"""V2-2 IT workspace: form C (IT creates tickets, also on behalf of employees), team-scoped operational
access, requester capacity vs engineer capacity, and the separate Update (form D) / Post (form E) actions.

Scope rule: an agent may OPERATE a ticket when it is assigned to them, its group is one of their active
teams, or it has no group yet (the shared unrouted triage pool). An agent who raised a ticket that sits
outside that scope only has requester capacity: view, public comments, attachments - nothing else."""
import re
import uuid

import pytest
from sqlalchemy import func, select, update

from app.db import session_factory
from app.models import Notification, Ticket, TicketAttachment, TicketComment
from tests.conftest import DEV_NAMES, csrf_from, user_id
from tests.test_attachments import PDF, upload
from tests.test_tickets import agent_post, cat_id, get_ticket, history, ids, listed, raise_ticket

pytestmark = pytest.mark.needs_db


def it_create(client, expect: int = 303, **fields):
    type_ = fields.pop("type", "incident")
    kind = "request" if type_ == "request" else "incident"
    data = {"csrf_token": csrf_from(client, f"/agent/new?type={type_}"), "type": type_, "requester_id": "self",
            "channel": "telephone", "title": "Docking station dead", "description": "No video on either screen",
            "category_id": cat_id(fields.pop("category", "Hardware"), kind), "priority": "3", **fields}
    r = client.post("/agent/new", data=data, follow_redirects=False)
    assert r.status_code == expect, re.findall(r'flash-error[^>]*><span>([^<]+)', r.text)
    return r


def number_of(r) -> str:
    return r.headers["location"].rsplit("/", 1)[1]


def comments(number: str) -> list[tuple[str, str]]:
    with session_factory()() as s:
        t = s.scalar(select(Ticket).where(Ticket.number == number))
        return [(c.visibility, c.body) for c in s.scalars(select(TicketComment).where(TicketComment.ticket_id == t.id))]


# --- form C ------------------------------------------------------------------------------------------
def test_it_form_c_fields(login_dev):
    page = login_dev("bilal").get("/agent/new?type=incident").text
    for name in ("requester_id", "channel", "priority", "category_id", "group_id", "assignee_id"):
        assert f'name="{name}"' in page
    assert "Ali Khan" in page and "Telephone" in page and "Walk-in" in page
    assert "Admin IT" not in re.search(r'name="requester_id".*?</select>', page, re.S).group(0)
    assert "Hina IT" not in re.search(r'name="requester_id".*?</select>', page, re.S).group(0)
    page = login_dev("bilal").get("/agent/new?type=request").text
    assert 'name="required_by"' in page and "Software license" in page


def test_it_logs_an_incident_on_behalf_of_an_employee(login_dev):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    u = ids(team="Service Desk", bilal=DEV_NAMES["bilal"], ali=DEV_NAMES["ali"])
    r = it_create(bilal, requester_id=u["ali"], channel="telephone", priority="2", group_id=u["team"],
                  assignee_id=u["bilal"])
    number = number_of(r)
    assert r.headers["location"] == f"/agent/tickets/{number}"
    t = get_ticket(number)
    assert t.requester_id == user_id(DEV_NAMES["ali"]) and t.created_by_id == user_id(DEV_NAMES["bilal"])
    assert t.contact_channel == "telephone" and t.priority == 2 and t.status == "assigned"
    assert "logged by Bilal IT for Ali Khan via Telephone" in history(number)[0].new_value
    # the employee sees it as their own ticket and was told about it
    assert f'/portal/tickets/{number}' in ali.get("/portal/tickets", params={"q": number}).text
    page = ali.get(f"/portal/tickets/{number}").text
    assert "Docking station dead" in page
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(Notification).where(
            Notification.ticket_id == t.id, Notification.user_id == t.requester_id)) == 1


def test_it_logs_a_request_for_itself_by_email(login_dev):
    hina = login_dev("hina")
    r = it_create(hina, type="request", category="Software license", title="Visual Studio license",
                  channel="email", required_by="")
    number = number_of(r)
    t = get_ticket(number)
    assert number.startswith("REQ") and t.requester_id == t.created_by_id == user_id(DEV_NAMES["hina"])
    assert t.contact_channel == "email" and t.assignment_group.name == "Systems & Applications"


