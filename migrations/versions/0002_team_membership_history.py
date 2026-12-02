"""Team memberships are retired instead of deleted.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-30

Before: removing an engineer from a team deleted the team_members row, and the composite
foreign key (assignment_group_id, assigned_to_id) then cleared assigned_to_id on EVERY ticket
they had handled in that group - including resolved and closed ones. Historical assignments
were lost.

Now: the row stays with is_active = false (who removed it and when), so closed tickets keep
their engineer. Only active memberships count for new assignments (enforced by the app).
Additive only: three columns with safe defaults; existing rows become active members.
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade(schema: str, app_role: str) -> None:
    op.add_column("team_members", sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"),
                                            nullable=False), schema=schema)
    op.add_column("team_members", sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True), schema=schema)
    op.add_column("team_members", sa.Column("removed_by_id", sa.Uuid(), nullable=True), schema=schema)
    op.create_foreign_key(op.f("fk_team_members_removed_by_id_users"), "team_members", "users",
                          ["removed_by_id"], ["id"], source_schema=schema, referent_schema=schema)


def downgrade(schema: str, app_role: str) -> None:
    op.drop_constraint(op.f("fk_team_members_removed_by_id_users"), "team_members", schema=schema, type_="foreignkey")
    for column in ("removed_by_id", "removed_at", "is_active"):
        op.drop_column("team_members", column, schema=schema)
