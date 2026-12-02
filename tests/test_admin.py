"""Phase 5 administration and reporting through the real web routes (development users, PostgreSQL)."""
import csv
import io
import re
import secrets
import uuid

import pytest
from sqlalchemy import select, text

from app.db import session_factory
from app.models import Category, Role, SlaPolicy, Team, TeamMember
from tests.conftest import DEV_NAMES, audit_rows, csrf_from, user_id
from tests.test_tickets import agent_post, get_ticket, ids, listed, portal_post, raise_ticket

pytestmark = pytest.mark.needs_db
TAG = secrets.token_hex(3)


def _first_resolution_code() -> str:
    from app.services.tickets import RESOLUTION_CODES

    return RESOLUTION_CODES[0]


RESOLUTION = _first_resolution_code()


def flashes(r) -> str:
    from html import unescape

    return unescape(" ".join(re.findall(r'class="flash flash-\w+"[^>]*><span>([^<]*)', r.text)))


def post(client, url: str, page: str, **data):
    return client.post(url, data={"csrf_token": csrf_from(client, page), **data}, follow_redirects=True)


def team_id(name: str) -> str:
    with session_factory()() as s:
        return str(s.scalar(select(Team.id).where(Team.name == name)))


def category(name: str) -> Category:
    with session_factory()() as s:
        return s.scalar(select(Category).where(Category.name == name))


def admin_listed(client, number: str, **params) -> bool:
    """V2: administrators browse tickets read-only under /admin/tickets."""
    params.setdefault("q", number)
    return f'href="/admin/tickets/{number}"' in client.get("/admin/tickets", params=params).text


def resolve(client, number: str) -> None:
    agent_post(client, number, status="in_progress")
    agent_post(client, number, status="resolved", resolution_code=RESOLUTION, resolution_notes="Fixed")


def make_overdue(number: str, hours: int = 3) -> None:
    with session_factory()() as s:
        s.execute(text("UPDATE tickets SET resolution_due_at = now() - make_interval(hours => :h) WHERE number = :n"),
                  {"h": hours, "n": number})
        s.commit()


# --- access ----------------------------------------------------------------------------------
ADMIN_PAGES = ["/admin", "/admin/reports", "/admin/reports?period=7", "/admin/reports?period=all", "/admin/users",
               "/admin/users?department=Finance&state=enabled&q=a", "/admin/teams", "/admin/teams?show=all",
               "/admin/categories", "/admin/sla", "/admin/roles", "/admin/account-history",
               "/admin/account-history?who=bilal&source=admin&date_from=2020-01-01&date_to=2099-01-01",
               "/admin/ticket-history", "/admin/ticket-history?field=status&who=bilal&number=INC",
               "/admin/audit?event=admin.*", "/admin/health"]


def test_admin_pages_render_and_are_admin_only(login_dev):
    admin, bilal, ali = login_dev("admin"), login_dev("bilal"), login_dev("ali")
    for page in ADMIN_PAGES:
        r = admin.get(page)
        assert r.status_code == 200, page
        assert "Traceback" not in r.text and "arrives in Phase" not in r.text, page
    tid = team_id("Service Desk")
    assert admin.get(f"/admin/teams/{tid}").status_code == 200
    assert admin.get(f"/admin/categories?edit={category('Hardware').id}").status_code == 200
    # V2: an agent is refused (403) on the internal site; the employee site has no /admin at all (404)
    for client, home, expected in ((bilal, "/agent", 403), (ali, "/portal", 404)):
        for page in ("/admin/reports", "/admin/categories", "/admin/sla", f"/admin/teams/{tid}", "/admin/ticket-history",
                     "/admin/tickets"):
            assert client.get(page).status_code == expected, page
        token = csrf_from(client, home)
        for url in ("/admin/teams", "/admin/categories", "/admin/sla/4", "/admin/roles/agent"):
            assert client.post(url, data={"csrf_token": token, "name": "x"}).status_code == expected
    assert admin.post("/admin/teams", data={"name": "No token"}).status_code == 403  # CSRF


