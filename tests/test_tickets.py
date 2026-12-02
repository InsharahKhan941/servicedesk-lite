"""Phase 3 ticket workflow through the real web routes (development users, PostgreSQL)."""
import re
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.db import session_factory
from app.services import workflow
from app.models import Category, Notification, Team, TeamMember, Ticket, TicketComment, TicketHistory
from tests.conftest import DEV_NAMES, audit_rows, csrf_from, user_id

pytestmark = pytest.mark.needs_db
NUMBER = re.compile(r"^INC\d{6}$")


# --- helpers -------------------------------------------------------------------------------
def ids(**names) -> dict:
    with session_factory()() as s:
        out = {}
        for key, name in names.items():
            if key.startswith("cat"):
                out[key] = str(s.scalar(select(Category.id).where(Category.name == name, Category.kind == "incident")))
            elif key.startswith("team"):
                out[key] = str(s.scalar(select(Team.id).where(Team.name == name)))
            else:
                out[key] = str(user_id(name))
        return out


def get_ticket(number: str) -> Ticket:
    with session_factory()() as s:
        return s.scalar(select(Ticket).where(Ticket.number == number))


def history(number: str) -> list[TicketHistory]:
    with session_factory()() as s:
        t = s.scalar(select(Ticket).where(Ticket.number == number))
        return list(s.scalars(select(TicketHistory).where(TicketHistory.ticket_id == t.id)
                              .order_by(TicketHistory.created_at)))


REQUEST_TYPE_FOR = {"Software": "Software license", "Account & Access": "Application access", "Hardware": "Equipment",
                    "Other": "Other"}


def raise_ticket(client, type="incident", title="VPN drops every 30 minutes", category="Network / VPN",
                 impact="2", urgency="1", description="The VPN client disconnects and I lose the finance share.",
                 priority=None, required_by=""):
    """Employee raises a ticket through form A (incident) or B (request). V1 tests still pass impact/urgency;
    V2 forms only take an explicit priority, so the helper sends the priority the V1 matrix would have given."""
    priority = priority or str(workflow.calculate_priority(int(impact), int(urgency)))
    if type == "request":
        category = REQUEST_TYPE_FOR.get(category, category)
    token = csrf_from(client, f"/portal/new?type={type}")
    r = client.post("/portal/new", data={"csrf_token": token, "type": type, "title": title, "description": description,
                                         "category_id": cat_id(category, "request" if type == "request" else "incident"),
                                         "priority": priority, "required_by": required_by},
                    follow_redirects=False)
    assert r.status_code == 303, r.text[:500]
    return r.headers["location"].rsplit("/", 1)[1]


def cat_id(name: str, kind: str = "incident") -> str:
    with session_factory()() as s:
        return str(s.scalar(select(Category.id).where(Category.name == name, Category.kind == kind)))


def agent_post(client, number: str, expect: int = 303, **fields):
    """V2-2: field changes go to Update (form D); comment / work_note go to Post (form E), as in the UI."""
    messages = [(vis, fields.pop(key)) for key, vis in (("comment", "public"), ("work_note", "internal"))
                if fields.get(key)]
    fields.pop("comment", None), fields.pop("work_note", None)
    page = client.get(f"/agent/tickets/{number}").text
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    r = None
    if {k for k, v in fields.items() if v is not None} - {"version"} or not messages:
        version = re.search(r'name="version" value="(\d+)"', page).group(1)
        data = {"csrf_token": token, "version": fields.pop("version", version), "action": fields.pop("action", "update")}
        data.update({k: v for k, v in fields.items() if v is not None})
        r = client.post(f"/agent/tickets/{number}", data=data, follow_redirects=False)
        assert r.status_code == expect, f"{r.status_code}: {re.findall(r'flash-error[^>]*><span>([^<]+)', r.text)}"
        if expect != 303:
            return r
    for visibility, body in messages:
        p = client.post(f"/agent/tickets/{number}/post", data={"csrf_token": token, "visibility": visibility,
                                                               "body": body}, follow_redirects=False)
        assert p.status_code == 303, f"post {visibility}: {p.status_code}"
        r = r or p
    return r