@pytest.mark.parametrize("fields,message", [
    ({"channel": ""}, "Choose how the request reached IT"),
    ({"channel": "pigeon"}, "Choose how the request reached IT"),
    ({"requester_id": "hina"}, "Choose yourself or an active employee"),
    ({"requester_id": "admin"}, "Choose yourself or an active employee"),
    ({"requester_id": str(uuid.uuid4())}, "Choose yourself or an active employee"),
    ({"priority": ""}, "Choose a priority"),
    ({"assignee_id": "hina", "group_id": "Service Desk"}, "is not a member of Service Desk"),
])
def test_form_c_validation(login_dev, fields, message):
    bilal = login_dev("bilal")
    for key in ("requester_id", "assignee_id"):
        if fields.get(key) in DEV_NAMES:
            fields[key] = str(user_id(DEV_NAMES[fields[key]]))
    if "group_id" in fields:
        fields["group_id"] = ids(team=fields["group_id"])["team"]
    with session_factory()() as s:
        before = s.scalar(select(func.count()).select_from(Ticket))
    r = it_create(bilal, expect=400, **fields)
    assert message in r.text
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(Ticket)) == before


def test_employees_and_admins_cannot_use_form_c(login_dev):
    ali, admin = login_dev("ali"), login_dev("admin")
    assert ali.get("/agent/new").status_code == 404               # not on the employee site at all
    assert admin.get("/agent/new").status_code == 403             # internal site, but not an agent


# --- requester capacity (My Raised Tickets) --------------------------------------------------------------
def test_it_requester_outside_the_owning_team(login_dev, memory_store):
    """Hina (Systems & Applications) raises a Hardware incident, which routes to Service Desk."""
    hina, bilal = login_dev("hina"), login_dev("bilal")
    r = it_create(hina, title="My monitor is flickering", channel="walk_in")
    number = number_of(r)
    assert r.headers["location"] == f"/agent/raised/{number}"
    assert get_ticket(number).assignment_group.name == "Service Desk"
    assert f'href="/agent/raised/{number}"' in hina.get("/agent/raised", params={"q": number}).text
    assert hina.get(f"/agent/tickets/{number}", follow_redirects=False).headers["location"] == f"/agent/raised/{number}"
    assert not listed(hina, "/agent/queue/all", number) and not listed(hina, "/agent/queue/unassigned", number)

    agent_post(bilal, number, action="assign_me", status="in_progress")
    agent_post(bilal, number, comment="Swapping the cable this afternoon.", work_note="SECRET: monitor batch recall")
    upload(bilal, f"/agent/tickets/{number}", ("cable.pdf", PDF, "application/pdf"))

    page = hina.get(f"/agent/raised/{number}").text
    assert "Swapping the cable this afternoon." in page and "SECRET" not in page
    assert 'id="updateForm"' not in page and 'name="status"' not in page and "Internal work note" not in page
    with session_factory()() as s:
        att = s.scalar(select(TicketAttachment).join(Ticket).where(Ticket.number == number))
    assert hina.get(f"/attachments/{att.id}").content == PDF            # requester may download

    # public comment from the requester reaches the engineer
    token = csrf_from(hina, f"/agent/raised/{number}")
    assert hina.post(f"/agent/raised/{number}/comment", data={"csrf_token": token, "body": "Thanks!"},
                     follow_redirects=False).status_code == 303
    assert ("public", "Thanks!") in comments(number)
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(Notification).where(
            Notification.user_id == user_id(DEV_NAMES["bilal"]), Notification.body == "Thanks!")) == 1

    # no operational action through the engineer routes
    v = str(get_ticket(number).version)
    r = hina.post(f"/agent/tickets/{number}", data={"csrf_token": token, "version": v, "status": "on_hold",
                                                     "state_reason": "x"}, follow_redirects=False)
    assert r.status_code == 303 and get_ticket(number).status == "in_progress"
    hina.post(f"/agent/tickets/{number}/post", data={"csrf_token": token, "visibility": "internal",
                                                     "body": "sneaky note"}, follow_redirects=False)
    assert ("internal", "sneaky note") not in comments(number)
    # requester actions (confirm / reopen) are for the requester, who is Hina here
    agent_post(bilal, number, status="resolved", resolution_code="Solved (permanently)", resolution_notes="New cable")
    assert "Confirm fixed" in hina.get(f"/agent/raised/{number}").text


