import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, SmallInteger, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from .base import created_at, updated_at, uuid_pk


CATEGORY_KINDS = ("incident", "request")


class Category(Base):
    """An incident category (kind='incident') or a service request type (kind='request')."""

    __tablename__ = "categories"

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    kind: Mapped[str] = mapped_column(String(10), nullable=False, default="incident", server_default="incident")
    description: Mapped[str | None] = mapped_column(Text)
    default_team_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("teams.id", ondelete="SET NULL"))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    __table_args__ = (
        CheckConstraint("kind IN ('incident', 'request')", name="kind"),
        UniqueConstraint("kind", "name", name="uq_categories_kind_name"),
    )


class SlaPolicy(Base):
    """Response and resolution targets per priority (P1-P4), 24x7 clock."""

    __tablename__ = "sla_policies"

    id: Mapped[uuid.UUID] = uuid_pk()
    priority: Mapped[int] = mapped_column(SmallInteger, nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    response_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    resolution_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    __table_args__ = (
        CheckConstraint("priority BETWEEN 1 AND 4", name="priority"),
        CheckConstraint("response_minutes > 0 AND resolution_minutes >= response_minutes", name="targets"),
    )