def portal_post(client, number: str, action: str, expect: int = 303, **fields):
    page = client.get(f"/portal/tickets/{number}").text
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    version = re.search(r'name="version" value="(\d+)"', page)
    data = {"csrf_token": token, "version": version.group(1) if version else "", **fields}
    r = client.post(f"/portal/tickets/{number}/{action}", data=data, follow_redirects=False)
    assert r.status_code == expect, f"{r.status_code}: {re.findall(r'flash-error[^>]*><span>([^<]+)', r.text)}"
    return r


def listed(client, url: str, number: str, **params) -> bool:
    """True if the ticket appears as a row in the list (not just in a message). Searches by number,
    because lists are paged and earlier tests may have created many tickets."""
    params.setdefault("q", number)
    return f'href="/agent/tickets/{number}"' in client.get(url, params=params).text


def statuses(number: str) -> list[str]:
    return [h.new_value for h in history(number) if h.field == "status"]


# --- creation ------------------------------------------------------------------------------
def test_employee_creates_incident_with_priority_sla_and_routing(login_dev):
    ali = login_dev("ali")
    number = raise_ticket(ali, priority="2")
    t = get_ticket(number)
    assert NUMBER.match(number) and t.status == "new" and t.type == "incident"
    assert (t.impact, t.urgency, t.priority) == (None, None, 2)     # V2: the requester chooses P2 directly
    assert t.created_by_id == t.requester_id and t.contact_channel == "portal"
    assert t.assignment_group.name == "Network Operations"            # category default group
    assert t.assigned_to_id is None
    assert t.response_due_at - t.created_at == timedelta(minutes=30)  # P2 SLA (seeded policy)
    assert t.resolution_due_at - t.created_at == timedelta(hours=8)
    created = history(number)[0]
    assert created.action == "created" and "routed to Network Operations" in created.new_value and created.request_id
    page = ali.get(f"/portal/tickets/{number}").text
    assert "VPN drops every 30 minutes" in page and "2 - High" in page
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(Notification).where(Notification.ticket_id == t.id)) == 1


def test_service_request_and_validation(login_dev):
    ali = login_dev("ali")
    number = raise_ticket(ali, type="request", title="Install Power BI Desktop", category="Software", priority="4")
    t = get_ticket(number)
    assert re.fullmatch(r"REQ\d{6}", number)
    assert t.type == "request" and t.priority == 4 and t.assignment_group.name == "Systems & Applications"
    assert t.category.kind == "request" and t.category.name == "Software license"
    token = csrf_from(ali, "/portal/new")
    for bad, message in [({"category_id": ""}, "Choose a category"), ({"title": "x"}, "at least 3 characters"),
                         ({"priority": "7"}, "Choose a priority"), ({"priority": ""}, "Choose a priority"),
                         ({"description": " "}, "Describe"),
                         # a request type is not an incident category
                         ({"category_id": cat_id("Equipment", "request")}, "Choose a category")]:
        data = {"csrf_token": token, "type": "incident", "title": "Printer broken", "description": "Jammed",
                "category_id": ids(cat="Printer")["cat"], "priority": "3", **bad}
        before = _ticket_count()
        r = ali.post("/portal/new", data=data)
        assert r.status_code == 400 and message in r.text, (bad, r.status_code)
        assert _ticket_count() == before


def _ticket_count() -> int:
    with session_factory()() as s:
        return s.scalar(select(func.count()).select_from(Ticket))


