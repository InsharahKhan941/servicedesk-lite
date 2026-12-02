from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth.login import LoginError, dev_login, ldap_login
from ..config import get_settings
from ..db import get_db
from ..models import User
from ..security.csrf import verify_csrf
from ..security.permissions import get_principal
from ..security.mode import ALLOWED_ROLES, request_mode
from ..security.session import Principal, end_session
from ..services.audit import audit_now
from ..templating import render

router = APIRouter()


def _safe_next(value: str | None, fallback: str) -> str:
    if value and value.startswith("/") and not value.startswith("//") and "\\" not in value:
        return value
    return fallback


def _dev_users(request: Request, db: Session) -> list[User]:
    """Local development only: the development users whose single role belongs to this site."""
    if not get_settings().dev_login_enabled:
        return []
    allowed = ALLOWED_ROLES[request_mode(request)]
    return [u for u in db.scalars(select(User).where(User.source == "dev", User.enabled).order_by(User.display_name))
            if len(u.role_codes) == 1 and u.role_codes <= allowed]


def _login_page(request: Request, db: Session, status_code: int = 200, **ctx):
    settings = get_settings()
    ctx.setdefault("next_url", request.query_params.get("next", ""))
    return render(request, "login.html", status_code=status_code, dev_users=_dev_users(request, db),
                  ldap_enabled=settings.auth_mode == "ldap", domain=settings.ldap_domain, **ctx)


@router.get("/")
def home(principal: Principal | None = Depends(get_principal)):
    return RedirectResponse(principal.landing_url if principal else "/login", status_code=303)


@router.get("/login")
def login_page(request: Request, principal: Principal | None = Depends(get_principal), db: Session = Depends(get_db)):
    if principal:
        return RedirectResponse(principal.landing_url, status_code=303)
    return _login_page(request, db)


@router.post("/login", dependencies=[Depends(verify_csrf)])
def login(request: Request, username: str = Form(""), password: str = Form(""), dev_user_id: str = Form(""),
          next: str = Form(""), db: Session = Depends(get_db)):
    settings = get_settings()
    try:
        if dev_user_id:
            result = dev_login(db, request, dev_user_id)
        elif settings.auth_mode == "ldap":
            result = ldap_login(db, request, username, password)
        else:
            raise LoginError("ldap_disabled", "Directory sign-in is not enabled in this environment.")
    except LoginError as exc:
        status = 503 if exc.category.startswith("directory_") else 400 if exc.category == "invalid_username" \
            else 403 if exc.category in ("wrong_site", "role_conflict") else 401
        return _login_page(request, db, status_code=status, error=exc.message, username=username, next_url=next)
    from ..security.session import Principal as P

    landing = P(user=result.user, roles=frozenset(result.roles)).landing_url
    return RedirectResponse(_safe_next(next, landing), status_code=303)


@router.post("/logout", dependencies=[Depends(verify_csrf)])
def logout(request: Request, principal: Principal | None = Depends(get_principal), db: Session = Depends(get_db)):
    if principal:
        audit_now(db, "logout", "success", request=request, actor_id=principal.id,
                  actor_username=principal.user.username, target_type="user", target_id=principal.id)
    end_session(request)
    return RedirectResponse("/login", status_code=303)
