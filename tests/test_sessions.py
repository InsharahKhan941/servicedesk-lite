"""Session revocation: disabled users, revoked roles, epoch bumps, expiry, logout (no AD needed)."""
import time

import pytest
from sqlalchemy import delete, select, update

from app.db import session_factory
from app.models import Role, User, UserRole
from app.security import session as session_module
from tests.conftest import DEV_NAMES, audit_rows, csrf_from, user_id

pytestmark = pytest.mark.needs_db


def set_user(username: str, **values):
    with session_factory()() as s:
        s.execute(update(User).where(User.username == username).values(**values))
        s.commit()


def test_disabled_user_loses_existing_session(login_dev):
    sara = login_dev("sara")
    assert sara.get("/portal").status_code == 200
    set_user(DEV_NAMES["sara"], enabled=False)
    try:
        r = sara.get("/portal", follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"].startswith("/login")
        assert any(e.detail["reason"] == "account_disabled" for e in audit_rows("session.revoked", actor_username=DEV_NAMES["sara"]))
    finally:
        set_user(DEV_NAMES["sara"], enabled=True)


def test_revoked_role_takes_effect_on_next_request(login_dev):
    bilal = login_dev("bilal")
    assert bilal.get("/agent").status_code == 200
    with session_factory()() as s:
        agent = s.scalar(select(Role).where(Role.code == "agent"))
        uid = user_id(DEV_NAMES["bilal"])
        s.execute(delete(UserRole).where(UserRole.user_id == uid, UserRole.role_id == agent.id))
        employee = s.scalar(select(Role).where(Role.code == "employee"))
        s.add(UserRole(user_id=uid, role_id=employee.id, source="dev"))
        s.commit()
    try:
        # V2: an employee role is not allowed on the internal site, so the session ends at once
        r = bilal.get("/agent", follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"].startswith("/login")
        assert audit_rows("session.revoked", actor_username=DEV_NAMES["bilal"])[-1].detail["reason"] == "wrong_site"
    finally:
        with session_factory()() as s:
            s.execute(delete(UserRole).where(UserRole.user_id == uid))
            s.add(UserRole(user_id=uid, role_id=agent.id, source="dev"))
            s.commit()


def test_all_roles_removed_ends_session(login_dev):
    sara = login_dev("sara")
    uid = user_id(DEV_NAMES["sara"])
    with session_factory()() as s:
        role_ids = list(s.scalars(select(UserRole.role_id).where(UserRole.user_id == uid)))
        s.execute(delete(UserRole).where(UserRole.user_id == uid))
        s.commit()
    try:
        assert sara.get("/portal", follow_redirects=False).status_code == 303
    finally:
        with session_factory()() as s:
            for rid in role_ids:
                s.add(UserRole(user_id=uid, role_id=rid, source="dev"))
            s.commit()


def test_admin_revoke_sessions_ends_other_session(login_dev):
    sara, admin = login_dev("sara"), login_dev("admin")
    assert sara.get("/portal").status_code == 200
    token = csrf_from(admin, "/admin")
    r = admin.post(f"/admin/users/{user_id(DEV_NAMES['sara'])}/revoke-sessions", data={"csrf_token": token})
    assert r.status_code == 200 and "sessions" in r.text
    assert sara.get("/portal", follow_redirects=False).status_code == 303
    assert audit_rows("admin.revoke_sessions", actor_username=DEV_NAMES["admin"])
    assert login_dev("sara").get("/portal").status_code == 200  # can sign in again


def test_absolute_session_lifetime_server_side(login_dev, monkeypatch):
    ali = login_dev("ali")
    monkeypatch.setattr(session_module, "_now", lambda: int(time.time()) + 9 * 3600)
    assert ali.get("/portal", follow_redirects=False).status_code == 303
    assert any(e.detail["reason"] == "expired" for e in audit_rows("session.revoked", actor_username=DEV_NAMES["ali"]))


def test_signed_cookie_also_expires(login_dev, monkeypatch):
    ali = login_dev("ali")
    real = time.time
    monkeypatch.setattr(time, "time", lambda: real() + 9 * 3600)
    assert ali.get("/portal", follow_redirects=False).status_code == 303


def test_logout_clears_session_and_is_audited(login_dev):
    ali = login_dev("ali")
    token = csrf_from(ali, "/portal")
    assert ali.post("/logout", data={"csrf_token": token}, follow_redirects=False).headers["location"] == "/login"
    assert ali.get("/portal", follow_redirects=False).status_code == 303
    assert audit_rows("logout", actor_username=DEV_NAMES["ali"])


def test_new_session_id_on_login(database, seeded):
    from fastapi.testclient import TestClient

    from tests.conftest import get_app

    c = TestClient(get_app("employee"))
    c.get("/login")
    before = c.cookies.get("sdl_session")
    c.post("/login", data={"csrf_token": csrf_from(c), "dev_user_id": str(user_id(DEV_NAMES["ali"]))})
    assert c.cookies.get("sdl_session") != before


def test_tampered_cookie_is_ignored(login_dev):
    ali = login_dev("ali")
    cookie = ali.cookies.get("sdl_session")
    ali.cookies.set("sdl_session", cookie[:-4] + ("AAAA" if not cookie.endswith("AAAA") else "BBBB"))
    assert ali.get("/portal", follow_redirects=False).status_code == 303


def test_dev_sessions_end_when_dev_login_is_disabled(login_dev, fresh_settings):
    ali = login_dev("ali")
    fresh_settings(AUTH_MODE="ldap", ALLOW_DEV_LOGIN="false")
    assert ali.get("/portal", follow_redirects=False).status_code == 303


# --- V2: two apps, two cookies, two secrets ------------------------------------------------------
@pytest.mark.parametrize("mode,cookie", [("employee", "sdl_session"), ("internal", "sdl_internal")])
def test_session_cookie_per_site(database, seeded, mode, cookie):
    from fastapi.testclient import TestClient

    from tests.conftest import get_app

    c = TestClient(get_app(mode))
    header = c.get("/login").headers["set-cookie"]
    assert header.startswith(f"{cookie}=")
    attrs = {a.strip().split("=")[0].lower() for a in header.split(";")[1:]}
    assert "httponly" in attrs and "samesite" in attrs and "domain" not in attrs  # host-only
    assert "samesite=lax" in header.lower()


def test_cookie_from_one_site_is_useless_on_the_other(login_dev):
    from fastapi.testclient import TestClient

    from tests.conftest import get_app

    ali = login_dev("ali")
    assert ali.get("/portal").status_code == 200
    stolen = ali.cookies.get("sdl_session")
    internal = TestClient(get_app("internal"))
    for name in ("sdl_session", "sdl_internal"):  # wrong name, and right name with the other app's signature
        internal.cookies.set(name, stolen)
        assert internal.get("/agent", follow_redirects=False).status_code == 303
    bilal = login_dev("bilal")
    employee = TestClient(get_app("employee"))
    employee.cookies.set("sdl_session", bilal.cookies.get("sdl_internal"))
    assert employee.get("/portal", follow_redirects=False).status_code == 303


def test_secure_cookie_in_production(fresh_settings, database):
    import os

    if os.environ.get("DB_SSLMODE") != "verify-full":
        pytest.skip("production mode needs the test database on verify-full TLS")
    from fastapi.testclient import TestClient

    from app.main import create_app

    from tests.conftest import ROOT

    fresh_settings(ENVIRONMENT="production", AUTH_MODE="ldap", ALLOW_DEV_LOGIN="false", APP_MODE="employee",
                   LDAP_TLS_MODE="ldaps", LDAP_CA_CERT=(ROOT / "tests" / "data" / "cryptiq-root-ca.pem").read_text())
    header = TestClient(create_app("employee")).get("/login").headers["set-cookie"].lower()
    assert "secure" in header and "httponly" in header and "domain" not in header
