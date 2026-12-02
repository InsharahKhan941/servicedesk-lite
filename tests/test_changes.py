"""V2-4 change management and dynamic two-approver rounds, through the real routes (dev users, PostgreSQL).

Dev users: hina (Systems & Applications), bilal and usman (Service Desk + Network Operations),
farah (Service Desk), admin. Approvers are configured per test through the admin route (form G).
"""
import re
import threading
import uuid
from datetime import datetime, timedelta

import pytest
from sqlalchemy import func, select, update

from app.db import session_factory
from app.models import (
    ApprovalDecision, ApprovalRound, AuditLog, ChangeDetail, Notification, TeamApprover, TeamMember, Ticket,
    TicketComment, TicketHistory, User,
)
from app.services import reports
from tests.conftest import DEV_NAMES, audit_rows, csrf_from, user_id
from tests.test_tickets import ids

pytestmark = pytest.mark.needs_db


# --- helpers ---------------------------------------------------------------------------------------------
def when(days=3, hours=0):
    return (datetime.now() + timedelta(days=days, hours=hours)).strftime("%Y-%m-%dT%H:%M")


def team_id(name="Service Desk") -> str:
    return ids(team=name)["team"]


def configure(admin, primary, secondary, team="Service Desk", expect="saved"):
    tid = team_id(team)
    r = admin.post(f"/admin/teams/{tid}/approvers", data={"csrf_token": csrf_from(admin, f"/admin/teams/{tid}"),
                                                          "primary_id": str(user_id(DEV_NAMES[primary])),
                                                          "secondary_id": str(user_id(DEV_NAMES[secondary]))})
    assert expect in r.text, re.findall(r'flash-\w+[^>]*><span>([^<]+)', r.text)
    return r


@pytest.fixture
def admin(login_dev):
    c = login_dev("admin")
    configure(c, "bilal", "usman")                 # Service Desk: bilal + usman
    yield c
    with session_factory()() as s:                 # leave no configuration behind for other tests
        s.query(TeamApprover).delete()
        s.commit()


FORM = dict(title="Upgrade pfSense to 2.7.2", description="Security fixes; vendor advisory 2026-11.",
            affected_system="pfSense firewall FW01", risk="medium", priority="3",
            implementation_plan="1. Backup config\n2. Upgrade\n3. Reboot", backout_plan="Restore the backup image",
            test_plan="VPN, NAT and web filtering checks")


def new_change(client, action="draft", expect=303, **overrides):
    data = {"csrf_token": csrf_from(client, "/agent/changes/new"), "action": action, "team_id": team_id(),
            "planned_start": when(3), "planned_end": when(3, 2), **FORM, **overrides}
    r = client.post("/agent/changes/new", data=data, follow_redirects=False)
    assert r.status_code == expect, re.findall(r'flash-error[^>]*><span>([^<]+)', r.text)
    return r.headers["location"].rsplit("/", 1)[1] if expect == 303 else r


def change(number):
    with session_factory()() as s:
        t = s.scalar(select(Ticket).where(Ticket.number == number))
        d = s.get(ChangeDetail, t.id)
        s.expunge_all()
        return t, d


def version(client, number) -> str:
    return re.search(r'name="version" value="(\d+)"', client.get(f"/agent/changes/{number}").text).group(1)


def act(client, number, path, expect=303, **data):
    page = client.get(f"/agent/changes/{number}").text
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    v = re.search(r'name="version" value="(\d+)"', page)
    payload = {"csrf_token": token, **({"version": v.group(1)} if v else {}), **data}
    r = client.post(f"/agent/changes/{number}/{path}", data=payload, follow_redirects=False)
    assert r.status_code == expect, (r.status_code, re.findall(r'flash-error[^>]*><span>([^<]+)', r.text))
    return r


def decision_id(number, who) -> str:
    with session_factory()() as s:
        t = s.scalar(select(Ticket).where(Ticket.number == number))
        return str(s.scalar(select(ApprovalDecision.id).join(ApprovalRound, ApprovalRound.id == ApprovalDecision.round_id)
                            .where(ApprovalRound.change_id == t.id, ApprovalDecision.status == "pending",
                                   ApprovalDecision.approver_id == user_id(DEV_NAMES[who]))))


def decide(client, number, who, action="approve", comment="", expect=303, did=None):
    return act(client, number, "decision", expect=expect, decision_id=did or decision_id(number, who), action=action,
               comment=comment)