# --- teams -----------------------------------------------------------------------------------
def test_create_edit_and_deactivate_team(login_dev):
    admin, ali, bilal = login_dev("admin"), login_dev("ali"), login_dev("bilal")
    name = f"Desktop Support {TAG}"
    r = post(admin, "/admin/teams", "/admin/teams", name=f"  {name} ", description="PCs and peripherals")
    assert r.status_code == 200 and f"Assignment group '{name}' created" in flashes(r)
    tid = team_id(name)
    assert r.url.path == f"/admin/teams/{tid}"
    assert audit_rows("admin.team_created", target_id=tid)

    r = post(admin, "/admin/teams", "/admin/teams", name=name.upper())
    assert "already uses the name" in flashes(r)
    r = post(admin, "/admin/teams", "/admin/teams", name=" ")
    assert "Enter a team name" in flashes(r)

    r = post(admin, f"/admin/teams/{tid}", f"/admin/teams/{tid}", name=name + " Team", description="PCs",
             is_active="on")
    assert "Assignment group saved." in flashes(r)
    row = audit_rows("admin.team_updated", target_id=tid)[-1]
    assert row.detail["changes"]["name"] == [name, name + " Team"]
    r = post(admin, f"/admin/teams/{tid}", f"/admin/teams/{tid}", name=name + " Team", description="PCs", is_active="on")
    assert "No changes to save." in flashes(r)
    name += " Team"

    # members: only IT staff; a ticket in the group blocks deactivation until it is closed
    r = post(admin, f"/admin/teams/{tid}/members", f"/admin/teams/{tid}", user_id=str(user_id(DEV_NAMES["bilal"])))
    assert "added to" in flashes(r)
    number = raise_ticket(ali, title="Monitor flickers")
    agent_post(bilal, number, group_id=tid, assignee_id=str(user_id(DEV_NAMES["bilal"])))
    r = post(admin, f"/admin/teams/{tid}", f"/admin/teams/{tid}", name=name, description="PCs")
    assert "still has 1 ticket(s) that are not closed" in flashes(r)
    assert get_ticket(number).assignment_group.is_active

    resolve(bilal, number)
    portal_post(ali, number, "close")  # requester confirms -> Closed
    r = post(admin, f"/admin/teams/{tid}", f"/admin/teams/{tid}", name=name, description="PCs")
    assert "Assignment group saved." in flashes(r)
    with session_factory()() as s:
        assert s.get(Team, uuid.UUID(tid)).is_active is False
    t = get_ticket(number)  # history preserved: the closed ticket keeps its group and engineer
    assert t.assignment_group.name == name and t.assignee.username == DEV_NAMES["bilal"]

    # inactive: hidden from the active list and the agent's group list, cannot take members or tickets
    assert name not in admin.get("/admin/teams").text and name in admin.get("/admin/teams?show=all").text
    other = raise_ticket(ali, title="Keyboard missing keys")
    assert name not in bilal.get(f"/agent/tickets/{other}").text
    r = agent_post(bilal, other, expect=400, group_id=tid)
    assert "Choose a valid assignment group" in r.text
    r = post(admin, f"/admin/teams/{tid}/members", f"/admin/teams/{tid}", user_id=str(user_id(DEV_NAMES["admin"])))
    assert "is inactive" in flashes(r)
    assert name in bilal.get(f"/agent/tickets/{number}").text  # the old ticket still shows it

    r = post(admin, f"/admin/teams/{tid}", f"/admin/teams/{tid}", name=name, description="PCs", is_active="on")
    assert "saved" in flashes(r)


def test_default_group_of_active_category_cannot_be_deactivated(login_dev):
    admin = login_dev("admin")
    tid = team_id("Network Operations")
    with session_factory()() as s:  # make sure no unclosed tickets block it first, so we hit the category rule
        unclosed = s.scalar(text("SELECT count(*) FROM tickets WHERE assignment_group_id = :t AND status <> 'closed'"),
                            {"t": tid})
    r = post(admin, f"/admin/teams/{tid}", f"/admin/teams/{tid}", name="Network Operations",
             description="LAN, Wi-Fi, VPN and firewall")
    message = flashes(r)
    assert ("not closed" in message) if unclosed else ("is the default group for" in message and "Network / VPN" in message)
    with session_factory()() as s:
        assert s.get(Team, uuid.UUID(tid)).is_active


