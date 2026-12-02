"""Server-side authorization (V2): two sites, one role per user, no inheritance (development users, no AD)."""
import re

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.db import session_factory
from app.models import Ticket, User
from tests.conftest import DEV_NAMES, audit_rows, csrf_from, get_app, user_id

pytestmark = pytest.mark.needs_db
PUBLIC = {"/", "/login", "/health", "/health/live", "/health/ready", "/robots.txt"}


def ticket_of(username: str) -> str:
    with session_factory()() as s:
        return s.scalar(select(Ticket.number).join(User, Ticket.requester_id == User.id)
                        .where(User.username == username, Ticket.status != "new").order_by(Ticket.number))


def routes(mode: str, method: str) -> list[str]:
    """Every application route (test-only routes that other test files add, /_test/..., are ignored)."""
    return sorted({r.path for r in get_app(mode).routes
                   if isinstance(r, APIRoute) and method in r.methods and not r.path.startswith("/_test")})


def concrete(path: str) -> str:
    """Fill path parameters with harmless values: authorization must be decided before any lookup."""
    return re.sub(r"\{[^}]+\}", lambda m: "INC000001" if m.group(0) == "{number}" else
                  "00000000-0000-0000-0000-000000000000" if "id" in m.group(0) else "x", path)


# --- the two sites expose different route sets ------------------------------------------------
def test_each_site_mounts_only_its_own_consoles(database):
    employee, internal = routes("employee", "GET") + routes("employee", "POST"), \
        routes("internal", "GET") + routes("internal", "POST")
    assert any(p.startswith("/portal") for p in employee)
    assert not any(p.startswith(("/agent", "/admin")) for p in employee)
    assert any(p.startswith("/agent") for p in internal) and any(p.startswith("/admin") for p in internal)
    assert not any(p.startswith("/portal") for p in internal)
    for shared in ("/login", "/logout", "/attachments/{attachment_id}", "/health/ready", "/robots.txt"):
        assert shared in employee and shared in internal


@pytest.mark.parametrize("mode,paths", [("employee", ["/agent", "/agent/queue/all", "/admin", "/admin/users"]),
                                        ("internal", ["/portal", "/portal/new", "/portal/tickets"])])
def test_other_sites_routes_do_not_exist(database, mode, paths):
    c = TestClient(get_app(mode))
    for path in paths:
        assert c.get(path, follow_redirects=False).status_code == 404, path


