"""SIMULATED Active Directory tests against the stand-in Samba AD DC (scripts/dev/samba_test_dc.sh).

These exercise the real ldap3 code over real LDAPS, but the directory is a local stand-in for
cryptiq.internal whose certificate comes from a TEST CA. They are NOT tests against DC01; for the
real DC run `python -m app.cli check ldap` and `python -m app.cli check-login <user>` (see docs).
"""
import logging
import ssl
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from ldap3 import MODIFY_ADD, MODIFY_DELETE, MODIFY_REPLACE, Connection, Server, Tls
from sqlalchemy import func, select

from app.auth import directory
from app.db import session_factory
from app.models import AccountHistory, AuditLog, User
from app.security import session as session_module
from tests.conftest import client_for, AD_ENV, audit_rows, csrf_from

pytestmark = [pytest.mark.needs_db, pytest.mark.needs_ad]
PASSWORD = AD_ENV.get("TEST_AD_USER_PASSWORD", "")
BASE_DN = "DC=cryptiq,DC=internal"


def configure_ad(fresh_settings):
    """Settings for the stand-in DC over verified LDAPS, with the read-only service account."""
    ca = Path(AD_ENV["TEST_AD_CA_FILE"]).read_text()
    return fresh_settings(
        AUTH_MODE="ldap", ALLOW_DEV_LOGIN="false", LDAP_HOST=AD_ENV["TEST_AD_HOST"],
        LDAP_PORT=AD_ENV["TEST_AD_LDAPS_PORT"], LDAP_TLS_MODE="ldaps", LDAP_CA_CERT=ca, LDAP_TIMEOUT="3",
        LDAP_TLS_SERVER_NAME=None, LDAP_BIND_USER=AD_ENV["TEST_AD_SERVICE_USER"],
        LDAP_BIND_PASSWORD=AD_ENV["TEST_AD_SERVICE_PASSWORD"], AUTHZ_REVALIDATE_MINUTES="1")


@pytest.fixture
def ad(fresh_settings, database, seeded):
    return configure_ad(fresh_settings)


class DirectoryAdmin:
    """Changes the stand-in directory, the way an AD administrator would in ADUC."""

    def __init__(self):
        ctx = ssl.create_default_context(cafile=AD_ENV["TEST_AD_CA_FILE"])

        class _Tls(Tls):
            def wrap_socket(self, c, do_handshake=False):
                c.socket = ctx.wrap_socket(c.socket, do_handshake_on_connect=do_handshake,
                                           server_hostname=AD_ENV["TEST_AD_HOST"])

        server = Server(AD_ENV["TEST_AD_HOST"], port=int(AD_ENV["TEST_AD_LDAPS_PORT"]), use_ssl=True, tls=_Tls())
        self.conn = Connection(server, AD_ENV["TEST_AD_ADMIN_USER"], AD_ENV["TEST_AD_ADMIN_PASSWORD"], auto_bind=True)

    def dn(self, name: str, cls: str = "user") -> str:
        self.conn.search(BASE_DN, f"(&(objectClass={cls})(sAMAccountName={name}))", attributes=["distinguishedName"])
        return self.conn.entries[0].entry_dn

    def set_enabled(self, user: str, enabled: bool):
        assert self.conn.modify(self.dn(user), {"userAccountControl": [(MODIFY_REPLACE, [512 if enabled else 514])]})

    def group(self, user: str, group: str, add: bool):
        op = MODIFY_ADD if add else MODIFY_DELETE
        assert self.conn.modify(self.dn(group, "group"), {"member": [(op, [self.dn(user)])]}), self.conn.result

    def rename(self, old: str, new: str):
        assert self.conn.modify(self.dn(old), {"sAMAccountName": [(MODIFY_REPLACE, [new])],
                                               "userPrincipalName": [(MODIFY_REPLACE, [f"{new}@cryptiq.internal"])]})


@pytest.fixture
def dc():
    admin = DirectoryAdmin()
    yield admin
    admin.conn.unbind()


def login(client: TestClient, username: str, password: str = PASSWORD):
    return client.post("/login", data={"csrf_token": csrf_from(client), "username": username, "password": password},
                       follow_redirects=False)


