"""Small in-memory login throttle (per Gunicorn worker).

Stops password guessing through the app and protects AD accounts from lockout caused by it.
AD's own lockout policy remains the authoritative control.
"""
import threading
import time
from collections import defaultdict, deque

WINDOW_SECONDS = 300
MAX_PER_USERNAME = 5
MAX_PER_IP = 20

_lock = threading.Lock()
_failures: dict[str, deque] = defaultdict(deque)


def _prune(key: str, now: float) -> deque:
    q = _failures[key]
    while q and now - q[0] > WINDOW_SECONDS:
        q.popleft()
    return q


def is_blocked(ip: str | None, username: str) -> bool:
    now = time.monotonic()
    with _lock:
        return (len(_prune(f"u:{ip}:{username.lower()}", now)) >= MAX_PER_USERNAME
                or len(_prune(f"i:{ip}", now)) >= MAX_PER_IP)


def record_failure(ip: str | None, username: str) -> None:
    now = time.monotonic()
    with _lock:
        _prune(f"u:{ip}:{username.lower()}", now).append(now)
        _prune(f"i:{ip}", now).append(now)


def reset(ip: str | None, username: str) -> None:
    with _lock:
        _failures.pop(f"u:{ip}:{username.lower()}", None)


def clear_all() -> None:
    with _lock:
        _failures.clear()