def test_member_removal_preserves_closed_history(login_dev):
    admin, ali, bilal, usman = login_dev("admin"), login_dev("ali"), login_dev("bilal"), login_dev("usman")
    u = ids(team="Network Operations", bilal=DEV_NAMES["bilal"])
    open_no = raise_ticket(ali, title="VPN keeps asking for password", category="Network / VPN")
    resolved_no = raise_ticket(ali, title="Shared drive mapping missing", category="Network / VPN")
    closed_no = raise_ticket(ali, title="Wi-Fi certificate warning", category="Network / VPN")
    for n in (open_no, resolved_no, closed_no):
        agent_post(bilal, n, group_id=u["team"], assignee_id=u["bilal"])
    for n in (resolved_no, closed_no):
        resolve(bilal, n)
    portal_post(ali, closed_no, "close")

    page = f"/admin/teams/{u['team']}"
    try:
        r = post(admin, f"/admin/teams/{u['team']}/members/{u['bilal']}/remove", page)
        assert "returned to the group queue; closed tickets keep their engineer" in flashes(r)
        assert "Former members" in r.text and "Bilal IT (removed" in r.text
        assert get_ticket(open_no).assigned_to_id is None and get_ticket(open_no).status == "new"
        assert get_ticket(closed_no).assignee.username == DEV_NAMES["bilal"]      # history kept
        assert get_ticket(resolved_no).assignee.username == DEV_NAMES["bilal"]
        with session_factory()() as s:
            m = s.get(TeamMember, (uuid.UUID(u["team"]), uuid.UUID(u["bilal"])))
            assert m.is_active is False and m.removed_at is not None and m.removed_by_id is not None

        # V2-2: the returned ticket left his scope; the remaining member cannot hand it back to him
        assert bilal.get(f"/agent/tickets/{open_no}").status_code == 404
        r = agent_post(usman, open_no, expect=400, assignee_id=u["bilal"])
        assert "is not a member of Network Operations" in r.text
        # a ticket still assigned to him stays in his scope, so old work can still be followed up
        agent_post(bilal, resolved_no, work_note="Checked again after the team change")
        # requester reopens: the former member does not silently keep it
        portal_post(ali, resolved_no, "reopen", reason="Still missing")
        t = get_ticket(resolved_no)
        assert t.status == "reopened" and t.assigned_to_id is None and t.assignment_group.name == "Network Operations"
        assert listed(usman, "/agent/queue/unassigned", resolved_no)
        assert not listed(bilal, "/agent/queue/unassigned", resolved_no)
    finally:
        r = post(admin, f"/admin/teams/{u['team']}/members", page, user_id=u["bilal"])
        assert "added to Network Operations" in flashes(r)
    with session_factory()() as s:
        assert s.get(TeamMember, (uuid.UUID(u["team"]), uuid.UUID(u["bilal"]))).is_active  # same row reused
    assert audit_rows("admin.team_member_removed", target_id=u["team"])


