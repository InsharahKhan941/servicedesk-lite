"""V2-3: directory synchronisation run history and runtime settings.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-02

Additive only:
* directory_sync_runs: one row per synchronisation attempt (manual or automatic), written once
  when the run ends. Append-only for every role (same trigger as the audit log); the runtime role
  has SELECT and INSERT only.
* app_settings: key/value settings administrators change at runtime. Seeded with the automatic
  sync switch (on) and interval (15 minutes). No secrets are stored here.
No existing table or row is changed. Forward-only, like 0003.
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

DEFAULT_SETTINGS = {"directory_sync.auto_enabled": "true", "directory_sync.interval_minutes": "15"}


def upgrade(schema: str, app_role: str) -> None:
    s = schema
    op.create_table(
        "directory_sync_runs",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("trigger", sa.String(length=10), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        *[sa.Column(name, sa.Integer(), server_default="0", nullable=False)
          for name in ("scanned", "created", "updated", "disabled", "roles_removed", "conflicts", "errors")],
        sa.Column("error_category", sa.String(length=40), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False),
        sa.CheckConstraint("trigger IN ('manual', 'automatic')", name=op.f("ck_directory_sync_runs_trigger")),
        sa.CheckConstraint("status IN ('success', 'failed', 'blocked')", name=op.f("ck_directory_sync_runs_status")),
        sa.CheckConstraint("finished_at >= started_at", name=op.f("ck_directory_sync_runs_finished_after_start")),
        sa.ForeignKeyConstraint(["actor_id"], [f"{s}.users.id"], name=op.f("fk_directory_sync_runs_actor_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_directory_sync_runs")),
        schema=schema,
    )
    op.create_index("ix_directory_sync_runs_started_at", "directory_sync_runs", ["started_at"], schema=schema)
    op.execute(f"CREATE TRIGGER directory_sync_runs_no_update_delete BEFORE UPDATE OR DELETE ON {s}.directory_sync_runs "
               f"FOR EACH ROW EXECUTE FUNCTION {s}.reject_history_change()")
    op.execute(f"CREATE TRIGGER directory_sync_runs_no_truncate BEFORE TRUNCATE ON {s}.directory_sync_runs "
               f"FOR EACH STATEMENT EXECUTE FUNCTION {s}.reject_history_change()")

    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("value", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_by_id", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(["updated_by_id"], [f"{s}.users.id"], name=op.f("fk_app_settings_updated_by_id_users")),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_app_settings")),
        schema=schema,
    )
    for key, value in DEFAULT_SETTINGS.items():
        op.execute(sa.text(f"INSERT INTO {s}.app_settings (key, value) VALUES (:k, CAST(:v AS jsonb)) "
                           "ON CONFLICT (key) DO NOTHING").bindparams(k=key, v=value))

    # Default privileges already give the runtime role SELECT, INSERT, UPDATE on new tables;
    # make the explicit grants visible here and keep the run history insert-only.
    op.execute(f"GRANT SELECT, INSERT ON {s}.directory_sync_runs TO {app_role}")
    op.execute(f"REVOKE UPDATE, DELETE, TRUNCATE ON {s}.directory_sync_runs FROM {app_role}")
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON {s}.app_settings TO {app_role}")
    op.execute(f"REVOKE DELETE, TRUNCATE ON {s}.app_settings FROM {app_role}")


def downgrade(schema: str, app_role: str) -> None:
    raise RuntimeError("Migration 0004 is forward-only: directory sync history is an audit record.")