def rounds_of(number):
    with session_factory()() as s:
        t = s.scalar(select(Ticket).where(Ticket.number == number))
        out = []
        for r in s.scalars(select(ApprovalRound).where(ApprovalRound.change_id == t.id).order_by(ApprovalRound.round_no)):
            out.append((r.round_no, r.status, sorted((d.slot, s.get(User, d.approver_id).username, d.status)
                                                     for d in r.decisions)))
        return out


def statuses(number):
    with session_factory()() as s:
        t = s.scalar(select(Ticket).where(Ticket.number == number))
        return [h.new_value for h in s.scalars(select(TicketHistory).where(TicketHistory.ticket_id == t.id,
                                                                            TicketHistory.field == "status")
                                               .order_by(TicketHistory.created_at))]


# --- form F -------------------------------------------------------------------------------------------------
def test_change_form_and_access(login_dev, admin):
    hina = login_dev("hina")
    page = hina.get("/agent/changes/new").text
    for name in ("team_id", "affected_system", "risk", "priority", "planned_start", "planned_end", "title",
                 "description", "implementation_plan", "backout_plan", "test_plan", "files"):
        assert f'name="{name}"' in page, name
    assert "Save draft" in page and "Submit for approval" in page and "Bilal IT and Usman IT" in page
    assert login_dev("ali").get("/agent/changes/new").status_code == 404        # employee app: not mounted
    assert admin.get("/agent/changes/new").status_code == 403                    # admins don't raise changes
    assert admin.get("/agent/approvals").status_code == 403


def test_create_draft_with_chg_number_and_no_sla(login_dev, admin):
    hina = login_dev("hina")
    number = new_change(hina)
    t, d = change(number)
    assert re.fullmatch(r"CHG\d{6,}", number) and t.type == "change" and t.status == "draft"
    assert t.category_id is None and t.sla_policy_id is None and t.response_due_at is None and t.resolution_due_at is None
    assert t.requester_id == t.created_by_id == user_id(DEV_NAMES["hina"]) and t.priority == 3
    assert d.risk == "medium" and d.affected_system == "pfSense firewall FW01" and d.planned_end > d.planned_start
    assert d.current_round == 0 and rounds_of(number) == []
    assert audit_rows("change.created", target_id=number)


@pytest.mark.parametrize("field,value,message", [
    ("title", "x", "short description"), ("affected_system", "", "affected system"), ("risk", "extreme", "risk"),
    ("priority", "", "Choose a priority"), ("team_id", "", "implementing team"), ("implementation_plan", " ", "implementation plan"),
    ("backout_plan", "", "backout plan"), ("test_plan", "", "test and validation plan"), ("description", "", "description"),
    ("planned_start", "", "planned start"), ("planned_end", "not a date", "planned end"),
])
def test_required_fields(login_dev, admin, field, value, message):
    with session_factory()() as s:
        before = s.scalar(select(func.count()).select_from(Ticket).where(Ticket.type == "change"))
    r = new_change(login_dev("hina"), expect=400, **{field: value})
    assert message in r.text
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(Ticket).where(Ticket.type == "change")) == before


def test_planned_end_must_be_after_start(login_dev, admin):
    hina = login_dev("hina")
    for end in (when(3), when(2)):
        r = new_change(hina, expect=400, planned_start=when(3), planned_end=end)
        assert "planned end must be after the planned start" in r.text


# --- submission and the approver snapshot ---------------------------------------------------------------------
def test_submit_needs_a_configuration(login_dev, admin):
    hina = login_dev("hina")
    number = new_change(hina, team_id=team_id("Systems & Applications"))      # no approvers configured there
    r = act(hina, number, "submit", expect=400)
    assert "has no change approvers configured" in r.text and change(number)[0].status == "draft"
    # "Submit for approval" on the form keeps the draft when the submission is refused
    r = hina.post("/agent/changes/new", data={"csrf_token": csrf_from(hina, "/agent/changes/new"), "action": "submit",
                                              "team_id": team_id("Systems & Applications"), "planned_start": when(3),
                                              "planned_end": when(3, 1), **FORM}, follow_redirects=True)
    assert "saved as a draft, but not submitted" in r.text