# --- categories --------------------------------------------------------------------------------
def test_category_lifecycle(login_dev):
    admin, ali, bilal = login_dev("admin"), login_dev("ali"), login_dev("bilal")
    name = f"Printing {TAG}"
    sd, net = team_id("Service Desk"), team_id("Network Operations")
    r = post(admin, "/admin/categories", "/admin/categories", name=name, description="Printers and scanning",
             default_team_id=sd, sort_order="65")
    assert f"Category '{name}' created" in flashes(r)
    cat = category(name)
    assert str(cat.default_team_id) == sd and cat.sort_order == 65
    assert audit_rows("admin.category_created", target_id=str(cat.id))
    assert "already uses the name" in flashes(post(admin, "/admin/categories", "/admin/categories", name=name.lower()))
    assert "whole number" in flashes(post(admin, "/admin/categories", "/admin/categories", name=name + "x",
                                          sort_order="ten"))

    first = raise_ticket(ali, title="Printer jammed", category=name)
    assert get_ticket(first).assignment_group.name == "Service Desk"

    edit = f"/admin/categories?edit={cat.id}"
    r = post(admin, f"/admin/categories/{cat.id}", edit, name=name, description="Printers", default_team_id=net,
             sort_order="65", is_active="on")
    assert "Category saved" in flashes(r)
    changes = audit_rows("admin.category_updated", target_id=str(cat.id))[-1].detail["changes"]
    assert changes["default_team"] == ["Service Desk", "Network Operations"]
    second = raise_ticket(ali, title="Network printer offline", category=name)
    assert get_ticket(second).assignment_group.name == "Network Operations"
    assert get_ticket(first).assignment_group.name == "Service Desk"  # existing ticket unchanged

    # deactivate: gone from the new-ticket form, refused if forged, existing tickets keep it
    r = post(admin, f"/admin/categories/{cat.id}", edit, name=name, description="Printers", default_team_id=net,
             sort_order="65")
    assert "Category saved" in flashes(r)
    assert name not in ali.get("/portal/new").text
    token = csrf_from(ali, "/portal/new")
    r = ali.post("/portal/new", data={"csrf_token": token, "type": "incident", "title": "Forged", "description": "x",
                                      "category_id": str(cat.id), "priority": "3"})
    assert r.status_code == 400 and "Choose a category" in r.text
    page = bilal.get(f"/agent/tickets/{first}").text
    assert f'value="{name}" readonly' in page          # V2-2: category is read-only for IT, still shown
    agent_post(bilal, first, status="in_progress", work_note="Category is inactive but the ticket still updates")
    t = get_ticket(first)
    assert t.category.name == name and t.status == "in_progress"


def test_category_default_must_be_active_team(login_dev):
    admin = login_dev("admin")
    name = f"Retired Group {TAG}"
    post(admin, "/admin/teams", "/admin/teams", name=name)
    tid = team_id(name)
    post(admin, f"/admin/teams/{tid}", f"/admin/teams/{tid}", name=name, description="")  # deactivate (empty group)
    r = post(admin, "/admin/categories", "/admin/categories", name=f"Uses retired {TAG}", default_team_id=tid)
    assert "Choose an active assignment group" in flashes(r)


# --- SLA ---------------------------------------------------------------------------------------
def test_sla_policy_edit(login_dev):
    admin, ali = login_dev("admin"), login_dev("ali")
    with session_factory()() as s:
        p4 = s.scalar(select(SlaPolicy).where(SlaPolicy.priority == 4))
        original = (p4.name, p4.response_minutes, p4.resolution_minutes)
    before = raise_ticket(ali, title="Low priority before change", impact="3", urgency="3")
    try:
        assert "cannot be shorter" in flashes(post(admin, "/admin/sla/4", "/admin/sla", name="P4 - Low",
                                                   response_hours="5", resolution_hours="2", is_active="on"))
        assert "in hours" in flashes(post(admin, "/admin/sla/4", "/admin/sla", name="P4 - Low",
                                          response_hours="soon", resolution_hours="2", is_active="on"))
        assert "between 1 minute" in flashes(post(admin, "/admin/sla/4", "/admin/sla", name="P4 - Low",
                                                  response_hours="0", resolution_hours="2", is_active="on"))
        r = post(admin, "/admin/sla/4", "/admin/sla", name="P4 - Low (pilot)", response_hours="0.5",
                 resolution_hours="2", is_active="on")
        assert "SLA saved" in flashes(r) and "30 min" in r.text and "2 h" in r.text
        changes = audit_rows("admin.sla_updated")[-1].detail["changes"]
        assert changes["response_minutes"] == [original[1], 30] and changes["resolution_minutes"] == [original[2], 120]

        after = get_ticket(raise_ticket(ali, title="Low priority after change", impact="3", urgency="3"))
        assert (after.resolution_due_at - after.created_at).total_seconds() == 2 * 3600
        old = get_ticket(before)
        assert (old.resolution_due_at - old.created_at).total_seconds() == original[2] * 60  # not recalculated

        post(admin, "/admin/sla/4", "/admin/sla", name="P4 - Low (pilot)", response_hours="0.5", resolution_hours="2")
        none = get_ticket(raise_ticket(ali, title="Low priority without SLA", impact="3", urgency="3"))
        assert none.resolution_due_at is None and none.sla_policy_id is None
        assert admin.post("/admin/sla/9", data={"csrf_token": csrf_from(admin, "/admin/sla")}).status_code == 404
    finally:
        post(admin, "/admin/sla/4", "/admin/sla", name=original[0], response_hours=str(original[1] / 60),
             resolution_hours=str(original[2] / 60), is_active="on")
    with session_factory()() as s:
        p4 = s.scalar(select(SlaPolicy).where(SlaPolicy.priority == 4))
        assert (p4.name, p4.response_minutes, p4.resolution_minutes, p4.is_active) == (*original, True)


