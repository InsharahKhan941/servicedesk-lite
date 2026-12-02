"""Baseline schema: identity, teams, catalog, tickets, history, audit, notifications.

Revision ID: 0001
Revises:
Create Date: 2026-11-30

Also creates the ticket number sequence, append-only protection for the history and
audit tables, the runtime role's grants and default reference data.
Runs as sdl_migrator (schema owner). Forward-only: there is no downgrade.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

APPEND_ONLY = ("ticket_history", "account_history", "audit_logs")
APP_DELETE_ALLOWED = ("user_roles", "team_members")

ROLES = [
    ("employee", "Employee", "SDL-Employees"),
    ("agent", "IT Agent", "SDL-Agents"),
    ("admin", "Administrator", "SDL-Admins"),
]
SLA = [  # priority, name, response minutes, resolution minutes (24x7)
    (1, "P1 - Critical", 15, 4 * 60),
    (2, "P2 - High", 30, 8 * 60),
    (3, "P3 - Moderate", 4 * 60, 3 * 24 * 60),
    (4, "P4 - Low", 8 * 60, 5 * 24 * 60),
]
TEAMS = [
    ("Service Desk", "First-line support and triage"),
    ("Network Operations", "LAN, Wi-Fi, VPN and firewall"),
    ("Systems & Applications", "Servers, email and business applications"),
]
CATEGORIES = [  # name, default team, sort order
    ("Hardware", "Service Desk", 10),
    ("Software", "Systems & Applications", 20),
    ("Network / VPN", "Network Operations", 30),
    ("Account & Access", "Service Desk", 40),
    ("Email", "Systems & Applications", 50),
    ("Printer", "Service Desk", 60),
    ("Other", "Service Desk", 90),
]


def upgrade(schema: str, app_role: str) -> None:
    s = f'"{schema}"'
    op.execute(f"CREATE SEQUENCE IF NOT EXISTS {s}.ticket_number_seq START WITH 1 INCREMENT BY 1")

    op.create_table('roles',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('code', sa.String(length=20), nullable=False),
    sa.Column('name', sa.String(length=64), nullable=False),
    sa.Column('ad_group_name', sa.String(length=256), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("code IN ('employee', 'agent', 'admin')", name=op.f('ck_roles_code')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_roles')),
    sa.UniqueConstraint('ad_group_name', name=op.f('uq_roles_ad_group_name')),
    sa.UniqueConstraint('code', name=op.f('uq_roles_code')),
    schema=schema
    )
    op.create_table('sla_policies',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('priority', sa.SmallInteger(), nullable=False),
    sa.Column('name', sa.String(length=64), nullable=False),
    sa.Column('response_minutes', sa.Integer(), nullable=False),
    sa.Column('resolution_minutes', sa.Integer(), nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('priority BETWEEN 1 AND 4', name=op.f('ck_sla_policies_priority')),
    sa.CheckConstraint('response_minutes > 0 AND resolution_minutes >= response_minutes', name=op.f('ck_sla_policies_targets')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sla_policies')),
    sa.UniqueConstraint('priority', name=op.f('uq_sla_policies_priority')),
    schema=schema
    )
    op.create_table('teams',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_teams')),
    sa.UniqueConstraint('name', name=op.f('uq_teams_name')),
    schema=schema
    )
    op.create_table('users',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('ad_object_guid', sa.Uuid(), nullable=False),
    sa.Column('username', sa.String(length=256), nullable=False),
    sa.Column('upn', sa.String(length=256), nullable=True),
    sa.Column('email', sa.String(length=320), nullable=True),
    sa.Column('display_name', sa.String(length=256), nullable=False),
    sa.Column('department', sa.String(length=128), nullable=True),
    sa.Column('title', sa.String(length=128), nullable=True),
    sa.Column('enabled', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('source', sa.String(length=10), server_default='ad', nullable=False),
    sa.Column('session_epoch', sa.Integer(), server_default='0', nullable=False),
    sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_synced_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("source IN ('ad', 'dev')", name=op.f('ck_users_source')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('ad_object_guid', name=op.f('uq_users_ad_object_guid')),
    schema=schema
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=False, schema=schema)
    op.create_index('uq_users_username_lower', 'users', [sa.text('lower(username)')], unique=True, schema=schema)
    op.create_table('account_history',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('actor_id', sa.Uuid(), nullable=True),
    sa.Column('source', sa.String(length=20), nullable=False),
    sa.Column('field', sa.String(length=64), nullable=False),
    sa.Column('old_value', sa.Text(), nullable=True),
    sa.Column('new_value', sa.Text(), nullable=True),
    sa.Column('request_id', sa.String(length=64), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("source IN ('ad_login', 'ad_sync', 'admin', 'system')", name=op.f('ck_account_history_source')),
    sa.ForeignKeyConstraint(['actor_id'], [f'{schema}.users.id'], name=op.f('fk_account_history_actor_id_users')),
    sa.ForeignKeyConstraint(['user_id'], [f'{schema}.users.id'], name=op.f('fk_account_history_user_id_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_account_history')),
    schema=schema
    )
    op.create_index('ix_account_history_user_id_created_at', 'account_history', ['user_id', 'created_at'], unique=False, schema=schema)
    op.create_table('audit_logs',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('occurred_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('actor_id', sa.Uuid(), nullable=True),
    sa.Column('actor_username', sa.String(length=256), nullable=True),
    sa.Column('event_type', sa.String(length=64), nullable=False),
    sa.Column('outcome', sa.String(length=10), nullable=False),
    sa.Column('target_type', sa.String(length=40), nullable=True),
    sa.Column('target_id', sa.String(length=64), nullable=True),
    sa.Column('detail', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('source_ip', sa.String(length=45), nullable=True),
    sa.Column('request_id', sa.String(length=64), nullable=True),
    sa.CheckConstraint("outcome IN ('success', 'failure', 'denied')", name=op.f('ck_audit_logs_outcome')),
    sa.ForeignKeyConstraint(['actor_id'], [f'{schema}.users.id'], name=op.f('fk_audit_logs_actor_id_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_audit_logs')),
    schema=schema
    )
    op.create_index('ix_audit_logs_actor_id', 'audit_logs', ['actor_id'], unique=False, schema=schema)
    op.create_index('ix_audit_logs_event_type', 'audit_logs', ['event_type'], unique=False, schema=schema)
    op.create_index('ix_audit_logs_occurred_at', 'audit_logs', ['occurred_at'], unique=False, schema=schema)
    op.create_table('categories',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('default_team_id', sa.Uuid(), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('sort_order', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['default_team_id'], [f'{schema}.teams.id'], name=op.f('fk_categories_default_team_id_teams'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_categories')),
    sa.UniqueConstraint('name', name=op.f('uq_categories_name')),
    schema=schema
    )
    op.create_table('team_members',
    sa.Column('team_id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('added_by_id', sa.Uuid(), nullable=True),
    sa.Column('added_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['added_by_id'], [f'{schema}.users.id'], name=op.f('fk_team_members_added_by_id_users')),
    sa.ForeignKeyConstraint(['team_id'], [f'{schema}.teams.id'], name=op.f('fk_team_members_team_id_teams')),
    sa.ForeignKeyConstraint(['user_id'], [f'{schema}.users.id'], name=op.f('fk_team_members_user_id_users')),
    sa.PrimaryKeyConstraint('team_id', 'user_id', name=op.f('pk_team_members')),
    schema=schema
    )
    op.create_index('ix_team_members_user_id', 'team_members', ['user_id'], unique=False, schema=schema)
    op.create_table('user_roles',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('role_id', sa.Uuid(), nullable=False),
    sa.Column('source', sa.String(length=20), server_default='ad_group', nullable=False),
    sa.Column('granted_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['role_id'], [f'{schema}.roles.id'], name=op.f('fk_user_roles_role_id_roles')),
    sa.ForeignKeyConstraint(['user_id'], [f'{schema}.users.id'], name=op.f('fk_user_roles_user_id_users')),
    sa.PrimaryKeyConstraint('user_id', 'role_id', name=op.f('pk_user_roles')),
    schema=schema
    )
    op.create_index('ix_user_roles_role_id', 'user_roles', ['role_id'], unique=False, schema=schema)
    op.create_table('tickets',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('number', sa.String(length=20), nullable=False),
    sa.Column('type', sa.String(length=20), server_default='incident', nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('category_id', sa.Uuid(), nullable=False),
    sa.Column('impact', sa.SmallInteger(), server_default='3', nullable=False),
    sa.Column('urgency', sa.SmallInteger(), server_default='3', nullable=False),
    sa.Column('priority', sa.SmallInteger(), server_default='4', nullable=False),
    sa.Column('status', sa.String(length=20), server_default='new', nullable=False),
    sa.Column('requester_id', sa.Uuid(), nullable=False),
    sa.Column('assignment_group_id', sa.Uuid(), nullable=True),
    sa.Column('assigned_to_id', sa.Uuid(), nullable=True),
    sa.Column('sla_policy_id', sa.Uuid(), nullable=True),
    sa.Column('response_due_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('resolution_due_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('first_response_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('resolution_code', sa.String(length=40), nullable=True),
    sa.Column('resolution_notes', sa.Text(), nullable=True),
    sa.Column('reopen_count', sa.Integer(), server_default='0', nullable=False),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('assigned_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("status IN ('new', 'assigned', 'in_progress', 'on_hold', 'resolved', 'closed', 'reopened')", name=op.f('ck_tickets_status')),
    sa.CheckConstraint("type IN ('incident', 'request')", name=op.f('ck_tickets_type')),
    sa.CheckConstraint('assigned_to_id IS NULL OR assignment_group_id IS NOT NULL', name=op.f('ck_tickets_assignee_needs_group')),
    sa.CheckConstraint('impact BETWEEN 1 AND 3', name=op.f('ck_tickets_impact')),
    sa.CheckConstraint('priority BETWEEN 1 AND 4', name=op.f('ck_tickets_priority')),
    sa.CheckConstraint('urgency BETWEEN 1 AND 3', name=op.f('ck_tickets_urgency')),
    sa.ForeignKeyConstraint(['assigned_to_id'], [f'{schema}.users.id'], name=op.f('fk_tickets_assigned_to_id_users')),
    sa.ForeignKeyConstraint(['assignment_group_id', 'assigned_to_id'], [f'{schema}.team_members.team_id', f'{schema}.team_members.user_id'], name='fk_tickets_assignee_in_group', ondelete='SET NULL (assigned_to_id)'),
    sa.ForeignKeyConstraint(['assignment_group_id'], [f'{schema}.teams.id'], name=op.f('fk_tickets_assignment_group_id_teams')),
    sa.ForeignKeyConstraint(['category_id'], [f'{schema}.categories.id'], name=op.f('fk_tickets_category_id_categories')),
    sa.ForeignKeyConstraint(['requester_id'], [f'{schema}.users.id'], name=op.f('fk_tickets_requester_id_users')),
    sa.ForeignKeyConstraint(['sla_policy_id'], [f'{schema}.sla_policies.id'], name=op.f('fk_tickets_sla_policy_id_sla_policies')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_tickets')),
    sa.UniqueConstraint('number', name=op.f('uq_tickets_number')),
    schema=schema
    )
    op.create_index('ix_tickets_assigned_to_id', 'tickets', ['assigned_to_id'], unique=False, schema=schema)
    op.create_index('ix_tickets_assignment_group_id', 'tickets', ['assignment_group_id'], unique=False, schema=schema)
    op.create_index('ix_tickets_category_id', 'tickets', ['category_id'], unique=False, schema=schema)
    op.create_index('ix_tickets_created_at', 'tickets', ['created_at'], unique=False, schema=schema)
    op.create_index('ix_tickets_priority', 'tickets', ['priority'], unique=False, schema=schema)
    op.create_index('ix_tickets_requester_id', 'tickets', ['requester_id'], unique=False, schema=schema)
    op.create_index('ix_tickets_resolution_due_at', 'tickets', ['resolution_due_at'], unique=False, schema=schema)
    op.create_index('ix_tickets_search', 'tickets', [sa.text("to_tsvector('english', title || ' ' || description)")], unique=False, schema=schema, postgresql_using='gin')
    op.create_index('ix_tickets_status', 'tickets', ['status'], unique=False, schema=schema)
    op.create_index('ix_tickets_updated_at', 'tickets', ['updated_at'], unique=False, schema=schema)
    op.create_table('notifications',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('ticket_id', sa.Uuid(), nullable=True),
    sa.Column('event_type', sa.String(length=40), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('body', sa.Text(), nullable=True),
    sa.Column('channel', sa.String(length=10), server_default='in_app', nullable=False),
    sa.Column('status', sa.String(length=10), server_default='delivered', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("channel IN ('in_app')", name=op.f('ck_notifications_channel')),
    sa.CheckConstraint("status IN ('pending', 'delivered', 'read', 'failed')", name=op.f('ck_notifications_status')),
    sa.ForeignKeyConstraint(['ticket_id'], [f'{schema}.tickets.id'], name=op.f('fk_notifications_ticket_id_tickets')),
    sa.ForeignKeyConstraint(['user_id'], [f'{schema}.users.id'], name=op.f('fk_notifications_user_id_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_notifications')),
    schema=schema
    )
    op.create_index('ix_notifications_user_id_status', 'notifications', ['user_id', 'status'], unique=False, schema=schema)
    op.create_table('ticket_attachments',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('ticket_id', sa.Uuid(), nullable=False),
    sa.Column('blob_name', sa.String(length=512), nullable=False),
    sa.Column('original_filename', sa.String(length=255), nullable=False),
    sa.Column('content_type', sa.String(length=127), nullable=False),
    sa.Column('size_bytes', sa.BigInteger(), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=True),
    sa.Column('status', sa.String(length=10), server_default='pending', nullable=False),
    sa.Column('uploaded_by_id', sa.Uuid(), nullable=False),
    sa.Column('uploaded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('deleted_by_id', sa.Uuid(), nullable=True),
    sa.CheckConstraint("status IN ('pending', 'active', 'deleted')", name=op.f('ck_ticket_attachments_status')),
    sa.CheckConstraint('size_bytes >= 0', name=op.f('ck_ticket_attachments_size')),
    sa.ForeignKeyConstraint(['deleted_by_id'], [f'{schema}.users.id'], name=op.f('fk_ticket_attachments_deleted_by_id_users')),
    sa.ForeignKeyConstraint(['ticket_id'], [f'{schema}.tickets.id'], name=op.f('fk_ticket_attachments_ticket_id_tickets')),
    sa.ForeignKeyConstraint(['uploaded_by_id'], [f'{schema}.users.id'], name=op.f('fk_ticket_attachments_uploaded_by_id_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ticket_attachments')),
    sa.UniqueConstraint('blob_name', name=op.f('uq_ticket_attachments_blob_name')),
    schema=schema
    )
    op.create_index('ix_ticket_attachments_status_uploaded_at', 'ticket_attachments', ['status', 'uploaded_at'], unique=False, schema=schema)
    op.create_index('ix_ticket_attachments_ticket_id', 'ticket_attachments', ['ticket_id'], unique=False, schema=schema)
    op.create_table('ticket_comments',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('ticket_id', sa.Uuid(), nullable=False),
    sa.Column('author_id', sa.Uuid(), nullable=False),
    sa.Column('visibility', sa.String(length=10), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("visibility IN ('public', 'internal')", name=op.f('ck_ticket_comments_visibility')),
    sa.ForeignKeyConstraint(['author_id'], [f'{schema}.users.id'], name=op.f('fk_ticket_comments_author_id_users')),
    sa.ForeignKeyConstraint(['ticket_id'], [f'{schema}.tickets.id'], name=op.f('fk_ticket_comments_ticket_id_tickets')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ticket_comments')),
    schema=schema
    )
    op.create_index('ix_ticket_comments_ticket_id_created_at', 'ticket_comments', ['ticket_id', 'created_at'], unique=False, schema=schema)
    op.create_table('ticket_history',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('ticket_id', sa.Uuid(), nullable=False),
    sa.Column('actor_id', sa.Uuid(), nullable=True),
    sa.Column('action', sa.String(length=40), nullable=False),
    sa.Column('field', sa.String(length=64), nullable=True),
    sa.Column('old_value', sa.Text(), nullable=True),
    sa.Column('new_value', sa.Text(), nullable=True),
    sa.Column('request_id', sa.String(length=64), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['actor_id'], [f'{schema}.users.id'], name=op.f('fk_ticket_history_actor_id_users')),
    sa.ForeignKeyConstraint(['ticket_id'], [f'{schema}.tickets.id'], name=op.f('fk_ticket_history_ticket_id_tickets')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ticket_history')),
    schema=schema
    )
    op.create_index('ix_ticket_history_ticket_id_created_at', 'ticket_history', ['ticket_id', 'created_at'], unique=False, schema=schema)

    # Append-only history and audit tables: blocked for every role, including the owner.
    op.execute(f"""
        CREATE OR REPLACE FUNCTION {s}.reject_history_change() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'table %.% is append-only', TG_TABLE_SCHEMA, TG_TABLE_NAME
                USING ERRCODE = 'insufficient_privilege';
        END $$""")
    for table in APPEND_ONLY:
        op.execute(f"CREATE TRIGGER {table}_no_update_delete BEFORE UPDATE OR DELETE ON {s}.{table} "
                   f"FOR EACH ROW EXECUTE FUNCTION {s}.reject_history_change()")
        op.execute(f"CREATE TRIGGER {table}_no_truncate BEFORE TRUNCATE ON {s}.{table} "
                   f"FOR EACH STATEMENT EXECUTE FUNCTION {s}.reject_history_change()")

    # Runtime role: no DDL, no hard deletes except membership tables, insert-only history.
    op.execute(f"REVOKE ALL ON SCHEMA {s} FROM PUBLIC")
    op.execute(f"GRANT USAGE ON SCHEMA {s} TO {app_role}")
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA {s} TO {app_role}")
    op.execute(f"REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON {s}.alembic_version FROM {app_role}")
    for table in APPEND_ONLY:
        op.execute(f"REVOKE UPDATE, DELETE, TRUNCATE ON {s}.{table} FROM {app_role}")
    for table in APP_DELETE_ALLOWED:
        op.execute(f"GRANT DELETE ON {s}.{table} TO {app_role}")
    op.execute(f"GRANT USAGE, SELECT ON SEQUENCE {s}.ticket_number_seq TO {app_role}")
    op.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA {s} GRANT SELECT, INSERT, UPDATE ON TABLES TO {app_role}")
    op.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA {s} GRANT USAGE, SELECT ON SEQUENCES TO {app_role}")

    # Default reference data. ON CONFLICT keeps anything an administrator already changed.
    conn = op.get_bind()
    for code, name, group in ROLES:
        conn.execute(sa.text(f"INSERT INTO {s}.roles (code, name, ad_group_name) VALUES (:c, :n, :g) "
                             "ON CONFLICT (code) DO NOTHING"), {"c": code, "n": name, "g": group})
    for priority, name, response, resolution in SLA:
        conn.execute(sa.text(f"INSERT INTO {s}.sla_policies (priority, name, response_minutes, resolution_minutes) "
                             "VALUES (:p, :n, :r, :x) ON CONFLICT (priority) DO NOTHING"),
                     {"p": priority, "n": name, "r": response, "x": resolution})
    for name, description in TEAMS:
        conn.execute(sa.text(f"INSERT INTO {s}.teams (name, description) VALUES (:n, :d) "
                             "ON CONFLICT (name) DO NOTHING"), {"n": name, "d": description})
    for name, team, order in CATEGORIES:
        conn.execute(sa.text(f"INSERT INTO {s}.categories (name, default_team_id, sort_order) "
                             f"SELECT :n, id, :o FROM {s}.teams WHERE name = :t ON CONFLICT (name) DO NOTHING"),
                     {"n": name, "t": team, "o": order})


def downgrade(schema: str, app_role: str) -> None:
    raise RuntimeError("The baseline migration cannot be downgraded: it would delete every table and record.")