def test_submit_snapshots_two_approvers_and_notifies_them(login_dev, admin):
    hina = login_dev("hina")
    number = new_change(hina, action="submit")
    t, d = change(number)
    assert t.status == "awaiting_approval" and d.current_round == 1
    assert rounds_of(number) == [(1, "pending", [(1, DEV_NAMES["bilal"], "pending"), (2, DEV_NAMES["usman"], "pending")])]
    with session_factory()() as s:
        notified = set(s.scalars(select(Notification.user_id).where(Notification.ticket_id == t.id,
                                                                    Notification.event_type == "approval.requested")))
    assert notified == {user_id(DEV_NAMES["bilal"]), user_id(DEV_NAMES["usman"])}
    detail = audit_rows("change.submitted", target_id=number)[-1].detail
    assert detail["round"] == 1 and set(detail["approvers"]) == {DEV_NAMES["bilal"], DEV_NAMES["usman"]}
    for who in ("bilal", "usman"):
        assert number in login_dev(who).get("/agent/approvals").text


def test_requester_or_submitter_can_not_be_an_approver(login_dev, admin):
    bilal = login_dev("bilal")                                 # bilal is a configured approver of Service Desk
    number = new_change(bilal)
    r = act(bilal, number, "submit", expect=400)
    assert "approve their own change" in r.text and change(number)[0].status == "draft"
    # a team member (also an approver) submitting someone else's draft is refused as well
    number = new_change(login_dev("farah"))
    r = act(login_dev("usman"), number, "submit", expect=400)
    assert "approve their own change" in r.text


def test_configuration_changes_do_not_touch_an_open_round(login_dev, admin):
    hina, bilal, usman, farah = login_dev("hina"), login_dev("bilal"), login_dev("usman"), login_dev("farah")
    number = new_change(hina, action="submit")
    configure(admin, "farah", "usman")                        # bilal replaced in the configuration
    assert rounds_of(number)[0][2][0] == (1, DEV_NAMES["bilal"], "pending")    # snapshot unchanged
    assert f"/agent/changes/{number}#" not in farah.get("/agent/approvals").text
    decide(bilal, number, "bilal")                            # the snapshotted approver still decides
    decide(usman, number, "usman")
    assert change(number)[0].status == "approved"
    # the next round uses the new configuration
    act(hina, number, "submit", expect=400)                   # an approved change can't be resubmitted
    assert farah.get(f"/agent/changes/{number}").status_code == 200   # team member may view


# --- decisions --------------------------------------------------------------------------------------------------
def test_full_lifecycle(login_dev, admin):
    hina, bilal, usman, farah = login_dev("hina"), login_dev("bilal"), login_dev("usman"), login_dev("farah")
    number = new_change(hina, action="submit")
    decide(bilal, number, "bilal", comment="Looks fine")
    t, _ = change(number)
    assert t.status == "awaiting_approval"                    # one approval is not enough
    act(hina, number, "transition", expect=400, action="schedule")
    decide(usman, number, "usman")
    assert change(number)[0].status == "approved"
    act(farah, number, "implementer", assignee_id=str(user_id(DEV_NAMES["farah"])))
    act(hina, number, "transition", action="schedule")
    act(farah, number, "transition", expect=400, action="close", outcome="successful", notes="x")   # wrong state
    act(farah, number, "transition", action="start")
    t, d = change(number)
    assert t.status == "implementing" and d.actual_start and t.assignee.username == DEV_NAMES["farah"]
    act(farah, number, "transition", action="complete")
    r = act(farah, number, "transition", expect=400, action="close", outcome="", notes="")
    assert "outcome" in r.text
    act(farah, number, "transition", action="close", outcome="successful", notes="Upgraded; VPN and NAT verified.")
    t, d = change(number)
    assert t.status == "closed" and t.closed_at and d.outcome == "successful" and d.actual_end
    assert statuses(number) == ["awaiting_approval", "approved", "scheduled", "implementing", "review", "closed"]
    assert rounds_of(number) == [(1, "approved", [(1, DEV_NAMES["bilal"], "approved"), (2, DEV_NAMES["usman"], "approved")])]
    assert [r.detail["target"] for r in audit_rows("change.transition", target_id=number)] == \
        ["scheduled", "implementing", "review", "closed"]
    assert len(audit_rows("approval.approved", target_id=number)) == 2
    page = hina.get(f"/agent/changes/{number}").text
    assert "Looks fine" in page and "Round 1" in page and "Successful" in page


