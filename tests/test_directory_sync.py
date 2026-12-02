"""V2-3 directory synchronisation against the SIMULATED AD (stand-in Samba DC over verified LDAPS).

Covers discovery before first sign-in, objectGUID identity, paging, nested groups, attribute updates,
disabled accounts, removed memberships, role conflicts, safety on failures and incomplete scans,
the large-removal guard, the advisory lock, the automatic schedule (internal app only) and the
Directory Synchronization pages. These are not tests against DC01.
"""
import threading
import uuid

import pytest
from ldap3 import MODIFY_REPLACE
from sqlalchemy import func, select, text, update

from app.auth import sync as dirsync
from app.auth.directory import DirectoryUnavailable, ServiceDirectory
from app.auth.sync_scheduler import SyncScheduler, should_schedule
from app.db import session_factory
from app.models import AccountHistory, AuditLog, DirectorySyncRun, Role, Ticket, User
from tests.conftest import audit_rows, client_for, csrf_from
from tests.test_ad_auth import BASE_DN, PASSWORD, DirectoryAdmin, configure_ad, db_user, login

pytestmark = [pytest.mark.needs_db, pytest.mark.needs_ad]
OU = f"OU=ServiceDesk,{BASE_DN}"


class Directory(DirectoryAdmin):
    """Adds accounts and groups to the stand-in DC, the way an AD administrator would."""

    def __init__(self):
        super().__init__()
        self.created: list[str] = []

    def add_user(self, name: str, groups=("SDL-Employees",), **attrs) -> str:
        dn = f"CN={name},{OU}"
        values = {"sAMAccountName": name, "userPrincipalName": f"{name}@cryptiq.internal",
                  "displayName": attrs.pop("display_name", name.replace(".", " ").title()),
                  "unicodePwd": f'"{PASSWORD}"'.encode("utf-16-le"), "userAccountControl": 512, **attrs}
        assert self.conn.add(dn, ["top", "person", "organizationalPerson", "user"], values), self.conn.result
        self.created.append(dn)
        for g in groups:
            self.group(name, g, add=True)
        return dn

    def add_group(self, name: str, members=()) -> str:
        dn = f"CN={name},{OU}"
        assert self.conn.add(dn, ["top", "group"], {"sAMAccountName": name}), self.conn.result
        self.created.append(dn)
        for m in members:
            self.group(m, name, add=True)
        return dn

    def set_attrs(self, user: str, **attrs):
        """None clears an attribute."""
        assert self.conn.modify(self.dn(user), {k: [(MODIFY_REPLACE, [] if v is None else [v])]
                                                for k, v in attrs.items()}), self.conn.result

    def cleanup(self):
        for dn in reversed(self.created):
            self.conn.delete(dn)
        self.conn.unbind()


@pytest.fixture
def ad(fresh_settings, database, seeded):
    return configure_ad(fresh_settings)


@pytest.fixture
def dc():
    d = Directory()
    yield d
    d.cleanup()


def sync(trigger="manual", **kw) -> dirsync.SyncOutcome:
    with session_factory()() as db:
        actor = db.scalar(select(User).where(User.username == "admin.it")) if trigger == "manual" else None
        outcome = dirsync.run_directory_sync(db, trigger=trigger, actor=actor, **kw)
        if outcome.run is not None:
            db.refresh(outcome.run)
            db.expunge(outcome.run)
        return outcome


def names(run: DirectorySyncRun, key: str) -> set[str]:
    return {row["username"] for row in (run.details.get(key) or [])}


def snapshot_users() -> list[tuple]:
    with session_factory()() as s:
        rows = s.scalars(select(User).where(User.source == "ad").order_by(User.username))
        return [(u.username, u.enabled, tuple(sorted(u.role_codes)), u.department, u.title, u.session_epoch) for u in rows]


@pytest.fixture
def synced(ad):
    """Baseline: one successful sync so later tests compare against a known state."""
    out = sync()
    assert out.status == "success", out.message
    return out