def test_creator_on_behalf_keeps_requester_capacity_but_not_requester_actions(login_dev):
    hina, bilal, ali = login_dev("hina"), login_dev("bilal"), login_dev("ali")
    u = ids(ali=DEV_NAMES["ali"])
    number = number_of(it_create(hina, requester_id=u["ali"], title="Keyboard for Ali is missing keys"))
    page = hina.get(f"/agent/raised/{number}").text
    assert "Keyboard for Ali is missing keys" in page and "Confirm fixed" not in page
    agent_post(bilal, number, action="assign_me", status="in_progress")
    agent_post(bilal, number, status="resolved", resolution_code="Solved (permanently)", resolution_notes="Replaced")
    assert "Confirm fixed" not in hina.get(f"/agent/raised/{number}").text
    token = csrf_from(hina, f"/agent/raised/{number}")
    r = hina.post(f"/agent/raised/{number}/close", data={"csrf_token": token}, follow_redirects=False)
    assert r.status_code in (303, 400) and get_ticket(number).status == "resolved"
    assert "Confirm fixed" in ali.get(f"/portal/tickets/{number}").text


# --- engineer scope -------------------------------------------------------------------------------------
def test_out_of_scope_tickets_are_invisible_everywhere(login_dev, memory_store):
    ali, bilal, hina = login_dev("ali"), login_dev("bilal"), login_dev("hina")
    number = raise_ticket(ali, title="Badge reader broken at gate", category="Hardware")   # Service Desk
    upload(ali, f"/portal/tickets/{number}", ("photo.pdf", PDF, "application/pdf"))
    with session_factory()() as s:
        att = s.scalar(select(TicketAttachment).join(Ticket).where(Ticket.number == number))
    assert hina.get(f"/agent/tickets/{number}").status_code == 404                   # direct URL
    assert hina.get(f"/agent/raised/{number}").status_code == 404
    assert hina.get(f"/attachments/{att.id}").status_code == 404                      # download
    for q in (number, "Badge reader"):                                                # search, every queue
        for queue in ("all", "unassigned", "team", "incidents", "mine"):
            page = hina.get(f"/agent/queue/{queue}", params={"q": q}).text
            assert f"/agent/tickets/{number}" not in page and "Badge reader broken" not in page.replace(
                'value="Badge reader"', "")
    assert number not in hina.get("/agent").text                                      # dashboard
    token = csrf_from(hina, "/agent")
    for path, data in [(f"/agent/tickets/{number}", {"status": "in_progress", "version": "1"}),
                       (f"/agent/tickets/{number}/post", {"visibility": "public", "body": "hi"}),
                       (f"/agent/raised/{number}/comment", {"body": "hi"})]:
        assert hina.post(path, data={"csrf_token": token, **data}).status_code == 404
    r = hina.post(f"/agent/tickets/{number}/attachments", data={"csrf_token": token},
                  files=[("files", ("x.pdf", PDF, "application/pdf"))])
    assert r.status_code == 404
    assert get_ticket(number).status == "new" and comments(number) == []
    assert listed(bilal, "/agent/queue/unassigned", number)                           # owning team sees it


def test_unassigned_queue_is_scoped_and_unrouted_tickets_are_shared(login_dev):
    ali, bilal, hina, usman = login_dev("ali"), login_dev("bilal"), login_dev("hina"), login_dev("usman")
    sys_ticket = raise_ticket(ali, title="Excel crashes on open", category="Software")      # Systems & Apps
    unrouted = raise_ticket(ali, title="Something odd with my PC", category="Other")
    with session_factory()() as s:
        s.execute(update(Ticket).where(Ticket.number == unrouted).values(assignment_group_id=None))
        s.commit()
    assert listed(hina, "/agent/queue/unassigned", sys_ticket)
    assert not listed(bilal, "/agent/queue/unassigned", sys_ticket)
    assert not listed(usman, "/agent/queue/unassigned", sys_ticket)
    for agent in (bilal, hina, usman):                                   # the triage pool is shared
        assert listed(agent, "/agent/queue/unassigned", unrouted)
    # triage: Hina routes it to Network Operations; it leaves her scope and appears for that team
    agent_post(hina, unrouted, group_id=ids(team="Network Operations")["team"])
    assert hina.get(f"/agent/tickets/{unrouted}").status_code == 404
    assert listed(usman, "/agent/queue/unassigned", unrouted) and listed(bilal, "/agent/queue/unassigned", unrouted)


