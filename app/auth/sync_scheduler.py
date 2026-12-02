"""Automatic directory synchronisation (internal web app only, V2-3).

Each Gunicorn worker of the internal app runs one daemon thread. Every DIRECTORY_SYNC_CHECK_SECONDS
(default 60, with a random start offset so workers don't line up) it reads the admin settings and
the last run. When the interval has elapsed it calls run_directory_sync(), which takes the
PostgreSQL advisory lock and re-checks that the run is still due *inside* the lock. So with any
number of workers, exactly one sync runs per interval; the others get "already running" or
"not due" and do nothing.

Database connections: the thread borrows ONE connection from its worker's existing pool (2 + 1)
only while it checks or runs; it never opens connections of its own. See V2_CHANGES.md (budget).
The employee app never starts this thread.
"""
import logging
import random
import threading

from ..config import get_settings
from ..db import session_factory
from ..models.base import utcnow
from .sync import next_due, run_directory_sync

log = logging.getLogger("sdl.sync.scheduler")


class SyncScheduler:
    def __init__(self, check_seconds: int):
        self.check_seconds = check_seconds
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is None:
            self._thread = threading.Thread(target=self._loop, name="sdl-directory-sync", daemon=True)
            self._thread.start()
            log.info("Automatic directory sync scheduler started (check every %ss)", self.check_seconds)

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=10)

    def _loop(self) -> None:
        if self._stop.wait(random.uniform(1, self.check_seconds)):
            return
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception:  # pragma: no cover - logged, the loop keeps going
                log.exception("Directory sync check failed")
            if self._stop.wait(self.check_seconds):
                return

    def tick(self) -> str:
        """One check. Returns what happened (for tests and logs)."""
        if not get_settings().directory_sync_enabled:
            return "not_configured"
        with session_factory()() as db:
            due = next_due(db)
            if due is None:
                return "disabled"
            if due > utcnow():
                return "not_due"
            return run_directory_sync(db, trigger="automatic").status


def should_schedule(app_mode: str) -> bool:
    s = get_settings()
    return app_mode == "internal" and s.directory_sync_scheduler and s.directory_sync_enabled
