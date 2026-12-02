"""V2-4: change management and team approvals.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-02

Additive and data-preserving (decision D2: a change is a tickets row with type 'change'):
* tickets: type may be 'change'; the status check becomes type-aware (incidents/requests keep exactly
  their V1 statuses; changes use draft ... cancelled); category_id becomes optional for changes only;
  a change always has an implementing team (assignment_group_id).
* change_details (1:1 with a change): affected system, risk, planned start/end (end after start),
  implementation/backout/test plans, current approval round, actual times, outcome.
* team_approvers: the two configured approvers of a team (form G), both team members (composite FK
  to team_members) and different people.
* approval_rounds / approval_decisions: one round per submission with a snapshot of the two
  approvers; at most one pending round per change, one live decision per slot and per approver.
No existing row is changed: every V1/V2 ticket already satisfies the new checks.
Forward-only, like 0003 and 0004.
"""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

TICKET_STATUSES = ("new", "assigned", "in_progress", "on_hold", "resolved", "closed", "reopened")
CHANGE_STATUSES = ("draft", "awaiting_approval", "approved", "scheduled", "implementing", "review", "closed",
                   "rejected", "cancelled")


def _in(column, values):
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def upgrade(schema: str, app_role: str) -> None:
    s = schema
    # --- tickets: allow changes ------------------------------------------------------------------
    op.drop_constraint(op.f("ck_tickets_type"), "tickets", schema=schema, type_="check")
    op.create_check_constraint(op.f("ck_tickets_type"), "tickets", "type IN ('incident', 'request', 'change')",
                               schema=schema)
    op.drop_constraint(op.f("ck_tickets_status"), "tickets", schema=schema, type_="check")
    op.create_check_constraint(op.f("ck_tickets_status"), "tickets",
                               f"(type = 'change' AND {_in('status', CHANGE_STATUSES)}) OR "
                               f"(type <> 'change' AND {_in('status', TICKET_STATUSES)})", schema=schema)
    op.alter_column("tickets", "category_id", nullable=True, schema=schema)
    op.create_check_constraint(op.f("ck_tickets_category_required"), "tickets",
                               "type = 'change' OR category_id IS NOT NULL", schema=schema)
    op.create_check_constraint(op.f("ck_tickets_change_needs_team"), "tickets",
                               "type <> 'change' OR assignment_group_id IS NOT NULL", schema=schema)

    # --- change details ------------------------------------------------------------------------------
    op.create_table(
        "change_details",
        sa.Column("ticket_id", sa.Uuid(), nullable=False),
        sa.Column("affected_system", sa.String(length=200), nullable=False),
        sa.Column("risk", sa.String(length=10), nullable=False),
        sa.Column("planned_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("planned_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("implementation_plan", sa.Text(), nullable=False),
        sa.Column("backout_plan", sa.Text(), nullable=False),
        sa.Column("test_plan", sa.Text(), nullable=False),
        sa.Column("current_round", sa.Integer(), server_default="0", nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("actual_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("actual_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("outcome", sa.String(length=30), nullable=True),
        sa.Column("closure_notes", sa.Text(), nullable=True),
        sa.CheckConstraint("risk IN ('low', 'medium', 'high')", name=op.f("ck_change_details_risk")),
        sa.CheckConstraint("outcome IN ('successful', 'successful_with_issues', 'backed_out', 'failed')",
                           name=op.f("ck_change_details_outcome")),
        sa.CheckConstraint("planned_end > planned_start", name=op.f("ck_change_details_end_after_start")),
        sa.ForeignKeyConstraint(["ticket_id"], [f"{s}.tickets.id"], name=op.f("fk_change_details_ticket_id_tickets")),
        sa.PrimaryKeyConstraint("ticket_id", name=op.f("pk_change_details")),
        schema=schema,
    )

    # --- team approvers (form G) ------------------------------------------------------------------------
    op.create_table(
        "team_approvers",
        sa.Column("team_id", sa.Uuid(), nullable=False),
        sa.Column("primary_approver_id", sa.Uuid(), nullable=False),
        sa.Column("secondary_approver_id", sa.Uuid(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_by_id", sa.Uuid(), nullable=True),
        sa.CheckConstraint("primary_approver_id <> secondary_approver_id",
                           name=op.f("ck_team_approvers_distinct_approvers")),
        sa.ForeignKeyConstraint(["team_id", "primary_approver_id"], [f"{s}.team_members.team_id", f"{s}.team_members.user_id"],
                                name="fk_team_approvers_primary_member"),
        sa.ForeignKeyConstraint(["team_id", "secondary_approver_id"], [f"{s}.team_members.team_id", f"{s}.team_members.user_id"],
                                name="fk_team_approvers_secondary_member"),
        sa.ForeignKeyConstraint(["primary_approver_id"], [f"{s}.users.id"], name="fk_team_approvers_primary_approver_id_users"),
        sa.ForeignKeyConstraint(["secondary_approver_id"], [f"{s}.users.id"],
                                name="fk_team_approvers_secondary_approver_id_users"),
        sa.ForeignKeyConstraint(["team_id"], [f"{s}.teams.id"], name=op.f("fk_team_approvers_team_id_teams")),
        sa.ForeignKeyConstraint(["updated_by_id"], [f"{s}.users.id"], name=op.f("fk_team_approvers_updated_by_id_users")),
        sa.PrimaryKeyConstraint("team_id", name=op.f("pk_team_approvers")),
        schema=schema,
    )

    # --- approval rounds and decisions --------------------------------------------------------------------
    op.create_table(
        "approval_rounds",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("change_id", sa.Uuid(), nullable=False),
        sa.Column("round_no", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=12), server_default="pending", nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("submitted_by_id", sa.Uuid(), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("close_reason", sa.Text(), nullable=True),
        sa.CheckConstraint("status IN ('pending', 'approved', 'rejected', 'invalidated', 'cancelled')",
                           name=op.f("ck_approval_rounds_status")),
        sa.ForeignKeyConstraint(["change_id"], [f"{s}.tickets.id"], name=op.f("fk_approval_rounds_change_id_tickets")),
        sa.ForeignKeyConstraint(["submitted_by_id"], [f"{s}.users.id"], name=op.f("fk_approval_rounds_submitted_by_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_approval_rounds")),
        sa.UniqueConstraint("change_id", "round_no", name="uq_approval_rounds_change_round"),
        schema=schema,
    )
    op.create_index("uq_approval_rounds_one_pending", "approval_rounds", ["change_id"], unique=True, schema=schema,
                    postgresql_where=sa.text("status = 'pending'"))
    op.create_table(
        "approval_decisions",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("round_id", sa.Uuid(), nullable=False),
        sa.Column("slot", sa.SmallInteger(), nullable=False),
        sa.Column("approver_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=12), server_default="pending", nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("reassigned_by_id", sa.Uuid(), nullable=True),
        sa.Column("reassign_reason", sa.Text(), nullable=True),
        sa.CheckConstraint("slot IN (1, 2)", name=op.f("ck_approval_decisions_slot")),
        sa.CheckConstraint("status IN ('pending', 'approved', 'rejected', 'cancelled', 'reassigned')",
                           name=op.f("ck_approval_decisions_status")),
        sa.CheckConstraint("status <> 'rejected' OR (comment IS NOT NULL AND length(trim(comment)) > 0)",
                           name=op.f("ck_approval_decisions_reject_needs_comment")),
        sa.ForeignKeyConstraint(["round_id"], [f"{s}.approval_rounds.id"], name=op.f("fk_approval_decisions_round_id_approval_rounds")),
        sa.ForeignKeyConstraint(["approver_id"], [f"{s}.users.id"], name=op.f("fk_approval_decisions_approver_id_users")),
        sa.ForeignKeyConstraint(["reassigned_by_id"], [f"{s}.users.id"],
                                name=op.f("fk_approval_decisions_reassigned_by_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_approval_decisions")),
        schema=schema,
    )
    op.create_index("uq_approval_decisions_live_slot", "approval_decisions", ["round_id", "slot"], unique=True,
                    schema=schema, postgresql_where=sa.text("status <> 'reassigned'"))
    op.create_index("uq_approval_decisions_live_approver", "approval_decisions", ["round_id", "approver_id"],
                    unique=True, schema=schema, postgresql_where=sa.text("status <> 'reassigned'"))
    op.create_index("ix_approval_decisions_approver_status", "approval_decisions", ["approver_id", "status"],
                    schema=schema)

    # Runtime role: default privileges already grant SELECT, INSERT, UPDATE; made explicit here.
    for table in ("change_details", "approval_rounds", "approval_decisions", "team_approvers"):
        op.execute(f"GRANT SELECT, INSERT, UPDATE ON {s}.{table} TO {app_role}")
    op.execute(f"REVOKE DELETE, TRUNCATE ON {s}.change_details, {s}.approval_rounds, {s}.approval_decisions "
               f"FROM {app_role}")
    op.execute(f"GRANT DELETE ON {s}.team_approvers TO {app_role}")   # an admin may clear a team's configuration


def downgrade(schema: str, app_role: str) -> None:
    raise RuntimeError("Migration 0005 is forward-only: change records and approvals cannot be represented in 0004.")
