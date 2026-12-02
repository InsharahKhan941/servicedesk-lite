import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, text

from app.db import Base
from app.dbsetup import psql_script
from tests.conftest import ROOT, run_migrations

pytestmark = pytest.mark.needs_db

EXPECTED_TABLES = {
    "users", "roles", "user_roles", "teams", "team_members", "categories", "sla_policies", "tickets",
    "ticket_comments", "ticket_attachments", "ticket_history", "account_history", "audit_logs", "notifications",
    "directory_sync_runs", "app_settings", "change_details", "team_approvers", "approval_rounds",
    "approval_decisions", "alembic_version",
}


def test_upgrade_creates_full_schema(migrator_engine):
    tables = set(inspect(migrator_engine).get_table_names(schema="sdl"))
    assert tables == EXPECTED_TABLES
    with migrator_engine.connect() as conn:
        assert conn.execute(text("SELECT version_num FROM sdl.alembic_version")).scalar() == "0005"
        for seq in ("ticket_number_seq", "req_number_seq", "chg_number_seq"):
            assert conn.execute(text(f"SELECT to_regclass('sdl.{seq}')")).scalar() is not None


def test_models_match_migrations(migrator_engine):
    from migrations.filters import COMPARE_OPTIONS

    with migrator_engine.connect() as conn:
        conn.execute(text("SET search_path TO pg_catalog, public"))
        ctx = MigrationContext.configure(conn, opts=COMPARE_OPTIONS)
        diff = compare_metadata(ctx, Base.metadata)
    assert diff == [], f"models and migrations differ - create a new migration: {diff}"


def test_reference_data(db):
    rows = db.execute(text("SELECT code, ad_group_name FROM roles ORDER BY code")).all()
    assert rows == [("admin", "SDL-Admins"), ("agent", "SDL-Agents"), ("employee", "SDL-Employees")]
    assert db.execute(text("SELECT count(*) FROM sla_policies")).scalar() == 4
    baseline = ("Hardware", "Software", "Network / VPN", "Account & Access", "Email", "Printer", "Other")
    assert db.execute(text("SELECT count(*) FROM categories WHERE default_team_id IS NOT NULL AND kind = 'incident' "
                           "AND name = ANY(:n)"), {"n": list(baseline)}).scalar() == 7
    assert db.execute(text("SELECT count(*) FROM categories WHERE kind = 'request'")).scalar() >= 5


def test_rerunning_migrations_is_non_destructive(migrator_engine, db):
    db.execute(text("UPDATE roles SET ad_group_name = 'SDL-Admins-Custom' WHERE code = 'admin'"))
    db.execute(text("INSERT INTO teams (name) VALUES ('Kept Team')"))
    db.commit()
    run_migrations()
    assert db.execute(text("SELECT ad_group_name FROM roles WHERE code='admin'")).scalar() == "SDL-Admins-Custom"
    assert db.execute(text("SELECT count(*) FROM teams WHERE name='Kept Team'")).scalar() == 1
    db.execute(text("UPDATE roles SET ad_group_name = 'SDL-Admins' WHERE code = 'admin'"))
    db.commit()