def test_transfer_moves_operational_access_to_the_new_team(login_dev):
    ali, bilal, hina = login_dev("ali"), login_dev("bilal"), login_dev("hina")
    number = raise_ticket(ali, title="Need Power BI gateway", category="Hardware")        # Service Desk
    agent_post(bilal, number, action="assign_me")
    agent_post(bilal, number, work_note="Belongs to the apps team")
    assert hina.get(f"/agent/tickets/{number}").status_code == 404
    r = agent_post(bilal, number, group_id=ids(team="Systems & Applications")["team"])
    assert r.headers["location"] == "/agent/queue/team"
    t = get_ticket(number)
    assert t.assigned_to_id is None and t.status == "new"
    assert bilal.get(f"/agent/tickets/{number}").status_code == 404
    page = hina.get(f"/agent/tickets/{number}").text
    assert "Belongs to the apps team" in page                         # the new team sees the work notes
    agent_post(hina, number, action="assign_me")
    assert get_ticket(number).assignee.username == DEV_NAMES["hina"]


# --- Update (form D) and Post (form E) are separate ------------------------------------------------------
def test_update_ignores_message_fields_and_post_ignores_ticket_fields(login_dev):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Headset crackles", category="Hardware")
    agent_post(bilal, number, action="assign_me")
    page = bilal.get(f"/agent/tickets/{number}").text
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    version = re.search(r'name="version" value="(\d+)"', page).group(1)
    # Update carrying message fields: the state changes, no comment is created
    r = bilal.post(f"/agent/tickets/{number}", follow_redirects=False,
                   data={"csrf_token": token, "version": version, "action": "update", "status": "in_progress",
                         "body": "smuggled", "comment": "smuggled", "work_note": "smuggled", "visibility": "public"})
    assert r.status_code == 303 and get_ticket(number).status == "in_progress" and comments(number) == []
    # Post carrying ticket fields: the message is added, nothing else changes (not even the version)
    before = get_ticket(number)
    r = bilal.post(f"/agent/tickets/{number}/post", follow_redirects=False,
                   data={"csrf_token": token, "visibility": "public", "body": "On it.", "status": "resolved",
                         "assignee_id": "none", "group_id": ids(team="Network Operations")["team"],
                         "priority": "1", "version": str(before.version)})
    assert r.status_code == 303
    after = get_ticket(number)
    assert (after.status, after.assigned_to_id, after.assignment_group_id, after.priority, after.version) == \
        (before.status, before.assigned_to_id, before.assignment_group_id, before.priority, before.version)
    assert comments(number) == [("public", "On it.")] and after.first_response_at is not None
    # an empty post is refused
    r = bilal.post(f"/agent/tickets/{number}/post", data={"csrf_token": token, "visibility": "public", "body": " "})
    assert r.status_code == 400 and "Write a comment" in r.text


def test_engineer_page_has_separate_update_and_post_forms(login_dev):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Webcam not detected", category="Hardware", priority="2")
    page = bilal.get(f"/agent/tickets/{number}").text
    update_form = re.search(r'<form[^>]*id="updateForm".*?</form>', page, re.S).group(0)
    post_form = re.search(rf'<form[^>]*action="/agent/tickets/{number}/post".*?</form>', page, re.S).group(0)
    assert 'name="status"' in update_form and 'name="group_id"' in update_form and 'name="body"' not in update_form
    assert 'name="body"' in post_form and 'name="visibility"' in post_form and 'name="status"' not in post_form
    assert 'name="priority"' not in page and 'name="category_id"' not in page        # read-only for IT
    assert re.search(r'<label>Priority</label><input value="2 - High" readonly', page)


def test_internal_notes_never_reach_requesters_or_notifications(login_dev):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Phone extension dead", category="Hardware")
    agent_post(bilal, number, action="assign_me")
    agent_post(bilal, number, work_note="INTERNAL-ONLY-7731 vendor contract details")
    with session_factory()() as s:
        bodies = list(s.scalars(select(Notification.body).where(Notification.body.contains("INTERNAL-ONLY-7731"))))
    assert bodies == []
    assert "INTERNAL-ONLY-7731" not in ali.get(f"/portal/tickets/{number}").text
    assert "INTERNAL-ONLY-7731" not in ali.get("/portal/notifications").text
    assert "INTERNAL-ONLY-7731" not in bilal.get("/agent/notifications").text
    # an employee cannot post an internal note on their own ticket either
    token = csrf_from(ali, f"/portal/tickets/{number}")
    ali.post(f"/portal/tickets/{number}/comment", data={"csrf_token": token, "body": "mine", "visibility": "internal"})
    assert ("public", "mine") in comments(number) and ("internal", "mine") not in comments(number)


