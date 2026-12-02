"""V2-1: one package, two web apps (APP_MODE), deployment-level safeguards."""
import os
import threading

import pytest
from fastapi.testclient import TestClient

from app.config import ConfigError
from tests.conftest import DEV_NAMES, csrf_from, get_app, user_id


# --- APP_MODE is mandatory and validated -------------------------------------------------------
def test_production_refuses_missing_app_mode(fresh_settings):
    with pytest.raises(ConfigError, match="APP_MODE is not set"):
        fresh_settings(ENVIRONMENT="production", AUTH_MODE="ldap", ALLOW_DEV_LOGIN="false", APP_MODE=None)


@pytest.mark.parametrize("env", ["local", "production"])
def test_unknown_app_mode_is_refused(fresh_settings, env):
    with pytest.raises(ConfigError, match="APP_MODE must be 'employee' or 'internal'"):
        fresh_settings(ENVIRONMENT=env, AUTH_MODE="ldap", ALLOW_DEV_LOGIN="false", APP_MODE="both")


def test_local_default_is_internal_and_values_are_case_insensitive(fresh_settings):
    assert fresh_settings(APP_MODE=None).app_mode == "internal"
    assert fresh_settings(APP_MODE="Employee").app_mode == "employee"


def test_create_app_rejects_unknown_mode():
    from app.main import create_app

    with pytest.raises(ValueError):
        create_app("admin")


# --- headers that are the same on both sites ---------------------------------------------------
@pytest.mark.parametrize("mode", ["employee", "internal"])
def test_noindex_header_and_robots_txt(mode):
    c = TestClient(get_app(mode))
    for path in ("/login", "/health/live", "/robots.txt"):
        assert c.get(path).headers["x-robots-tag"] == "noindex, nofollow", path
    r = c.get("/robots.txt")
    assert r.status_code == 200 and r.text == "User-agent: *\nDisallow: /\n"


@pytest.mark.needs_db
def test_forwarded_headers_never_grant_access(login_dev):
    """Network placement is enforced by Azure; a forged X-Forwarded-For changes nothing."""
    forged = {"X-Forwarded-For": "10.10.1.5", "X-Forwarded-Host": "app-sdl-internal-01.azurewebsites.net",
              "X-Forwarded-Proto": "https"}
    internal = TestClient(get_app("internal"))
    r = internal.get("/admin", headers=forged, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/login")
    r = internal.post("/login", headers=forged,
                      data={"csrf_token": csrf_from(internal), "dev_user_id": str(user_id(DEV_NAMES["ali"]))})
    assert r.status_code == 403  # an employee is still refused on the internal site
    bilal = login_dev("bilal")
    assert bilal.get("/admin", headers=forged).status_code == 403
    employee = TestClient(get_app("employee"))
    assert employee.get("/agent", headers=forged).status_code == 404


# --- telemetry: the two apps share one Application Insights resource -------------------------
@pytest.mark.parametrize("mode,role", [("employee", "sdl-employee"), ("internal", "sdl-internal")])
def test_telemetry_role_name_per_app(monkeypatch, mode, role):
    import azure.monitor.opentelemetry as distro

    from app import telemetry
    from app.security.mode import TELEMETRY_ROLE

    assert TELEMETRY_ROLE[mode] == role
    seen = {}
    monkeypatch.setattr(distro, "configure_azure_monitor", lambda **kw: seen.update(kw))
    monkeypatch.delenv("OTEL_SERVICE_NAME", raising=False)
    monkeypatch.setattr(telemetry, "_protect_exported_logs", lambda: None)
    import opentelemetry.instrumentation.sqlalchemy as sqla

    monkeypatch.setattr(sqla.SQLAlchemyInstrumentor, "instrument", lambda self, **kw: None)
    try:
        assert telemetry.setup_telemetry("InstrumentationKey=00000000-0000-0000-0000-000000000000", 0.5, role)
        assert os.environ["OTEL_SERVICE_NAME"] == role  # becomes cloud_RoleName in Application Insights
        assert seen["connection_string"].startswith("InstrumentationKey=")
    finally:
        telemetry._enabled = False


# --- database connection budget ----------------------------------------------------------------
@pytest.mark.needs_db
def test_readiness_probe_never_opens_an_extra_connection(database, monkeypatch):
    """Worst case per worker = DB_POOL_SIZE + DB_MAX_OVERFLOW (2 + 1), probe included."""
    from app.config import get_settings
    from app.db import make_engine
    from app.routers import health

    engine = make_engine(os.environ["DATABASE_URL"], get_settings(), pool_size=2, max_overflow=1, pool_timeout=1)
    monkeypatch.setattr(health, "_probe_engine", lambda: engine)
    try:
        health.reset_cache()
        assert health.database_ready() is True and engine.pool.checkedout() == 0  # probe returned its connection
        held = [engine.connect() for _ in range(3)]  # every request in this worker is busy
        assert engine.pool.checkedout() == 3
        health.reset_cache()
        health._state["ok"] = True
        results = []
        threads = [threading.Thread(target=lambda: results.append(health.database_ready())) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert results == [True] * 5 and engine.pool.checkedout() == 3  # no fourth connection, no waiting
        for c in held:
            c.close()
    finally:
        health.reset_cache()
        engine.dispose()