def test_employee_cannot_forge_fields(login_dev):
    ali = login_dev("ali")
    token = csrf_from(ali, "/portal/new")
    r = ali.post("/portal/new", data={"csrf_token": token, "type": "incident", "title": "Forged", "description": "x",
                                      "category_id": ids(cat="Other")["cat"], "impact": "1", "urgency": "1",
                                      "status": "resolved", "assignee_id": str(user_id(DEV_NAMES["bilal"])),
                                      "requester_id": str(user_id(DEV_NAMES["sara"])), "channel": "telephone",
                                      "created_by_id": str(user_id(DEV_NAMES["bilal"])),
                                      "group_id": ids(team="Network Operations")["team"],
                                      "priority": "4"}, follow_redirects=False)
    t = get_ticket(r.headers["location"].rsplit("/", 1)[1])
    # only the chosen priority is taken; impact/urgency, state, people, channel and group are ignored
    assert t.status == "new" and t.assigned_to_id is None and t.priority == 4
    assert t.impact is None and t.urgency is None and t.contact_channel == "portal"
    assert t.requester_id == t.created_by_id == user_id(DEV_NAMES["ali"])
    assert t.assignment_group.name == "Service Desk"          # the category default, not the forged group
    portal_post(ali, t.number, "comment", body="Public only", visibility="internal")
    with session_factory()() as s:
        assert s.scalar(select(TicketComment.visibility).where(TicketComment.ticket_id == t.id)) == "public"
    # V2: the agent workspace does not exist on the employee site at all
    assert ali.post(f"/agent/tickets/{t.number}", data={"csrf_token": token, "status": "in_progress"}).status_code == 404
    assert get_ticket(t.number).status == "new"


# --- the full lifecycle ------------------------------------------------------------------------
def test_full_employee_to_agent_lifecycle(login_dev):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    u = ids(net="Network Operations", team="Network Operations", bilal=DEV_NAMES["bilal"])
    number = raise_ticket(ali)

    # 1. agent sees it in the unassigned queue and assigns group + engineer -> Assigned (implicit)
    assert listed(bilal, "/agent/queue/unassigned", number)
    agent_post(bilal, number, group_id=u["team"], assignee_id=u["bilal"])
    t = get_ticket(number)
    assert t.status == "assigned" and t.assignee.display_name == "Bilal IT" and t.assigned_at
    assert not listed(bilal, "/agent/queue/unassigned", number) and listed(bilal, "/agent/queue/mine", number)

    # 2. in progress + public reply + internal work note in one update
    agent_post(bilal, number, status="in_progress", comment="I can see the VPN gateway dropping your session.",
               work_note="INTERNAL: IKE SA lifetime mismatch on pfSense phase 2")
    t = get_ticket(number)
    assert t.status == "in_progress" and t.first_response_at
    portal = ali.get(f"/portal/tickets/{number}").text
    assert "I can see the VPN gateway dropping your session." in portal
    assert "IKE SA lifetime mismatch" not in portal and "Work notes" not in portal
    assert "IKE SA lifetime mismatch" in bilal.get(f"/agent/tickets/{number}").text

    # 3. resolving requires resolution code + notes
    r = agent_post(bilal, number, expect=400, status="resolved")
    assert "resolution code" in r.text and get_ticket(number).status == "in_progress"
    agent_post(bilal, number, status="resolved", resolution_code="Solved (permanently)",
               resolution_notes="Aligned the IPsec phase 2 lifetime on both sides.")
    t = get_ticket(number)
    assert t.status == "resolved" and t.resolved_at and t.resolution_code == "Solved (permanently)"
    portal = ali.get(f"/portal/tickets/{number}").text
    assert "Aligned the IPsec phase 2 lifetime" in portal and "Confirm fixed" in portal

    # 4. requester reopens (reason required)
    portal_post(ali, number, "reopen", expect=400, reason="")
    portal_post(ali, number, "reopen", reason="It dropped again this morning.")
    t = get_ticket(number)
    assert t.status == "reopened" and t.reopen_count == 1 and t.resolution_code is None

    # 5. agent works it again, resolves, requester confirms -> Closed
    agent_post(bilal, number, status="in_progress")
    agent_post(bilal, number, status="resolved", resolution_code="Solved (workaround)",
               resolution_notes="Set DPD to 30s while the ISP fixes the link.")
    portal_post(ali, number, "close")
    t = get_ticket(number)
    assert t.status == "closed" and t.closed_at
    assert statuses(number) == ["assigned", "in_progress", "resolved", "reopened", "in_progress", "resolved", "closed"]

    # 6. closed: no more comments from the requester; history complete and attributed
    portal_post(ali, number, "comment", expect=400, body="one more thing")
    rows = history(number)
    assert all(h.request_id for h in rows)
    actors = {h.actor_id for h in rows}
    assert actors == {user_id(DEV_NAMES["ali"]), user_id(DEV_NAMES["bilal"])}
    fields = [h.field for h in rows if h.field]
    for f in ("assigned_to", "status", "resolution"):
        assert f in fields
    assert "routed to Network Operations" in rows[0].new_value   # group came from the category at creation
    with session_factory()() as s:
        n = s.scalar(select(func.count()).select_from(Notification).where(Notification.ticket_id == t.id,
                                                                          Notification.user_id == user_id(DEV_NAMES["ali"])))
    assert n >= 5   # created, reply, resolved x2, ...
    agent_page = bilal.get(f"/agent/tickets/{number}").text
    assert "Assigned to: (empty) → Bilal IT" in agent_page and "State: Resolved → Closed" in agent_page


