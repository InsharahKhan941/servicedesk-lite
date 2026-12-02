"""Final regression (V2 release): independent and concurrent sessions across users, devices and both apps.

Sessions are signed, host-only cookies (`sdl_session` on the employee app, `sdl_internal` on the internal
app) bound to the user's session epoch. Logging out clears only that browser's cookie; disabling an
account or removing its role ends every session of THAT user on the next request (see test_sessions.py).
"""
import re
import threading

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.db import session_factory
from app.models import Ticket, User
from tests.conftest import DEV_NAMES, csrf_from, get_app, site_for, user_id
from tests.test_tickets import agent_post, get_ticket, raise_ticket

pytestmark = pytest.mark.needs_db


def dev_login(client: TestClient, short: str):
    token = csrf_from(client)
    r = client.post("/login", data={"csrf_token": token, "dev_user_id": str(user_id(DEV_NAMES[short]))},
                    follow_redirects=False)
    assert r.status_code == 303, r.text[:200]
    return client


def device(short: str) -> TestClient:
    """A separate browser/device: its own cookie jar."""
    return dev_login(TestClient(get_app(site_for(DEV_NAMES[short])), raise_server_exceptions=False), short)


HOME = {"employee": "/portal", "agent": "/agent", "admin": "/admin"}
NAMES = {"ali": "Ali Khan", "sara": "Sara Ahmed", "bilal": "Bilal IT", "usman": "Usman IT", "hina": "Hina IT",
         "admin": "Admin IT"}
ROLE = {"ali": "employee", "sara": "employee", "bilal": "agent", "usman": "agent", "hina": "agent", "admin": "admin"}


def test_many_users_signed_in_at_once_stay_independent(seeded):
    clients = {short: device(short) for short in NAMES}
    for short, c in clients.items():                      # every session sees only its own identity and console
        page = c.get(HOME[ROLE[short]]).text
        assert NAMES[short] in page, short
        assert all(NAMES[o] not in page.split("</header>")[0] for o in NAMES if o != short), short
    # parallel requests from all sessions keep their identities
    results, lock = [], threading.Lock()

    def hit(short, c):
        for _ in range(3):
            ok = NAMES[short] in c.get(HOME[ROLE[short]]).text
            with lock:
                results.append(ok)

    threads = [threading.Thread(target=hit, args=item) for item in clients.items()]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert results and all(results)
    for c in clients.values():
        c.close()


def test_same_user_on_two_devices_and_independent_logout(seeded):
    laptop, phone = device("bilal"), device("bilal")
    other = device("usman")
    assert laptop.get("/agent").status_code == 200 and phone.get("/agent").status_code == 200
    r = laptop.post("/logout", data={"csrf_token": csrf_from(laptop, "/agent")}, follow_redirects=False)
    assert r.status_code == 303
    assert laptop.get("/agent", follow_redirects=False).status_code == 303          # this device signed out
    assert phone.get("/agent").status_code == 200                                     # the other device still works
    assert other.get("/agent").status_code == 200                                     # unrelated users unaffected
    for c in (laptop, phone, other):
        c.close()


def test_employee_and_internal_sessions_in_the_same_browser_profile(seeded):
    """One cookie jar holding both apps' cookies (as a browser profile does for two sites): each app reads only
    its own cookie, and signing out of one site leaves the other signed in."""
    profile = TestClient(get_app("employee"), raise_server_exceptions=False)
    internal = TestClient(get_app("internal"), raise_server_exceptions=False)
    dev_login(profile, "ali")
    dev_login(internal, "bilal")
    for c in (internal.cookies.jar):
        profile.cookies.set(c.name, c.value)                 # same jar now carries sdl_session and sdl_internal
    assert {"sdl_session", "sdl_internal"} <= {c.name for c in profile.cookies.jar}
    internal_view = TestClient(get_app("internal"), raise_server_exceptions=False, cookies=dict(profile.cookies))
    assert "Ali Khan" in profile.get("/portal").text
    assert "Bilal IT" in internal_view.get("/agent").text
    assert internal_view.get("/portal").status_code == 404                     # the internal app has no portal
    profile.post("/logout", data={"csrf_token": csrf_from(profile, "/portal")})
    assert profile.get("/portal", follow_redirects=False).status_code == 303   # employee site signed out
    internal_view.cookies.delete("sdl_session")
    assert internal_view.get("/agent").status_code == 200                       # internal site still signed in
    for c in (profile, internal, internal_view):
        c.close()


def test_disabling_one_user_ends_only_their_sessions(seeded):
    ali_a, ali_b, sara = device("ali"), device("ali"), device("sara")
    with session_factory()() as s:
        s.execute(update(User).where(User.username == DEV_NAMES["ali"]).values(enabled=False))
        s.commit()
    try:
        for c in (ali_a, ali_b):
            assert c.get("/portal", follow_redirects=False).status_code == 303   # both of Ali's devices end
        assert sara.get("/portal").status_code == 200                           # Sara is unaffected
    finally:
        with session_factory()() as s:
            s.execute(update(User).where(User.username == DEV_NAMES["ali"]).values(enabled=True))
            s.commit()
    for c in (ali_a, ali_b, sara):
        c.close()


def test_two_agents_update_the_same_ticket_at_the_same_moment(login_dev):
    ali, bilal, usman = login_dev("ali"), login_dev("bilal"), login_dev("usman")
    number = raise_ticket(ali, title="Concurrent agents", category="Hardware")        # Service Desk: both members
    forms = []
    for c in (bilal, usman):
        page = c.get(f"/agent/tickets/{number}").text
        forms.append((c, re.search(r'name="csrf_token" value="([^"]+)"', page).group(1),
                      re.search(r'name="version" value="(\d+)"', page).group(1)))
    barrier, codes = threading.Barrier(2), []

    def save(c, token, version):
        barrier.wait()
        codes.append(c.post(f"/agent/tickets/{number}", data={"csrf_token": token, "version": version,
                                                               "action": "assign_me"}, follow_redirects=False).status_code)

    threads = [threading.Thread(target=save, args=f) for f in forms]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert sorted(codes) == [303, 409]                     # one wins, the other is told to reload; nothing lost
    t = get_ticket(number)
    assert t.status == "assigned" and t.assigned_to_id in (user_id(DEV_NAMES["bilal"]), user_id(DEV_NAMES["usman"]))
    with session_factory()() as s:
        assert s.scalar(select(Ticket.version).where(Ticket.number == number)) == t.version
    agent_post(bilal if t.assigned_to_id == user_id(DEV_NAMES["bilal"]) else usman, number, status="in_progress")
    assert get_ticket(number).status == "in_progress"