# --- discovery -----------------------------------------------------------------------------------
def test_discovers_users_before_first_sign_in(ad, dc):
    dc.add_user("new.starter", department="Treasury", title="Analyst", mail="new.starter@cryptiq.internal")
    out = sync()
    assert out.status == "success" and "new.starter" in names(out.run, "created")
    u = db_user("new.starter")
    assert u.source == "ad" and u.enabled and u.role_codes == {"employee"} and u.last_login_at is None
    assert (u.department, u.title, u.email, u.display_name) == ("Treasury", "Analyst", "new.starter@cryptiq.internal",
                                                                "New Starter")
    # the same rows on a second run: nothing new, nothing changed
    again = sync()
    assert again.run.created == 0 and "new.starter" not in names(again.run, "updated")
    # just-in-time sign-in still works and links to the SAME row (objectGUID)
    c = client_for("new.starter")
    assert login(c, "new.starter").status_code == 303 and c.get("/portal").status_code == 200
    after = db_user("new.starter")
    assert after.id == u.id and after.last_login_at is not None
    created = [r for r in (again.run.details.get("created") or [])]
    assert created == []


def test_all_three_groups_nested_members_and_disabled_accounts(synced):
    run = synced.run
    assert set(run.details["groups"]) == {"SDL-Employees", "SDL-Agents", "SDL-Admins"}
    for username, roles in (("ali.khan", {"employee"}), ("sara.ahmed", {"employee"}), ("bilal.it", {"agent"}),
                            ("nested.agent", {"agent"}), ("admin.it", {"admin"})):
        u = db_user(username)
        assert u is not None and u.enabled and u.role_codes == roles, username
    # nested.agent is only in IT-Network-Team, which is inside SDL-Agents (same rule as sign-in)
    assert run.details["groups"]["SDL-Agents"] >= 2
    # a disabled AD account in an SDL group is not created as a new user
    assert db_user("disabled.user") is None
    assert run.scanned >= 6


def test_paging_reads_every_page(ad, fresh_settings, dc):
    for i in range(3):
        dc.add_user(f"page.user{i}")
    fresh_settings(LDAP_PAGE_SIZE="2")
    out = sync()
    assert out.status == "success" and out.run.details["pages"] >= 5      # several pages per group
    assert {f"page.user{i}" for i in range(3)} <= {u for u, *_ in snapshot_users()}


SARA = {"displayName": "Sara Ahmed", "department": "HR", "title": None, "mail": "sara.ahmed@cryptiq.internal"}


def test_object_guid_is_the_stable_identity_and_attributes_follow_ad(synced, dc):
    before = db_user("sara.ahmed")
    dc.rename("sara.ahmed", "sara.malik")
    dc.set_attrs("sara.malik", department="Payroll", title="Payroll Officer", mail="sara.malik@cryptiq.internal",
                 displayName="Sara Malik")
    try:
        out = sync()
        assert out.status == "success" and "sara.malik" in names(out.run, "updated")
        after = db_user("sara.malik")
        assert after.id == before.id and after.ad_object_guid == before.ad_object_guid and db_user("sara.ahmed") is None
        assert (after.display_name, after.department, after.title, after.email) == (
            "Sara Malik", "Payroll", "Payroll Officer", "sara.malik@cryptiq.internal")
        with session_factory()() as s:
            rows = list(s.scalars(select(AccountHistory).where(AccountHistory.user_id == after.id,
                                                               AccountHistory.source == "ad_sync",
                                                               AccountHistory.request_id == f"dirsync-{out.run.id.hex[:20]}")))
        assert {"username", "department", "title", "email", "display_name"} <= {r.field for r in rows}
    finally:
        dc.rename("sara.malik", "sara.ahmed")
        dc.set_attrs("sara.ahmed", **SARA)       # as created by scripts/dev/samba_test_dc.sh
        sync()


# --- removals ----------------------------------------------------------------------------------------
def test_disabled_account_is_disabled_and_history_is_kept(synced, dc):
    ali = db_user("ali.khan")
    with session_factory()() as s:
        tickets_before = s.scalar(select(func.count()).select_from(Ticket).where(Ticket.requester_id == ali.id))
    c = client_for("ali.khan")
    assert login(c, "ali.khan").status_code == 303
    dc.set_enabled("ali.khan", False)
    try:
        out = sync()
        assert out.status == "success" and "ali.khan" in names(out.run, "disabled")
        assert "ali.khan" not in names(out.run, "updated")          # listed once, as disabled
        after = db_user("ali.khan")
        assert after.id == ali.id and not after.enabled and after.session_epoch > ali.session_epoch
        assert c.get("/portal", follow_redirects=False).status_code == 303          # session ended
        with session_factory()() as s:   # nothing is deleted: tickets still point at the same user row
            assert s.scalar(select(func.count()).select_from(Ticket).where(Ticket.requester_id == ali.id)) == tickets_before
    finally:
        dc.set_enabled("ali.khan", True)
        out = sync()
        assert db_user("ali.khan").enabled and db_user("ali.khan").role_codes == {"employee"}