def test_baseline_cannot_be_downgraded():
    import importlib.util

    path = ROOT / "migrations" / "versions" / "0001_baseline_schema.py"
    spec = importlib.util.spec_from_file_location("baseline", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with pytest.raises(RuntimeError, match="cannot be downgraded"):
        module.downgrade("sdl", "sdl_app")


def test_committed_roles_script_is_current():
    assert (ROOT / "deploy" / "db_roles.sql").read_text() == psql_script(), \
        "deploy/db_roles.sql is stale: run `python -m app.dbsetup > deploy/db_roles.sql`"


import contextlib  # noqa: E402


@contextlib.contextmanager
def scratch_database(suffix: str):
    """A separate throwaway database with the test roles, for upgrade tests from older revisions."""
    import os

    from alembic.config import Config
    from sqlalchemy import create_engine
    from sqlalchemy.engine import make_url
    from sqlalchemy.pool import NullPool

    from app.dbsetup import role_statements
    from tests.conftest import APP_ROLE, MIGRATOR, RUN, _connect_args, admin_engine

    name = f"sdl_test_{suffix}_{RUN}"
    with admin_engine().connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        conn.execute(text(f'CREATE DATABASE "{name}"'))
    engines = []
    try:
        with admin_engine(name).connect() as conn:
            for stmt in role_statements(database=name, migrator=MIGRATOR, app=APP_ROLE):
                conn.execute(text(stmt))
        mig_url = make_url(os.environ["MIGRATION_DATABASE_URL"]).set(database=name).render_as_string(hide_password=False)
        app_url = make_url(os.environ["DATABASE_URL"]).set(database=name).render_as_string(hide_password=False)
        cfg = Config(str(ROOT / "alembic.ini"))
        cfg.set_main_option("script_location", str(ROOT / "migrations"))
        cfg.attributes["url"] = mig_url
        cfg.attributes["skip_logging_config"] = True

        def engine(as_app: bool = False):
            e = create_engine(app_url if as_app else mig_url, poolclass=NullPool, connect_args=_connect_args())
            engines.append(e)
            return e

        yield cfg, engine
    finally:
        for e in engines:
            e.dispose()
        with admin_engine().connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))


def test_0002_upgrade_keeps_existing_memberships_active():
    """A database at 0001 with a member is upgraded to 0002: the member stays (active), nothing is lost."""
    from alembic import command

    with scratch_database("up2") as (cfg, engine):
        command.upgrade(cfg, "0001")
        mig = engine()
        with mig.begin() as conn:
            uid = conn.execute(text("INSERT INTO sdl.users (ad_object_guid, username, display_name, source) "
                                    "VALUES (gen_random_uuid(), 'up.test', 'Up Test', 'dev') RETURNING id")).scalar()
            conn.execute(text("INSERT INTO sdl.team_members (team_id, user_id) "
                              "SELECT id, :u FROM sdl.teams WHERE name = 'Service Desk'"), {"u": uid})
        command.upgrade(cfg, "0002")
        with mig.connect() as conn:
            assert conn.execute(text("SELECT version_num FROM sdl.alembic_version")).scalar() == "0002"
            row = conn.execute(text("SELECT is_active, removed_at, removed_by_id FROM sdl.team_members "
                                    "WHERE user_id = :u"), {"u": uid}).one()
            assert tuple(row) == (True, None, None)


SNAPSHOT_SQL = {
    "tickets": "SELECT number, type, title, description, category_id, impact, urgency, priority, status, requester_id, "
               "assignment_group_id, assigned_to_id, response_due_at, resolution_due_at, resolution_code, version, "
               "created_at FROM sdl.tickets ORDER BY number",
    "comments": "SELECT ticket_id, author_id, visibility, body, created_at FROM sdl.ticket_comments ORDER BY created_at, body",
    "attachments": "SELECT ticket_id, blob_name, original_filename, content_type, size_bytes, sha256, status, "
                   "uploaded_by_id FROM sdl.ticket_attachments ORDER BY blob_name",
    "history": "SELECT ticket_id, actor_id, action, field, old_value, new_value FROM sdl.ticket_history ORDER BY created_at, action",
    "users": "SELECT id, ad_object_guid, username, display_name, enabled FROM sdl.users ORDER BY username",
    "members": "SELECT team_id, user_id, is_active FROM sdl.team_members ORDER BY team_id, user_id",
    "categories": "SELECT id, name, default_team_id, is_active FROM sdl.categories ORDER BY name",
}


