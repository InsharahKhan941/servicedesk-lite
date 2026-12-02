"""Sign-in flows. Production: Active Directory over verified LDAPS only. Local: optional dev login."""
import logging
import uuid
from dataclasses import dataclass

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import User
from ..models.base import utcnow
from ..security import throttle
from ..security.session import start_session
from ..services.audit import audit, audit_now, client_ip
from .directory import AuthenticationFailed, DirectoryUnavailable, authenticate, parse_login_name
from .identity import apply_directory_account, group_names

log = logging.getLogger("sdl.login")

UNAVAILABLE = "Login service unavailable – cannot reach company directory. Please try again later."
GENERIC = "Incorrect username or password."
MESSAGES = {
    "empty_password": "Enter your password.",
    "invalid_username": "Enter your username, for example ali.khan or ali.khan@cryptiq.internal.",
    "wrong_domain": GENERIC,
    "must_change_password": "Your password must be changed before you can sign in. "
                            "Change it on a domain computer (Ctrl+Alt+Del), then try again.",
    "password_expired": "Your password has expired. Change it on a domain computer, then try again.",
    "account_locked": "Your account is locked. Contact the IT service desk.",
    "account_disabled": "Your account cannot sign in. Contact the IT service desk.",
    "account_expired": "Your account cannot sign in. Contact the IT service desk.",
    "no_application_role": "Your account is not allowed to use ServiceDesk Lite. "
                           "Ask IT to add you to SDL-Employees.",
    "throttled": "Too many failed attempts. Wait 5 minutes and try again.",
    "role_conflict": "Your account is in more than one ServiceDesk Lite group (SDL-Employees, SDL-Agents, "
                     "SDL-Admins). Each person must be in exactly one. Ask IT to correct your group membership.",
}


class LoginError(Exception):
    def __init__(self, category: str, message: str):
        super().__init__(message)
        self.category = category
        self.message = message


@dataclass
class LoginResult:
    user: User
    roles: set[str]


def _fail(db: Session, request: Request, username: str, category: str, *, user: User | None = None,
          count_failure: bool = True) -> LoginError:
    if count_failure:
        throttle.record_failure(client_ip(request), username)
    audit_now(db, "login.failure", "failure", request=request, actor_id=user.id if user else None,
              actor_username=username, target_type="user", target_id=user.id if user else None,
              detail={"reason": category, "method": "ldap"})
    log.info("Login failed for %s: %s", username or "-", category)
    return LoginError(category, MESSAGES.get(category, GENERIC))


def _check_role_and_site(db: Session, request: Request, audit_name: str, user: User, roles: set[str],
                         method: str) -> None:
    """V2: exactly one mapped role, and that role must belong to this site. No session otherwise."""
    from ..security.mode import WRONG_SITE_MESSAGE, request_mode, role_allowed

    if len(roles) > 1:
        db.commit()  # keep the directory refresh; the conflict stays visible to administrators
        audit_now(db, "login.failure", "denied", request=request, actor_id=user.id, actor_username=audit_name,
                  target_type="user", target_id=user.id,
                  detail={"reason": "role_conflict", "roles": sorted(roles), "method": method})
        log.warning("Login refused for %s: mapped to several SDL roles %s", audit_name, sorted(roles))
        raise LoginError("role_conflict", MESSAGES["role_conflict"])
    mode = request_mode(request)
    role = next(iter(roles))
    if not role_allowed(mode, role):
        db.commit()
        audit_now(db, "login.failure", "denied", request=request, actor_id=user.id, actor_username=audit_name,
                  target_type="user", target_id=user.id,
                  detail={"reason": "wrong_site", "role": role, "site": mode, "method": method})
        log.info("Login refused for %s: role %s is not allowed on the %s site", audit_name, role, mode)
        raise LoginError("wrong_site", WRONG_SITE_MESSAGE[mode])


def ldap_login(db: Session, request: Request, raw_username: str, password: str) -> LoginResult:
    settings = get_settings()
    username = (raw_username or "").strip()[:256]
    ip = client_ip(request)
    if not username:
        raise LoginError("invalid_username", MESSAGES["invalid_username"])
    try:
        audit_name = parse_login_name(username, settings).username_for_audit
    except AuthenticationFailed as exc:
        raise _fail(db, request, username, exc.category, count_failure=False) from None
    if not password:  # never contact AD with an empty password (it would be an anonymous bind)
        raise _fail(db, request, audit_name, "empty_password", count_failure=False)
    if throttle.is_blocked(ip, audit_name):
        raise _fail(db, request, audit_name, "throttled", count_failure=False)
    try:
        account = authenticate(username, password, settings, group_names(db))
    except AuthenticationFailed as exc:
        raise _fail(db, request, audit_name, exc.category) from None
    except DirectoryUnavailable as exc:
        audit_now(db, "login.failure", "failure", request=request, actor_username=audit_name,
                  detail={"reason": f"directory_{exc.category}", "method": "ldap"})
        raise LoginError(f"directory_{exc.category}", UNAVAILABLE) from None

    existing = db.scalar(select(User).where(User.ad_object_guid == account.object_guid))
    if not account.enabled:
        raise _fail(db, request, audit_name, "account_disabled", user=existing)
    result = apply_directory_account(db, account, source="ad_login", create=bool(account.groups) or existing is not None)
    roles = result.role_codes
    if not roles:
        db.commit()  # keeps any revocation of previously held roles
        raise _fail(db, request, audit_name, "no_application_role", user=result.user)
    user = result.user
    _check_role_and_site(db, request, audit_name, user, roles, "ldap")
    user.last_login_at = utcnow()
    audit(db, "login.success", "success", request=request, actor_id=user.id, actor_username=user.username,
          target_type="user", target_id=user.id,
          detail={"method": "ldap", "roles": sorted(roles), "first_login": result.created,
                  "directory_changes": [c[0] for c in result.changes]})
    db.commit()
    throttle.reset(ip, audit_name)
    start_session(request, user, "ldap")
    log.info("Login succeeded for %s (%s)", user.username, ",".join(sorted(roles)))
    return LoginResult(user=user, roles=roles)


def dev_login(db: Session, request: Request, user_id: str) -> LoginResult:
    """Local development only: refused unless ENVIRONMENT=local, AUTH_MODE=dev and ALLOW_DEV_LOGIN=true."""
    settings = get_settings()
    if not settings.dev_login_enabled:
        audit_now(db, "login.failure", "denied", request=request, detail={"reason": "dev_login_disabled"})
        raise LoginError("dev_login_disabled", "Development sign-in is disabled.")
    try:
        user = db.get(User, uuid.UUID(user_id))
    except (ValueError, TypeError):
        user = None
    if user is None or user.source != "dev" or not user.enabled or not user.roles:
        audit_now(db, "login.failure", "failure", request=request, actor_username=str(user_id)[:64],
                  detail={"reason": "unknown_dev_user", "method": "dev"})
        raise LoginError("unknown_dev_user", "Choose a development user.")
    _check_role_and_site(db, request, user.username, user, set(user.role_codes), "dev")
    user.last_login_at = utcnow()
    audit(db, "login.success", "success", request=request, actor_id=user.id, actor_username=user.username,
          target_type="user", target_id=user.id, detail={"method": "dev", "roles": sorted(user.role_codes)})
    db.commit()
    start_session(request, user, "dev")
    return LoginResult(user=user, roles=set(user.role_codes))