def test_internal_notes_are_not_in_the_admin_csv_export(login_dev):
    ali, bilal, admin = login_dev("ali"), login_dev("bilal"), login_dev("admin")
    number = raise_ticket(ali, title="Scanner driver missing", category="Hardware")
    agent_post(bilal, number, action="assign_me")
    agent_post(bilal, number, work_note="CSV-SECRET-4410 licence key on the vendor portal")
    r = admin.get("/admin/reports/tickets.csv")
    assert r.status_code == 200 and number in r.text and "CSV-SECRET-4410" not in r.text


def test_it_workspace_navigation(login_dev):
    bilal = login_dev("bilal")
    page = bilal.get("/agent").text
    entries = [("Dashboard", "/agent"), ("My Assignments", "/agent/queue/mine"),
               ("My Team Queue", "/agent/queue/team"), ("Unassigned Tickets", "/agent/queue/unassigned"),
               ("Incidents", "/agent/queue/incidents"), ("Service Requests", "/agent/queue/requests"),
               ("My Raised Tickets", "/agent/raised"), ("Notifications", "/agent/notifications"),
               ("New Incident", "/agent/new?type=incident"), ("New Service Request", "/agent/new?type=request")]
    for label, href in entries:
        assert f'href="{href}"' in page and label in page, label
        assert bilal.get(href).status_code == 200, href
    assert 'href="/admin' not in page
    raise_ticket(login_dev("ali"), type="request", title="Spare charger", category="Equipment", priority="4")
    listed_numbers = set(re.findall(r'href="/agent/tickets/([A-Z]{3}\d+)"', bilal.get("/agent/queue/requests").text))
    with session_factory()() as s:
        types = set(s.scalars(select(Ticket.type).where(Ticket.number.in_(listed_numbers))))
    assert listed_numbers and types == {"request"}     # REQ numbers and legacy INC-numbered requests alike


# --- response SLA: only an engineer's public reply counts (correction after V2-2 review) -------------------
def test_first_response_is_the_first_public_engineer_reply(login_dev):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Laptop fan very loud", category="Hardware")
    agent_post(bilal, number, action="assign_me")                                    # assignment + notification
    agent_post(bilal, number, status="in_progress")                                   # ordinary state change
    agent_post(bilal, number, status="on_hold", state_reason="Waiting for the vendor")
    agent_post(bilal, number, work_note="Fan part ordered")                          # internal work note
    agent_post(bilal, number, status="in_progress")
    portal = ali.get(f"/portal/tickets/{number}").text
    token = csrf_from(ali, f"/portal/tickets/{number}")
    ali.post(f"/portal/tickets/{number}/comment", data={"csrf_token": token, "body": "Any news?"})  # requester
    assert get_ticket(number).first_response_at is None and "Laptop fan very loud" in portal
    assert "no engineer reply yet" in bilal.get(f"/agent/tickets/{number}").text

    agent_post(bilal, number, comment="The new fan arrives tomorrow.")                # first public reply
    first = get_ticket(number).first_response_at
    assert first is not None
    agent_post(bilal, number, comment="Fitted, please check.")                       # later replies keep it
    agent_post(bilal, number, status="resolved", resolution_code="Solved (permanently)", resolution_notes="New fan")
    assert get_ticket(number).first_response_at == first
    assert "responded" in bilal.get(f"/agent/tickets/{number}").text


def test_requester_capacity_and_out_of_scope_posts_never_count_as_a_response(login_dev):
    hina, bilal = login_dev("hina"), login_dev("bilal")
    number = number_of(it_create(hina, title="Desk phone shows no line"))           # Service Desk, not Hina's
    token = csrf_from(hina, f"/agent/raised/{number}")
    hina.post(f"/agent/raised/{number}/comment", data={"csrf_token": token, "body": "Still dead"})
    assert get_ticket(number).first_response_at is None                             # IT person as requester
    agent_post(bilal, number, comment="Checking the switch port.")
    assert get_ticket(number).first_response_at is not None


def test_historical_first_response_is_preserved(login_dev):
    from datetime import datetime, timezone

    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Legacy response time", category="Hardware")
    legacy = datetime(2026, 11, 1, 9, 30, tzinfo=timezone.utc)
    with session_factory()() as s:
        s.execute(update(Ticket).where(Ticket.number == number).values(first_response_at=legacy))
        s.commit()
    agent_post(bilal, number, action="assign_me")
    agent_post(bilal, number, comment="Another reply")
    assert get_ticket(number).first_response_at == legacy