# --- role mapping ------------------------------------------------------------------------------
def test_role_mapping_edit(login_dev):
    from app.auth.identity import group_names

    admin = login_dev("admin")
    try:
        r = post(admin, "/admin/roles/agent", "/admin/roles", ad_group_name="SDL-IT-Staff")
        assert "IT Agent now maps to the AD group 'SDL-IT-Staff'" in flashes(r)
        with session_factory()() as s:
            assert "SDL-IT-Staff" in group_names(s) and "SDL-Agents" not in group_names(s)
        detail = audit_rows("admin.role_mapping_updated")[-1].detail
        assert detail == {"role": "agent", "changes": {"ad_group_name": ["SDL-Agents", "SDL-IT-Staff"]}}
        assert "already mapped to the Administrator role" in flashes(
            post(admin, "/admin/roles/agent", "/admin/roles", ad_group_name="sdl-admins"))
        for bad in ("CN=SDL-Agents,OU=Groups", "SDL*", "a)(cn=*", ""):
            assert "SDL-IT-Staff" in post(admin, "/admin/roles/agent", "/admin/roles", ad_group_name=bad).text
        assert admin.post("/admin/roles/superuser", data={"csrf_token": csrf_from(admin, "/admin/roles"),
                                                          "ad_group_name": "X"}).status_code == 404
    finally:
        post(admin, "/admin/roles/agent", "/admin/roles", ad_group_name="SDL-Agents")
    with session_factory()() as s:
        assert sorted(s.execute(select(Role.code, Role.ad_group_name)).all()) == \
            [("admin", "SDL-Admins"), ("agent", "SDL-Agents"), ("employee", "SDL-Employees")]


# --- history search ----------------------------------------------------------------------------
def test_account_and_ticket_history_search(login_dev):
    admin, ali, bilal = login_dev("admin"), login_dev("ali"), login_dev("bilal")
    tid = team_id("Service Desk")
    post(admin, f"/admin/teams/{tid}/members/{user_id(DEV_NAMES['bilal'])}/remove", f"/admin/teams/{tid}")
    post(admin, f"/admin/teams/{tid}/members", f"/admin/teams/{tid}", user_id=str(user_id(DEV_NAMES["bilal"])))
    r = admin.get("/admin/account-history", params={"who": "dev-bilal", "field": "team", "source": "admin"})
    assert "member of Service Desk" in r.text and "added to Service Desk" in r.text
    assert "No matching history" in admin.get("/admin/account-history", params={"who": "nobody-xyz"}).text

    number = raise_ticket(ali, title="History search check")
    agent_post(bilal, number, action="assign_me")
    r = admin.get("/admin/ticket-history", params={"number": number, "field": "assigned_to"})
    assert f"/admin/tickets/{number}" in r.text and "Assigned to: (empty) → Bilal IT" in r.text
    r = admin.get("/admin/ticket-history", params={"number": number, "field": "created"})
    assert "Ticket created" in r.text and "Assigned to:" not in r.text
    r = admin.get("/admin/ticket-history", params={"number": number, "who": "nobody-xyz"})
    assert "No matching changes" in r.text
    assert "admin.team_member_removed" in admin.get("/admin/audit", params={"event": "admin.*"}).text


