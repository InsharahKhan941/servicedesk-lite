"""Ticket workflow: creation, agent updates, requester actions.

Every change and its ticket_history rows are added to the caller's session and committed
together (one transaction). Concurrent edits are detected with tickets.version: the form
posts the version it showed, and SQLAlchemy's version_id_col rejects any stale write.
Status changes follow services.workflow.TRANSITIONS exactly.
"""
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, text, update
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import (
    Category, Notification, SlaPolicy, Team, TeamMember, Ticket, TicketComment, TicketHistory, User,
)
from ..models.base import utcnow
from ..models.tickets import TICKET_TYPES
from ..security import permissions as perm
from ..security.request_id import current_request_id
from ..security.session import Principal
from . import workflow as wf

RESOLUTION_CODES = [
    "Solved (permanently)",
    "Solved (workaround)",
    "Not solved (not reproducible)",
    "Not solved (too costly)",
    "Duplicate",
]
CANCELLED = "Cancelled by requester"
CONFIRMED = "Confirmed by requester"
TYPE_LABELS = {"incident": "Incident", "request": "Service request"}
MAX_TITLE, MAX_TEXT = 200, 10000


class TicketError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class TicketConflict(TicketError):
    pass


# --- helpers ------------------------------------------------------------------------
def _history(db: Session, t: Ticket, actor: User | None, action: str, field: str | None = None,
             old=None, new=None) -> None:
    db.add(TicketHistory(ticket_id=t.id, actor_id=actor.id if actor else None, action=action, field=field,
                         old_value=None if old is None else str(old)[:2000],
                         new_value=None if new is None else str(new)[:2000], request_id=current_request_id()))


def _notify(db: Session, user_id: uuid.UUID | None, t: Ticket, event: str, title: str, body: str | None = None,
            skip: uuid.UUID | None = None) -> None:
    if user_id and user_id != skip:
        db.add(Notification(user_id=user_id, ticket_id=t.id, event_type=event, title=title[:200],
                            body=(body or t.title)[:1000], status="delivered"))


def _clean(value: str | None, limit: int) -> str:
    return (value or "").replace("\x00", "").strip()[:limit]


def _level(value, name: str) -> int:
    try:
        v = int(value)
    except (TypeError, ValueError):
        raise TicketError(f"Choose a valid {name}.") from None
    if v not in (1, 2, 3):
        raise TicketError(f"Choose a valid {name}.")
    return v


def _uuid(value) -> uuid.UUID | None:
    if value in (None, "", "none"):
        return None
    try:
        return uuid.UUID(str(value))
    except ValueError:
        raise TicketError("Invalid selection.") from None


def apply_sla(db: Session, t: Ticket) -> None:
    policy = db.scalar(select(SlaPolicy).where(SlaPolicy.priority == t.priority, SlaPolicy.is_active))
    t.sla_policy_id = policy.id if policy else None
    start = t.created_at or utcnow()
    t.response_due_at = start + timedelta(minutes=policy.response_minutes) if policy else None
    t.resolution_due_at = start + timedelta(minutes=policy.resolution_minutes) if policy else None


NUMBER_SEQUENCES = {"incident": "ticket_number_seq", "request": "req_number_seq", "change": "chg_number_seq"}
FIXED_PREFIX = {"request": "REQ", "change": "CHG"}


def number_prefix(type: str) -> str:
    return FIXED_PREFIX.get(type) or get_settings().ticket_prefix  # INC by default


def next_number(db: Session, type: str = "incident") -> str:
    """INC/REQ/CHG + at least six digits from that type's own PostgreSQL sequence (atomic, shared by both
    web apps). A rolled-back transaction may leave a gap; numbers are never reused."""
    s = get_settings()
    seq = db.execute(text(f'SELECT nextval(\'"{s.db_schema}".{NUMBER_SEQUENCES[type]}\')')).scalar()
    return f"{number_prefix(type)}{seq:06d}"


def _priority(value) -> int:
    try:
        v = int(str(value).strip())
    except (TypeError, ValueError):
        raise TicketError("Choose a priority (P1 Critical, P2 High, P3 Moderate or P4 Low).") from None
    if v not in (1, 2, 3, 4):
        raise TicketError("Choose a priority (P1 Critical, P2 High, P3 Moderate or P4 Low).")
    return v


def _required_by(value) -> date | None:
    raw = (value or "").strip()
    if not raw:
        return None
    try:
        day = date.fromisoformat(raw)
    except ValueError:
        raise TicketError("Enter the required-by date as a date (YYYY-MM-DD).") from None
    today = datetime.now(ZoneInfo(get_settings().display_tz)).date()
    if day < today:
        raise TicketError("The required-by date cannot be in the past.")
    if day > today + timedelta(days=366):
        raise TicketError("The required-by date must be within the next year.")
    return day