def db_user(username: str) -> User | None:
    with session_factory()() as s:
        return s.scalar(select(User).where(func.lower(User.username) == username.lower()))


def last_failure_reason(username: str) -> str:
    rows = audit_rows("login.failure", actor_username=username)
    return rows[-1].detail["reason"] if rows else ""


# --- sign-in and role mapping ------------------------------------------------------------
@pytest.mark.parametrize("username,landing,roles", [
    ("ali.khan", "/portal", {"employee"}),
    ("bilal.it", "/agent", {"agent"}),
    ("admin.it", "/admin", {"admin"}),
    ("nested.agent", "/agent", {"agent"}),          # member of IT-Network-Team, which is inside SDL-Agents
])
def test_ad_users_sign_in_with_mapped_roles(ad, username, landing, roles):
    c = client_for(username)
    r = login(c, username)
    assert r.status_code == 303 and r.headers["location"] == landing
    user = db_user(username)
    assert user.source == "ad" and user.role_codes == roles and user.enabled
    assert c.get(landing).status_code == 200
    success = audit_rows("login.success", actor_username=username)[-1]
    assert success.detail["method"] == "ldap" and set(success.detail["roles"]) == roles


def test_object_guid_is_the_identity(ad, dc):
    c = client_for("sara.ahmed")
    assert login(c, "sara.ahmed").status_code == 303
    first = db_user("sara.ahmed")
    with Connection(directory.ldap_server(ad), user="sara.ahmed@cryptiq.internal", password=PASSWORD, auto_bind=True) as conn:
        conn.search(BASE_DN, "(sAMAccountName=sara.ahmed)", attributes=["objectGUID"])
        import uuid as _uuid
        assert first.ad_object_guid == _uuid.UUID(bytes_le=conn.entries[0].entry_raw_attributes["objectGUID"][0])
    dc.rename("sara.ahmed", "sara.malik")
    try:
        assert login(client_for("sara.malik"), "sara.malik").status_code == 303
        renamed = db_user("sara.malik")
        assert renamed.id == first.id and renamed.ad_object_guid == first.ad_object_guid
        with session_factory()() as s:
            change = s.scalar(select(AccountHistory).where(AccountHistory.user_id == first.id,
                                                           AccountHistory.field == "username")
                              .order_by(AccountHistory.created_at.desc()))
        assert (change.old_value, change.new_value, change.source) == ("sara.ahmed", "sara.malik", "ad_login")
    finally:
        dc.rename("sara.malik", "sara.ahmed")
        login(client_for("sara.ahmed"), "sara.ahmed")


@pytest.mark.parametrize("form", ["ali.khan", "ALI.KHAN", "ali.khan@cryptiq.internal", "CRYPTIQ\\ali.khan"])
def test_accepted_username_formats(ad, form):
    assert login(client_for(form), form).status_code == 303


def test_user_without_sdl_group_is_denied_and_not_created(ad):
    r = login(client_for("no.groups"), "no.groups")
    assert r.status_code == 401 and "not allowed to use ServiceDesk Lite" in r.text
    assert db_user("no.groups") is None
    assert last_failure_reason("no.groups") == "no_application_role"


def test_disabled_ad_account_cannot_sign_in(ad):
    r = login(client_for("disabled.user"), "disabled.user")
    assert r.status_code == 401 and db_user("disabled.user") is None
    assert last_failure_reason("disabled.user") in ("bad_credentials", "account_disabled")


def test_wrong_password_is_generic_and_audited(ad, caplog):
    caplog.set_level(logging.DEBUG)
    secret = "Wr0ng-Secret-Value!"
    r = login(client_for("ali.khan"), "ali.khan", secret)
    assert r.status_code == 401 and "Incorrect username or password" in r.text
    assert last_failure_reason("ali.khan") == "bad_credentials"
    assert secret not in caplog.text
    with session_factory()() as s:
        details = " ".join(str(a.detail) for a in s.scalars(select(AuditLog)))
    assert secret not in details and PASSWORD not in details


def test_other_domain_prefix_rejected(ad):
    assert login(client_for("OTHER\\ali.khan"), "OTHER\\ali.khan").status_code == 401