def test_on_hold_requires_reason_and_cancel_by_requester(login_dev):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Monitor flickers", category="Hardware", impact="3", urgency="2")
    agent_post(bilal, number, action="assign_me")
    assert get_ticket(number).status == "assigned"
    r = agent_post(bilal, number, expect=400, status="on_hold")
    assert "state change reason" in r.text
    # V2-2: a work note is not a state reason - Update and Post are separate actions
    r = agent_post(bilal, number, expect=400, status="on_hold", state_reason="  ")
    agent_post(bilal, number, status="on_hold", state_reason="Waiting for replacement cable")
    assert get_ticket(number).status == "on_hold"
    reason = [h for h in history(number) if h.action == "state_reason"]
    assert reason and reason[-1].new_value == "Waiting for replacement cable"
    assert "Waiting for replacement cable" not in ali.get(f"/portal/tickets/{number}").text   # IT-only
    assert "Waiting for replacement cable" in bilal.get(f"/agent/tickets/{number}").text
    second = raise_ticket(ali, title="Duplicate request", category="Other", impact="3", urgency="3")
    portal_post(ali, second, "close")
    t = get_ticket(second)
    assert t.status == "closed" and t.resolution_code == "Cancelled by requester"
    portal_post(ali, number, "close", expect=400)          # cannot close an on-hold ticket


@pytest.mark.parametrize("path,target", [
    ([], "resolved"), ([], "closed"), (["in_progress"], "closed"), (["in_progress"], "new"),
])
def test_invalid_transitions_are_refused(login_dev, path, target):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Transition test", category="Other", impact="3", urgency="3")
    for step in path:
        agent_post(bilal, number, status=step)
    before = get_ticket(number).status
    r = agent_post(bilal, number, expect=400, status=target, resolution_code="Duplicate", resolution_notes="x")
    assert "cannot move" in r.text and get_ticket(number).status == before


def test_requester_cannot_reopen_closed_or_change_others(login_dev):
    ali, sara, bilal = login_dev("ali"), login_dev("sara"), login_dev("bilal")
    number = raise_ticket(ali, title="Closed one", category="Other", impact="3", urgency="3")
    portal_post(ali, number, "close")
    portal_post(ali, number, "reopen", expect=400, reason="please")
    assert sara.get(f"/portal/tickets/{number}").status_code == 404
    token = csrf_from(sara, "/portal")
    assert sara.post(f"/portal/tickets/{number}/comment", data={"csrf_token": token, "body": "hi"}).status_code == 404
    r = agent_post(bilal, number, expect=400, status="reopened")                   # agents may reopen Closed,
    assert "being reopened" in r.text and get_ticket(number).status == "closed"   # but only with a reason
    agent_post(bilal, number, status="reopened", state_reason="Reopening at the user's request")
    assert get_ticket(number).status == "reopened"