def test_rejection_needs_a_reason_and_resubmission_starts_a_new_round(login_dev, admin):
    hina, bilal, usman = login_dev("hina"), login_dev("bilal"), login_dev("usman")
    number = new_change(hina, action="submit")
    r = decide(bilal, number, "bilal", action="reject", comment="  ", expect=400)
    assert "reason for rejecting" in r.text and change(number)[0].status == "awaiting_approval"
    decide(bilal, number, "bilal", action="reject", comment="Backout plan has no timing")
    t, _ = change(number)
    assert t.status == "rejected"
    assert rounds_of(number) == [(1, "rejected", [(1, DEV_NAMES["bilal"], "rejected"), (2, DEV_NAMES["usman"], "cancelled")])]
    assert f"/agent/changes/{number}#" not in usman.get("/agent/approvals").text   # no longer waiting for usman
    act(hina, number, "transition", expect=400, action="schedule")
    # revise (material edit returns it to Draft) and resubmit -> round 2 with a fresh snapshot
    data = {"csrf_token": csrf_from(hina, f"/agent/changes/{number}/edit"), "version": version(hina, number),
            "team_id": team_id(), "planned_start": when(4), "planned_end": when(4, 2), **FORM,
            "backout_plan": "Restore the backup image within 15 minutes"}
    assert hina.post(f"/agent/changes/{number}/edit", data=data, follow_redirects=False).status_code == 303
    assert change(number)[0].status == "draft"
    act(hina, number, "submit")
    assert [r[:2] for r in rounds_of(number)] == [(1, "rejected"), (2, "pending")]
    decide(bilal, number, "bilal")
    decide(usman, number, "usman")
    assert change(number)[0].status == "approved"
    page = hina.get(f"/agent/changes/{number}").text
    assert "Backout plan has no timing" in page and "Round 2" in page          # history retained
    with session_factory()() as s:
        n = s.scalar(select(Notification).where(Notification.event_type == "change.rejected",
                                                Notification.user_id == user_id(DEV_NAMES["hina"])))
    assert n is not None and "Backout plan has no timing" in n.body


def test_resubmitting_a_rejected_change_directly(login_dev, admin):
    hina, bilal = login_dev("hina"), login_dev("bilal")
    number = new_change(hina, action="submit")
    decide(bilal, number, "bilal", action="reject", comment="Wrong window")
    act(hina, number, "submit")
    assert [r[:2] for r in rounds_of(number)] == [(1, "rejected"), (2, "pending")]


def test_only_the_assigned_pending_approver_decides(login_dev, admin):
    hina, bilal, usman, farah = login_dev("hina"), login_dev("bilal"), login_dev("usman"), login_dev("farah")
    number = new_change(hina, action="submit")
    bilal_decision = decision_id(number, "bilal")
    r = decide(farah, number, None, did=bilal_decision, expect=400)            # forged: someone else's decision
    assert "not an approver" in r.text
    r = decide(hina, number, None, did=bilal_decision, expect=400)             # the requester
    assert "not an approver" in r.text
    assert admin.post(f"/agent/changes/{number}/decision", data={"csrf_token": csrf_from(admin, "/admin"),
                                                                  "decision_id": bilal_decision,
                                                                  "action": "approve"}).status_code == 403
    decide(bilal, number, "bilal")
    r = decide(bilal, number, None, did=bilal_decision, expect=400)            # double submission
    assert "already recorded" in r.text
    r = decide(usman, number, "usman", action="maybe", expect=400)
    assert "Approve or Reject" in r.text
    assert rounds_of(number)[0][2] == [(1, DEV_NAMES["bilal"], "approved"), (2, DEV_NAMES["usman"], "pending")]


def test_old_round_decisions_are_refused(login_dev, admin):
    hina, bilal = login_dev("hina"), login_dev("bilal")
    number = new_change(hina, action="submit")
    old = decision_id(number, "bilal")
    data = {"csrf_token": csrf_from(hina, f"/agent/changes/{number}/edit"), "version": version(hina, number),
            "team_id": team_id(), "planned_start": when(5), "planned_end": when(5, 1), **FORM}
    hina.post(f"/agent/changes/{number}/edit", data=data)
    act(hina, number, "submit")
    r = decide(bilal, number, None, did=old, expect=400)
    assert "already recorded" in r.text or "no longer open" in r.text
    assert rounds_of(number)[0][1] == "invalidated"


