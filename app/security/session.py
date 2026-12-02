"""Signed-cookie sessions with server-side revocation.

The cookie only holds the user id, the user's session epoch and timestamps. Every request:
* reloads the user from PostgreSQL (disabled users and removed roles take effect immediately),
* compares the epoch (bumped on role removal, AD disable, sync, or admin "revoke sessions"),
* enforces the absolute lifetime (SESSION_MAX_HOURS),
* for AD users, re-checks AD with the service account every AUTHZ_REVALIDATE_MINUTES.
If AD is unreachable during revalidation the session continues until its absolute expiry
(availability during VPN outages); changes are applied on the next successful check.
"""
import logging
import secrets
import time
import uuid
from dataclasses import dataclass

from fastapi import Request
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import User
from .csrf import rotate_csrf

log = logging.getLogger("sdl.session")

ROLE_RANK = {"employee": 1, "agent": 2, "admin": 3}
ROLE_CONFLICT = "role_conflict"


def _now() -> int:
    return int(time.time())


@dataclass
class Principal:
    """The signed-in user. V2: exactly ONE effective role (employee, agent or admin).

    No inheritance: an administrator is not an IT agent and has no employee portal; an agent has
    no administration. A user mapped to several SDL groups is a conflict and never gets a Principal.
    """
    user: User
    roles: frozenset[str]

    @property
    def id(self) -> uuid.UUID:
        return self.user.id

    @property
    def role(self) -> str:
        return next(iter(self.roles)) if len(self.roles) == 1 else ""

    @property
    def is_agent(self) -> bool:
        return self.role == "agent"

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_employee(self) -> bool:
        return self.role == "employee"

    @property
    def top_role(self) -> str:  # kept for templates/logs written before V2
        return self.role

    @property
    def landing_url(self) -> str:
        return {"admin": "/admin", "agent": "/agent"}.get(self.role, "/portal")

    def has(self, role: str) -> bool:
        """Exact role check (V2: no capability inheritance between roles)."""
        return bool(self.role) and self.role == role


def start_session(request: Request, user: User, method: str) -> None:
    request.session.clear()
    now = _now()
    request.session.update({"uid": str(user.id), "ep": user.session_epoch, "iat": now, "rv": now,
                            "m": method, "sid": secrets.token_hex(8)})
    rotate_csrf(request)


def end_session(request: Request) -> None:
    request.session.clear()


def _revoke(request: Request, db: Session, user: User | None, reason: str) -> None:
    from ..services.audit import audit_now

    sid = request.session.get("sid")
    end_session(request)
    audit_now(db, "session.revoked", "success", request=request, actor_id=user.id if user else None,
              actor_username=user.username if user else None, target_type="user",
              target_id=user.id if user else None, detail={"reason": reason, "session": sid})


def _revalidate(request: Request, db: Session, user: User) -> bool:
    """Returns False if the user lost access."""
    from ..auth.directory import DirectoryError
    from ..auth.identity import apply_directory_account, mark_missing
    from ..auth.sync import open_service_directory

    try:
        with open_service_directory(db) as directory:
            account = directory.by_guid(user.ad_object_guid)
    except DirectoryError as exc:
        log.warning("Session revalidation skipped for %s: directory %s", user.username, exc.category)
        request.session["rv"] = _now()
        return True
    if account is None:
        mark_missing(db, user, source="ad_sync")
    else:
        apply_directory_account(db, account, source="ad_sync", create=False)
    db.commit()
    request.session["rv"] = _now()
    return user.enabled and bool(user.roles) and user.session_epoch == request.session.get("ep")


def load_principal(request: Request, db: Session) -> Principal | None:
    data = request.session
    uid = data.get("uid")
    if not uid:
        return None
    settings = get_settings()
    now = _now()
    try:
        user = db.get(User, uuid.UUID(uid))
    except (ValueError, TypeError):
        user = None
    if user is None:
        end_session(request)
        return None
    if now - int(data.get("iat", 0)) > settings.session_max_hours * 3600:
        _revoke(request, db, user, "expired")
        return None
    if user.source == "dev" and not settings.dev_login_enabled:
        _revoke(request, db, user, "dev_login_disabled")
        return None
    if not user.enabled:
        _revoke(request, db, user, "account_disabled")
        return None
    if data.get("ep") != user.session_epoch:
        _revoke(request, db, user, "epoch_changed")
        return None
    if user.source == "ad" and settings.directory_sync_enabled \
            and now - int(data.get("rv", 0)) > settings.authz_revalidate_minutes * 60:
        if not _revalidate(request, db, user):
            _revoke(request, db, user, "revalidation_failed")
            return None
    roles = frozenset(user.role_codes)
    if not roles:
        _revoke(request, db, user, "no_roles")
        return None
    if len(roles) > 1:  # several mapped SDL groups: fail closed until AD is corrected
        _revoke(request, db, user, ROLE_CONFLICT)
        return None
    from .mode import request_mode, role_allowed

    if not role_allowed(request_mode(request), next(iter(roles))):  # e.g. promoted to agent while on the public app
        _revoke(request, db, user, "wrong_site")
        return None
    return Principal(user=user, roles=roles)