# --- assignment rules -----------------------------------------------------------------------------
def test_engineer_must_be_in_the_assignment_group(login_dev):
    ali, hina = login_dev("ali"), login_dev("hina")
    u = ids(hina=DEV_NAMES["hina"], ali=DEV_NAMES["ali"], team_sys="Systems & Applications",
            team_net="Network Operations")
    number = raise_ticket(ali, title="Excel add-in missing", category="Software", impact="3", urgency="3")
    assert get_ticket(number).assignment_group.name == "Systems & Applications"     # Hina's team
    count = len(history(number))
    r = agent_post(hina, number, expect=400, group_id=u["team_net"], assignee_id=u["hina"])
    assert "is not a member of Network Operations" in r.text and len(history(number)) == count
    r = agent_post(hina, number, expect=400, group_id=u["team_sys"], assignee_id=u["ali"])
    assert "active IT agents" in r.text
    agent_post(hina, number, group_id=u["team_sys"], assignee_id=u["hina"])
    assert get_ticket(number).status == "assigned"
    # transferred to a group she is not in -> engineer cleared, back to New, and her operational access ends
    r = agent_post(hina, number, group_id=u["team_net"])
    assert r.headers["location"] == "/agent/queue/team"
    t = get_ticket(number)
    assert t.assignment_group.name == "Network Operations" and t.assigned_to_id is None and t.status == "new"
    assert hina.get(f"/agent/tickets/{number}").status_code == 404


def test_assign_to_me_uses_my_team(login_dev):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Account locked", category="Account & Access", impact="3", urgency="1")
    agent_post(bilal, number, action="assign_me")
    t = get_ticket(number)
    assert t.assigned_to_id == user_id(DEV_NAMES["bilal"]) and t.assignment_group.name == "Service Desk"
    assert t.status == "assigned"
    agent_post(bilal, number, assignee_id="none")
    assert get_ticket(number).status == "new"


def test_priority_and_category_are_read_only_for_engineers(login_dev):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Slow login", category="Account & Access", priority="4")
    before = get_ticket(number)
    assert before.priority == 4
    page = bilal.get(f"/agent/tickets/{number}").text
    assert 'name="priority"' not in page and 'name="category_id"' not in page and 'name="impact"' not in page
    agent_post(bilal, number, priority="1", impact="1", urgency="1", category_id=ids(cat="Email")["cat"],
               title="Hacked title", description="Hacked", status="in_progress")
    after = get_ticket(number)
    assert after.status == "in_progress"                                    # the allowed field is applied
    assert (after.priority, after.impact, after.urgency) == (4, None, None)
    assert after.category_id == before.category_id and after.title == "Slow login"
    assert after.resolution_due_at == before.resolution_due_at
    assert not any(h.field in ("priority", "category", "impact", "urgency") for h in history(number))


# --- concurrency + transactional history ----------------------------------------------------------
def test_concurrent_agent_edits_do_not_lose_updates(login_dev):
    # V2: admins never edit tickets, so the two editors are the same agent in two browser tabs
    ali, bilal, second_tab = login_dev("ali"), login_dev("bilal"), login_dev("bilal")
    number = raise_ticket(ali, title="Concurrency check", category="Other", impact="3", urgency="3")
    page = second_tab.get(f"/agent/tickets/{number}").text          # tab 2 opens the form (version v)
    stale_version = re.search(r'name="version" value="(\d+)"', page).group(1)
    agent_post(bilal, number, status="in_progress")                 # tab 1 saves first
    rows_before = len(history(number))
    r = agent_post(second_tab, number, expect=409, version=stale_version, status="on_hold",
                   state_reason="Stale tab")
    assert "changed by someone else" in r.text
    t = get_ticket(number)
    assert t.status == "in_progress" and len(history(number)) == rows_before
    # posting a message never conflicts: it does not touch the ticket's fields or version
    version = t.version
    agent_post(second_tab, number, comment="Reply from the second tab")
    t = get_ticket(number)
    assert t.version == version and t.status == "in_progress"
    with session_factory()() as s:
        bodies = list(s.scalars(select(TicketComment.body).where(TicketComment.ticket_id == t.id)))
    assert "Reply from the second tab" in bodies