# --- material edits (D4) ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("stage", ["awaiting_one_approval", "approved", "scheduled"])
def test_material_edit_invalidates_approvals(login_dev, admin, stage):
    hina, bilal, usman = login_dev("hina"), login_dev("bilal"), login_dev("usman")
    number = new_change(hina, action="submit")
    decide(bilal, number, "bilal")
    if stage in ("approved", "scheduled"):
        decide(usman, number, "usman")
    if stage == "scheduled":
        act(hina, number, "transition", action="schedule")
    data = {"csrf_token": csrf_from(hina, f"/agent/changes/{number}/edit"), "version": version(hina, number),
            "team_id": team_id(), "planned_start": when(3), "planned_end": when(3, 2), **FORM, "risk": "high"}
    r = hina.post(f"/agent/changes/{number}/edit", data=data, follow_redirects=True)
    assert "material change" in r.text and "Risk" in r.text
    t, d = change(number)
    assert t.status == "draft" and d.risk == "high"
    rnd = rounds_of(number)[0]
    assert rnd[1] == "invalidated" and rnd[2][0] == (1, DEV_NAMES["bilal"], "approved")   # approval kept as history
    act(hina, number, "transition", expect=400, action="schedule")
    assert audit_rows("change.edited", target_id=number)[-1].detail["invalidated_round"] == 1
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(Notification).where(
            Notification.ticket_id == t.id, Notification.event_type == "approval.invalidated")) >= 1


def test_unchanged_save_keeps_approvals(login_dev, admin):
    hina, bilal, usman = login_dev("hina"), login_dev("bilal"), login_dev("usman")
    start, end = when(3), when(3, 2)
    number = new_change(hina, action="submit", planned_start=start, planned_end=end)
    decide(bilal, number, "bilal")
    decide(usman, number, "usman")
    data = {"csrf_token": csrf_from(hina, f"/agent/changes/{number}/edit"), "version": version(hina, number),
            "team_id": team_id(), "planned_start": start, "planned_end": end, **FORM}
    r = hina.post(f"/agent/changes/{number}/edit", data=data, follow_redirects=True)
    assert "No changes to save" in r.text and change(number)[0].status == "approved"


def test_no_material_edits_after_implementation_starts(login_dev, admin):
    hina, bilal, usman = login_dev("hina"), login_dev("bilal"), login_dev("usman")
    number = new_change(hina, action="submit")
    decide(bilal, number, "bilal")
    decide(usman, number, "usman")
    act(hina, number, "transition", action="schedule")
    act(hina, number, "transition", action="start")
    data = {"csrf_token": csrf_from(hina, f"/agent/changes/{number}"), "version": version(hina, number),
            "team_id": team_id(), "planned_start": when(3), "planned_end": when(3, 2), **FORM, "risk": "low"}
    r = hina.post(f"/agent/changes/{number}/edit", data=data)
    assert r.status_code == 400 and "implementation has started" in r.text and change(number)[1].risk == "medium"
    assert hina.get(f"/agent/changes/{number}/edit", follow_redirects=False).status_code == 303
    r = act(hina, number, "cancel", expect=400, reason="Too late")
    assert "be cancelled" in r.text


def test_cancel_needs_a_reason_and_closes_the_round(login_dev, admin):
    hina = login_dev("hina")
    number = new_change(hina, action="submit")
    assert "reason" in act(hina, number, "cancel", expect=400, reason="").text
    act(hina, number, "cancel", reason="Vendor withdrew the release")
    t, d = change(number)
    assert t.status == "cancelled" and d.closure_notes == "Vendor withdrew the release"
    assert rounds_of(number)[0][1] == "cancelled"
    assert f"/agent/changes/{number}#" not in login_dev("bilal").get("/agent/approvals").text


def test_stale_forms_are_refused(login_dev, admin):
    hina, farah = login_dev("hina"), login_dev("farah")
    number = new_change(hina)
    stale = version(hina, number)
    act(farah, number, "submit", expect=303)                  # someone else submitted first
    page = hina.get(f"/agent/changes/{number}").text
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    r = hina.post(f"/agent/changes/{number}/submit", data={"csrf_token": token, "version": stale})
    assert r.status_code == 409 and "updated by someone else" in r.text
    assert len(rounds_of(number)) == 1