# --- reports -----------------------------------------------------------------------------------
def test_reports_and_overdue(login_dev):
    from app.services import reports

    admin, ali, bilal = login_dev("admin"), login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="=HYPERLINK(\"http://evil\") overdue report check", impact="1", urgency="1")
    agent_post(bilal, number, action="assign_me")
    make_overdue(number)

    with session_factory()() as s:
        r = reports.build(s, "all")
        db_total = s.scalar(text("SELECT count(*) FROM tickets WHERE type <> 'change'"))   # V2-4: changes have no SLA
        db_overdue = s.scalar(text("SELECT count(*) FROM tickets WHERE status IN "
                                   "('new','assigned','in_progress','on_hold','reopened') AND resolution_due_at < now()"))
    assert r.total == db_total == sum(r.by_status.values()) == sum(r.by_priority.values())
    assert r.total == sum(n for _, n, _ in r.by_category) == sum(n for _, n, _, _ in r.by_group)
    assert r.open + r.resolved + r.closed == r.total and r.overdue == db_overdue >= 1
    bilal_row = next(e for e in r.engineers if e["user"].username == DEV_NAMES["bilal"])
    assert bilal_row["open"] >= 1 and bilal_row["overdue"] >= 1
    assert number in [t.number for t in r.overdue_tickets]

    page = admin.get("/admin/reports?period=7").text
    for label in ("Total tickets", "Tickets by priority", "Tickets by state", "Tickets by category",
                  "Tickets by assignment group", "Engineer workload", "Overdue tickets"):
        assert label in page
    assert f"/admin/tickets/{number}" in page and "/admin/tickets?sla=overdue" in page
    assert admin.get("/admin/reports?period=bogus").status_code == 200  # falls back to 30 days

    # clickable figures lead to matching lists
    assert admin_listed(admin, number, sla="overdue")
    assert admin_listed(admin, number, assignee=DEV_NAMES["bilal"], status="open")
    assert not admin_listed(admin, number, assignee="none")
    fresh = raise_ticket(ali, title="Not overdue yet")
    assert not admin_listed(admin, fresh, sla="overdue")
    assert admin_listed(admin, fresh, assignee="none")
    dashboard = admin.get("/admin").text                           # V2-4 design I: KPIs only, config on its own pages
    assert "Overdue tickets" in dashboard and "SLA policies" not in dashboard and "Overdue" in admin.get("/admin/sla").text

    with session_factory()() as s:
        db_total = s.scalar(text("SELECT count(*) FROM tickets WHERE type <> 'change'"))   # V2-4: changes have no SLA
    r = admin.get("/admin/reports/tickets.csv?period=all")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "attachment;" in r.headers["content-disposition"]
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
    assert rows[0][0] == "Number" and len(rows) == db_total + 1
    row = next(x for x in rows if x[0] == number)
    assert row[2].startswith("'=HYPERLINK") and row[-1] == "yes"  # formula neutralised, flagged overdue
    assert audit_rows("admin.report_exported")
    assert bilal.get("/admin/reports/tickets.csv").status_code == 403


def test_users_filters_and_profile(login_dev):
    admin = login_dev("admin")
    r = admin.get("/admin/users", params={"role": "agent"})
    assert "Bilal IT" in r.text and "Ali Khan" not in r.text
    with session_factory()() as s:
        depts = dict(s.execute(text("SELECT username, department FROM users WHERE username IN (:a, :b)"),
                               {"a": DEV_NAMES["ali"], "b": DEV_NAMES["bilal"]}).all())
    r = admin.get("/admin/users", params={"department": depts[DEV_NAMES["ali"]]})
    assert "Ali Khan" in r.text and (("Bilal IT" in r.text) == (depts[DEV_NAMES["bilal"]] == depts[DEV_NAMES["ali"]]))
    assert "Ali Khan" in admin.get("/admin/users", params={"q": depts[DEV_NAMES["ali"]]}).text  # search by department
    page = admin.get(f"/admin/users/{user_id(DEV_NAMES['bilal'])}").text
    assert "Assignment groups" in page and "open assigned" in page and "come from Active Directory" in page
