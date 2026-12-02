"""V2-3 directory synchronisation: run history (append-only) and runtime application settings."""
import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from .base import in_list, ts, updated_at, uuid_pk

SYNC_TRIGGERS = ("manual", "automatic")
SYNC_STATUSES = ("success", "failed", "blocked")


class DirectorySyncRun(Base):
    """One directory synchronisation attempt. Written once, when the run ends; never updated
    (append-only like the audit log), so the history can't be rewritten."""

    __tablename__ = "directory_sync_runs"

    id: Mapped[uuid.UUID] = uuid_pk()
    trigger: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False)
    started_at: Mapped[datetime] = ts(nullable=False)
    finished_at: Mapped[datetime] = ts(nullable=False)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    scanned: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    updated: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    disabled: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    roles_removed: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    conflicts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    errors: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    error_category: Mapped[str | None] = mapped_column(String(40))
    error_message: Mapped[str | None] = mapped_column(Text)
    details: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")

    __table_args__ = (
        CheckConstraint(in_list("trigger", SYNC_TRIGGERS), name="trigger"),
        CheckConstraint(in_list("status", SYNC_STATUSES), name="status"),
        CheckConstraint("finished_at >= started_at", name="finished_after_start"),
        Index("ix_directory_sync_runs_started_at", "started_at"),
    )


class AppSetting(Base):
    """Settings administrators change at runtime (for example the directory sync interval).
    Secrets never go here; they stay in App Service settings / Key Vault."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[dict | int | bool | str] = mapped_column(JSONB, nullable=False)
    updated_at: Mapped[datetime] = updated_at()
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