# --- eligibility, directory and team changes ------------------------------------------------------------------------
def test_removed_team_member_can_not_approve_and_admin_reassigns(login_dev, admin):
    hina, bilal, usman, farah = login_dev("hina"), login_dev("bilal"), login_dev("usman"), login_dev("farah")
    number = new_change(hina, action="submit")
    sd = team_id()
    with session_factory()() as s:                             # usman leaves Service Desk (as the admin route does)
        s.execute(update(TeamMember).where(TeamMember.team_id == sd, TeamMember.user_id == user_id(DEV_NAMES["usman"]))
                  .values(is_active=False))
        s.commit()
    try:
        r = decide(usman, number, "usman", expect=400)
        assert "no longer decide" in r.text and "not an active member" in r.text
        assert audit_rows("approval.refused", target_id=number)
        page = admin.get(f"/admin/changes/{number}").text
        assert "not an active member" in page and "Reassign" in page
        did = decision_id(number, "usman")
        token = csrf_from(admin, f"/admin/changes/{number}")
        for bad, message in [(DEV_NAMES["hina"], "requested or submitted"), (DEV_NAMES["bilal"], "already the other approver"),
                             (DEV_NAMES["usman"], "not an active member"), (DEV_NAMES["admin"], "not an IT agent")]:
            r = admin.post(f"/admin/changes/{number}/reassign", data={"csrf_token": token, "decision_id": did,
                                                                      "approver_id": str(user_id(bad)), "reason": "x"})
            assert message in r.text, bad
        r = admin.post(f"/admin/changes/{number}/reassign", data={"csrf_token": token, "decision_id": did,
                                                                  "approver_id": str(user_id(DEV_NAMES["farah"])),
                                                                  "reason": ""})
        assert "reason" in r.text
        r = admin.post(f"/admin/changes/{number}/reassign", data={"csrf_token": token, "decision_id": did,
                                                                  "approver_id": str(user_id(DEV_NAMES["farah"])),
                                                                  "reason": "Usman moved to another team"},
                       follow_redirects=True)
        assert "two-approval requirement is unchanged" in r.text
        assert rounds_of(number)[0][2] == [(1, DEV_NAMES["bilal"], "pending"), (2, DEV_NAMES["farah"], "pending"),
                                           (2, DEV_NAMES["usman"], "reassigned")]
        assert audit_rows("approval.reassigned", target_id=number)[-1].detail["new"] == DEV_NAMES["farah"]
        decide(bilal, number, "bilal")
        assert change(number)[0].status == "awaiting_approval"       # still needs the second approval
        decide(farah, number, "farah")
        assert change(number)[0].status == "approved"
    finally:
        with session_factory()() as s:
            s.execute(update(TeamMember).where(TeamMember.team_id == sd, TeamMember.user_id == user_id(DEV_NAMES["usman"]))
                      .values(is_active=True))
            s.commit()


def test_disabled_or_conflicting_approver_can_not_approve(login_dev, admin):
    from app.services import changes as chg
    from app.security.session import Principal

    hina = login_dev("hina")
    number = new_change(hina, action="submit")
    did = decision_id(number, "bilal")
    with session_factory()() as s:                                    # disabled in AD (sync) mid-round
        s.execute(update(User).where(User.username == DEV_NAMES["bilal"]).values(enabled=False))
        s.commit()
    try:
        with session_factory()() as s:
            t = s.scalar(select(Ticket).where(Ticket.number == number))
            bilal = s.get(User, user_id(DEV_NAMES["bilal"]))
            with pytest.raises(chg.ChangeError, match="disabled"):
                chg.decide(s, None, Principal(bilal, frozenset({"agent"})), t, did, "approve", "")
            s.rollback()
        with session_factory()() as s:                                # nothing was recorded but the refusal
            assert s.get(ApprovalDecision, uuid.UUID(did)).status == "pending"
        assert audit_rows("approval.refused", target_id=number)[-1].detail["reason"] == "Bilal IT is disabled"
    finally:
        with session_factory()() as s:
            s.execute(update(User).where(User.username == DEV_NAMES["bilal"]).values(enabled=True))
            s.commit()
    # an approver who is put in a second SDL group (role conflict) can't decide either
    from app.models import Role, UserRole
    with session_factory()() as s:
        s.add(UserRole(user_id=user_id(DEV_NAMES["bilal"]), role_id=s.scalar(select(Role.id).where(Role.code == "admin"))))
        s.commit()
    try:
        with session_factory()() as s:
            t = s.scalar(select(Ticket).where(Ticket.number == number))
            bilal = s.get(User, user_id(DEV_NAMES["bilal"]))
            with pytest.raises(chg.ChangeError, match="several SDL roles"):
                chg.decide(s, None, Principal(bilal, frozenset({"agent"})), t, did, "approve", "")
            s.rollback()
    finally:
        with session_factory()() as s:
            s.query(UserRole).filter(UserRole.user_id == user_id(DEV_NAMES["bilal"]),
                                     UserRole.role_id == s.scalar(select(Role.id).where(Role.code == "admin"))).delete()
            s.commit()
    # submission is refused while a configured approver is ineligible
    with session_factory()() as s:
        s.execute(update(User).where(User.username == DEV_NAMES["usman"]).values(enabled=False))
        s.commit()
    try:
        number2 = new_change(hina)
        assert "Usman IT is disabled" in act(hina, number2, "submit", expect=400).text
    finally:
        with session_factory()() as s:
            s.execute(update(User).where(User.username == DEV_NAMES["usman"]).values(enabled=True))
            s.commit()