def test_0003_preserves_a_populated_0002_database():
    """V2-2: a 0002 database holding users, tickets (incl. a legacy INC-numbered service request), comments,
    attachments, history and memberships upgrades to 0003 without changing any existing record."""
    from alembic import command

    with scratch_database("up3") as (cfg, engine):
        command.upgrade(cfg, "0002")
        mig = engine()
        with mig.begin() as conn:
            def user(name, guid):
                return conn.execute(text("INSERT INTO sdl.users (ad_object_guid, username, display_name, source) "
                                         "VALUES (CAST(:g AS uuid), :u, :d, 'ad') RETURNING id"),
                                    {"g": guid, "u": name, "d": name.title()}).scalar()

            ali = user("ali.khan", "11111111-1111-1111-1111-111111111111")
            bilal = user("bilal.it", "22222222-2222-2222-2222-222222222222")
            team = conn.execute(text("SELECT id FROM sdl.teams WHERE name = 'Network Operations'")).scalar()
            cat = conn.execute(text("SELECT id FROM sdl.categories WHERE name = 'Network / VPN'")).scalar()
            other = conn.execute(text("SELECT id FROM sdl.categories WHERE name = 'Other'")).scalar()
            conn.execute(text("INSERT INTO sdl.team_members (team_id, user_id) VALUES (:t, :u)"), {"t": team, "u": bilal})
            tickets = {}
            for number, type_, impact, urgency, prio, status, category, assignee in (
                    ("INC000005", "incident", 2, 1, 2, "in_progress", cat, bilal),
                    ("INC000007", "request", 3, 3, 4, "new", other, None),      # legacy INC-numbered request
                    ("INC000012", "incident", 1, 1, 1, "closed", cat, bilal)):
                tickets[number] = conn.execute(text(
                    "INSERT INTO sdl.tickets (number, type, title, description, category_id, impact, urgency, priority,"
                    " status, requester_id, assignment_group_id, assigned_to_id) VALUES (:n, :ty, :ti, 'd', :c, :i, :u, :p,"
                    " :s, :r, :g, :a) RETURNING id"), {"n": number, "ty": type_, "ti": f"Title {number}", "c": category,
                                                       "i": impact, "u": urgency, "p": prio, "s": status, "r": ali,
                                                       "g": team if assignee else None, "a": assignee}).scalar()
            t5 = tickets["INC000005"]
            conn.execute(text("INSERT INTO sdl.ticket_comments (ticket_id, author_id, visibility, body) VALUES "
                              "(:t, :a, 'public', 'Public reply'), (:t, :b, 'internal', 'Internal note')"),
                         {"t": t5, "a": ali, "b": bilal})
            conn.execute(text("INSERT INTO sdl.ticket_attachments (ticket_id, blob_name, original_filename, content_type,"
                              " size_bytes, sha256, status, uploaded_by_id) VALUES (:t, 'tickets/INC000005/x/err.png',"
                              " 'err.png', 'image/png', 1234, :h, 'active', :u)"), {"t": t5, "h": "a" * 64, "u": ali})
            conn.execute(text("INSERT INTO sdl.ticket_history (ticket_id, actor_id, action, field, old_value, new_value)"
                              " VALUES (:t, :b, 'status', 'status', 'new', 'in_progress')"), {"t": t5, "b": bilal})
            conn.execute(text("SELECT setval('sdl.ticket_number_seq', 9)"))  # deliberately BELOW the highest number
            before = {k: [tuple(r) for r in conn.execute(text(q))] for k, q in SNAPSHOT_SQL.items()}

        command.upgrade(cfg, "0003")
        with mig.connect() as conn:
            assert conn.execute(text("SELECT version_num FROM sdl.alembic_version")).scalar() == "0003"
            after = {k: [tuple(r) for r in conn.execute(text(q))] for k, q in SNAPSHOT_SQL.items()}
            old_ids = {r[0] for r in before["categories"]}
            after["categories"] = [r for r in after["categories"] if r[0] in old_ids]  # new request types added
            for key in before:
                assert after[key] == before[key], f"{key} changed during the upgrade"
            new_cols = conn.execute(text("SELECT number, created_by_id = requester_id, contact_channel, required_by "
                                         "FROM sdl.tickets ORDER BY number")).all()
            assert [tuple(r) for r in new_cols] == [("INC000005", True, "portal", None), ("INC000007", True, "portal", None),
                                                     ("INC000012", True, "portal", None)]
            assert conn.execute(text("SELECT count(*) FROM sdl.categories WHERE kind = 'incident'")).scalar() == 7
            assert sorted(conn.execute(text("SELECT name FROM sdl.categories WHERE kind = 'request'")).scalars()) == \
                ["Application access", "Equipment", "Other", "Shared folder", "Software license"]
        with mig.connect() as conn, pytest.raises(Exception, match="append-only"):  # protection still in force
            conn.execute(text("UPDATE sdl.ticket_history SET new_value = 'x'"))
        with engine(as_app=True).connect() as conn:  # the runtime role can draw every number
            nums = [conn.execute(text(f"SELECT nextval('sdl.{q}')")).scalar()
                    for q in ("ticket_number_seq", "req_number_seq", "chg_number_seq")]
            assert nums == [13, 1, 1]  # INC continues above INC000012 even though the sequence was behind


