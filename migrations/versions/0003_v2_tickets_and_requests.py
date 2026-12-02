"""V2-2: per-type numbering, on-behalf creation, explicit priority, request types.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-02

Additive and data-preserving:
* INC numbers keep using ticket_number_seq (moved above the highest existing INC-style number
  as a safety net). New sequences req_number_seq and chg_number_seq start above any existing
  REQ / CHG numbers (none in V1). Plain PostgreSQL sequences: unique and concurrency-safe across
  both web apps; a rolled-back transaction may leave a gap, which is acceptable.
* tickets.created_by_id (backfilled = requester_id), tickets.contact_channel (backfilled
  'portal'), tickets.required_by (date, requests only).
* tickets.impact / urgency become optional. Legacy values are kept untouched; new tickets carry
  only the explicitly selected priority.
* categories.kind = 'incident' | 'request' (existing rows: incident); names are unique per kind;
  five default request types are added (if missing) with a default team when that team exists.
Existing ticket numbers, links, comments, attachments and history are not modified.
Forward-only (no downgrade): new REQ/CHG records could not be represented in 0002.
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

CHANNELS = ("portal", "telephone", "email", "walk_in")
REQUEST_TYPES = [  # name, default team (by name; skipped if it doesn't exist), sort order
    ("Software license", "Systems & Applications", 110),
    ("Application access", "Service Desk", 120),
    ("Equipment", "Service Desk", 130),
    ("Shared folder", "Systems & Applications", 140),
    ("Other", "Service Desk", 190),
]


def _max_number(conn, s: str, where: str) -> int:
    value = conn.execute(sa.text(
        f"SELECT max(NULLIF(regexp_replace(number, '[^0-9]', '', 'g'), '')::bigint) FROM {s}.tickets WHERE {where}"
    )).scalar()
    return int(value or 0)


def upgrade(schema: str, app_role: str) -> None:
    s = f'"{schema}"'
    conn = op.get_bind()

    # --- numbering --------------------------------------------------------------------------
    inc_max = _max_number(conn, s, "number !~ '^(REQ|CHG)'")
    if inc_max:
        conn.execute(sa.text(f"SELECT setval('{s}.ticket_number_seq', greatest(:m, "
                             f"(SELECT last_value FROM {s}.ticket_number_seq)), true)"), {"m": inc_max})
    for name, prefix in (("req_number_seq", "REQ"), ("chg_number_seq", "CHG")):
        op.execute(f"CREATE SEQUENCE IF NOT EXISTS {s}.{name} START WITH 1 INCREMENT BY 1")
        existing = _max_number(conn, s, f"number ~ '^{prefix}'")
        if existing:
            conn.execute(sa.text(f"SELECT setval('{s}.{name}', :m, true)"), {"m": existing})
        op.execute(f"GRANT USAGE, SELECT ON SEQUENCE {s}.{name} TO {app_role}")

    # --- tickets: requester vs created-by, channel, required-by, optional impact/urgency ----------
    op.add_column("tickets", sa.Column("created_by_id", sa.Uuid(), nullable=True), schema=schema)
    op.execute(f"UPDATE {s}.tickets SET created_by_id = requester_id WHERE created_by_id IS NULL")
    op.alter_column("tickets", "created_by_id", nullable=False, schema=schema)
    op.create_foreign_key(op.f("fk_tickets_created_by_id_users"), "tickets", "users", ["created_by_id"], ["id"],
                          source_schema=schema, referent_schema=schema)
    op.create_index("ix_tickets_created_by_id", "tickets", ["created_by_id"], unique=False, schema=schema)
    op.add_column("tickets", sa.Column("contact_channel", sa.String(length=10), server_default="portal",
                                       nullable=False), schema=schema)
    op.create_check_constraint(op.f("ck_tickets_contact_channel"), "tickets",
                               "contact_channel IN (" + ", ".join(f"'{c}'" for c in CHANNELS) + ")", schema=schema)
    op.add_column("tickets", sa.Column("required_by", sa.Date(), nullable=True), schema=schema)
    for column in ("impact", "urgency"):
        op.alter_column("tickets", column, nullable=True, server_default=None, schema=schema)

    # --- categories become incident categories or request types --------------------------------
    op.add_column("categories", sa.Column("kind", sa.String(length=10), server_default="incident", nullable=False),
                  schema=schema)
    op.create_check_constraint(op.f("ck_categories_kind"), "categories", "kind IN ('incident', 'request')",
                               schema=schema)
    op.drop_constraint("uq_categories_name", "categories", schema=schema, type_="unique")
    op.create_unique_constraint(op.f("uq_categories_kind_name"), "categories", ["kind", "name"], schema=schema)
    for name, team, order in REQUEST_TYPES:
        conn.execute(sa.text(
            f"INSERT INTO {s}.categories (name, kind, default_team_id, sort_order) "
            f"SELECT CAST(:name AS varchar), 'request', (SELECT id FROM {s}.teams WHERE name = :team), :order "
            f"WHERE NOT EXISTS (SELECT 1 FROM {s}.categories WHERE kind = 'request' AND name = CAST(:name AS varchar))"),
            {"name": name, "team": team, "order": order})


def downgrade(schema: str, app_role: str) -> None:
    raise RuntimeError("Migration 0003 is forward-only: REQ/CHG numbered records and request types "
                       "cannot be represented in revision 0002.")

