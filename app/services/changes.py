"""V2-4 change management: form F, lifecycle, dynamic two-approver rounds (decisions D2, D4–D6).

Lifecycle: Draft → Awaiting Approval → Approved → Scheduled → Implementing → Review → Closed, with
Rejected and Cancelled as explicit outcomes. Rules enforced here (routes only call these):

* Only IT agents create changes. The requester / creator and *active* members of the implementing
  team manage them (edit, submit, progress, cancel, assign an implementer). Admins read only.
* Submission snapshots the team's two configured approvers into a new round. It is refused if the
  team has no configuration, if either approver is no longer an enabled IT agent and active member,
  if they are the same person, or if either is the requester or the person submitting.
* Each approver decides once per round; a rejection needs a reason and ends the round. Both must
  approve. Eligibility is checked again at decision time, so a directory or team change can't let an
  ineligible approver decide. An administrator can reassign a pending slot (audited, with a reason)
  to another eligible member; that never removes the two-approval requirement.
* A material edit (team, system, schedule, risk, priority, title/description or plans) after
  submission invalidates the open or approved round and returns the change to Draft; history is kept
  and a new round is needed. No material edits once implementation has started.
* Approved → Scheduled → Implementing requires the CURRENT round to be approved by both approvers.
* Every mutating call locks the change row (SELECT ... FOR UPDATE) and, where a form was shown,
  compares the version, so double submissions, parallel decisions and stale forms can't corrupt the
  state. Partial unique indexes back this up (one pending round per change, one live decision per
  slot and per approver).
* Changes have no SLA: no sla policy, no due dates, and incident reports exclude them.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import (
    ApprovalDecision, ApprovalRound, ChangeDetail, TeamApprover, TeamMember, Team, Ticket, TicketComment, User,
)
from ..models.base import utcnow
from ..security import permissions as perm
from ..security.session import Principal
from . import workflow as wf
from .audit import audit, audit_now
from .tickets import MAX_TEXT, TicketError, _clean, _history, _notify, _priority, _uuid, is_member, next_number

DRAFT, AWAITING, APPROVED, SCHEDULED, IMPLEMENTING, REVIEW, CLOSED, REJECTED, CANCELLED = (
    "draft", "awaiting_approval", "approved", "scheduled", "implementing", "review", "closed", "rejected", "cancelled")
STATUS_LABELS = {DRAFT: "Draft", AWAITING: "Awaiting Approval", APPROVED: "Approved", SCHEDULED: "Scheduled",
                 IMPLEMENTING: "Implementing", REVIEW: "Review", CLOSED: "Closed", REJECTED: "Rejected",
                 CANCELLED: "Cancelled"}
FLOW = (DRAFT, AWAITING, APPROVED, SCHEDULED, IMPLEMENTING, REVIEW, CLOSED)
OPEN = (DRAFT, AWAITING, APPROVED, SCHEDULED, IMPLEMENTING, REVIEW, REJECTED)
EDITABLE = (DRAFT, AWAITING, APPROVED, SCHEDULED, REJECTED)       # material edits allowed (D4)
CANCELLABLE = (DRAFT, AWAITING, APPROVED, SCHEDULED, REJECTED)
SUBMITTABLE = (DRAFT, REJECTED)
RISK_LABELS = {"low": "Low", "medium": "Medium", "high": "High"}
OUTCOME_LABELS = {"successful": "Successful", "successful_with_issues": "Successful with issues",
                  "backed_out": "Backed out", "failed": "Failed"}
# action -> (from, to)
TRANSITIONS = {"schedule": (APPROVED, SCHEDULED), "start": (SCHEDULED, IMPLEMENTING),
               "complete": (IMPLEMENTING, REVIEW), "close": (REVIEW, CLOSED)}
ACTION_LABELS = {"schedule": "Schedule", "start": "Start implementation", "complete": "Implementation complete → Review",
                 "close": "Close change"}
MATERIAL = ("assignment_group_id", "affected_system", "risk", "priority", "planned_start", "planned_end", "title",
            "description", "implementation_plan", "backout_plan", "test_plan")
FIELD_LABELS = {"assignment_group_id": "Implementing team", "affected_system": "Affected system", "risk": "Risk",
                "priority": "Priority", "planned_start": "Planned start", "planned_end": "Planned end",
                "title": "Short description", "description": "Description / business justification",
                "implementation_plan": "Implementation plan", "backout_plan": "Backout plan",
                "test_plan": "Test and validation plan"}


class ChangeError(TicketError):
    pass


class ChangeConflict(ChangeError):
    """The change was modified by someone else since the form was shown."""


# --- eligibility (D6) ---------------------------------------------------------------------------------
def approver_problem(db: Session, user: User | None, team_id) -> str | None:
    """Why this user can't approve for the team right now, or None if eligible. Checked when the
    configuration is saved, at submission (snapshot) and again at decision time."""
    if user is None:
        return "not found"
    if not user.enabled:
        return f"{user.display_name} is disabled"
    if user.role_codes != {"agent"}:
        return f"{user.display_name} is not an IT agent" + (" (several SDL roles)" if len(user.role_codes) > 1 else "")
    if not is_member(db, team_id, user.id):
        team = db.get(Team, team_id)
        return f"{user.display_name} is not an active member of {team.name if team else 'the team'}"
    return None


def eligible_approvers(db: Session, team_id) -> list[User]:
    rows = db.scalars(select(User).join(TeamMember, TeamMember.user_id == User.id)
                      .where(TeamMember.team_id == team_id, TeamMember.is_active, User.enabled)
                      .order_by(User.display_name))
    return [u for u in rows if u.role_codes == {"agent"}]


def team_config(db: Session, team_id) -> TeamApprover | None:
    return db.get(TeamApprover, team_id) if team_id else None


def config_problems(db: Session, cfg: TeamApprover | None) -> list[str]:
    if cfg is None:
        return ["No approvers are configured for this team."]
    out = [p for p in (approver_problem(db, cfg.primary, cfg.team_id), approver_problem(db, cfg.secondary, cfg.team_id)) if p]
    if cfg.primary_approver_id == cfg.secondary_approver_id:
        out.append("The two approvers must be different people.")
    return out


def set_team_approvers(db: Session, request, p: Principal, team: Team, primary_id, secondary_id) -> dict:
    """Form G (administrators). Validates eligibility, saves and audits. Open rounds keep their snapshot."""
    if not p.is_admin:
        raise ChangeError("Only administrators configure change approvers.")
    if not team.is_active:
        raise ChangeError(f"{team.name} is inactive.")
    primary, secondary = db.get(User, _uuid(primary_id)) if primary_id else None, \
        db.get(User, _uuid(secondary_id)) if secondary_id else None
    if primary is None or secondary is None:
        raise ChangeError("Choose both a primary and a secondary approver.")
    if primary.id == secondary.id:
        raise ChangeError("The primary and secondary approver must be different people.")
    for who in (primary, secondary):
        problem = approver_problem(db, who, team.id)
        if problem:
            raise ChangeError(f"{problem}. Approvers must be enabled IT agents and active members of the team.")
    cfg = db.get(TeamApprover, team.id)
    old = (cfg.primary.display_name, cfg.secondary.display_name) if cfg else (None, None)
    if cfg is None:
        cfg = TeamApprover(team_id=team.id, primary_approver_id=primary.id, secondary_approver_id=secondary.id,
                           updated_by_id=p.id)
        db.add(cfg)
    elif (cfg.primary_approver_id, cfg.secondary_approver_id) == (primary.id, secondary.id):
        return {}
    else:
        cfg.primary_approver_id, cfg.secondary_approver_id, cfg.updated_by_id = primary.id, secondary.id, p.id
        cfg.updated_at = utcnow()
    db.flush()
    db.expire(cfg, ["primary", "secondary"])
    changes = {"primary": [old[0], primary.display_name], "secondary": [old[1], secondary.display_name]}
    audit(db, "admin.team_approvers_updated", "success", request=request, actor_id=p.id, actor_username=p.user.username,
          target_type="team", target_id=team.id, detail={"team": team.name, "changes": changes})
    return changes


def clear_team_approvers(db: Session, request, p: Principal, team: Team) -> bool:
    if not p.is_admin:
        raise ChangeError("Only administrators configure change approvers.")
    cfg = db.get(TeamApprover, team.id)
    if cfg is None:
        return False
    detail = {"team": team.name, "removed": [cfg.primary.display_name, cfg.secondary.display_name]}
    db.delete(cfg)
    audit(db, "admin.team_approvers_cleared", "success", request=request, actor_id=p.id, actor_username=p.user.username,
          target_type="team", target_id=team.id, detail=detail)
    return True


# --- validation of form F --------------------------------------------------------------------------------
@dataclass
class ChangeForm:
    title: str = ""
    description: str = ""
    team_id: str = ""
    affected_system: str = ""
    risk: str = ""
    priority: str = ""
    planned_start: str = ""
    planned_end: str = ""
    implementation_plan: str = ""
    backout_plan: str = ""
    test_plan: str = ""


def _local_dt(value: str, label: str) -> datetime:
    raw = (value or "").strip()
    if not raw:
        raise ChangeError(f"Enter the {label} (date and time).")
    try:
        naive = datetime.fromisoformat(raw)
    except ValueError:
        raise ChangeError(f"Enter the {label} as a date and time.") from None
    if naive.tzinfo is None:
        naive = naive.replace(tzinfo=ZoneInfo(get_settings().display_tz))
    return naive.astimezone(timezone.utc)


def _text(value, label: str, minimum: int, maximum: int) -> str:
    value = _clean(value, maximum + 1)
    if len(value) < minimum:
        raise ChangeError(f"Enter the {label}." if minimum <= 1 else f"Enter the {label} (at least {minimum} characters).")
    if len(value) > maximum:
        raise ChangeError(f"The {label} can be at most {maximum} characters.")
    return value


def validate(db: Session, form: ChangeForm) -> dict:
    title = _text(" ".join((form.title or "").split()), "short description", 3, 200)
    system = _text(" ".join((form.affected_system or "").split()), "affected system or service", 2, 200)
    team = db.get(Team, _uuid(form.team_id)) if form.team_id not in (None, "", "none") else None
    if team is None or not team.is_active:
        raise ChangeError("Choose an active implementing team.")
    if form.risk not in RISK_LABELS:
        raise ChangeError("Choose the risk (Low, Medium or High).")
    priority = _priority(form.priority)
    start, end = _local_dt(form.planned_start, "planned start"), _local_dt(form.planned_end, "planned end")
    if end <= start:
        raise ChangeError("The planned end must be after the planned start.")
    return {"title": title, "description": _text(form.description, "description and business justification", 1, MAX_TEXT),
            "assignment_group_id": team.id, "affected_system": system, "risk": form.risk, "priority": priority,
            "planned_start": start, "planned_end": end,
            "implementation_plan": _text(form.implementation_plan, "implementation plan", 1, MAX_TEXT),
            "backout_plan": _text(form.backout_plan, "backout plan", 1, MAX_TEXT),
            "test_plan": _text(form.test_plan, "test and validation plan", 1, MAX_TEXT)}


# --- helpers ------------------------------------------------------------------------------------------------
def _lock(db: Session, t: Ticket, version=None) -> ChangeDetail:
    """Serialise every change operation on this record (row lock until commit) and detect stale forms."""
    db.execute(select(Ticket.id).where(Ticket.id == t.id).with_for_update())   # plain row lock, no joins
    db.refresh(t)
    if version not in (None, "") and str(t.version) != str(version):
        raise ChangeConflict("This change was updated by someone else after you opened it. "
                             "Your action was not applied; review the current state and try again.")
    detail = db.get(ChangeDetail, t.id, populate_existing=True)
    if detail is None:
        raise ChangeError("Not a change request.")
    return detail


def _require_manager(db: Session, p: Principal, t: Ticket) -> None:
    if not perm.can_manage_change(db, p, t):
        raise ChangeError("Only the requester and active members of the implementing team can do that.")


def current_round(db: Session, t: Ticket, detail: ChangeDetail | None = None) -> ApprovalRound | None:
    detail = detail or db.get(ChangeDetail, t.id)
    if detail is None or not detail.current_round:
        return None
    return db.scalar(select(ApprovalRound).where(ApprovalRound.change_id == t.id,
                                                 ApprovalRound.round_no == detail.current_round))


def rounds(db: Session, t: Ticket) -> list[ApprovalRound]:
    return list(db.scalars(select(ApprovalRound).where(ApprovalRound.change_id == t.id)
                           .order_by(ApprovalRound.round_no.desc())))


def live_decisions(rnd: ApprovalRound) -> list[ApprovalDecision]:
    return sorted([d for d in rnd.decisions if d.status != "reassigned"], key=lambda d: d.slot)


def approvals_valid(db: Session, t: Ticket, detail: ChangeDetail | None = None) -> bool:
    rnd = current_round(db, t, detail)
    if rnd is None or rnd.status != "approved":
        return False
    live = live_decisions(rnd)
    return len(live) == 2 and all(d.status == "approved" for d in live) and live[0].approver_id != live[1].approver_id


def _set_status(db: Session, t: Ticket, actor: User, new: str) -> None:
    _history(db, t, actor, "status", "status", t.status, new)
    t.status = new
    t.updated_at = utcnow()
    if new == CLOSED:
        t.closed_at = t.updated_at


def _fmt(field: str, value) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(ZoneInfo(get_settings().display_tz)).strftime("%Y-%m-%d %H:%M")
    if field == "priority":
        return wf.PRIORITY_LABELS.get(value, str(value))
    if field == "risk":
        return RISK_LABELS.get(value, value)
    text_ = str(value)
    return text_ if len(text_) <= 120 else text_[:117] + "…"


def _audit(db, request, p: Principal, event: str, t: Ticket, outcome: str = "success", **detail) -> None:
    audit(db, event, outcome, request=request, actor_id=p.id, actor_username=p.user.username,
          target_type="change", target_id=t.number, detail=detail)


# --- create / edit --------------------------------------------------------------------------------------------
def create_change(db: Session, request, p: Principal, form: ChangeForm, submit: bool = False) -> Ticket:
    if not p.is_agent:
        raise ChangeError("Only IT agents raise change requests.")
    values = validate(db, form)
    now = utcnow()
    t = Ticket(number=next_number(db, "change"), type="change", status=DRAFT, title=values["title"],
               description=values["description"], category_id=None, impact=None, urgency=None,
               priority=values["priority"], requester_id=p.id, created_by_id=p.id, contact_channel="portal",
               assignment_group_id=values["assignment_group_id"], created_at=now, updated_at=now)
    db.add(t)
    db.flush()
    db.add(ChangeDetail(ticket_id=t.id, **{k: values[k] for k in ("affected_system", "risk", "planned_start",
                                                                   "planned_end", "implementation_plan",
                                                                   "backout_plan", "test_plan")}))
    team = db.get(Team, values["assignment_group_id"])
    _history(db, t, p.user, "created", None, None,
             f"Change request, {wf.PRIORITY_LABELS[t.priority]}, {RISK_LABELS[values['risk']]} risk, "
             f"implementing team {team.name}, {values['affected_system']}")
    _audit(db, request, p, "change.created", t, team=team.name, risk=values["risk"], priority=t.priority)
    db.flush()
    if submit:
        submit_change(db, request, p, t, t.version)
    return t


def update_change(db: Session, request, p: Principal, t: Ticket, form: ChangeForm, version) -> list[str]:
    """Material edit (D4). Returns the labels of changed fields; [] if nothing changed."""
    detail = _lock(db, t, version)
    _require_manager(db, p, t)
    if t.status not in EDITABLE:
        raise ChangeError(f"A change that is {STATUS_LABELS[t.status]} can no longer be edited"
                          + (" (implementation has started)." if t.status in (IMPLEMENTING, REVIEW) else "."))
    values = validate(db, form)
    changed = []
    for field in MATERIAL:
        target = t if hasattr(Ticket, field) and field not in ("affected_system",) else detail
        old = getattr(target, field)
        new = values[field]
        if old != new:
            old_text, new_text = _fmt(field, old), _fmt(field, new)
            if field == "assignment_group_id":
                old_text = db.get(Team, old).name if old else None
                new_text = db.get(Team, new).name
            _history(db, t, p.user, "change_field", FIELD_LABELS[field], old_text, new_text)
            setattr(target, field, new)
            changed.append(FIELD_LABELS[field])
    if not changed:
        return []
    if t.assigned_to_id and not is_member(db, t.assignment_group_id, t.assigned_to_id):
        _history(db, t, p.user, "assignment", "assigned_to", t.assignee.display_name if t.assignee else None, None)
        t.assigned_to_id = None
    t.updated_at = utcnow()
    invalidated = None
    if t.status != DRAFT:
        invalidated = _close_round(db, t, detail, "invalidated", f"Material edit: {', '.join(changed)}", p.user)
        _set_status(db, t, p.user, DRAFT)
    _audit(db, request, p, "change.edited", t, fields=changed,
           invalidated_round=invalidated.round_no if invalidated else None)
    db.flush()
    return changed


def _close_round(db: Session, t: Ticket, detail: ChangeDetail, status: str, reason: str, actor: User) -> ApprovalRound | None:
    """Ends the current round (invalidated / cancelled); pending decisions are cancelled. Approved or
    rejected decisions stay as history. Approvers of a still-open round are told."""
    rnd = current_round(db, t, detail)
    if rnd is None or rnd.status not in ("pending", "approved"):
        return None
    was = rnd.status
    rnd.status, rnd.closed_at, rnd.close_reason = status, utcnow(), reason
    for d in live_decisions(rnd):
        if d.status == "pending":
            d.status, d.decided_at = "cancelled", rnd.closed_at
        _notify(db, d.approver_id, t, f"approval.{status}", f"{t.number}: approval round {rnd.round_no} {status}",
                reason, skip=actor.id)
    _history(db, t, actor, "approval", None, None,
             f"Round {rnd.round_no} {status} (was {was}): {reason}")
    return rnd


# --- submit (snapshot) --------------------------------------------------------------------------------------------
def submit_change(db: Session, request, p: Principal, t: Ticket, version) -> ApprovalRound:
    detail = _lock(db, t, version)
    _require_manager(db, p, t)
    if t.status not in SUBMITTABLE:
        raise ChangeError(f"Only a draft or rejected change can be submitted (this one is {STATUS_LABELS[t.status]}).")
    cfg = team_config(db, t.assignment_group_id)
    team = db.get(Team, t.assignment_group_id)
    if cfg is None:
        raise ChangeError(f"{team.name} has no change approvers configured. Ask an administrator to configure two "
                          "approvers for the team (Teams & Members → Approval configuration).")
    approvers = [db.get(User, cfg.primary_approver_id), db.get(User, cfg.secondary_approver_id)]
    for who in approvers:
        problem = approver_problem(db, who, team.id)
        if problem:
            raise ChangeError(f"Submission refused: {problem}. Ask an administrator to update the approvers of {team.name}.")
    if approvers[0].id == approvers[1].id:
        raise ChangeError(f"Submission refused: {team.name} needs two different approvers.")
    for who in approvers:
        if who.id in (t.requester_id, p.id):
            raise ChangeError(f"Submission refused: {who.display_name} is one of the configured approvers of {team.name} "
                              "and can't approve their own change. Ask an administrator to configure other approvers.")
    now = utcnow()
    detail.current_round += 1
    detail.submitted_at = now
    rnd = ApprovalRound(change_id=t.id, round_no=detail.current_round, status="pending", submitted_at=now,
                        submitted_by_id=p.id)
    db.add(rnd)
    db.flush()
    for slot, who in enumerate(approvers, start=1):
        db.add(ApprovalDecision(round_id=rnd.id, slot=slot, approver_id=who.id, status="pending", created_at=now))
        _notify(db, who.id, t, "approval.requested", f"Approval needed: {t.number}",
                f"{p.user.display_name} submitted {t.number} ({t.title}) for {team.name}. Round {rnd.round_no}.")
    _history(db, t, p.user, "approval", None, None,
             f"Round {rnd.round_no} submitted for approval by {approvers[0].display_name} and {approvers[1].display_name}")
    _set_status(db, t, p.user, AWAITING)
    if t.requester_id != p.id:
        _notify(db, t.requester_id, t, "change.submitted", f"{t.number} submitted for approval", t.title)
    _audit(db, request, p, "change.submitted", t, round=rnd.round_no,
           approvers=[approvers[0].username, approvers[1].username], team=team.name)
    db.flush()
    db.expire(rnd, ["decisions"])
    return rnd


# --- decisions (H) ------------------------------------------------------------------------------------------------
def decide(db: Session, request, p: Principal, t: Ticket, decision_id, action: str, comment: str) -> ApprovalDecision:
    if action not in ("approve", "reject"):
        raise ChangeError("Choose Approve or Reject.")
    detail = _lock(db, t)
    decision = db.get(ApprovalDecision, _uuid(decision_id), populate_existing=True) if decision_id else None
    if decision is None or decision.approver_id != p.id:
        raise ChangeError("You are not an approver of this change.")
    rnd = db.get(ApprovalRound, decision.round_id, populate_existing=True)
    if rnd.change_id != t.id:
        raise ChangeError("You are not an approver of this change.")
    if decision.status != "pending":
        raise ChangeError(f"Your decision for round {rnd.round_no} is already recorded ({decision.status}).")
    if rnd.status != "pending" or rnd.round_no != detail.current_round or t.status != AWAITING:
        raise ChangeError(f"Approval round {rnd.round_no} is no longer open ({rnd.status}).")
    if p.id in (t.requester_id, rnd.submitted_by_id):
        raise ChangeError("You can't approve a change you requested or submitted.")
    problem = approver_problem(db, p.user, t.assignment_group_id)
    if problem:
        # recorded in its own transaction (nothing else has changed yet), so the refusal stays in the audit log
        audit_now(db, "approval.refused", "denied", request=request, actor_id=p.id, actor_username=p.user.username,
                  target_type="change", target_id=t.number, detail={"round": rnd.round_no, "reason": problem})
        raise ChangeError(f"You can no longer decide on this change: {problem}. An administrator can reassign the approval.")
    comment = _clean(comment, 2000)
    if action == "reject" and not comment:
        raise ChangeError("Enter the reason for rejecting the change.")
    now = utcnow()
    decision.status = "approved" if action == "approve" else "rejected"
    decision.comment, decision.decided_at = comment or None, now
    _history(db, t, p.user, "approval", None, None,
             f"{p.user.display_name} {decision.status} round {rnd.round_no}" + (f": {comment}" if comment else ""))
    _audit(db, request, p, f"approval.{decision.status}", t, round=rnd.round_no, slot=decision.slot, comment=comment or None)
    others = [d for d in live_decisions(rnd) if d.id != decision.id]
    if action == "reject":
        rnd.status, rnd.closed_at, rnd.close_reason = "rejected", now, f"Rejected by {p.user.display_name}"
        for d in others:
            if d.status == "pending":
                d.status, d.decided_at = "cancelled", now
                _notify(db, d.approver_id, t, "approval.closed", f"{t.number}: approval no longer needed",
                        f"Round {rnd.round_no} was rejected by {p.user.display_name}.")
        _set_status(db, t, p.user, REJECTED)
        _notify(db, t.requester_id, t, "change.rejected", f"{t.number} was rejected",
                f"{p.user.display_name}: {comment}")
    elif all(d.status == "approved" for d in others):
        rnd.status, rnd.closed_at = "approved", now
        _set_status(db, t, p.user, APPROVED)
        _notify(db, t.requester_id, t, "change.approved", f"{t.number} is approved",
                f"Both approvers approved round {rnd.round_no}. It can now be scheduled.")
    else:
        t.updated_at = now
        _notify(db, t.requester_id, t, "approval.decision", f"{t.number}: 1 of 2 approvals",
                f"{p.user.display_name} approved round {rnd.round_no}.")
    db.flush()
    return decision


def reassign(db: Session, request, p: Principal, t: Ticket, decision_id, new_approver_id, reason: str) -> ApprovalDecision:
    """D5: an administrator replaces an unavailable PENDING approver. Never approves, never skips a slot."""
    if not p.is_admin:
        raise ChangeError("Only administrators can reassign an approval.")
    detail = _lock(db, t)
    decision = db.get(ApprovalDecision, _uuid(decision_id), populate_existing=True) if decision_id else None
    rnd = db.get(ApprovalRound, decision.round_id, populate_existing=True) if decision else None
    if decision is None or rnd.change_id != t.id:
        raise ChangeError("That approval does not belong to this change.")
    if decision.status != "pending" or rnd.status != "pending" or rnd.round_no != detail.current_round:
        raise ChangeError("Only a pending approval in the open round can be reassigned.")
    reason = _clean(reason, 1000)
    if not reason:
        raise ChangeError("Enter the reason for the reassignment (for example: on leave until …).")
    new = db.get(User, _uuid(new_approver_id)) if new_approver_id else None
    if new is None:
        raise ChangeError("Choose the new approver.")
    other_ids = {d.approver_id for d in live_decisions(rnd) if d.id != decision.id}
    if new.id in (t.requester_id, rnd.submitted_by_id):
        raise ChangeError(f"{new.display_name} requested or submitted this change and can't approve it.")
    if new.id in other_ids:
        raise ChangeError(f"{new.display_name} is already the other approver; two different people must approve.")
    problem = approver_problem(db, new, t.assignment_group_id)
    if problem:
        raise ChangeError(f"Can't reassign: {problem}.")
    if new.id == decision.approver_id:
        raise ChangeError(f"{new.display_name} already holds this approval.")
    now = utcnow()
    old = decision.approver
    decision.status, decision.decided_at = "reassigned", now
    decision.reassigned_by_id, decision.reassign_reason = p.id, reason
    db.flush()                                   # frees the slot (partial unique index) before the new row
    new_decision = ApprovalDecision(round_id=rnd.id, slot=decision.slot, approver_id=new.id, status="pending",
                                    created_at=now)
    db.add(new_decision)
    _history(db, t, p.user, "approval", None, None,
             f"Round {rnd.round_no}: approval reassigned from {old.display_name} to {new.display_name} ({reason})")
    _notify(db, new.id, t, "approval.requested", f"Approval needed: {t.number}",
            f"{p.user.display_name} reassigned an approval of {t.number} to you: {reason}")
    _notify(db, old.id, t, "approval.reassigned", f"{t.number}: approval reassigned", reason)
    _notify(db, t.requester_id, t, "approval.reassigned", f"{t.number}: approver changed",
            f"{old.display_name} → {new.display_name}: {reason}")
    _audit(db, request, p, "approval.reassigned", t, round=rnd.round_no, slot=decision.slot, old=old.username,
           new=new.username, reason=reason)
    t.updated_at = now
    db.flush()
    db.expire(rnd, ["decisions"])
    return new_decision


# --- lifecycle ------------------------------------------------------------------------------------------------------
def transition(db: Session, request, p: Principal, t: Ticket, action: str, version, outcome: str = "",
               notes: str = "") -> str:
    if action not in TRANSITIONS:
        raise ChangeError("Unknown action.")
    detail = _lock(db, t, version)
    _require_manager(db, p, t)
    source, target = TRANSITIONS[action]
    if t.status != source:
        raise ChangeError(f"{ACTION_LABELS[action]} is only possible from {STATUS_LABELS[source]} "
                          f"(this change is {STATUS_LABELS[t.status]}).")
    if action in ("schedule", "start") and not approvals_valid(db, t, detail):
        raise ChangeError("Implementation needs a current approval round approved by both approvers.")
    now = utcnow()
    if action == "start":
        detail.actual_start = now
    elif action == "complete":
        detail.actual_end = now
    elif action == "close":
        notes = _clean(notes, MAX_TEXT)
        if outcome not in OUTCOME_LABELS or not notes:
            raise ChangeError("Choose the outcome and enter the review notes to close the change.")
        detail.outcome, detail.closure_notes = outcome, notes
        _history(db, t, p.user, "change_field", "Outcome", None, f"{OUTCOME_LABELS[outcome]}: {notes}")
    _set_status(db, t, p.user, target)
    _notify(db, t.requester_id, t, "change.status", f"{t.number} is now {STATUS_LABELS[target]}", t.title, skip=p.id)
    if t.assigned_to_id:
        _notify(db, t.assigned_to_id, t, "change.status", f"{t.number} is now {STATUS_LABELS[target]}", t.title, skip=p.id)
    _audit(db, request, p, "change.transition", t, source=source, target=target,
           **({"change_outcome": outcome} if action == "close" else {}))
    db.flush()
    return target


def cancel(db: Session, request, p: Principal, t: Ticket, version, reason: str) -> None:
    detail = _lock(db, t, version)
    _require_manager(db, p, t)
    if t.status not in CANCELLABLE:
        raise ChangeError(f"A change that is {STATUS_LABELS[t.status]} can't be cancelled"
                          + (" once implementation has started; complete it and record the outcome." if t.status in (
                              IMPLEMENTING, REVIEW) else "."))
    reason = _clean(reason, 2000)
    if not reason:
        raise ChangeError("Enter the reason for cancelling the change.")
    _close_round(db, t, detail, "cancelled", f"Change cancelled: {reason}", p.user)
    detail.closure_notes = reason
    _set_status(db, t, p.user, CANCELLED)
    _notify(db, t.requester_id, t, "change.status", f"{t.number} was cancelled", reason, skip=p.id)
    _audit(db, request, p, "change.cancelled", t, reason=reason)
    db.flush()


def assign_implementer(db: Session, request, p: Principal, t: Ticket, user_id, version) -> None:
    _lock(db, t, version)
    _require_manager(db, p, t)
    if t.status in (CLOSED, CANCELLED):
        raise ChangeError("This change is finished.")
    new_id = _uuid(user_id)
    if new_id == t.assigned_to_id:
        return
    new = None
    if new_id is not None:
        new = db.get(User, new_id)
        if new is None or not new.enabled or not new.is_it_agent or not is_member(db, t.assignment_group_id, new.id):
            raise ChangeError("The implementer must be an enabled IT agent and an active member of the implementing team.")
    _history(db, t, p.user, "assignment", "assigned_to", t.assignee.display_name if t.assignee else None,
             new.display_name if new else None)
    t.assigned_to_id, t.assigned_at, t.updated_at = new_id, utcnow() if new else None, utcnow()
    if new:
        _notify(db, new.id, t, "change.assigned", f"{t.number} assigned to you for implementation", t.title, skip=p.id)
    _audit(db, request, p, "change.implementer", t, implementer=new.username if new else None)
    db.flush()


def post(db: Session, p: Principal, t: Ticket, visibility: str, body: str) -> str:
    """Communication on a change (form E semantics): never changes fields or state, no version bump.
    Internal work notes are for the implementing team only."""
    from sqlalchemy import update as sql_update

    body = _clean(body, MAX_TEXT)
    if visibility not in ("public", "internal"):
        raise ChangeError("Choose comment or internal work note.")
    if not body:
        raise ChangeError("Write a comment or work note first.")
    if not perm.can_post(db, p, t, visibility):
        raise ChangeError("Only the implementing team can add internal work notes." if visibility == "internal"
                          else "Comments can't be added to this change.")
    db.add(TicketComment(ticket_id=t.id, author_id=p.id, visibility=visibility, body=body))
    _history(db, t, p.user, "work_note" if visibility == "internal" else "comment")
    if visibility == "public":
        for uid in {t.requester_id, t.assigned_to_id} - {None, p.id}:
            _notify(db, uid, t, "change.comment", f"New comment on {t.number}", body)
    db.flush()
    db.execute(sql_update(Ticket).where(Ticket.id == t.id).values(updated_at=utcnow()))
    db.expire(t, ["updated_at"])
    return "work note" if visibility == "internal" else "comment"


# --- queries ----------------------------------------------------------------------------------------------------------
def scope_clause(db: Session, p: Principal):
    """Changes an agent may see: requested/created by them, in one of their active teams, assigned to
    them, or where they are (or were) an approver."""
    team_ids = select(TeamMember.team_id).where(TeamMember.user_id == p.id, TeamMember.is_active)
    approver_of = select(ApprovalRound.change_id).join(ApprovalDecision, ApprovalDecision.round_id == ApprovalRound.id) \
        .where(ApprovalDecision.approver_id == p.id)
    return and_(Ticket.type == "change", or_(Ticket.requester_id == p.id, Ticket.created_by_id == p.id,
                                             Ticket.assigned_to_id == p.id, Ticket.assignment_group_id.in_(team_ids),
                                             Ticket.id.in_(approver_of)))


def pending_for(db: Session, p: Principal):
    """(decision, round, change) awaiting this user's decision, oldest first."""
    return db.execute(select(ApprovalDecision, ApprovalRound, Ticket)
                      .join(ApprovalRound, ApprovalRound.id == ApprovalDecision.round_id)
                      .join(Ticket, Ticket.id == ApprovalRound.change_id)
                      .where(ApprovalDecision.approver_id == p.id, ApprovalDecision.status == "pending",
                             ApprovalRound.status == "pending", Ticket.status == AWAITING)
                      .order_by(ApprovalRound.submitted_at)).unique().all()


def history_for(db: Session, p: Principal, limit: int = 200):
    return db.execute(select(ApprovalDecision, ApprovalRound, Ticket)
                      .join(ApprovalRound, ApprovalRound.id == ApprovalDecision.round_id)
                      .join(Ticket, Ticket.id == ApprovalRound.change_id)
                      .where(ApprovalDecision.approver_id == p.id, ApprovalDecision.status != "pending")
                      .order_by(ApprovalDecision.decided_at.desc().nulls_last()).limit(limit)).unique().all()


def pending_approvals_total(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(ApprovalDecision)
                     .join(ApprovalRound, ApprovalRound.id == ApprovalDecision.round_id)
                     .where(ApprovalDecision.status == "pending", ApprovalRound.status == "pending")) or 0


def my_decision(rnd: ApprovalRound | None, p: Principal) -> ApprovalDecision | None:
    if rnd is None or rnd.status != "pending":
        return None
    return next((d for d in live_decisions(rnd) if d.approver_id == p.id and d.status == "pending"), None)