# --- lists -------------------------------------------------------------------------------------------
def test_agent_lists_search_sort_filter(login_dev):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Zebra scanner offline", category="Hardware", impact="1", urgency="1")
    assert listed(bilal, "/agent/queue/all", number, q=number)
    assert listed(bilal, "/agent/queue/all", number, q="zebra")
    assert not listed(bilal, "/agent/queue/all", number, q="zebra", category="Email")
    assert listed(bilal, "/agent/queue/all", number, priority="1", status="open")
    page = bilal.get("/agent/queue/all", params={"sort": "priority", "dir": "asc"}).text
    numbers = re.findall(r'href="/agent/tickets/(INC\d+)"', page)
    with session_factory()() as s:
        prios = [s.scalar(select(Ticket.priority).where(Ticket.number == n)) for n in numbers]
    assert prios == sorted(prios)
    assert bilal.get("/agent/queue/all", params={"sort": "nonsense", "dir": "sideways"}).status_code == 200
    assert listed(bilal, "/agent/queue/team", number)      # Hardware -> Service Desk, Bilal is a member


def test_notifications_are_shown_and_marked_read(login_dev):
    ali = login_dev("ali")
    raise_ticket(ali, title="Notify me", category="Other", impact="3", urgency="3")
    page = ali.get("/portal/notifications").text
    assert "received" in page
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(Notification).where(
            Notification.user_id == user_id(DEV_NAMES["ali"]), Notification.status == "delivered")) == 0


# --- team membership (admin) ---------------------------------------------------------------------------
def test_removing_team_member_returns_tickets_to_queue(login_dev):
    ali, bilal, usman, admin = login_dev("ali"), login_dev("bilal"), login_dev("usman"), login_dev("admin")
    u = ids(team="Network Operations", bilal=DEV_NAMES["bilal"])
    number = raise_ticket(ali, title="Wi-Fi drops in room B", category="Network / VPN", impact="2", urgency="2")
    agent_post(bilal, number, group_id=u["team"], assignee_id=u["bilal"])
    token = csrf_from(admin, "/admin/teams")
    try:
        r = admin.post(f"/admin/teams/{u['team']}/members/{u['bilal']}/remove", data={"csrf_token": token})
        assert r.status_code == 200 and "open ticket(s) returned to the group queue" in r.text
        t = get_ticket(number)
        assert t.assigned_to_id is None and t.status == "new" and t.assignment_group.name == "Network Operations"
        assert audit_rows("admin.team_member_removed", actor_username=DEV_NAMES["admin"])
        # V2-2: Bilal is no longer in Network Operations, so the ticket left his scope ...
        assert not listed(bilal, "/agent/queue/unassigned", number)
        assert bilal.get(f"/agent/tickets/{number}").status_code == 404
        # ... and the remaining team member sees it in the unassigned queue and cannot hand it back to him
        assert listed(usman, "/agent/queue/unassigned", number)
        r = agent_post(usman, number, expect=400, assignee_id=u["bilal"])
        assert "is not a member of Network Operations" in r.text
    finally:
        r = admin.post(f"/admin/teams/{u['team']}/members", data={"csrf_token": token, "user_id": u["bilal"]})
        assert "added to Network Operations" in r.text
    import uuid

    with session_factory()() as s:
        assert s.scalar(select(TeamMember.is_active).where(TeamMember.team_id == uuid.UUID(u["team"]),
                                                           TeamMember.user_id == uuid.UUID(u["bilal"])))


def test_only_staff_can_join_teams(login_dev):
    admin = login_dev("admin")
    u = ids(team="Service Desk", ali=DEV_NAMES["ali"])
    r = admin.post(f"/admin/teams/{u['team']}/members", data={"csrf_token": csrf_from(admin, "/admin/teams"),
                                                               "user_id": u["ali"]})
    assert "Only enabled IT agents (SDL-Agents) can join" in r.text
    # V2: administrators oversee teams but cannot be members (or engineers) themselves
    r = admin.post(f"/admin/teams/{u['team']}/members", data={"csrf_token": csrf_from(admin, "/admin/teams"),
                                                               "user_id": str(user_id(DEV_NAMES["admin"]))})
    assert "Administrators oversee teams but are not team members" in r.text
    assert "Admin IT (dev-admin.it)" not in admin.get(f"/admin/teams/{u['team']}").text  # not offered
    assert login_dev("bilal").get("/admin/teams").status_code == 403
