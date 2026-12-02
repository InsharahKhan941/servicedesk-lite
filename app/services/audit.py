"""Append-only application audit events (audit_logs). Never pass passwords, tokens or cookies."""
import ipaddress
import logging
import re
import uuid

from fastapi import Request
from sqlalchemy.orm import Session

from ..models import AuditLog
from ..security.request_id import current_request_id

log = logging.getLogger("sdl.audit")
_FORBIDDEN_KEYS = re.compile(r"(?i)pass|secret|token|cookie|session|authorization|credential")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def client_ip(request: Request | None) -> str | None:
    """Client address after ProxyHeadersMiddleware. App Service may append ':port' to IPv4."""
    if request is None or request.client is None:
        return None
    host = request.client.host or ""
    if host.count(":") == 1:
        host = host.split(":")[0]
    host = host.strip("[]")
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        return None


def clean_username(value: str | None) -> str | None:
    if not value:
        return None
    return _CONTROL.sub("", value).strip()[:256] or None


def _scalar(value, limit: int):
    if isinstance(value, str):
        return _CONTROL.sub("", value)[:limit]
    return value if isinstance(value, (int, float, bool)) or value is None else str(value)[:limit]


def _clean_detail(detail: dict | None, depth: int = 0) -> dict | None:
    if not detail:
        return None
    out = {}
    for key, value in detail.items():
        if _FORBIDDEN_KEYS.search(str(key)):
            continue
        if isinstance(value, dict) and depth == 0:  # one nested level, e.g. {"changes": {"name": [old, new]}}
            out[str(key)] = _clean_detail(value, depth + 1) or {}
        elif isinstance(value, (list, tuple, set)):
            out[str(key)] = [_scalar(v, 200) for v in list(value)[:50]]
        else:
            out[str(key)] = _scalar(value, 500)
    return out


def audit(db: Session, event_type: str, outcome: str, *, request: Request | None = None,
          actor_id: uuid.UUID | None = None, actor_username: str | None = None,
          target_type: str | None = None, target_id: str | uuid.UUID | None = None,
          detail: dict | None = None) -> AuditLog:
    """Adds an audit row to the session. The caller commits (same transaction as the change)."""
    row = AuditLog(
        event_type=event_type,
        outcome=outcome,
        actor_id=actor_id,
        actor_username=clean_username(actor_username),
        target_type=target_type,
        target_id=str(target_id) if target_id is not None else None,
        detail=_clean_detail(detail),
        source_ip=client_ip(request),
        request_id=current_request_id(),
    )
    db.add(row)
    log.info("audit %s %s actor=%s target=%s:%s", event_type, outcome,
             row.actor_username or actor_id or "-", target_type or "-", row.target_id or "-")
    return row


def audit_now(db: Session, *args, **kwargs) -> None:
    """Audit in its own transaction, e.g. for failed logins where nothing else is committed."""
    try:
        audit(db, *args, **kwargs)
        db.commit()
    except Exception:
        db.rollback()
        log.exception("Could not write audit event %s", args[0] if args else "?")