# --- the password only ever travels over the verified TLS connection --------------------
@pytest.fixture
def ldap_spy(monkeypatch):
    from ldap3.strategy.base import BaseStrategy

    calls = {"open": 0, "bind": [], "verified": []}
    real_open, real_bind, real_verify = BaseStrategy.open, Connection.bind, directory._require_verified_tls

    def open_(self, *a, **k):
        calls["open"] += 1
        return real_open(self, *a, **k)

    def bind(self, *a, **k):
        calls["bind"].append((id(self), self.user, type(self.socket).__name__))
        return real_bind(self, *a, **k)

    def verify(conn, settings):
        real_verify(conn, settings)
        if not isinstance(conn.socket, ssl.SSLSocket):
            calls["verified"].append((id(conn), None, None, "plain"))
            return
        cert = conn.socket.getpeercert()
        cn = dict(x[0] for x in cert["subject"])["commonName"]
        calls["verified"].append((id(conn), conn.socket.server_hostname, cn, conn.socket.version()))

    monkeypatch.setattr(BaseStrategy, "open", open_)
    monkeypatch.setattr(Connection, "bind", bind)
    monkeypatch.setattr(directory, "_require_verified_tls", verify)
    return calls


def test_credentials_are_sent_only_on_the_verified_connection(ad, ldap_spy):
    assert login(client_for("ali.khan"), "ali.khan").status_code == 303
    (bind_conn, bind_user, sock_type), = [b for b in ldap_spy["bind"] if b[1] == "ali.khan@cryptiq.internal"]
    (ver_conn, hostname, cn, tls_version), = ldap_spy["verified"]
    assert bind_conn == ver_conn, "bind must happen on the same connection whose certificate was verified"
    assert sock_type == "SSLSocket" and hostname == cn == "dc01.cryptiq.internal" and tls_version.startswith("TLSv1.")


@pytest.mark.parametrize("override,label", [
    ({"LDAP_CA_CERT": (Path(__file__).parent / "data" / "cryptiq-root-ca.pem").read_text()}, "untrusted CA"),
    ({"LDAP_TLS_SERVER_NAME": "dc02.cryptiq.internal"}, "wrong host name"),
])
def test_bad_certificate_means_no_bind_and_no_fallback(ad, ldap_spy, fresh_settings, override, label):
    fresh_settings(**override)
    started = time.monotonic()
    r = login(client_for("ali.khan"), "ali.khan")
    assert r.status_code == 503 and "cannot reach company directory" in r.text, label
    assert ldap_spy["bind"] == [], f"{label}: credentials must never be sent"
    assert last_failure_reason("ali.khan") == "directory_tls_error"
    assert time.monotonic() - started < 10


def test_plain_ldap_is_refused_not_downgraded(ad, ldap_spy, fresh_settings):
    """Local-only LDAP_TLS_MODE=none against the DC's plain port: the DC refuses the simple bind."""
    fresh_settings(LDAP_TLS_MODE="none", LDAP_PORT=AD_ENV["TEST_AD_LDAP_PORT"], LDAP_CA_CERT=None,
                   LDAP_BIND_USER=None, LDAP_BIND_PASSWORD=None)
    r = login(client_for("ali.khan"), "ali.khan")
    assert r.status_code == 503 and last_failure_reason("ali.khan") == "directory_tls_required"


def test_empty_password_never_contacts_directory(ad, ldap_spy):
    r = login(client_for("ali.khan"), "ali.khan", "")
    assert r.status_code == 401 and ldap_spy["open"] == 0
    assert last_failure_reason("ali.khan") == "empty_password"


def test_filter_injection_rejected_before_directory(ad, ldap_spy):
    r = login(client_for("ali.khan)(objectClass=*"), "ali.khan)(objectClass=*")
    assert r.status_code in (400, 401) and ldap_spy["open"] == 0


def test_unreachable_directory_fails_fast(ad, fresh_settings):
    fresh_settings(LDAP_PORT="1")
    started = time.monotonic()
    r = login(client_for("ali.khan"), "ali.khan")
    assert r.status_code == 503 and "cannot reach company directory" in r.text
    assert time.monotonic() - started < 8


def test_login_throttle_protects_ad_accounts(ad, ldap_spy):
    c = client_for("bilal.it")
    for _ in range(5):
        login(c, "bilal.it", "bad-password-1")
    opens = ldap_spy["open"]
    r = login(c, "bilal.it")  # even the right password is refused while throttled
    assert r.status_code == 401 and "Too many failed attempts" in r.text and ldap_spy["open"] == opens