def test_removed_group_membership_removes_the_role_only(synced, dc):
    dc.group("bilal.it", "SDL-Agents", add=False)
    try:
        out = sync()
        assert "bilal.it" in names(out.run, "roles_removed")
        row = next(r for r in out.run.details["roles_removed"] if r["username"] == "bilal.it")
        assert row["reason"] == "no longer in an SDL group" and "open_assigned" in row
        u = db_user("bilal.it")
        assert u.role_codes == set() and u.enabled          # the AD account itself is fine
        r = login(client_for("bilal.it"), "bilal.it")
        assert r.status_code == 401                         # no application role -> no access
    finally:
        dc.group("bilal.it", "SDL-Agents", add=True)
        sync()
        assert db_user("bilal.it").role_codes == {"agent"}


def test_deleted_account_is_disabled_only_when_ad_confirms_it(synced, dc):
    dc.add_user("leaver.one")
    sync()
    assert db_user("leaver.one").enabled
    dc.conn.delete(dc.created.pop())                     # deleted in AD
    out = sync()
    assert "leaver.one" in names(out.run, "disabled")
    row = next(r for r in out.run.details["disabled"] if r["username"] == "leaver.one")
    assert row["reason"] == "not found in AD"
    assert not db_user("leaver.one").enabled


def test_conflicting_sdl_memberships_are_reported_and_refused(synced, dc):
    c = client_for("bilal.it")
    assert login(c, "bilal.it").status_code == 303 and c.get("/agent").status_code == 200
    dc.group("bilal.it", "SDL-Admins", add=True)
    try:
        out = sync()
        assert out.run.conflicts >= 1 and "bilal.it" in names(out.run, "conflicts")
        assert c.get("/agent", follow_redirects=False).status_code in (303, 403)   # open session ends
        assert login(client_for("bilal.it"), "bilal.it").status_code == 403        # refused until AD is fixed
    finally:
        dc.group("bilal.it", "SDL-Admins", add=False)
        out = sync()
        assert out.run.conflicts == 0 and db_user("bilal.it").role_codes == {"agent"}


# --- safety ----------------------------------------------------------------------------------------
def test_unreachable_directory_changes_nothing(synced, fresh_settings):
    before = snapshot_users()
    fresh_settings(LDAP_PORT="6399", LDAP_TIMEOUT="2")
    out = sync()
    assert out.status == "failed" and out.run.error_category == "unreachable" and snapshot_users() == before
    assert audit_rows("directory.sync", outcome="failure")[-1].detail["status"] == "failed"
    admin = client_for("admin.it")
    configure_ad(fresh_settings)                         # the directory is back for the admin's sign-in
    assert login(admin, "admin.it").status_code == 303
    page = admin.get(f"/admin/directory-sync/runs/{out.run.id}").text
    assert "nothing was changed" in page and "No user, role or account history was changed" in page
    assert "Newly discovered users" not in page


def test_bad_certificate_changes_nothing(synced, fresh_settings):
    before = snapshot_users()
    fresh_settings(LDAP_TLS_SERVER_NAME="wrong.cryptiq.internal")
    out = sync()
    assert out.status == "failed" and out.run.error_category in ("tls_error", "tls_required") and snapshot_users() == before


def test_interrupted_scan_changes_nothing(synced, dc, monkeypatch):
    """A page fails half-way through: users removed in AD meanwhile are NOT disabled, nobody is created."""
    dc.add_user("half.scan")
    dc.set_enabled("ali.khan", False)
    original, calls = ServiceDirectory.member_entries, {"n": 0}

    def flaky(self, group_dn, page_size):
        calls["n"] += 1
        if calls["n"] == 2:                             # the second group breaks after its first entry
            for i, item in enumerate(original(self, group_dn, page_size)):
                if i == 1:
                    raise DirectoryUnavailable("search_error", "connection reset during page 2")
                yield item
        else:
            yield from original(self, group_dn, page_size)

    monkeypatch.setattr(ServiceDirectory, "member_entries", flaky)
    before = snapshot_users()
    try:
        out = sync()
        assert out.status == "failed" and out.run.error_category == "search_error"
        assert snapshot_users() == before and db_user("half.scan") is None and db_user("ali.khan").enabled
    finally:
        monkeypatch.undo()
        dc.set_enabled("ali.khan", True)


