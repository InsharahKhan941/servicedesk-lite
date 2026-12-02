"""V2 deployment modes: one package, two web apps.

employee  public app (app-sdl-prod-1): SDL-Employees only, lands on /portal
internal  private app (private endpoint, public access disabled): SDL-Agents -> /agent, SDL-Admins -> /admin

The mode is fixed per process (APP_MODE) and stored on the FastAPI app, so tests can run both
side by side. Every user has exactly one effective role (see Principal); the mode decides
which roles may sign in and keep a session. Network placement is enforced by Azure, never by
request headers such as X-Forwarded-For.
"""
from fastapi import Request

EMPLOYEE, INTERNAL = "employee", "internal"
ALLOWED_ROLES = {EMPLOYEE: frozenset({"employee"}), INTERNAL: frozenset({"agent", "admin"})}
COOKIE_NAMES = {EMPLOYEE: "sdl_session", INTERNAL: "sdl_internal"}
SITE_NAMES = {EMPLOYEE: "Employee Self-Service", INTERNAL: "IT Service Desk (internal)"}
TELEMETRY_ROLE = {EMPLOYEE: "sdl-employee", INTERNAL: "sdl-internal"}
WRONG_SITE_MESSAGE = {
    EMPLOYEE: "This site is for employees. IT staff and administrators use the internal IT Service Desk site.",
    INTERNAL: "This site is for IT staff and administrators. Employees use the Employee Self-Service site.",
}


def request_mode(request: Request) -> str:
    mode = getattr(request.app.state, "app_mode", None)
    if mode in ALLOWED_ROLES:
        return mode
    from ..config import get_settings

    return get_settings().app_mode


def role_allowed(mode: str, role: str) -> bool:
    return role in ALLOWED_ROLES.get(mode, frozenset())
