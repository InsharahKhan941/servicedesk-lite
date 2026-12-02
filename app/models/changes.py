"""V2-4 change management (decision D2): a change is a `tickets` row with type='change' and a CHG
number, plus a 1:1 `change_details` row. Approvals are rounds with exactly two decisions (one per
configured team approver, snapshotted at submission)."""
import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint, ForeignKey, ForeignKeyConstraint, Index, Integer, SmallInteger, String, Text, UniqueConstraint,
    Uuid, text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base
from .base import created_at, in_list, ts, updated_at, uuid_pk

CHANGE_RISKS = ("low", "medium", "high")
CHANGE_OUTCOMES = ("successful", "successful_with_issues", "backed_out", "failed")
ROUND_STATUSES = ("pending", "approved", "rejected", "invalidated", "cancelled")
DECISION_STATUSES = ("pending", "approved", "rejected", "cancelled", "reassigned")


class ChangeDetail(Base):
    __tablename__ = "change_details"

    ticket_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tickets.id"), primary_key=True)
    affected_system: Mapped[str] = mapped_column(String(200), nullable=False)
    risk: Mapped[str] = mapped_column(String(10), nullable=False)
    planned_start: Mapped[datetime] = ts(nullable=False)
    planned_end: Mapped[datetime] = ts(nullable=False)
    implementation_plan: Mapped[str] = mapped_column(Text, nullable=False)
    backout_plan: Mapped[str] = mapped_column(Text, nullable=False)
    test_plan: Mapped[str] = mapped_column(Text, nullable=False)
    current_round: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    submitted_at: Mapped[datetime | None] = ts()
    actual_start: Mapped[datetime | None] = ts()
    actual_end: Mapped[datetime | None] = ts()
    outcome: Mapped[str | None] = mapped_column(String(30))
    closure_notes: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint(in_list("risk", CHANGE_RISKS), name="risk"),
        CheckConstraint(in_list("outcome", CHANGE_OUTCOMES), name="outcome"),
        CheckConstraint("planned_end > planned_start", name="end_after_start"),
    )


class TeamApprover(Base):
    """Form G: the two change approvers of a team. Both must be members of the team (composite FK);
    the application also checks they are enabled IT agents and *active* members."""

    __tablename__ = "team_approvers"

    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("teams.id"), primary_key=True)
    primary_approver_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    secondary_approver_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    updated_at: Mapped[datetime] = updated_at()
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))

    primary = relationship("User", foreign_keys=[primary_approver_id],
                           primaryjoin="TeamApprover.primary_approver_id == User.id", lazy="joined", viewonly=True)
    secondary = relationship("User", foreign_keys=[secondary_approver_id],
                             primaryjoin="TeamApprover.secondary_approver_id == User.id", lazy="joined", viewonly=True)

    __table_args__ = (
        ForeignKeyConstraint(["team_id", "primary_approver_id"], ["team_members.team_id", "team_members.user_id"],
                             name="fk_team_approvers_primary_member"),
        ForeignKeyConstraint(["team_id", "secondary_approver_id"], ["team_members.team_id", "team_members.user_id"],
                             name="fk_team_approvers_secondary_member"),
        ForeignKeyConstraint(["primary_approver_id"], ["users.id"], name="fk_team_approvers_primary_approver_id_users"),
        ForeignKeyConstraint(["secondary_approver_id"], ["users.id"], name="fk_team_approvers_secondary_approver_id_users"),
        CheckConstraint("primary_approver_id <> secondary_approver_id", name="distinct_approvers"),
    )


class ApprovalRound(Base):
    __tablename__ = "approval_rounds"

    id: Mapped[uuid.UUID] = uuid_pk()
    change_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tickets.id"), nullable=False)
    round_no: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="pending", server_default="pending")
    submitted_at: Mapped[datetime] = created_at()
    submitted_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    closed_at: Mapped[datetime | None] = ts()
    close_reason: Mapped[str | None] = mapped_column(Text)

    decisions = relationship("ApprovalDecision", order_by="ApprovalDecision.created_at", lazy="selectin",
                             viewonly=True)

    __table_args__ = (
        UniqueConstraint("change_id", "round_no", name="uq_approval_rounds_change_round"),
        CheckConstraint(in_list("status", ROUND_STATUSES), name="status"),
        Index("uq_approval_rounds_one_pending", "change_id", unique=True, postgresql_where=text("status = 'pending'")),
    )


class ApprovalDecision(Base):
    """One approver's decision in a round. Slot 1 = primary, 2 = secondary (snapshot). A reassigned
    decision is kept with status 'reassigned' and a new pending row takes its slot."""

    __tablename__ = "approval_decisions"

    id: Mapped[uuid.UUID] = uuid_pk()
    round_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("approval_rounds.id"), nullable=False)
    slot: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    approver_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="pending", server_default="pending")
    comment: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime | None] = ts()
    created_at: Mapped[datetime] = created_at()
    reassigned_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    reassign_reason: Mapped[str | None] = mapped_column(Text)

    approver = relationship("User", foreign_keys=[approver_id], lazy="joined")

    __table_args__ = (
        CheckConstraint("slot IN (1, 2)", name="slot"),
        CheckConstraint(in_list("status", DECISION_STATUSES), name="status"),
        CheckConstraint("status <> 'rejected' OR (comment IS NOT NULL AND length(trim(comment)) > 0)",
                        name="reject_needs_comment"),
        Index("uq_approval_decisions_live_slot", "round_id", "slot", unique=True,
              postgresql_where=text("status <> 'reassigned'")),
        Index("uq_approval_decisions_live_approver", "round_id", "approver_id", unique=True,
              postgresql_where=text("status <> 'reassigned'")),
        Index("ix_approval_decisions_approver_status", "approver_id", "status"),
    )