def test_missing_group_fails_without_disabling(synced):
    before = snapshot_users()
    with session_factory()() as s:
        s.execute(update(Role).where(Role.code == "employee").values(ad_group_name="SDL-Employees-Missing"))
        s.commit()
    try:
        out = sync()
        assert out.status == "failed" and out.run.error_category == "group_not_found" and snapshot_users() == before
    finally:
        with session_factory()() as s:
            s.execute(update(Role).where(Role.code == "employee").values(ad_group_name="SDL-Employees"))
            s.commit()


def test_guard_blocks_and_confirmation_applies(synced, dc, monkeypatch):
    dc.add_group("SDL-Employees-Empty")
    monkeypatch.setattr(dirsync, "GUARD_MIN_USERS", 1)
    monkeypatch.setattr(dirsync, "GUARD_SHARE", 0.1)
    before = snapshot_users()
    with session_factory()() as s:
        s.execute(update(Role).where(Role.code == "employee").values(ad_group_name="SDL-Employees-Empty"))
        s.commit()
    try:
        out = sync()
        assert out.status == "blocked" and snapshot_users() == before
        assert out.run.details["guard"]["losing_access"] >= 2
        confirmed = sync(allow_large_removal=True)
        assert confirmed.status == "success" and confirmed.run.details.get("large_removal_confirmed")
        assert db_user("ali.khan").role_codes == set()
    finally:
        with session_factory()() as s:
            s.execute(update(Role).where(Role.code == "employee").values(ad_group_name="SDL-Employees"))
            s.commit()
        sync(allow_large_removal=True)
        assert db_user("ali.khan").role_codes == {"employee"}


# --- one run at a time; automatic sync on the internal app only ------------------------------------------
def test_only_one_sync_runs_at_a_time(synced):
    holder = session_factory()()
    holder.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": dirsync.LOCK_KEY})   # another worker is syncing
    try:
        with session_factory()() as s:
            assert dirsync.is_running(s)
        assert sync().status == "already_running"
        assert sync(trigger="automatic").status == "already_running"
    finally:
        holder.rollback()
        holder.close()
    with session_factory()() as s:
        assert not dirsync.is_running(s)


def test_concurrent_runs_from_two_workers(synced):
    results, barrier = [], threading.Barrier(2)

    def worker():
        barrier.wait()
        results.append(sync().status)

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert sorted(results) in (["already_running", "success"], ["success", "success"])
    # (two successes only if the first finished before the second asked for the lock; never overlapping)


def test_automatic_run_respects_the_interval(synced, monkeypatch):
    from datetime import timedelta

    with session_factory()() as s:
        s.execute(text("UPDATE app_settings SET value = 'true' WHERE key = 'directory_sync.auto_enabled'"))
        s.execute(text("UPDATE app_settings SET value = '15' WHERE key = 'directory_sync.interval_minutes'"))
        s.commit()
        last = dirsync.last_run(s)
        assert dirsync.next_due(s) == last.started_at + timedelta(minutes=15)
    scheduler = SyncScheduler(check_seconds=60)
    assert scheduler.tick() == "not_due"                   # the baseline sync just ran
    assert sync(trigger="automatic").status == "not_due"   # re-checked inside the lock as well
    with session_factory()() as s:
        count = s.scalar(select(func.count()).select_from(DirectorySyncRun))
    # once due, a tick runs exactly one automatic sync
    monkeypatch.setattr("app.auth.sync_scheduler.next_due", lambda db: dirsync.utcnow() - timedelta(minutes=1))
    monkeypatch.setattr(dirsync, "next_due", lambda db: dirsync.utcnow() - timedelta(minutes=1))
    assert scheduler.tick() == "success"
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(DirectorySyncRun)) == count + 1
        assert dirsync.last_run(s).trigger == "automatic"
    monkeypatch.undo()
    with session_factory()() as s:
        s.execute(text("UPDATE app_settings SET value = 'false' WHERE key = 'directory_sync.auto_enabled'"))
        s.commit()
    try:
        assert scheduler.tick() == "disabled"
        with session_factory()() as s:
            assert dirsync.next_due(s) is None
    finally:
        with session_factory()() as s:
            s.execute(text("UPDATE app_settings SET value = 'true' WHERE key = 'directory_sync.auto_enabled'"))
            s.commit()


