"""Compact service-health indicators for the admin dashboard (V2-4 design I).

Cheap and non-blocking by design: the dashboard must render quickly even when a dependency is down.
* PostgreSQL: the page itself just queried it; the TLS mode comes from settings.
* Active Directory: the outcome of the last directory synchronization (no live bind per page view).
* Blob Storage: a one-item listing with the app's own identity, cached for two minutes per worker.
Live, detailed checks stay on Administration → System Health.
"""
import threading
import time
from dataclasses import dataclass

from ..config import get_settings

BLOB_CACHE_SECONDS = 120
_lock = threading.Lock()
_blob = {"checked": 0.0, "ok": None, "detail": ""}


@dataclass
class Indicator:
    name: str
    state: str          # ok | warn | fail
    detail: str


def _blob_status() -> tuple[bool, str]:
    now = time.monotonic()
    if _blob["ok"] is not None and now - _blob["checked"] < BLOB_CACHE_SECONDS:
        return _blob["ok"], _blob["detail"]
    if not _lock.acquire(blocking=False):
        return bool(_blob["ok"]), _blob["detail"] or "checking"
    try:
        from ..storage import StorageUnavailable, get_store

        try:
            next(iter(get_store().list("_diagnostics/")), None)
            ok, detail = True, f"container '{get_settings().storage_container}' reachable"
        except StorageUnavailable as exc:
            ok, detail = False, f"not reachable ({str(exc)[:80]})"
        except Exception as exc:  # pragma: no cover - unexpected SDK error
            ok, detail = False, f"not reachable ({type(exc).__name__})"
        _blob.update(checked=time.monotonic(), ok=ok, detail=detail)
        return ok, detail
    finally:
        _lock.release()


_real_blob_status = _blob_status


def reset_cache() -> None:
    _blob.update(checked=0.0, ok=None, detail="")


def indicators(last_sync, last_run) -> list[Indicator]:
    s = get_settings()
    out = [Indicator("PostgreSQL", "ok", f"connected · TLS {s.db_sslmode}")]
    if not s.directory_sync_enabled:
        out.append(Indicator("Active Directory", "warn", "sign-in only; synchronization not configured"))
    elif last_run is not None and last_run.status != "success":
        out.append(Indicator("Active Directory", "fail", f"last synchronization {last_run.status}"
                                                          f"{' (' + last_run.error_category + ')' if last_run.error_category else ''}"))
    elif last_sync is not None:
        out.append(Indicator("Active Directory", "ok", f"{s.ldap_tls_mode.upper()} · last sync succeeded"))
    else:
        out.append(Indicator("Active Directory", "warn", "no synchronization has run yet"))
    ok, detail = _blob_status()
    out.append(Indicator("Blob Storage", "ok" if ok else "fail", detail))
    return out