SNAPSHOT_0004 = {
    **SNAPSHOT_SQL,
    "users": "SELECT id, ad_object_guid, username, upn, display_name, email, department, title, enabled, source, "
             "session_epoch, last_login_at, last_synced_at FROM sdl.users ORDER BY username",
    "user_roles": "SELECT user_id, role_id, source FROM sdl.user_roles ORDER BY user_id, role_id",
    "account_history": "SELECT user_id, actor_id, source, field, old_value, new_value FROM sdl.account_history "
                       "ORDER BY created_at, field",
    "audit": "SELECT event_type, outcome, actor_username, detail::text FROM sdl.audit_logs ORDER BY occurred_at, event_type",
    "tickets_v2": "SELECT number, created_by_id, contact_channel, required_by, first_response_at FROM sdl.tickets "
                  "ORDER BY number",
    "categories": "SELECT id, kind, name, default_team_id, is_active FROM sdl.categories ORDER BY kind, name",
}


def test_0004_preserves_a_populated_0003_database():
    """V2-3: a 0003 database with AD users and their roles, account history, audit rows, tickets (INC and REQ),
    comments, attachments, history and memberships upgrades to 0004 without changing any existing record."""
    from alembic import command

    with scratch_database("up4") as (cfg, engine):
        command.upgrade(cfg, "0003")
        mig = engine()
        with mig.begin() as conn:
            def user(name, guid, role):
                uid = conn.execute(text(
                    "INSERT INTO sdl.users (ad_object_guid, username, upn, display_name, email, department, title, "
                    "source, last_login_at, last_synced_at) VALUES (CAST(:g AS uuid), :u, :m, :d, "
                    ":m, 'Finance', 'Clerk', 'ad', now() - interval '2 days', now() - interval '1 day') "
                    "RETURNING id"), {"g": guid, "u": name, "m": f"{name}@cryptiq.internal", "d": name.title()}).scalar()
                conn.execute(text("INSERT INTO sdl.user_roles (user_id, role_id) SELECT :u, id FROM sdl.roles WHERE code = :r"),
                             {"u": uid, "r": role})
                conn.execute(text("INSERT INTO sdl.account_history (user_id, source, field, new_value) "
                                  "VALUES (:u, 'ad_login', 'account', 'linked')"), {"u": uid})
                return uid

            ali = user("ali.khan", "11111111-1111-1111-1111-111111111111", "employee")
            bilal = user("bilal.it", "22222222-2222-2222-2222-222222222222", "agent")
            user("admin.it", "33333333-3333-3333-3333-333333333333", "admin")
            team = conn.execute(text("SELECT id FROM sdl.teams WHERE name = 'Service Desk'")).scalar()
            conn.execute(text("INSERT INTO sdl.team_members (team_id, user_id) VALUES (:t, :u)"), {"t": team, "u": bilal})
            inc_cat = conn.execute(text("SELECT id FROM sdl.categories WHERE kind = 'incident' AND name = 'Hardware'")).scalar()
            req_cat = conn.execute(text("SELECT id FROM sdl.categories WHERE kind = 'request' AND name = 'Equipment'")).scalar()
            for number, type_, cat, channel, creator in (("INC000020", "incident", inc_cat, "portal", ali),
                                                         ("REQ000003", "request", req_cat, "telephone", bilal)):
                t = conn.execute(text(
                    "INSERT INTO sdl.tickets (number, type, title, description, category_id, priority, status, "
                    "requester_id, created_by_id, contact_channel, assignment_group_id, assigned_to_id, "
                    "first_response_at) VALUES (:n, :ty, 't', 'd', :c, 3, 'assigned', :r, :cb, :ch, :g, :a, now()) "
                    "RETURNING id"), {"n": number, "ty": type_, "c": cat, "r": ali, "cb": creator, "ch": channel,
                                      "g": team, "a": bilal}).scalar()
                conn.execute(text("INSERT INTO sdl.ticket_comments (ticket_id, author_id, visibility, body) VALUES "
                                  "(:t, :b, 'public', 'Reply'), (:t, :b, 'internal', 'Note')"), {"t": t, "b": bilal})
                conn.execute(text("INSERT INTO sdl.ticket_attachments (ticket_id, blob_name, original_filename, "
                                  "content_type, size_bytes, sha256, status, uploaded_by_id) VALUES (:t, :bn, 'a.pdf', "
                                  "'application/pdf', 10, :h, 'active', :u)"),
                             {"t": t, "bn": f"tickets/{number}/a.pdf", "h": "b" * 64, "u": ali})
                conn.execute(text("INSERT INTO sdl.ticket_history (ticket_id, actor_id, action) VALUES (:t, :a, 'created')"),
                             {"t": t, "a": creator})
            conn.execute(text("INSERT INTO sdl.audit_logs (event_type, outcome, actor_username, detail) VALUES "
                              "('directory.sync', 'success', 'admin.it', '{\"checked\": 3}')"))
            before = {k: [tuple(r) for r in conn.execute(text(q))] for k, q in SNAPSHOT_0004.items()}

        command.upgrade(cfg, "0004")
        with mig.connect() as conn:
            assert conn.execute(text("SELECT version_num FROM sdl.alembic_version")).scalar() == "0004"
            after = {k: [tuple(r) for r in conn.execute(text(q))] for k, q in SNAPSHOT_0004.items()}
            for key in before:
                assert after[key] == before[key], f"{key} changed during the upgrade"
            settings = dict(conn.execute(text("SELECT key, value FROM sdl.app_settings")).all())
            assert settings == {"directory_sync.auto_enabled": True, "directory_sync.interval_minutes": 15}
            assert conn.execute(text("SELECT count(*) FROM sdl.directory_sync_runs")).scalar() == 0
        with engine(as_app=True).connect() as conn:   # runtime role: insert runs, never rewrite them
            conn.execute(text("INSERT INTO sdl.directory_sync_runs (trigger, status, started_at, finished_at, scanned) "
                              "VALUES ('automatic', 'success', now(), now(), 3)"))
            conn.execute(text("UPDATE sdl.app_settings SET value = '30' WHERE key = 'directory_sync.interval_minutes'"))
            conn.commit()
            for sql in ("UPDATE sdl.directory_sync_runs SET scanned = 0", "DELETE FROM sdl.directory_sync_runs",
                        "DELETE FROM sdl.app_settings"):
                with pytest.raises(Exception, match="permission denied"):
                    conn.execute(text(sql))
                conn.rollback()
        with mig.connect() as conn, pytest.raises(Exception, match="append-only"):  # even the owner
            conn.execute(text("DELETE FROM sdl.directory_sync_runs"))