def test_admin_configuration_validation(login_dev, admin):
    configure(admin, "bilal", "bilal", expect="must be different")
    configure(admin, "bilal", "hina", expect="not an active member")              # hina is not in Service Desk
    configure(admin, "bilal", "admin", expect="not an IT agent")
    tid = team_id()
    r = admin.post(f"/admin/teams/{tid}/approvers", data={"csrf_token": csrf_from(admin, f"/admin/teams/{tid}"),
                                                          "primary_id": "", "secondary_id": ""})
    assert "Choose both" in r.text
    configure(admin, "farah", "usman")
    detail = audit_rows("admin.team_approvers_updated", target_id=tid)[-1].detail
    assert detail["changes"]["primary"] == ["Bilal IT", "Farah IT"]
    page = admin.get("/admin/approval-owners").text
    assert "Farah IT" in page and "Usman IT" in page and "Both must approve" in page
    bilal = login_dev("bilal")
    assert bilal.post(f"/admin/teams/{tid}/approvers", data={"csrf_token": csrf_from(bilal, "/agent")}).status_code == 403
    r = admin.post(f"/admin/teams/{tid}/approvers/clear", data={"csrf_token": csrf_from(admin, f"/admin/teams/{tid}")},
                   follow_redirects=True)
    assert "removed" in r.text
    with session_factory()() as s:
        assert s.get(TeamApprover, uuid.UUID(tid)) is None


# --- concurrency ---------------------------------------------------------------------------------------------------------
def _parallel(*calls):
    barrier, results = threading.Barrier(len(calls)), []

    def run(fn):
        barrier.wait()
        results.append(fn())

    threads = [threading.Thread(target=run, args=(fn,)) for fn in calls]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    return results


def test_both_approvers_at_the_same_time(login_dev, admin):
    hina, bilal, usman = login_dev("hina"), login_dev("bilal"), login_dev("usman")
    number = new_change(hina, action="submit")
    reqs = []
    for client, who in ((bilal, "bilal"), (usman, "usman")):
        token = csrf_from(client, f"/agent/changes/{number}")
        reqs.append((client, {"csrf_token": token, "decision_id": decision_id(number, who), "action": "approve"}))
    codes = _parallel(*[lambda c=c, d=d: c.post(f"/agent/changes/{number}/decision", data=d,
                                                 follow_redirects=False).status_code for c, d in reqs])
    assert sorted(codes) == [303, 303]
    assert change(number)[0].status == "approved" and statuses(number).count("approved") == 1
    assert rounds_of(number)[0][1] == "approved"


def test_double_click_and_duplicate_submission(login_dev, admin):
    hina, bilal = login_dev("hina"), login_dev("bilal")
    number = new_change(hina)
    token, v = csrf_from(hina, f"/agent/changes/{number}"), version(hina, number)
    codes = _parallel(*[lambda: hina.post(f"/agent/changes/{number}/submit", data={"csrf_token": token, "version": v},
                                          follow_redirects=False).status_code] * 2)
    assert sorted(codes) in ([303, 409], [303, 400])
    assert len(rounds_of(number)) == 1
    token, did = csrf_from(bilal, f"/agent/changes/{number}"), decision_id(number, "bilal")
    codes = _parallel(*[lambda: bilal.post(f"/agent/changes/{number}/decision", data={"csrf_token": token,
                                                                                     "decision_id": did, "action": "approve"},
                                           follow_redirects=False).status_code] * 2)
    assert sorted(codes) == [303, 400]
    assert len(audit_rows("approval.approved", target_id=number)) == 1


