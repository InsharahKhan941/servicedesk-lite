import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Integer, String, Text, Uuid, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..config import schema_name
from ..db import Base
from .base import created_at, in_list, ts, updated_at, uuid_pk

ROLE_CODES = ("employee", "agent", "admin")
USER_SOURCES = ("ad", "dev")


class User(Base):
    """An AD identity known to the application. AD stays authoritative; no passwords are stored."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = uuid_pk()
    ad_object_guid: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, unique=True)
    username: Mapped[str] = mapped_column(String(256), nullable=False)
    upn: Mapped[str | None] = mapped_column(String(256))
    email: Mapped[str | None] = mapped_column(String(320), index=True)
    display_name: Mapped[str] = mapped_column(String(256), nullable=False)
    department: Mapped[str | None] = mapped_column(String(128))
    title: Mapped[str | None] = mapped_column(String(128))
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    source: Mapped[str] = mapped_column(String(10), nullable=False, default="ad", server_default="ad")
    session_epoch: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    last_login_at: Mapped[datetime | None] = ts()
    last_synced_at: Mapped[datetime | None] = ts()
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    roles: Mapped[list["Role"]] = relationship(secondary=f"{schema_name()}.user_roles", viewonly=True, lazy="selectin")

    __table_args__ = (
        CheckConstraint(in_list("source", USER_SOURCES), name="source"),
        Index("uq_users_username_lower", func.lower(username), unique=True),
    )

    @property
    def role_codes(self) -> set[str]:
        return {r.code for r in self.roles}

    @property
    def is_it_agent(self) -> bool:
        """V2: exactly the IT Agent role (SDL-Agents). Only agents can be team members, engineers or approvers."""
        return self.role_codes == {"agent"}

    @property
    def role_conflict(self) -> bool:
        return len(self.role_codes) > 1


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    ad_group_name: Mapped[str] = mapped_column(String(256), nullable=False, unique=True)
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    __table_args__ = (CheckConstraint(in_list("code", ROLE_CODES), name="code"),)


class UserRole(Base):
    __tablename__ = "user_roles"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    role_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("roles.id"), primary_key=True)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="ad_group", server_default="ad_group")
    granted_at: Mapped[datetime] = created_at()

    __table_args__ = (Index("ix_user_roles_role_id", "role_id"),)


class Team(Base):
    """Assignment group, e.g. Service Desk, Network Operations."""

    __tablename__ = "teams"

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    members: Mapped[list["User"]] = relationship(secondary=f"{schema_name()}.team_members", viewonly=True, lazy="selectin",
                                                 primaryjoin="and_(Team.id == TeamMember.team_id, TeamMember.is_active)",
                                                 secondaryjoin="TeamMember.user_id == User.id")


class TeamMember(Base):
    __tablename__ = "team_members"

    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("teams.id"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    added_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    added_at: Mapped[datetime] = created_at()
    # Removed members keep their row (is_active = false) so past tickets keep their engineer.
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    removed_at: Mapped[datetime | None] = ts()
    removed_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))

    __table_args__ = (Index("ix_team_members_user_id", "user_id"),)