# --- route matrix: every registered route x role --------------------------------------------
@pytest.mark.parametrize("mode", ["employee", "internal"])
def test_anonymous_route_matrix(seeded, mode):
    c = TestClient(get_app(mode), raise_server_exceptions=False)
    for path in routes(mode, "GET"):
        r = c.get(concrete(path), follow_redirects=False)
        if path in PUBLIC:
            assert r.status_code in (200, 303, 503), path
        else:
            assert r.status_code == 303 and r.headers["location"].startswith("/login"), path
    token = csrf_from(c)
    for path in routes(mode, "POST"):
        if path in ("/login", "/logout"):
            continue
        r = c.post(concrete(path), data={"csrf_token": token}, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"].startswith("/login"), path


@pytest.mark.parametrize("short,own,other", [("bilal", "/agent", "/admin"), ("admin", "/admin", "/agent")])
def test_signed_in_route_matrix(login_dev, short, own, other):
    """An agent is refused every /admin route and an admin every /agent route (GET and POST), before any lookup."""
    c = login_dev(short)
    token = csrf_from(c, own)
    for path in routes("internal", "GET"):
        if path.startswith(other):
            assert c.get(concrete(path)).status_code == 403, path
    for path in routes("internal", "POST"):
        if path.startswith(other):
            assert c.post(concrete(path), data={"csrf_token": token}).status_code == 403, path
    denied = audit_rows("permission.denied", actor_username=DEV_NAMES[short])
    assert {(d.detail or {}).get("required_role") for d in denied} >= {other.strip("/")}  # other denials (e.g. attachments) carry other details


@pytest.mark.parametrize("mode", ["employee", "internal"])
def test_anonymous_is_sent_to_login(seeded, mode):
    c = TestClient(get_app(mode))
    path = "/portal/profile" if mode == "employee" else "/admin/users"
    r = c.get(path, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/login?next=")


def test_anonymous_json_gets_401(client, seeded):
    assert client.get("/agent", headers={"Accept": "application/json"}).status_code == 401


# --- employees --------------------------------------------------------------------------------
def test_employee_is_confined_to_portal(login_dev):
    ali = login_dev("ali")
    assert ali.get("/portal").status_code == 200
    for path in ("/agent", "/agent/queue/all", "/admin", "/admin/users", "/admin/audit", "/admin/health"):
        assert ali.get(path).status_code == 404, path  # not even mounted on the employee site


def test_employee_cannot_post_admin_actions_even_with_csrf(login_dev):
    ali = login_dev("ali")
    token = csrf_from(ali, "/portal")
    target = user_id(DEV_NAMES["bilal"])
    for path in ("/admin/directory/sync", f"/admin/users/{target}/revoke-sessions"):
        assert ali.post(path, data={"csrf_token": token}).status_code == 404


def test_employee_sees_only_own_tickets(login_dev):
    ali = login_dev("ali")
    own, other = ticket_of(DEV_NAMES["ali"]), ticket_of(DEV_NAMES["sara"])
    assert ali.get(f"/portal/tickets/{own}").status_code == 200
    assert ali.get(f"/portal/tickets/{other}").status_code == 404
    assert f'href="/portal/tickets/{own}"' in ali.get("/portal/tickets", params={"q": own}).text  # list is paged
    assert f'href="/portal/tickets/{other}"' not in ali.get("/portal/tickets", params={"q": other}).text
    assert other not in ali.get("/portal/tickets").text


def test_internal_notes_never_reach_the_requester(login_dev):
    own = ticket_of(DEV_NAMES["ali"])
    portal_page = login_dev("ali").get(f"/portal/tickets/{own}").text
    agent_page = login_dev("bilal").get(f"/agent/tickets/{own}").text
    assert "INTERNAL: checked DC01" in agent_page
    assert "INTERNAL: checked DC01" not in portal_page and "Work notes" not in portal_page
    assert "Thanks for reporting this" in portal_page


# --- IT agents and administrators (no inheritance) --------------------------------------------
def test_agent_has_workspace_but_not_admin(login_dev):
    bilal = login_dev("bilal")
    for path in ("/agent", "/agent/queue/unassigned", "/agent/queue/mine", "/agent/queue/team", "/agent/queue/all",
                 "/agent/notifications"):
        assert bilal.get(path).status_code == 200, path
    assert bilal.get("/admin").status_code == 403
    assert bilal.get("/admin/tickets").status_code == 403
    assert bilal.get("/portal").status_code == 404
    assert bilal.get("/agent/queue/bogus").status_code == 404


def test_admin_is_not_an_agent(login_dev):
    admin = login_dev("admin")
    for path in ("/admin", "/admin/users", "/admin/roles", "/admin/audit", "/admin/health", "/admin/tickets"):
        assert admin.get(path).status_code == 200, path
    for path in ("/agent", "/agent/queue/all", "/agent/notifications"):
        assert admin.get(path).status_code == 403, path
    assert admin.get("/portal").status_code == 404


def test_admin_has_read_only_oversight_of_tickets(login_dev):
    admin, bilal = login_dev("admin"), login_dev("bilal")
    number = ticket_of(DEV_NAMES["ali"])
    page = admin.get(f"/admin/tickets/{number}").text
    assert "Read-only oversight" in page and "INTERNAL: checked DC01" in page  # oversight includes work notes
    assert '<form method="post" action="/agent' not in page and 'name="version"' not in page
    assert f'href="/admin/tickets/{number}"' in admin.get("/admin/tickets", params={"q": number}).text
    # the operational endpoint refuses the admin even with a valid version and CSRF token
    agent_page = bilal.get(f"/agent/tickets/{number}").text
    version = re.search(r'name="version" value="(\d+)"', agent_page).group(1)
    r = admin.post(f"/agent/tickets/{number}", data={"csrf_token": csrf_from(admin, "/admin"), "version": version,
                                                     "status": "on_hold", "work_note": "admin edit"})
    assert r.status_code == 403
    with session_factory()() as s:
        assert s.scalar(select(Ticket.status).where(Ticket.number == number)) != "on_hold"


def test_admin_actions_require_csrf(login_dev):
    admin = login_dev("admin")
    target = user_id(DEV_NAMES["sara"])
    assert admin.post(f"/admin/users/{target}/revoke-sessions").status_code == 403


def test_landing_page_follows_the_single_role(login_dev):
    for short, landing in (("ali", "/portal"), ("bilal", "/agent"), ("admin", "/admin")):
        assert login_dev(short).get("/", follow_redirects=False).headers["location"] == landing


# --- development sign-in ------------------------------------------------------------------------
def test_dev_login_lists_only_this_sites_users(database, seeded):
    employee_page = TestClient(get_app("employee")).get("/login").text
    internal_page = TestClient(get_app("internal")).get("/login").text
    assert "Ali Khan" in employee_page and "Bilal IT" not in employee_page and "Admin IT" not in employee_page
    assert "Bilal IT" in internal_page and "Admin IT" in internal_page and "Ali Khan" not in internal_page
    assert "Employee Self-Service" in employee_page and "IT Service Desk (internal)" in internal_page


@pytest.mark.parametrize("short,mode", [("ali", "internal"), ("bilal", "employee"), ("admin", "employee")])
def test_dev_user_on_the_wrong_site_gets_no_session(database, seeded, short, mode):
    c = TestClient(get_app(mode))
    r = c.post("/login", data={"csrf_token": csrf_from(c), "dev_user_id": str(user_id(DEV_NAMES[short]))},
               follow_redirects=False)
    assert r.status_code == 403 and "This site is for" in r.text
    assert c.get("/", follow_redirects=False).headers["location"] == "/login"
    row = audit_rows("login.failure", actor_username=DEV_NAMES[short])[-1]
    assert row.outcome == "denied" and row.detail == {"reason": "wrong_site", "role": row.detail["role"],
                                                      "site": mode, "method": "dev"}


def test_dev_login_rejects_non_dev_users(database, seeded):
    c = TestClient(get_app("employee"))
    with session_factory()() as s:
        s.execute(update(User).where(User.username == DEV_NAMES["sara"]).values(source="ad"))
        s.commit()
    try:
        r = c.post("/login", data={"csrf_token": csrf_from(c), "dev_user_id": str(user_id(DEV_NAMES["sara"]))})
        assert r.status_code == 401 and "Choose a development user" in r.text
    finally:
        with session_factory()() as s:
            s.execute(update(User).where(User.username == DEV_NAMES["sara"]).values(source="dev"))
            s.commit()


def test_dev_login_refused_when_disabled(fresh_settings, database, seeded):
    fresh_settings(AUTH_MODE="ldap", ALLOW_DEV_LOGIN="false")
    c = TestClient(get_app("internal"))
    page = c.get("/login").text
    assert "Development sign-in" not in page and 'name="dev_user_id"' not in page
    r = c.post("/login", data={"csrf_token": csrf_from(c), "dev_user_id": str(user_id(DEV_NAMES["admin"]))})
    assert r.status_code == 401 and c.get("/admin", follow_redirects=False).status_code == 303


def test_denied_page_shows_only_own_navigation(login_dev):
    bilal = login_dev("bilal")
    r = bilal.get("/admin")
    assert r.status_code == 403 and "Unassigned Tickets" in r.text and "Audit Log" not in r.text
    admin = login_dev("admin")
    r = admin.get("/agent")
    assert r.status_code == 403 and "Audit Log" in r.text and "Unassigned Tickets" not in r.text
    for page in (bilal.get("/agent").text, admin.get("/admin").text):
        assert "console-switch" not in page and 'href="/portal"' not in page  # no console switcher


def test_two_roles_are_a_conflict_not_extra_privilege(login_dev):
    """V2: a user mapped to two roles is refused at sign-in and loses any open session (fail closed)."""
    from sqlalchemy import delete

    from app.models import Role, UserRole

    bilal = login_dev("bilal")
    assert bilal.get("/agent").status_code == 200
    uid = user_id(DEV_NAMES["bilal"])
    with session_factory()() as s:
        admin_role = s.scalar(select(Role).where(Role.code == "admin"))
        s.add(UserRole(user_id=uid, role_id=admin_role.id, source="dev"))
        s.commit()
    try:
        r = bilal.get("/admin", follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"].startswith("/login")  # not admin, not agent: out
        assert audit_rows("session.revoked", actor_username=DEV_NAMES["bilal"])[-1].detail["reason"] == "role_conflict"
        c = TestClient(get_app("internal"))
        r = c.post("/login", data={"csrf_token": csrf_from(c), "dev_user_id": str(uid)})
        assert r.status_code == 403 and "more than one ServiceDesk Lite group" in r.text
        assert c.get("/", follow_redirects=False).headers["location"] == "/login"
        row = audit_rows("login.failure", actor_username=DEV_NAMES["bilal"])[-1]
        assert row.detail["reason"] == "role_conflict" and row.detail["roles"] == ["admin", "agent"]
    finally:
        with session_factory()() as s:
            s.execute(delete(UserRole).where(UserRole.user_id == uid, UserRole.role_id == admin_role.id))
            s.commit()