def test_automatic_run_when_due(ad, monkeypatch):
    monkeypatch.setattr(dirsync, "next_due", lambda db: dirsync.utcnow())
    out = sync(trigger="automatic")
    assert out.status == "success" and out.run.trigger == "automatic" and out.run.actor_id is None
    row = audit_rows("directory.sync", actor_username="system:directory-sync")[-1]
    assert row.detail["trigger"] == "automatic" and row.target_id == str(out.run.id)


def test_scheduler_runs_only_on_the_internal_app(ad, fresh_settings):
    from fastapi.testclient import TestClient
    from tests.conftest import get_app

    fresh_settings(DIRECTORY_SYNC_SCHEDULER="on", DIRECTORY_SYNC_CHECK_SECONDS="3600")
    assert should_schedule("internal") and not should_schedule("employee")
    with TestClient(get_app("employee")) as c:
        assert c.app.state.sync_scheduler is None
    with TestClient(get_app("internal")) as c:
        assert isinstance(c.app.state.sync_scheduler, SyncScheduler)
        assert c.app.state.sync_scheduler._thread.is_alive()
    fresh_settings(DIRECTORY_SYNC_SCHEDULER="off")
    assert not should_schedule("internal")
    fresh_settings(DIRECTORY_SYNC_SCHEDULER="on", LDAP_BIND_USER=None, LDAP_BIND_PASSWORD=None)
    assert not should_schedule("internal")              # no service account, nothing to schedule


# --- the admin page ----------------------------------------------------------------------------------
def test_directory_synchronization_page_and_sync_now(ad, dc):
    admin = client_for("admin.it")
    assert login(admin, "admin.it").status_code == 303
    dashboard = admin.get("/admin").text
    assert "/admin/directory-sync/run" not in dashboard and "Sync from AD" not in dashboard   # moved off the dashboard
    assert 'href="/admin/directory-sync"' in dashboard
    page = admin.get("/admin/directory-sync").text
    for text_ in ("Directory synchronization", "Last successful synchronization", "Run history", "Sync Now",
                  "Next automatic run", "SDL-Agents"):
        assert text_ in page
    dc.add_user("page.discovered", department="Audit")
    r = admin.post("/admin/directory-sync/run", data={"csrf_token": csrf_from(admin, "/admin/directory-sync")},
                   follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/admin/directory-sync/runs/")
    run_page = admin.get(r.headers["location"]).text
    assert "Newly discovered users" in run_page and "page.discovered" in run_page and "success" in run_page
    assert "page.discovered" in admin.get("/admin/users", params={"q": "page.discovered"}).text
    assert admin.get("/admin/directory-sync/runs/not-a-uuid").status_code == 404
    assert admin.get(f"/admin/directory-sync/runs/{uuid.uuid4()}").status_code == 404


def test_sync_settings_are_validated_and_audited(ad):
    admin = client_for("admin.it")
    assert login(admin, "admin.it").status_code == 303
    token = csrf_from(admin, "/admin/directory-sync")
    for bad in ("4", "1441", "ten"):
        r = admin.post("/admin/directory-sync/settings", data={"csrf_token": token, "auto_enabled": "on",
                                                               "interval_minutes": bad})
        assert "minutes" in r.text
    r = admin.post("/admin/directory-sync/settings", data={"csrf_token": token, "auto_enabled": "on",
                                                           "interval_minutes": "30"})
    assert "Synchronization settings saved" in r.text
    try:
        with session_factory()() as s:
            assert dirsync.get_sync_settings(s).interval_minutes == 30
        assert audit_rows("admin.directory_sync_settings")[-1].detail["changes"]["directory_sync.interval_minutes"] == [15, 30]
    finally:
        admin.post("/admin/directory-sync/settings", data={"csrf_token": token, "auto_enabled": "on",
                                                           "interval_minutes": "15"})


def test_agents_and_employees_cannot_reach_sync(ad):
    agent, employee = client_for("bilal.it"), client_for("ali.khan")
    assert login(agent, "bilal.it").status_code == 303 and login(employee, "ali.khan").status_code == 303
    token = csrf_from(agent, "/agent")
    assert agent.get("/admin/directory-sync").status_code == 403
    assert agent.post("/admin/directory-sync/run", data={"csrf_token": token}).status_code == 403
    assert employee.get("/admin/directory-sync").status_code == 404           # not mounted on the employee app
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(AuditLog).where(
            AuditLog.event_type == "directory.sync", AuditLog.actor_username == "bilal.it")) == 0
