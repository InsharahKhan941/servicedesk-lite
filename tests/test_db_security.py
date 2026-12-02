"""The runtime role's database permissions and the append-only audit tables."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import InternalError, ProgrammingError

from tests.conftest import make_user

pytestmark = pytest.mark.needs_db

APPEND_ONLY = ["ticket_history", "account_history", "audit_logs", "directory_sync_runs"]


def denied(session, sql: str) -> str:
    with pytest.raises((ProgrammingError, InternalError)) as info:
        session.execute(text(sql))
    session.rollback()
    return str(info.value.orig)


@pytest.mark.parametrize("table", APPEND_ONLY)
def test_app_role_cannot_rewrite_history(db, table):
    for sql in (f"UPDATE {table} SET id = id", f"DELETE FROM {table}", f"TRUNCATE {table}"):
        assert "permission denied" in denied(db, sql)


def test_app_role_can_append_audit(db):
    db.execute(text("INSERT INTO audit_logs (event_type, outcome, detail) VALUES ('test.append', 'success', '{}')"))
    db.commit()
    assert db.execute(text("SELECT count(*) FROM audit_logs WHERE event_type='test.append'")).scalar() >= 1


def _seed_history_rows(conn) -> None:
    user = conn.execute(text("INSERT INTO sdl.users (ad_object_guid, username, display_name, source) "
                             "VALUES (gen_random_uuid(), 'owner-test-' || gen_random_uuid(), 'Owner Test', 'dev') "
                             "RETURNING id")).scalar()
    category = conn.execute(text("SELECT id FROM sdl.categories LIMIT 1")).scalar()
    ticket = conn.execute(text("INSERT INTO sdl.tickets (number, title, description, category_id, requester_id, "
                               "created_by_id) VALUES ('TST' || nextval('sdl.ticket_number_seq'), 't', 'd', :c, :u, :u) "
                               "RETURNING id"),
                          {"c": category, "u": user}).scalar()
    conn.execute(text("INSERT INTO sdl.ticket_history (ticket_id, actor_id, action) VALUES (:t, :u, 'test')"),
                 {"t": ticket, "u": user})
    conn.execute(text("INSERT INTO sdl.account_history (user_id, source, field) VALUES (:u, 'system', 'test')"),
                 {"u": user})
    conn.execute(text("INSERT INTO sdl.audit_logs (event_type, outcome) VALUES ('test', 'success')"))
    conn.execute(text("INSERT INTO sdl.directory_sync_runs (trigger, status, started_at, finished_at) "
                      "VALUES ('manual', 'failed', now(), now())"))
    conn.commit()


@pytest.mark.parametrize("table", APPEND_ONLY)
def test_even_schema_owner_cannot_rewrite_history(migrator_engine, table):
    with migrator_engine.connect() as conn:
        _seed_history_rows(conn)
        assert conn.execute(text(f"SELECT count(*) FROM sdl.{table}")).scalar() > 0
        for sql in (f"UPDATE sdl.{table} SET id = id", f"DELETE FROM sdl.{table}", f"TRUNCATE sdl.{table}"):
            with pytest.raises(Exception, match="append-only"):
                conn.execute(text(sql))
            conn.rollback()


def test_app_role_cannot_hard_delete_records(db):
    for table in ("tickets", "ticket_comments", "ticket_attachments", "users", "teams", "categories"):
        assert "permission denied" in denied(db, f"DELETE FROM {table}")


def test_app_role_cannot_change_schema(db):
    assert "permission denied" in denied(db, "CREATE TABLE sdl.evil (id int)")
    assert "must be owner" in denied(db, "DROP TABLE audit_logs")
    assert "must be owner" in denied(db, "ALTER TABLE tickets ADD COLUMN evil int")
    assert "permission denied" in denied(db, "UPDATE alembic_version SET version_num = 'x'")


def test_app_role_can_manage_memberships(db):
    user = make_user(db)
    team_id = db.execute(text("INSERT INTO teams (name) VALUES ('Membership Test') RETURNING id")).scalar()
    db.execute(text("INSERT INTO team_members (team_id, user_id) VALUES (:t, :u)"), {"t": team_id, "u": user.id})
    assert db.execute(text("DELETE FROM team_members WHERE team_id = :t"), {"t": team_id}).rowcount == 1
    db.rollback()
