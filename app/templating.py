from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import Request
from fastapi.templating import Jinja2Templates

from .config import get_settings
from .security.csrf import csrf_token
from .security.mode import SITE_NAMES
from .services import workflow

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


def local_time(value: datetime | None, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Stored in UTC, shown in DISPLAY_TZ (Asia/Karachi)."""
    if value is None:
        return ""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(ZoneInfo(get_settings().display_tz)).strftime(fmt)


def ago(value: datetime | None) -> str:
    if value is None:
        return "never"
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    secs = int((datetime.now(timezone.utc) - value).total_seconds())
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60)):
        if secs >= size:
            return f"{secs // size}{unit} ago"
    return "just now"


def initials(name: str | None) -> str:
    parts = (name or "?").split()
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


def filesize(n: int | None) -> str:
    from .services.attachments import human_size

    return human_size(n)


templates.env.filters.update(localtime=local_time, ago=ago, initials=initials, filesize=filesize)
templates.env.globals.update(
    STATUS_LABELS=workflow.STATUS_LABELS,
    PRIORITY_LABELS=workflow.PRIORITY_LABELS,
    LEVEL_LABELS=workflow.LEVEL_LABELS,
)


def flash(request: Request, message: str, category: str = "success") -> None:
    request.session.setdefault("_flashes", []).append({"msg": message, "cat": category})


def _console_for(path: str, user) -> str:
    """V2: the layout is the signed-in user's own console (one role, no switching between consoles)."""
    if user is not None:
        return {"admin": "admin", "agent": "agent"}.get(user.role, "portal")
    return "admin" if path.startswith("/admin") else "agent" if path.startswith("/agent") else "portal"


def _mode(request: Request) -> str:
    from .security.mode import request_mode

    try:
        return request_mode(request)
    except Exception:
        return ""


def render(request: Request, name: str, status_code: int = 200, **context):
    settings = get_settings()
    has_session = "session" in request.scope
    path = request.url.path
    base = {
        "request": request,
        "user": getattr(request.state, "user", None),
        "csrf_token": csrf_token(request) if has_session else "",
        "flashes": request.session.pop("_flashes", []) if has_session else [],
        "environment": settings.environment,
        "display_tz": settings.display_tz,
        "current_url": path + ("?" + request.url.query if request.url.query else ""),
        "console": _console_for(path, getattr(request.state, "user", None)),
        "status_code": status_code,
        "now_utc": datetime.now(timezone.utc),
        "request_id": request.scope.get("state", {}).get("request_id"),
        "app_mode": _mode(request),
        "site_name": SITE_NAMES.get(_mode(request), ""),
    }
    return templates.TemplateResponse(request, name, {**base, **context}, status_code=status_code)
