"""Application Insights through Azure Monitor OpenTelemetry (optional).

Enabled only when APPLICATIONINSIGHTS_CONNECTION_STRING is set (your existing Application
Insights resource; nothing is created). Sends:
  requests + response times (FastAPI), exceptions, application logs (logger "sdl.*"),
  dependencies: PostgreSQL via SQLAlchemy, HTTP/Azure SDK calls (Blob Storage).
Sampling: APPINSIGHTS_SAMPLING_RATIO (default 0.5 = half of the traces).
Turn OFF the portal's codeless Python agent, or telemetry is sent twice.
If anything here fails, the application starts and runs without telemetry.
"""
import logging
import os

log = logging.getLogger("sdl.telemetry")

EXCLUDED_URLS = "health,health/live,health/ready,static"
_enabled = False


def setup_telemetry(connection_string: str | None, sampling_ratio: float = 0.5,
                    role_name: str = "servicedesk-lite") -> bool:
    """role_name becomes cloud_RoleName in Application Insights (V2: sdl-employee / sdl-internal),
    so the two web apps sharing one resource can be told apart."""
    global _enabled
    if not connection_string:
        return False
    os.environ.setdefault("OTEL_PYTHON_FASTAPI_EXCLUDED_URLS", EXCLUDED_URLS)
    os.environ.setdefault("OTEL_SERVICE_NAME", role_name)
    for noisy in ("azure.monitor.opentelemetry.exporter", "azure.monitor.opentelemetry.exporter.statsbeat"):
        logging.getLogger(noisy).setLevel(logging.ERROR)
    try:
        from azure.monitor.opentelemetry import configure_azure_monitor

        configure_azure_monitor(connection_string=connection_string, logger_name="sdl",
                                sampling_ratio=sampling_ratio,
                                # FastAPI is instrumented explicitly in instrument_app() (fewer, cleaner spans)
                                instrumentation_options={"fastapi": {"enabled": False},
                                                         "django": {"enabled": False},
                                                         "flask": {"enabled": False},
                                                         "psycopg2": {"enabled": False}})
    except Exception as exc:
        log.warning("Application Insights telemetry not enabled: %s", type(exc).__name__)
        return False
    try:
        from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor

        SQLAlchemyInstrumentor().instrument(enable_commenter=False)
    except Exception as exc:
        log.warning("SQL dependency tracking not enabled: %s", type(exc).__name__)
    _protect_exported_logs()
    _enabled = True
    log.info("Application Insights telemetry enabled (role %s, sampling ratio %.2f)",
             os.environ.get("OTEL_SERVICE_NAME"), sampling_ratio)
    return True


def instrument_app(app) -> None:
    """Request telemetry (name, status, duration, exceptions) without the internal ASGI send/receive spans."""
    if not _enabled:
        return
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(app, excluded_urls=EXCLUDED_URLS, exclude_spans=["receive", "send"])
    except Exception as exc:
        log.warning("Request telemetry not enabled: %s", type(exc).__name__)


def _protect_exported_logs() -> None:
    """Apply the same secret redaction to log records sent to Application Insights."""
    from .logging_config import RedactingFilter

    for handler in logging.getLogger("sdl").handlers:
        if not any(isinstance(f, RedactingFilter) for f in handler.filters):
            handler.addFilter(RedactingFilter())


def enabled() -> bool:
    return _enabled