FULL_PATH_TABLES = ("users", "roles", "user_roles", "teams", "team_members", "categories", "sla_policies", "tickets",
                    "ticket_comments", "ticket_attachments", "ticket_history", "account_history", "audit_logs",
                    "notifications")


def test_full_upgrade_path_0002_to_head_preserves_every_record():
    """V2-4: a populated 0002 database (V1 production shape: AD users with roles, team memberships, tickets with
    SLA targets, first responses and resolutions, comments, work notes, attachments, ticket and account history,
    audit records, notifications) goes through 0003, 0004 and 0005. Every pre-existing column of every pre-existing
    row is unchanged; only new columns and new reference rows are added."""
    from alembic import command

    with scratch_database("upall") as (cfg, engine):
        command.upgrade(cfg, "0002")
        mig = engine()
        with mig.begin() as conn:
            def user(name, role, source="ad"):
                uid = conn.execute(text(
                    "INSERT INTO sdl.users (ad_object_guid, username, upn, display_name, email, department, source, "
                    "last_login_at) VALUES (gen_random_uuid(), :u, :m, :d, :m, 'Finance', :s, now()) RETURNING id"),
                    {"u": name, "m": f"{name}@cryptiq.internal", "d": name.title(), "s": source}).scalar()
                conn.execute(text("INSERT INTO sdl.user_roles (user_id, role_id) SELECT :u, id FROM sdl.roles WHERE code = :r"),
                             {"u": uid, "r": role})
                conn.execute(text("INSERT INTO sdl.account_history (user_id, source, field, new_value) "
                                  "VALUES (:u, 'ad_login', 'account', 'linked')"), {"u": uid})
                return uid

            ali, sara = user("ali.khan", "employee"), user("sara.ahmed", "employee")
            bilal, admin = user("bilal.it", "agent"), user("admin.it", "admin")
            team = conn.execute(text("SELECT id FROM sdl.teams WHERE name = 'Service Desk'")).scalar()
            conn.execute(text("INSERT INTO sdl.team_members (team_id, user_id) VALUES (:t, :u)"), {"t": team, "u": bilal})
            p2 = conn.execute(text("SELECT id FROM sdl.sla_policies WHERE priority = 2")).scalar()
            for i, (requester, status, cat) in enumerate(((ali, "resolved", "Hardware"), (sara, "closed", "Email"),
                                                          (ali, "in_progress", "Software"), (sara, "new", "Other"))):
                t = conn.execute(text(
                    "INSERT INTO sdl.tickets (number, type, title, description, category_id, impact, urgency, priority,"
                    " status, requester_id, assignment_group_id, assigned_to_id, sla_policy_id, response_due_at,"
                    " resolution_due_at, first_response_at, resolved_at, resolution_code, resolution_notes, reopen_count)"
                    " VALUES (:n, :ty, :ti, 'desc', (SELECT id FROM sdl.categories WHERE name = :c), 2, 1, 2, CAST(:s AS varchar), :r,"
                    " :g, :a, :p, now() + interval '30 min', now() + interval '8 hours', now() + interval '10 min',"
                    " CASE WHEN :done THEN now() + interval '2 hours' END,"
                    " CASE WHEN :done THEN 'Solved (permanently)' END,"
                    " CASE WHEN :done THEN 'Fixed' END, :ro) RETURNING id"),
                    {"n": f"INC{i + 1:06d}", "ty": "request" if cat == "Software" else "incident", "ti": f"V1 ticket {i}",
                     "c": cat, "s": status, "r": requester, "g": team if status != "new" else None,
                     "a": bilal if status != "new" else None, "p": p2, "ro": i % 2,
                     "done": status in ("resolved", "closed")}).scalar()
                conn.execute(text("INSERT INTO sdl.ticket_comments (ticket_id, author_id, visibility, body) VALUES "
                                  "(:t, :r, 'public', 'Please help'), (:t, :b, 'internal', 'Checked the logs')"),
                             {"t": t, "r": requester, "b": bilal})
                conn.execute(text("INSERT INTO sdl.ticket_attachments (ticket_id, blob_name, original_filename, "
                                  "content_type, size_bytes, sha256, status, uploaded_by_id) VALUES (:t, :bn, 'shot.png', "
                                  "'image/png', 2048, :h, 'active', :r)"),
                             {"t": t, "bn": f"tickets/INC{i + 1:06d}/{i}/shot.png", "h": f"{i}" * 64, "r": requester})
                conn.execute(text("INSERT INTO sdl.ticket_history (ticket_id, actor_id, action, field, old_value, new_value)"
                                  " VALUES (:t, :b, 'status', 'status', 'new', :s)"), {"t": t, "b": bilal, "s": status})
                conn.execute(text("INSERT INTO sdl.notifications (user_id, ticket_id, event_type, title, status) "
                                  "VALUES (:r, :t, 'ticket.status', 'Updated', 'read')"), {"r": requester, "t": t})
            conn.execute(text("INSERT INTO sdl.audit_logs (event_type, outcome, actor_id, actor_username, detail) VALUES "
                              "('login.success', 'success', :a, 'admin.it', '{\"method\": \"ldap\"}'), "
                              "('admin.team_member_added', 'success', :a, 'admin.it', '{}')"), {"a": admin})
            conn.execute(text("SELECT setval('sdl.ticket_number_seq', 4)"))
            columns = {t: [r[0] for r in conn.execute(text(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = 'sdl' AND table_name = :t "
                "ORDER BY ordinal_position"), {"t": t})] for t in FULL_PATH_TABLES}

            def snapshot(c):
                out = {}
                for table, cols in columns.items():
                    col_list = ", ".join(f'"{col}"::text' for col in cols)
                    out[table] = [tuple(r) for r in c.execute(text(f"SELECT {col_list} FROM sdl.{table} ORDER BY 1"))]
                return out

            before = snapshot(conn)

        command.upgrade(cfg, "head")
        with mig.connect() as conn:
            assert conn.execute(text("SELECT version_num FROM sdl.alembic_version")).scalar() == "0005"
            after = snapshot(conn)
            old_ids = {r[0] for r in before["categories"]}
            after["categories"] = [r for r in after["categories"] if r[0] in old_ids]     # request types were added
            for table in FULL_PATH_TABLES:
                assert after[table] == before[table], f"{table} changed on the way to 0005"
            # SLA history survived exactly (it is part of the tickets snapshot); spot-check it explicitly too
            sla = conn.execute(text("SELECT count(*) FROM sdl.tickets WHERE sla_policy_id IS NOT NULL AND "
                                    "response_due_at IS NOT NULL AND first_response_at IS NOT NULL")).scalar()
            assert sla == 4
            assert conn.execute(text("SELECT count(*) FROM sdl.tickets WHERE created_by_id = requester_id")).scalar() == 4
            assert conn.execute(text("SELECT count(*) FROM sdl.app_settings")).scalar() == 2
            for table in ("change_details", "team_approvers", "approval_rounds", "approval_decisions", "directory_sync_runs"):
                assert conn.execute(text(f"SELECT count(*) FROM sdl.{table}")).scalar() == 0
        with engine(as_app=True).connect() as conn:     # the runtime role can use the new schema
            assert conn.execute(text("SELECT nextval('sdl.ticket_number_seq')")).scalar() == 5
            assert conn.execute(text("SELECT nextval('sdl.chg_number_seq')")).scalar() == 1
            with pytest.raises(Exception, match="ck_tickets_status"):    # incident statuses stay strict
                conn.execute(text("UPDATE sdl.tickets SET status = 'scheduled' WHERE number = 'INC000001'"))
            conn.rollback()
