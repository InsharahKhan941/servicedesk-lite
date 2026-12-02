import uuid
from datetime import date, datetime

from sqlalchemy import (
    BigInteger, CheckConstraint, Date, ForeignKey, ForeignKeyConstraint, Index, Integer, Sequence, SmallInteger,
    String, Text, text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base
from .base import created_at, in_list, ts, updated_at, uuid_pk

TICKET_TYPES = ("incident", "request", "change")
TICKET_STATUSES = ("new", "assigned", "in_progress", "on_hold", "resolved", "closed", "reopened")
# V2-4: change requests have their own lifecycle (closed is shared)
CHANGE_STATUSES = ("draft", "awaiting_approval", "approved", "scheduled", "implementing", "review", "closed",
                   "rejected", "cancelled")
COMMENT_VISIBILITY = ("public", "internal")
ATTACHMENT_STATUSES = ("pending", "active", "deleted")
NOTIFICATION_STATUSES = ("pending", "delivered", "read", "failed")
CONTACT_CHANNELS = ("portal", "telephone", "email", "walk_in")

# One plain PostgreSQL sequence per record type (V2-2): unique and concurrency-safe across both web
# apps; a rolled-back transaction can leave a gap, which is accepted. INC keeps the V1 sequence.
ticket_number_seq = Sequence("ticket_number_seq", metadata=Base.metadata, start=1)      # INC
req_number_seq = Sequence("req_number_seq", metadata=Base.metadata, start=1)            # REQ
chg_number_seq = Sequence("chg_number_seq", metadata=Base.metadata, start=1)            # CHG (V2-4)


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[uuid.UUID] = uuid_pk()
    number: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False, default="incident", server_default="incident")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("categories.id"))  # required unless a change
    # V2-2: legacy only. New tickets carry the explicitly selected priority and no impact/urgency.
    impact: Mapped[int | None] = mapped_column(SmallInteger)
    urgency: Mapped[int | None] = mapped_column(SmallInteger)
    priority: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=4, server_default="4")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="new", server_default="new")
    requester_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)  # differs on-behalf
    contact_channel: Mapped[str] = mapped_column(String(10), nullable=False, default="portal",
                                                 server_default="portal")
    required_by: Mapped[date | None] = mapped_column(Date)  # service requests only
    assignment_group_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("teams.id"))
    assigned_to_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    sla_policy_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sla_policies.id"))
    response_due_at: Mapped[datetime | None] = ts()
    resolution_due_at: Mapped[datetime | None] = ts()
    first_response_at: Mapped[datetime | None] = ts()
    resolution_code: Mapped[str | None] = mapped_column(String(40))
    resolution_notes: Mapped[str | None] = mapped_column(Text)
    reopen_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()
    assigned_at: Mapped[datetime | None] = ts()
    resolved_at: Mapped[datetime | None] = ts()
    closed_at: Mapped[datetime | None] = ts()

    requester = relationship("User", foreign_keys=[requester_id], lazy="joined")
    created_by = relationship("User", foreign_keys=[created_by_id], lazy="joined")
    assignee = relationship("User", foreign_keys=[assigned_to_id], lazy="joined")
    assignment_group = relationship("Team", lazy="joined")
    category = relationship("Category", lazy="joined")
    change = relationship("ChangeDetail", uselist=False, lazy="select", viewonly=True)

    __mapper_args__ = {"version_id_col": version}
    __table_args__ = (
        # The assigned engineer must be a member of the assignment group. Removing the member
        # from the team clears only the engineer, so the ticket stays in the group's queue.
        ForeignKeyConstraint(
            ["assignment_group_id", "assigned_to_id"],
            ["team_members.team_id", "team_members.user_id"],
            name="fk_tickets_assignee_in_group",
            ondelete="SET NULL (assigned_to_id)",
        ),
        CheckConstraint(in_list("type", TICKET_TYPES), name="type"),
        CheckConstraint(f"(type = 'change' AND {in_list('status', CHANGE_STATUSES)}) OR "
                        f"(type <> 'change' AND {in_list('status', TICKET_STATUSES)})", name="status"),
        CheckConstraint("type = 'change' OR category_id IS NOT NULL", name="category_required"),
        CheckConstraint("type <> 'change' OR assignment_group_id IS NOT NULL", name="change_needs_team"),
        CheckConstraint("impact BETWEEN 1 AND 3", name="impact"),
        CheckConstraint("urgency BETWEEN 1 AND 3", name="urgency"),
        CheckConstraint("priority BETWEEN 1 AND 4", name="priority"),
        CheckConstraint(in_list("contact_channel", CONTACT_CHANNELS), name="contact_channel"),
        CheckConstraint("assigned_to_id IS NULL OR assignment_group_id IS NOT NULL", name="assignee_needs_group"),
        Index("ix_tickets_status", "status"),
        Index("ix_tickets_priority", "priority"),
        Index("ix_tickets_requester_id", "requester_id"),
        Index("ix_tickets_created_by_id", "created_by_id"),
        Index("ix_tickets_assignment_group_id", "assignment_group_id"),
        Index("ix_tickets_assigned_to_id", "assigned_to_id"),
        Index("ix_tickets_category_id", "category_id"),
        Index("ix_tickets_created_at", "created_at"),
        Index("ix_tickets_updated_at", "updated_at"),
        Index("ix_tickets_resolution_due_at", "resolution_due_at"),
        Index("ix_tickets_search", text("to_tsvector('english', title || ' ' || description)"),
              postgresql_using="gin"),
    )


class TicketComment(Base):
    __tablename__ = "ticket_comments"

    id: Mapped[uuid.UUID] = uuid_pk()
    ticket_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tickets.id"), nullable=False)
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    visibility: Mapped[str] = mapped_column(String(10), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = created_at()

    author = relationship("User", lazy="joined")

    __table_args__ = (
        CheckConstraint(in_list("visibility", COMMENT_VISIBILITY), name="visibility"),
        Index("ix_ticket_comments_ticket_id_created_at", "ticket_id", "created_at"),
    )


class TicketAttachment(Base):
    __tablename__ = "ticket_attachments"

    id: Mapped[uuid.UUID] = uuid_pk()
    ticket_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tickets.id"), nullable=False)
    blob_name: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(127), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="pending", server_default="pending")
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    uploaded_at: Mapped[datetime] = created_at()
    deleted_at: Mapped[datetime | None] = ts()
    deleted_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))

    __table_args__ = (
        CheckConstraint(in_list("status", ATTACHMENT_STATUSES), name="status"),
        CheckConstraint("size_bytes >= 0", name="size"),
        Index("ix_ticket_attachments_ticket_id", "ticket_id"),
        Index("ix_ticket_attachments_status_uploaded_at", "status", "uploaded_at"),
    )

    uploaded_by = relationship("User", foreign_keys=[uploaded_by_id], lazy="joined")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    ticket_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("tickets.id"))
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str | None] = mapped_column(Text)
    channel: Mapped[str] = mapped_column(String(10), nullable=False, default="in_app", server_default="in_app")
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="delivered", server_default="delivered")
    created_at: Mapped[datetime] = created_at()
    read_at: Mapped[datetime | None] = ts()

    __table_args__ = (
        CheckConstraint(in_list("status", NOTIFICATION_STATUSES), name="status"),
        CheckConstraint("channel IN ('in_app')", name="channel"),
        Index("ix_notifications_user_id_status", "user_id", "status"),
    )
