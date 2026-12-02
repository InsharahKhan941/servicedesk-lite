"""ServiceDesk Lite web application.

One package, two web apps (V2). APP_MODE decides what this process serves:
  employee  public self-service app: /portal for SDL-Employees only
  internal  private IT/admin app:    /agent for SDL-Agents, /admin for SDL-Admins
Both share /login, /logout, /attachments, /health and /robots.txt. Routes of the other mode are
simply not mounted (404). Gunicorn loads `app.main:app`; tests build both modes with create_app().
"""
import sys

from .config import ConfigError, get_settings

try:
    settings = get_settings()
except ConfigError as exc:
    print(exc, file=sys.stderr, flush=True)
    raise SystemExit(1) from None

from .logging_config import setup_logging  # noqa: E402

setup_logging(settings.log_level)

from .security.mode import COOKIE_NAMES, EMPLOYEE, INTERNAL, SITE_NAMES, TELEMETRY_ROLE  # noqa: E402
from .telemetry import setup_telemetry  # noqa: E402

setup_telemetry(settings.appinsights_connection_string, settings.appinsights_sampling_ratio,
                TELEMETRY_ROLE[settings.app_mode])

import logging  # noqa: E402
from contextlib import asynccontextmanager  # noqa: E402
from pathlib import Path  # noqa: E402

from fastapi import FastAPI  # noqa: E402
from fastapi.responses import PlainTextResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from starlette.middleware.sessions import SessionMiddleware  # noqa: E402
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware  # noqa: E402

from .errors import register_error_handlers  # noqa: E402
from .routers import admin, agent, attachments, auth, changes, health, portal  # noqa: E402
from .security.headers import SecurityHeadersMiddleware  # noqa: E402
from .security.request_id import RequestIdMiddleware  # noqa: E402
from .security.upload_limit import UploadLimitMiddleware  # noqa: E402
from .services.attachments import MAX_FILES_PER_UPLOAD, request_limit_bytes  # noqa: E402
from .telemetry import instrument_app  # noqa: E402
from .auth.sync_scheduler import SyncScheduler, should_schedule  # noqa: E402

log = logging.getLogger("sdl")
ROBOTS = "User-agent: *\nDisallow: /\n"  # courtesy only; access control is RBAC + Azure networking


def create_app(mode: str | None = None, session_secret: str | None = None) -> FastAPI:
    settings = get_settings()
    mode = mode or settings.app_mode
    if mode not in (EMPLOYEE, INTERNAL):
        raise ValueError(f"unknown APP_MODE {mode!r}")
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # V2-3: automatic directory sync, internal app only (one thread per worker, DB-locked runs)
        scheduler = SyncScheduler(settings.directory_sync_check_seconds) if should_schedule(mode) else None
        app.state.sync_scheduler = scheduler
        if scheduler:
            scheduler.start()
        try:
            yield
        finally:
            if scheduler:
                scheduler.stop()

    app = FastAPI(title=f"ServiceDesk Lite ({SITE_NAMES[mode]})", docs_url=None, redoc_url=None, openapi_url=None,
                  lifespan=lifespan)
    app.state.app_mode = mode
    app.state.sync_scheduler = None

    # Middleware runs outermost-first in the reverse order of registration:
    # ProxyHeaders -> RequestId -> SecurityHeaders -> Session -> UploadLimit -> routes
    app.add_middleware(
        UploadLimitMiddleware,
        limit_bytes=request_limit_bytes,
        message=lambda: (f"The upload is too large. Each file can be up to {get_settings().max_upload_mb} MB, "
                         f"with up to {MAX_FILES_PER_UPLOAD} files at a time. Nothing was saved."),
    )
    # Host-only cookie (no Domain attribute), a different name and secret per app: a session from one
    # app is never accepted by the other.
    app.add_middleware(
        SessionMiddleware,
        secret_key=session_secret or settings.session_secret,
        session_cookie=COOKIE_NAMES[mode],
        max_age=settings.session_max_hours * 3600,
        same_site="lax",
        https_only=settings.is_production,
    )
    app.add_middleware(SecurityHeadersMiddleware, hsts=settings.is_production)
    app.add_middleware(RequestIdMiddleware)
    # App Service terminates HTTPS and forwards X-Forwarded-Proto/For. The forwarded client address is
    # used for audit and sign-in throttling only, never for authorisation.
    app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")

    register_error_handlers(app)
    instrument_app(app)
    app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")

    @app.get("/robots.txt", include_in_schema=False)
    def robots():
        return PlainTextResponse(ROBOTS)

    app.include_router(health.router)
    mode_routers = (portal.router,) if mode == EMPLOYEE else (agent.router, changes.router, admin.router)
    for router in (auth.router, *mode_routers, attachments.router):
        app.include_router(router)
    return app


app = create_app()

if settings.dev_login_enabled:
    log.warning("AUTH_MODE=dev: development login is enabled (local environment only).")
log.info("ServiceDesk Lite started (app_mode=%s, environment=%s, auth_mode=%s, db_sslmode=%s, ldap_tls=%s)",
         settings.app_mode, settings.environment, settings.auth_mode, settings.db_sslmode, settings.ldap_tls_mode)