# --- scope, communication, oversight, exclusion from incident features -----------------------------------------------
def test_scope_and_work_notes(login_dev, admin):
    hina, bilal, farah = login_dev("hina"), login_dev("bilal"), login_dev("farah")
    ali = login_dev("ali")
    number = new_change(farah, team_id=team_id("Systems & Applications"))   # farah requests; Sys&Apps implements
    assert hina.get(f"/agent/changes/{number}").status_code == 200           # team member
    assert bilal.get(f"/agent/changes/{number}").status_code == 404          # outside: not team, requester or approver
    assert bilal.get(f"/agent/tickets/{number}").status_code == 404
    assert f"/agent/changes/{number}\"" not in bilal.get("/agent/changes", params={"view": "all"}).text
    assert ali.get(f"/agent/changes/{number}").status_code == 404
    act(hina, number, "post", visibility="internal", body="CHGNOTE-55 firmware checksum noted")
    act(farah, number, "post", visibility="public", body="Window agreed with finance")
    r = act(farah, number, "post", expect=400, visibility="internal", body="forged note")       # requester, not team
    assert "implementing team" in r.text
    farah_page = farah.get(f"/agent/changes/{number}").text
    assert "Window agreed with finance" in farah_page and "CHGNOTE-55" not in farah_page
    assert "CHGNOTE-55" in hina.get(f"/agent/changes/{number}").text
    with session_factory()() as s:
        assert not s.scalar(select(Notification.id).where(Notification.body.contains("CHGNOTE-55")))
        t = s.scalar(select(Ticket).where(Ticket.number == number))
        assert s.scalar(select(func.count()).select_from(TicketComment).where(TicketComment.ticket_id == t.id)) == 2
    assert hina.get(f"/agent/tickets/{number}", follow_redirects=False).headers["location"] == f"/agent/changes/{number}"
    assert "/agent/changes/" in hina.get(f"/agent/changes/{number}").text


def test_admin_has_read_only_oversight(login_dev, admin):
    hina = login_dev("hina")
    number = new_change(hina, action="submit")
    page = admin.get("/admin/changes").text
    assert number in page and "Read-only oversight" in page
    page = admin.get(f"/admin/changes/{number}").text
    assert "Read-only oversight view" in page and 'action="/agent/changes' not in page
    assert admin.get(f"/admin/tickets/{number}", follow_redirects=False).headers["location"] == f"/admin/changes/{number}"
    token = csrf_from(admin, "/admin")
    for path in ("submit", "transition", "cancel", "edit", "post", "implementer"):
        assert admin.post(f"/agent/changes/{number}/{path}", data={"csrf_token": token}).status_code == 403
    assert admin.get(f"/agent/changes/{number}").status_code == 403


def test_changes_are_excluded_from_incident_queues_reports_and_sla(login_dev, admin):
    bilal = login_dev("bilal")
    number = new_change(bilal, title="Excluded from incident lists")
    for queue in ("all", "team", "mine", "unassigned", "incidents", "requests"):
        assert f"/{number}" not in bilal.get(f"/agent/queue/{queue}", params={"q": number}).text, queue
    assert f"/{number}" not in admin.get("/admin/tickets", params={"q": number}).text
    assert number not in admin.get("/admin/reports/tickets.csv").text
    with session_factory()() as s:
        report = reports.build(s, "all")
        assert all(t.type != "change" for t in report.overdue_tickets)
        assert "draft" not in report.by_status and "awaiting_approval" not in report.by_status
    assert number in bilal.get("/agent/changes", params={"view": "all"}).text


def test_attachments_on_changes(login_dev, admin, memory_store):
    from tests.test_attachments import PDF, upload

    hina, bilal, farah = login_dev("hina"), login_dev("bilal"), login_dev("farah")
    number = new_change(farah, team_id=team_id("Systems & Applications"))
    assert upload(hina, f"/agent/changes/{number}", ("plan.pdf", PDF, "application/pdf")).status_code == 303
    with session_factory()() as s:
        from app.models import TicketAttachment
        att = s.scalar(select(TicketAttachment).join(Ticket).where(Ticket.number == number))
    assert farah.get(f"/attachments/{att.id}").content == PDF
    assert admin.get(f"/attachments/{att.id}").content == PDF
    assert bilal.get(f"/attachments/{att.id}").status_code == 404
    r = bilal.post(f"/agent/changes/{number}/attachments", data={"csrf_token": csrf_from(bilal, "/agent")},
                   files=[("files", ("x.pdf", PDF, "application/pdf"))])
    assert r.status_code == 404


def test_pending_approvals_and_history_pages(login_dev, admin):
    hina, bilal, usman = login_dev("hina"), login_dev("bilal"), login_dev("usman")
    number = new_change(hina, action="submit")
    assert number in bilal.get("/agent/approvals").text
    decide(bilal, number, "bilal", action="reject", comment="Clash with month-end")
    assert f"/agent/changes/{number}#" not in bilal.get("/agent/approvals").text
    history = bilal.get("/agent/approvals/history").text
    assert number in history and "Clash with month-end" in history and "Rejected" in history
    assert number in usman.get("/agent/approvals/history").text and "Not required" in usman.get("/agent/approvals/history").text
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.event_type == "approval.rejected",
                                                                        AuditLog.target_id == number)) == 1