def is_member(db: Session, team_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    """Active membership only: retired memberships are kept for history but cannot take new work."""
    row = db.get(TeamMember, (team_id, user_id))
    return row is not None and row.is_active


def assignable_engineers(db: Session) -> dict[uuid.UUID, list[User]]:
    """Active IT agents/admins per active team (for the Assigned to list)."""
    rows = db.execute(select(TeamMember.team_id, User).join(User, User.id == TeamMember.user_id)
                      .join(Team, Team.id == TeamMember.team_id)
                      .where(User.enabled, Team.is_active, TeamMember.is_active).order_by(User.display_name)).all()
    out: dict[uuid.UUID, list[User]] = {}
    for team_id, user in rows:
        if user.is_it_agent:
            out.setdefault(team_id, []).append(user)
    return out


def _check_engineer(db: Session, team_id: uuid.UUID | None, user_id: uuid.UUID | None) -> User | None:
    if user_id is None:
        return None
    if team_id is None:
        raise TicketError("Choose an assignment group before assigning an engineer.")
    engineer = db.get(User, user_id)
    if engineer is None or not engineer.enabled or not engineer.is_it_agent:
        raise TicketError("Tickets can only be assigned to active IT agents.")
    if not is_member(db, team_id, user_id):
        team = db.get(Team, team_id)
        raise TicketError(f"{engineer.display_name} is not a member of {team.name if team else 'that group'}.")
    return engineer


def _set_status(t: Ticket, new: str, now: datetime) -> None:
    t.status = new
    if new == wf.RESOLVED:
        t.resolved_at = now
        t.closed_at = None
    elif new == wf.CLOSED:
        t.closed_at = now
        t.resolved_at = t.resolved_at or now
    elif new == wf.REOPENED:
        t.reopen_count += 1
        t.resolved_at = t.closed_at = None
        t.resolution_code = t.resolution_notes = None


def _check_version(t: Ticket, version) -> None:
    try:
        posted = int(version)
    except (TypeError, ValueError):
        posted = -1
    if posted != t.version:
        raise TicketConflict(f"{t.number} was changed by someone else while you were editing. "
                             "Your changes were not saved - review the latest version and try again.")


# --- create ---------------------------------------------------------------------------------
CHANNEL_LABELS = {"portal": "Portal", "telephone": "Telephone", "email": "Email", "walk_in": "Walk-in"}


def eligible_requesters(db: Session) -> list[User]:
    """People an IT agent may log a ticket for: enabled users whose single role is Employee."""
    return [u for u in db.scalars(select(User).where(User.enabled).order_by(User.display_name))
            if u.role_codes == {"employee"}]


def create_ticket(db: Session, p: Principal, *, type: str, title: str, description: str, category_id, priority,
                  required_by=None, requester_id=None, channel: str | None = None, group_id=None,
                  assignee_id=None) -> Ticket:
    """V2-2: incidents (form A) and service requests (form B) from employees; IT can also log either for
    themselves or on behalf of an employee (form C) with a contact channel and an optional first assignment.
    Priority is chosen explicitly (no impact x urgency); the SLA follows that priority."""
    if type not in TICKET_TYPES:
        raise TicketError("Choose incident or service request.")
    is_request = type == "request"
    title, description = _clean(title, MAX_TITLE), _clean(description, MAX_TEXT)
    if len(title) < 3:
        raise TicketError("Enter the requested item or service (at least 3 characters)." if is_request
                          else "Enter a short description (at least 3 characters).")
    if not description:
        raise TicketError("Enter a business justification." if is_request else "Describe the problem.")
    category = db.get(Category, _uuid(category_id)) if category_id else None
    if category is None or not category.is_active or category.kind != type:
        raise TicketError("Choose a request type." if is_request else "Choose a category.")
    priority = _priority(priority)
    due = _required_by(required_by) if is_request else None

    requester, created_by = p.user, p.user
    if p.is_agent:  # form C: IT logs the ticket for itself or for an employee, with the contact channel
        if channel not in CHANNEL_LABELS:
            raise TicketError("Choose how the request reached IT (portal, telephone, email or walk-in).")
        if requester_id not in (None, "", "self", str(p.id)):
            requester = db.get(User, _uuid(requester_id))
            if requester is None or not requester.enabled or requester.role_codes != {"employee"}:
                raise TicketError("Choose yourself or an active employee as the requester.")
    elif p.is_employee:
        channel = "portal"  # employees always raise their own tickets through the portal
    else:
        raise TicketError("Administrators oversee tickets but do not raise them.")

    group = None
    if p.is_agent and group_id not in (None, "", "none"):
        group = db.get(Team, _uuid(group_id))
        if group is None or not group.is_active:
            raise TicketError("Choose an active assignment group.")
    elif category.default_team_id:
        group = db.get(Team, category.default_team_id)
    engineer = None
    if p.is_agent and assignee_id not in (None, "", "none"):
        engineer = _check_engineer(db, group.id if group else None, _uuid(assignee_id))

    now = utcnow()
    t = Ticket(number=next_number(db, type), type=type, title=title, description=description,
               category_id=category.id, impact=None, urgency=None, priority=priority, status=wf.NEW,
               requester_id=requester.id, created_by_id=created_by.id, contact_channel=channel,
               required_by=due, assignment_group_id=group.id if group else None, created_at=now, updated_at=now)
    apply_sla(db, t)
    db.add(t)
    db.flush()
    summary = f"{TYPE_LABELS[type]}, {wf.PRIORITY_LABELS[priority]}, {category.name}"
    if group:
        summary += f", routed to {group.name}"
    if requester.id != created_by.id:
        summary += f", logged by {created_by.display_name} for {requester.display_name} via {CHANNEL_LABELS[channel]}"
    elif channel != "portal":
        summary += f", via {CHANNEL_LABELS[channel]}"
    _history(db, t, created_by, "created", None, None, summary)
    if engineer:
        _history(db, t, created_by, "assignment", "assigned_to", None, engineer.display_name)
        t.assigned_to_id, t.assigned_at = engineer.id, now
        _history(db, t, created_by, "status", "status", wf.NEW, wf.ASSIGNED)
        t.status = wf.ASSIGNED
        _notify(db, engineer.id, t, "ticket.assigned", f"{t.number} assigned to you", skip=created_by.id)
    _notify(db, requester.id, t, "ticket.created", f"{t.number} received",
            f"We received your {TYPE_LABELS[type].lower()}: {title}", skip=None if requester.id == created_by.id
            else created_by.id)
    db.flush()
    return t


# --- engineer update (form D: fields only) ------------------------------------------------------
@dataclass
class AgentUpdate:
    """The ONLY fields an engineer's Update can change. Anything else posted is ignored (server-side
    allowlist): category / request type, priority, title, description and requester are read-only, and
    messages go through post_message(), never through Update."""
    version: str | int | None = None
    group_id: str | None = None
    assignee_id: str | None = None
    status: str | None = None
    resolution_code: str | None = None
    resolution_notes: str | None = None
    state_reason: str = ""      # required for On Hold and for reopening; recorded in the ticket history
    assign_to_me: bool = False
    changes: list[str] = field(default_factory=list)


def agent_update(db: Session, p: Principal, t: Ticket, u: AgentUpdate) -> list[str]:
    if not perm.can_operate(db, p, t):
        raise TicketError("Only engineers of this ticket's assignment group can update it.")
    _check_version(t, u.version)
    now = utcnow()
    actor = p.user
    reason = _clean(u.state_reason, 1000)
    changes: list[str] = []

    # assignment group + engineer (a hand-off to another team is allowed; the engineer must belong to it)
    group_id = t.assignment_group_id if u.group_id is None else _uuid(u.group_id)
    assignee_id = t.assigned_to_id if u.assignee_id is None else _uuid(u.assignee_id)
    if u.assign_to_me:
        if group_id is None or not is_member(db, group_id, p.id):
            mine = db.scalar(select(TeamMember.team_id).join(Team).where(TeamMember.user_id == p.id, TeamMember.is_active, Team.is_active)
                             .order_by(Team.name))
            if mine is None:
                raise TicketError("You are not a member of any assignment group. Ask an administrator to add you to a team.")
            group_id = mine
        assignee_id = p.id
    if group_id != t.assignment_group_id and assignee_id == t.assigned_to_id and assignee_id is not None \
            and (group_id is None or not is_member(db, group_id, assignee_id)):
        assignee_id = None  # moving to another group clears an engineer who is not in it
    explicit_target = u.status if u.status and u.status != t.status else None
    if explicit_target == wf.IN_PROGRESS and assignee_id is None and t.status in (wf.NEW, wf.REOPENED):
        if group_id is None or not is_member(db, group_id, p.id):
            mine = db.scalar(select(TeamMember.team_id).join(Team).where(TeamMember.user_id == p.id, TeamMember.is_active, Team.is_active)
                             .order_by(Team.name))
            if group_id is None and mine is not None:
                group_id = mine
            elif group_id is not None:
                raise TicketError("Starting work assigns the ticket to you, but you are not in its assignment group. "
                                  "Choose an engineer from that group or change the group.")
        assignee_id = p.id
    if group_id is not None and u.group_id is not None:
        team = db.get(Team, group_id)
        if team is None or not team.is_active:
            raise TicketError("Choose a valid assignment group.")
    if (group_id, assignee_id) != (t.assignment_group_id, t.assigned_to_id):
        engineer = _check_engineer(db, group_id, assignee_id)
    else:
        engineer = t.assignee
    if group_id != t.assignment_group_id:
        old = t.assignment_group.name if t.assignment_group else None
        new = db.get(Team, group_id).name if group_id else None
        _history(db, t, actor, "assignment", "assignment_group", old, new)
        t.assignment_group_id = group_id
        changes.append("assignment group")
    if assignee_id != t.assigned_to_id:
        _history(db, t, actor, "assignment", "assigned_to", t.assignee.display_name if t.assignee else None,
                 engineer.display_name if engineer else None)
        t.assigned_to_id = assignee_id
        t.assigned_at = now if assignee_id else None
        changes.append("assigned to")
        if engineer:
            _notify(db, engineer.id, t, "ticket.assigned", f"{t.number} assigned to you", skip=p.id)

    # status (explicit, or implied by assignment changes)
    target = explicit_target
    if target is None and "assigned to" in changes:
        if assignee_id and t.status in (wf.NEW, wf.REOPENED):
            target = wf.ASSIGNED
        elif assignee_id is None and t.status == wf.ASSIGNED:
            target = wf.NEW
    if target:
        transition = wf.find_transition(t.status, target, wf.AGENT)
        if transition is None:
            raise TicketError(f"A ticket cannot move from {wf.STATUS_LABELS[t.status]} to "
                              f"{wf.STATUS_LABELS.get(target, target)}.")
        needs = set(transition.requires)
        if "assignee" in needs and not assignee_id:
            raise TicketError("Choose an engineer to move the ticket to Assigned.")
        if "reason" in needs and not reason:
            raise TicketError("Enter a state change reason explaining why the ticket is on hold.")
        if "comment" in needs and not reason:
            raise TicketError("Enter a state change reason explaining why the ticket is being reopened.")
        if "resolution" in needs:
            code, notes = _clean(u.resolution_code, 40), _clean(u.resolution_notes, MAX_TEXT)
            if code not in RESOLUTION_CODES or not notes:
                raise TicketError("Choose a resolution code and enter resolution notes to resolve the ticket.")
            t.resolution_code, t.resolution_notes = code, notes
            _history(db, t, actor, "resolution", "resolution", None, f"{code}: {notes}")
        old_status = t.status
        _set_status(t, target, now)
        _history(db, t, actor, "status", "status", old_status, target)
        if reason and ("reason" in needs or "comment" in needs):
            _history(db, t, actor, "state_reason", "state_reason", None, reason)  # engineers only, not the portal
        changes.append("state")
        # a state change is not a response to the requester: first_response_at is set only by post_message()
        _notify(db, t.requester_id, t, "ticket.status", f"{t.number} is now {wf.STATUS_LABELS[target]}",
                (f"Resolution: {t.resolution_code} - {t.resolution_notes}" if target == wf.RESOLVED else t.title),
                skip=p.id)
    elif t.status == wf.RESOLVED and (u.resolution_code or u.resolution_notes):
        code, notes = _clean(u.resolution_code, 40), _clean(u.resolution_notes, MAX_TEXT)
        if code in RESOLUTION_CODES and notes and (code, notes) != (t.resolution_code, t.resolution_notes):
            _history(db, t, actor, "resolution", "resolution", f"{t.resolution_code}: {t.resolution_notes}", f"{code}: {notes}")
            t.resolution_code, t.resolution_notes = code, notes
            changes.append("resolution")

    if not changes:
        return []
    t.updated_at = now
    db.flush()
    return changes


# --- communication (form E: message only) ----------------------------------------------------------
def post_message(db: Session, p: Principal, t: Ticket, visibility: str, body: str) -> str:
    """Adds a public comment or an internal work note. Never changes assignment, state or any other field
    (the ticket row only gets its activity time, without a version bump, so open Update forms stay valid)."""
    body = _clean(body, MAX_TEXT)
    if visibility not in ("public", "internal"):
        raise TicketError("Choose public comment or internal work note.")
    if not body:
        raise TicketError("Write a comment or work note first.")
    if not perm.can_post(db, p, t, visibility):
        if visibility == "internal":
            raise TicketError("Only engineers of this ticket's assignment group can add internal work notes.")
        raise TicketError("This ticket is closed. Comments can no longer be added." if t.status == wf.CLOSED
                          else "You cannot comment on this ticket.")
    now = utcnow()
    db.add(TicketComment(ticket_id=t.id, author_id=p.id, visibility=visibility, body=body))
    _history(db, t, p.user, "work_note" if visibility == "internal" else "comment")
    values = {"updated_at": now}
    if visibility == "public":
        engineer = perm.engineer_scope(db, p, t) and t.requester_id != p.id
        if engineer:
            # Response SLA: the first PUBLIC reply from an authorised engineer. Assignment, state changes,
            # automatic notifications, work notes and requester comments never count. COALESCE keeps an
            # existing (historical) value even if two engineers reply at the same moment.
            values["first_response_at"] = func.coalesce(Ticket.first_response_at, now)
            _notify(db, t.requester_id, t, "ticket.comment", f"New reply on {t.number}", body, skip=p.id)
        else:  # requester or creator writing to IT
            _notify(db, t.assigned_to_id, t, "ticket.comment", f"{p.user.display_name} commented on {t.number}",
                    body, skip=p.id)
            if t.created_by_id != t.requester_id:
                other = t.requester_id if p.id == t.created_by_id else t.created_by_id
                _notify(db, other, t, "ticket.comment", f"New comment on {t.number}", body, skip=p.id)
    # internal work notes never notify anyone and never reach requesters
    db.flush()
    db.execute(update(Ticket).where(Ticket.id == t.id).values(**values))  # no version bump
    db.expire(t, ["updated_at", "first_response_at"])
    return "work note" if visibility == "internal" else "comment"


# --- requester actions ----------------------------------------------------------------------
def requester_comment(db: Session, p: Principal, t: Ticket, body: str) -> None:
    post_message(db, p, t, "public", body)


def requester_close(db: Session, p: Principal, t: Ticket, version) -> str:
    """Resolved -> Closed (confirm the fix) or New -> Closed (cancel), requester only."""
    if t.requester_id != p.id:
        raise TicketError("Only the person who raised this ticket can close it.")
    if not wf.find_transition(t.status, wf.CLOSED, wf.REQUESTER):
        raise TicketError(f"A {wf.STATUS_LABELS[t.status]} ticket cannot be closed by the requester.")
    _check_version(t, version)
    old, now = t.status, utcnow()
    if old == wf.NEW:
        t.resolution_code, t.resolution_notes = CANCELLED, "Cancelled by the requester before work started."
        _history(db, t, p.user, "resolution", "resolution", None, CANCELLED)
    _set_status(t, wf.CLOSED, now)
    _history(db, t, p.user, "status", "status", old, wf.CLOSED)
    _notify(db, t.assigned_to_id, t, "ticket.status", f"{t.number} closed by the requester",
            "Cancelled" if old == wf.NEW else CONFIRMED, skip=p.id)
    t.updated_at = now
    db.flush()
    return "cancelled" if old == wf.NEW else "closed"


def requester_reopen(db: Session, p: Principal, t: Ticket, reason: str, version) -> None:
    if t.requester_id != p.id:
        raise TicketError("Only the person who raised this ticket can reopen it.")
    if not wf.find_transition(t.status, wf.REOPENED, wf.REQUESTER):
        raise TicketError("Only resolved tickets can be reopened. Contact the service desk about closed tickets.")
    _check_version(t, version)
    reason = _clean(reason, MAX_TEXT)
    if not reason:
        raise TicketError("Tell IT why the problem is not fixed.")
    old, now = t.status, utcnow()
    db.add(TicketComment(ticket_id=t.id, author_id=p.id, visibility="public", body=reason))
    _history(db, t, p.user, "comment")
    _set_status(t, wf.REOPENED, now)
    _history(db, t, p.user, "status", "status", old, wf.REOPENED)
    if t.assigned_to_id and not (t.assignment_group_id and is_member(db, t.assignment_group_id, t.assigned_to_id)):
        # the engineer has left the group since resolving it: back to the group queue
        _history(db, t, None, "assignment", "assigned_to", t.assignee.display_name if t.assignee else None, None)
        t.assigned_to_id, t.assigned_at = None, None
    _notify(db, t.assigned_to_id, t, "ticket.status", f"{t.number} was reopened by the requester", reason, skip=p.id)
    t.updated_at = now
    db.flush()
