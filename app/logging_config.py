import logging
import re
import sys

from .security.request_id import current_request_id

_SECRET_KEY = r"[A-Za-z0-9_-]*(?:password|passwd|pwd|secret|token|api[_-]?key|session|cookie|authorization)[A-Za-z0-9_-]*"
_PATTERNS = [
    # bearer / basic tokens (before key=value, so "Authorization: Bearer x" loses the token itself)
    (re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}"), r"\1 [REDACTED]"),
    # credentials inside connection URLs: scheme://user:password@host
    (re.compile(r"(?i)\b([a-z][a-z0-9+.-]*://[^:/\s@]+:)([^@\s]+)(@)"), r"\1[REDACTED]\3"),
    # key=value, key: value, 'key': 'value' where the key looks secret (SESSION_SECRET, db_password, ...)
    (re.compile(rf"(?i)({_SECRET_KEY})(['\"]?\s*[=:]\s*)(?!\w+ \[REDACTED\])(\"[^\"]*\"|'[^']*'|[^\s,;&]+)"),
     r"\1\2[REDACTED]"),
    # SAS signatures
    (re.compile(r"(?i)\b(sig=)[^&\s]+"), r"\1[REDACTED]"),
]


def redact(text: str) -> str:
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    return text


class RedactingFilter(logging.Filter):
    """Last line of defence: secrets must never be logged, but if one is, it is masked."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            message = str(record.msg)
        record.msg = redact(message)
        record.args = None
        if record.exc_info and not record.exc_text:
            record.exc_text = logging.Formatter().formatException(record.exc_info)
        if record.exc_text:
            record.exc_text = redact(record.exc_text)
        record.request_id = current_request_id() or "-"
        return True


def setup_logging(level: str) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.addFilter(RedactingFilter())
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(request_id)s] %(name)s: %(message)s"))
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
    for noisy in ("azure.core.pipeline.policies.http_logging_policy", "azure.identity", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "gunicorn.error", "gunicorn.access"):
        lg = logging.getLogger(name)
        lg.handlers[:] = []
        lg.propagate = True
