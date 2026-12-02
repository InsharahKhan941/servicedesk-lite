"""Public health endpoints. They reveal no hosts, versions or error details.

/health/live   process is running (no dependency checks)
/health/ready  the database answers (SELECT 1) within 3 seconds; 503 otherwise
/health        alias of /health/live

Readiness never piles up probes during an outage: at most one database probe runs at a
time and its result is reused for CACHE_SECONDS. Callers arriving while a probe is running
get the last result.

V2 connection budget: the probe borrows a connection from the app's own pool instead of
opening an extra one, so a worker never holds more than DB_POOL_SIZE + DB_MAX_OVERFLOW
connections. When every pooled connection is busy, no probe is started and the last result is kept.
Per-dependency detail is for administrators only (Admin > System health, `python -m app.cli check`).
"""
import logging
import threading
import time

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from ..db import get_engine

log = logging.getLogger("sdl.health")
router = APIRouter(include_in_schema=False)
PROBE_TIMEOUT = 3
CACHE_SECONDS = 5
NO_CACHE = {"Cache-Control": "no-store"}

_lock = threading.Lock()
_state = {"ok": False, "checked": 0.0}


def _probe_engine():
    return get_engine()


def _pool_full(engine) -> bool:
    pool = getattr(engine, "pool", None)
    try:
        return pool.checkedout() >= pool.size() + max(pool._max_overflow, 0)
    except Exception:  # not a QueuePool (tests use fakes)
        return False


def database_ready() -> bool:
    now = time.monotonic()
    if now - _state["checked"] < CACHE_SECONDS:
        return _state["ok"]
    if not _lock.acquire(blocking=False):  # a probe is already running: don't start another
        return _state["ok"]
    try:
        engine = _probe_engine()
        if _pool_full(engine):  # all pooled connections busy: keep the last result, open nothing extra
            return _state["ok"]
        try:
            with engine.connect() as conn:
                conn.execute(text(f"SET statement_timeout = {PROBE_TIMEOUT * 1000}"))
                conn.execute(text("SELECT 1"))
                conn.execute(text("RESET statement_timeout"))
            ok = True
        except Exception as exc:
            log.error("Readiness: database check failed: %s", exc)
            ok = False
        _state.update(ok=ok, checked=time.monotonic())
        return ok
    finally:
        _lock.release()


def reset_cache() -> None:
    _state.update(ok=False, checked=0.0)


@router.get("/health/live")
@router.get("/health")
def live():
    return JSONResponse({"status": "alive"}, headers=NO_CACHE)


@router.get("/health/ready")
def ready():
    if database_ready():
        return JSONResponse({"status": "ready"}, headers=NO_CACHE)
    return JSONResponse({"status": "not_ready"}, status_code=503, headers=NO_CACHE)