# --- revocation ---------------------------------------------------------------------------
def _advance_clock(monkeypatch, seconds: int):
    monkeypatch.setattr(session_module, "_now", lambda: int(time.time()) + seconds)


def test_disabled_in_ad_loses_session_at_revalidation(ad, dc, monkeypatch):
    c = client_for("bilal.it")
    assert login(c, "bilal.it").status_code == 303 and c.get("/agent").status_code == 200
    dc.set_enabled("bilal.it", False)
    try:
        assert c.get("/agent").status_code == 200          # within the revalidation interval
        _advance_clock(monkeypatch, 120)                   # AUTHZ_REVALIDATE_MINUTES=1
        r = c.get("/agent", follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"].startswith("/login")
        assert not db_user("bilal.it").enabled
        assert any(e.detail["reason"] == "revalidation_failed" for e in audit_rows("session.revoked", actor_username="bilal.it"))
    finally:
        dc.set_enabled("bilal.it", True)
        monkeypatch.undo()
        login(client_for("bilal.it"), "bilal.it")


def test_group_removal_revokes_role_at_revalidation(ad, dc, monkeypatch):
    c = client_for("bilal.it")
    assert login(c, "bilal.it").status_code == 303
    dc.group("bilal.it", "SDL-Agents", add=False)
    try:
        _advance_clock(monkeypatch, 120)
        assert c.get("/agent", follow_redirects=False).status_code == 303
        assert db_user("bilal.it").role_codes == set()
        monkeypatch.undo()
        r = login(client_for("bilal.it"), "bilal.it")
        assert r.status_code == 401 and last_failure_reason("bilal.it") == "no_application_role"
    finally:
        dc.group("bilal.it", "SDL-Agents", add=True)
        monkeypatch.undo()
        assert login(client_for("bilal.it"), "bilal.it").status_code == 303


def test_admin_sync_from_ad_revokes_immediately(ad, dc):
    ali, admin = client_for("ali.khan"), client_for("admin.it")
    assert login(ali, "ali.khan").status_code == 303 and ali.get("/portal").status_code == 200
    assert login(admin, "admin.it").status_code == 303
    dc.set_enabled("ali.khan", False)
    try:
        r = admin.post("/admin/directory-sync/run", data={"csrf_token": csrf_from(admin, "/admin/directory-sync")})
        assert r.status_code == 200 and "Directory synchronization complete" in r.text and "Disabled users" in r.text
        assert ali.get("/portal", follow_redirects=False).status_code == 303   # no waiting for revalidation
        sync = audit_rows("directory.sync", actor_username="admin.it")[-1]
        assert sync.outcome == "success" and sync.detail["disabled"] >= 1
        with session_factory()() as s:
            uid = db_user("ali.khan").id
            assert s.scalar(select(AccountHistory).where(AccountHistory.user_id == uid, AccountHistory.field == "enabled",
                                                         AccountHistory.source == "ad_sync"))
    finally:
        dc.set_enabled("ali.khan", True)
        assert login(client_for("ali.khan"), "ali.khan").status_code == 303
        assert db_user("ali.khan").enabled


def test_sync_reports_missing_service_account(ad, fresh_settings):
    admin = client_for("admin.it")
    assert login(admin, "admin.it").status_code == 303
    fresh_settings(LDAP_BIND_USER=None, LDAP_BIND_PASSWORD=None)
    r = admin.post("/admin/directory-sync/run", data={"csrf_token": csrf_from(admin, "/admin/directory-sync")})
    assert "Nothing was changed" in r.text and "not_configured" in r.text
    assert audit_rows("directory.sync", outcome="failure")[-1].detail["reason"] == "not_configured"


def test_production_configuration_signs_in_over_ldaps(ad, fresh_settings):
    import os

    if os.environ.get("DB_SSLMODE") != "verify-full":
        pytest.skip("production mode needs the test database on verify-full TLS")
    s = fresh_settings(ENVIRONMENT="production")
    assert s.is_production and not s.dev_login_enabled
    c = client_for("admin.it")
    assert 'name="dev_user_id"' not in c.get("/login").text
    assert login(c, "admin.it").status_code == 303 and c.get("/admin").status_code == 200


def test_ad_users_complete_ticket_workflow(ad):
    """AD employee raises a ticket, AD admin adds the AD agent to a team, the agent assigns and resolves it."""
    import re

    from app.models import Category, Team

    ali, bilal, admin = client_for("ali.khan"), client_for("bilal.it"), client_for("admin.it")
    for c, name in ((ali, "ali.khan"), (bilal, "bilal.it"), (admin, "admin.it")):
        assert login(c, name).status_code == 303
    with session_factory()() as s:
        cat = s.scalar(select(Category.id).where(Category.name == "Network / VPN", Category.kind == "incident"))
        team = s.scalar(select(Team.id).where(Team.name == "Network Operations"))
    bilal_id = db_user("bilal.it").id
    r = ali.post("/portal/new", data={"csrf_token": csrf_from(ali, "/portal/new"), "type": "incident", "title": "AD flow",
                                      "description": "Raised by an AD user", "category_id": str(cat), "priority": "3"},
                 follow_redirects=False)
    number = r.headers["location"].rsplit("/", 1)[1]
    admin.post(f"/admin/teams/{team}/members", data={"csrf_token": csrf_from(admin, "/admin/teams"), "user_id": str(bilal_id)})

    def update(**fields):
        page = bilal.get(f"/agent/tickets/{number}").text
        data = {"csrf_token": re.search(r'name="csrf_token" value="([^"]+)"', page).group(1),
                "version": re.search(r'name="version" value="(\d+)"', page).group(1), "action": "update", **fields}
        return bilal.post(f"/agent/tickets/{number}", data=data, follow_redirects=False)

    try:
        assert update(group_id=str(team), assignee_id=str(bilal_id)).status_code == 303
        assert update(status="in_progress", comment="On it").status_code == 303
        assert update(status="resolved", resolution_code="Solved (permanently)", resolution_notes="Fixed").status_code == 303
        with session_factory()() as s:
            from app.models import Ticket

            t = s.scalar(select(Ticket).where(Ticket.number == number))
            assert t.status == "resolved" and t.assigned_to_id == bilal_id and t.requester.source == "ad"
        assert "Fixed" in ali.get(f"/portal/tickets/{number}").text
    finally:
        admin.post(f"/admin/teams/{team}/members/{bilal_id}/remove",
                   data={"csrf_token": csrf_from(admin, "/admin/teams")})


# --- V2: one role per person, one site per role ----------------------------------------------
@pytest.mark.parametrize("username,site", [("ali.khan", "internal"), ("bilal.it", "employee"),
                                           ("admin.it", "employee")])
def test_ad_user_on_the_wrong_site_gets_no_session(ad, username, site):
    from tests.conftest import get_app

    c = TestClient(get_app(site))
    r = login(c, username)  # correct password
    assert r.status_code == 403 and "This site is for" in r.text
    assert c.get("/", follow_redirects=False).headers["location"] == "/login"  # not signed in
    row = audit_rows("login.failure", actor_username=username)[-1]
    assert row.outcome == "denied" and row.detail["reason"] == "wrong_site" and row.detail["site"] == site


def test_user_in_two_sdl_groups_is_refused_and_audited(ad, dc):
    c = client_for("bilal.it")
    assert login(c, "bilal.it").status_code == 303 and c.get("/agent").status_code == 200
    dc.group("bilal.it", "SDL-Admins", add=True)
    try:
        r = login(client_for("bilal.it"), "bilal.it")
        assert r.status_code == 403 and "more than one ServiceDesk Lite group" in r.text
        row = audit_rows("login.failure", actor_username="bilal.it")[-1]
        assert row.detail["reason"] == "role_conflict" and row.detail["roles"] == ["admin", "agent"]
        # the refused sign-in refreshed the roles from AD, so the open session ends on its next request
        assert c.get("/agent", follow_redirects=False).status_code == 303
        assert any(e.detail["reason"] == "role_conflict" for e in audit_rows("session.revoked", actor_username="bilal.it"))
    finally:
        dc.group("bilal.it", "SDL-Admins", add=False)
        assert login(client_for("bilal.it"), "bilal.it").status_code == 303
