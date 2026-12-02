"""Friendly error responses: HTML for pages, JSON for /health and API paths. Never a stack trace."""
import logging
from html import escape

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from urllib.parse import quote

from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy.exc import DBAPIError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from starlette.exceptions import HTTPException as StarletteHTTPException

from .security.permissions import Forbidden, LoginRequired
from .templating import render

log = logging.getLogger("sdl.errors")

TITLES = {
    400: ("Bad request", "The request could not be understood. Check the form and try again."),
    403: ("Access denied", "You do not have permission to do that."),
    404: ("Not found", "The page or record you asked for does not exist, or you cannot see it."),
    405: ("Not allowed", "That action is not allowed here."),
    409: ("Conflict", "The record was changed by someone else. Reload and try again."),
    413: ("File too large", "The file is larger than the allowed size."),
    500: ("Something went wrong", "An unexpected error occurred. The IT team has been notified in the logs."),
    503: ("Service temporarily unavailable",
          "A required service (such as the database) is not responding. Please try again in a few minutes."),
}


def _wants_json(request: Request) -> bool:
    path = request.url.path
    return path.startswith(("/health", "/api/", "/static/")) or "application/json" in request.headers.get("accept", "")


def error_response(request: Request, status_code: int, detail: str | None = None):
    title, default_message = TITLES.get(status_code, TITLES[500] if status_code >= 500 else TITLES[400])
    message = detail if (detail and status_code < 500) else default_message
    if _wants_json(request):
        return JSONResponse({"error": title, "detail": message,
                             "request_id": request.scope.get("state", {}).get("request_id")},
                            status_code=status_code)
    try:
        return render(request, "errors/error.html", status_code=status_code, title=title, message=message)
    except Exception:
        # e.g. the signed-in user's row was expired by a rollback and the session is closed:
        # show the same page without the user header rather than an empty response.
        request.state.user = None
        try:
            return render(request, "errors/error.html", status_code=status_code, title=title, message=message)
        except Exception:
            log.exception("Error page could not be rendered")
            return HTMLResponse(f"<!doctype html><title>{escape(title)}</title><h1>{escape(title)}</h1>"
                                f"<p>{escape(message)}</p>", status_code=status_code)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(LoginRequired)
    async def login_required(request: Request, exc: LoginRequired):
        if _wants_json(request):
            return JSONResponse({"error": "Sign-in required"}, status_code=401)
        target = request.url.path + (("?" + request.url.query) if request.url.query else "")
        return RedirectResponse(f"/login?next={quote(target, safe='')}", status_code=303)

    @app.exception_handler(Forbidden)
    async def forbidden(request: Request, exc: Forbidden):
        return error_response(request, 403, exc.message)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        detail = exc.detail if isinstance(exc.detail, str) and exc.detail not in ("Not Found", "Method Not Allowed") else None
        response = error_response(request, exc.status_code, detail)
        for key, value in (exc.headers or {}).items():
            response.headers[key] = value
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        return error_response(request, 400)

    async def database_unavailable(request: Request, exc: Exception):
        log.error("Database unavailable on %s %s: %s", request.method, request.url.path, exc)
        return error_response(request, 503)

    for exc_type in (OperationalError, PoolTimeout):
        app.add_exception_handler(exc_type, database_unavailable)

    @app.exception_handler(DBAPIError)
    async def database_error(request: Request, exc: DBAPIError):
        if exc.connection_invalidated:
            return await database_unavailable(request, exc)
        log.exception("Database error on %s %s", request.method, request.url.path)
        return error_response(request, 500)

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception):
        log.exception("Unhandled error on %s %s", request.method, request.url.path)
        return error_response(request, 500)
