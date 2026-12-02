"""Apply Active Directory state to application users (login, sync and session revalidation).

AD is authoritative for identity, enabled state and group membership. The application keeps a
copy keyed by objectGUID, plus application roles derived from the configured AD groups.
Every change is written to account_history in the caller's transaction.
"""
import logging
import uuid
from dataclasses import dataclass, field

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..models import AccountHistory, Role, User, UserRole
from ..models.base import utcnow
from ..security.request_id import current_request_id
from .directory import DirectoryAccount

log = logging.getLogger("sdl.identity")

PROFILE_FIELDS = ("username", "upn", "display_name", "email", "department", "title")


def role_group_map(db: Session) -> dict[str, Role]:
    """AD group name (lowercase) -> Role, as configured in the roles table."""
    return {r.ad_group_name.lower(): r for r in db.scalars(select(Role))}


def group_names(db: Session) -> set[str]:
    return {r.ad_group_name for r in db.scalars(select(Role))}


@dataclass
class ApplyResult:
    user: User | None
    created: bool = False
    changes: list[tuple[str, str | None, str | None]] = field(default_factory=list)
    roles_removed: bool = False
    disabled: bool = False

    @property
    def role_codes(self) -> set[str]:
        return {r.code for r in self.user.roles} if self.user else set()


def _history(db: Session, user: User, actor_id, source: str, name: str, old, new) -> None:
    db.add(AccountHistory(user_id=user.id, actor_id=actor_id, source=source, field=name,
                          old_value=None if old is None else str(old)[:2000],
                          new_value=None if new is None else str(new)[:2000],
                          request_id=current_request_id()))


def _free_username(db: Session, account: DirectoryAccount, actor_id, source: str) -> None:
    """An AD account was deleted and recreated (new objectGUID) with the same username: retire the old row."""
    other = db.scalar(select(User).where(func.lower(User.username) == account.username.lower(),
                                         User.ad_object_guid != account.object_guid))
    if other is None:
        return
    retired = f"{other.username}#{str(other.ad_object_guid)[:8]}"
    _history(db, other, actor_id, source, "username", other.username, retired)
    other.username = retired
    if other.enabled:
        _history(db, other, actor_id, source, "enabled", True, False)
        other.enabled = False
        other.session_epoch += 1
    db.flush()


def apply_directory_account(db: Session, account: DirectoryAccount, *, source: str,
                            actor_id: uuid.UUID | None = None, create: bool = True) -> ApplyResult:
    mapping = role_group_map(db)
    wanted_roles = {mapping[g.lower()] for g in account.groups if g.lower() in mapping}
    user = db.scalar(select(User).where(User.ad_object_guid == account.object_guid))
    result = ApplyResult(user=user)
    if user is None:
        if not create:
            return result
        _free_username(db, account, actor_id, source)
        user = User(ad_object_guid=account.object_guid, username=account.username, upn=account.upn,
                    display_name=account.display_name or account.username, email=account.email,
                    department=account.department, title=account.title, enabled=account.enabled, source="ad")
        db.add(user)
        db.flush()
        _history(db, user, actor_id, source, "account", None, f"linked to AD objectGUID {account.object_guid}")
        result.user, result.created = user, True
    else:
        if account.username.lower() != user.username.lower():
            _free_username(db, account, actor_id, source)
        for name in PROFILE_FIELDS:
            new = getattr(account, name) if name != "display_name" else (account.display_name or account.username)
            old = getattr(user, name)
            if (old or None) != (new or None):
                _history(db, user, actor_id, source, name, old, new)
                result.changes.append((name, old, new))
                setattr(user, name, new)
        if user.enabled != account.enabled:
            _history(db, user, actor_id, source, "enabled", user.enabled, account.enabled)
            result.changes.append(("enabled", str(user.enabled), str(account.enabled)))
            user.enabled = account.enabled
            if not account.enabled:
                result.disabled = True

    current = {r.code: r for r in user.roles}
    wanted = {r.code: r for r in wanted_roles}
    if set(current) != set(wanted):
        _history(db, user, actor_id, source, "roles", ",".join(sorted(current)) or None,
                 ",".join(sorted(wanted)) or None)
        result.changes.append(("roles", ",".join(sorted(current)), ",".join(sorted(wanted))))
        removed = set(current) - set(wanted)
        if removed:
            db.execute(delete(UserRole).where(UserRole.user_id == user.id,
                                              UserRole.role_id.in_([current[c].id for c in removed])))
            result.roles_removed = True
        for code in set(wanted) - set(current):
            db.add(UserRole(user_id=user.id, role_id=wanted[code].id, source="ad_group"))
    if result.roles_removed or result.disabled:
        user.session_epoch += 1
        _history(db, user, actor_id, source, "sessions", None, "revoked (roles removed or account disabled)")
    user.last_synced_at = utcnow()
    db.flush()
    db.expire(user, ["roles"])
    return result


def mark_missing(db: Session, user: User, *, source: str, actor_id: uuid.UUID | None = None) -> bool:
    """The user's objectGUID no longer exists in AD: disable application access."""
    if not user.enabled and not user.roles:
        return False
    if user.enabled:
        _history(db, user, actor_id, source, "enabled", True, False)
        user.enabled = False
    if user.roles:
        _history(db, user, actor_id, source, "roles", ",".join(sorted(user.role_codes)), None)
        db.execute(delete(UserRole).where(UserRole.user_id == user.id))
    user.session_epoch += 1
    _history(db, user, actor_id, source, "sessions", None, "revoked (account not found in AD)")
    user.last_synced_at = utcnow()
    db.flush()
    db.expire(user, ["roles"])
    return True
