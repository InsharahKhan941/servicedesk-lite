"""Phase 1 review follow-ups: readiness probes, storage credential, tool TLS, DB owner check, telemetry."""
import os
import subprocess
import sys
import threading
import time
from types import SimpleNamespace

import pytest

from app.config import ConfigError, tool_db_tls
from app.routers import health


class SlowEngine:
    """Stands in for a database that hangs: every connect takes `delay` seconds and fails."""

    def __init__(self, delay: float):
        self.delay, self.calls = delay, 0

    def connect(self):
        self.calls += 1
        time.sleep(self.delay)
        raise OSError("timeout")


def test_readiness_never_piles_up_probes(monkeypatch):
    health.reset_cache()
    engine = SlowEngine(0.5)
    monkeypatch.setattr(health, "_probe_engine", lambda: engine)
    results = []
    threads = [threading.Thread(target=lambda: results.append(health.database_ready())) for _ in range(25)]
    started = time.monotonic()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert engine.calls == 1, "only one probe may run at a time"
    assert results.count(False) == 25 and time.monotonic() - started < 2
    for _ in range(10):                       # cached: no new probe inside CACHE_SECONDS
        assert health.database_ready() is False
    assert engine.calls == 1
    health.reset_cache()


def test_readiness_result_is_cached(monkeypatch):
    health.reset_cache()
    calls = []

    class OkEngine:
        def connect(self):
            calls.append(1)

            class C:
                def __enter__(s): return s
                def __exit__(s, *a): return False
                def execute(s, *a): return None
            return C()

    monkeypatch.setattr(health, "_probe_engine", lambda: OkEngine())
    assert all(health.database_ready() for _ in range(20)) and len(calls) == 1
    health.reset_cache()


def test_storage_uses_managed_identity_in_production(fresh_settings):
    from app import storage

    storage._credential.cache_clear()
    fresh_settings(ENVIRONMENT="local")
    assert storage.credential_name() == "DefaultAzureCredential"
    storage._credential.cache_clear()
    from tests.test_config import PRODUCTION

    if os.environ.get("DB_SSLMODE") != "verify-full":
        pytest.skip("production settings need verify-full database TLS in this run")
    fresh_settings(**PRODUCTION)
    assert storage.credential_name() == "ManagedIdentityCredential"
    storage._credential.cache_clear()


def test_database_tools_require_verify_full_in_production(monkeypatch):
    monkeypatch.setenv("SDL_SKIP_DOTENV", "1")
    monkeypatch.delenv("DB_SSLROOTCERT", raising=False)
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("DB_SSLMODE", raising=False)
    assert tool_db_tls()[0] == "verify-full"
    for mode in ("require", "disable", "verify-ca"):
        monkeypatch.setenv("DB_SSLMODE", mode)
        with pytest.raises(ConfigError, match="verify-full"):
            tool_db_tls()
    monkeypatch.setenv("ENVIRONMENT", "local")
    monkeypatch.setenv("DB_SSLMODE", "disable")
    assert tool_db_tls() == ("disable", None)


def test_role_setup_refuses_wrong_database_owner():
    from app.dbsetup import check_database_owner

    def conn(owner):
        return SimpleNamespace(execute=lambda sql: SimpleNamespace(fetchone=lambda: (owner,) if owner else None))

    with pytest.raises(SystemExit, match="owned by 'azure_pg_admin', not 'sqladmin'. No changes were made"):
        check_database_owner(conn("azure_pg_admin"), "sqladmin", "servicedesk")
    with pytest.raises(SystemExit, match="not found"):
        check_database_owner(conn(None), "sqladmin", "servicedesk")
    check_database_owner(conn("sqladmin"), "sqladmin", "servicedesk")


TELEMETRY_SCRIPT = """
import logging, os
from fastapi.testclient import TestClient
from app.main import app
from app import telemetry
c = TestClient(app)
print("enabled", telemetry.enabled(), "live", c.get("/health/live").status_code, "login", c.get("/login").status_code)
"""


@pytest.mark.parametrize("conn,expect", [
    ("InstrumentationKey=00000000-0000-0000-0000-000000000000;IngestionEndpoint=http://127.0.0.1:9/", "enabled True"),
    ("not-a-connection-string", "enabled False"),
])
def test_app_runs_with_or_without_telemetry(conn, expect):
    env = {k: v for k, v in os.environ.items()}
    env.update(APPLICATIONINSIGHTS_CONNECTION_STRING=conn, APPINSIGHTS_SAMPLING_RATIO="0.5",
               NO_PROXY="127.0.0.1", no_proxy="127.0.0.1", ALLOW_DEV_LOGIN="true", AUTH_MODE="dev")
    out = subprocess.run([sys.executable, "-c", TELEMETRY_SCRIPT], env=env, capture_output=True, text=True, timeout=90,
                         cwd=os.path.dirname(os.path.dirname(__file__)))
    assert expect in out.stdout and "live 200" in out.stdout, out.stdout + out.stderr[-2000:]


def test_sampling_ratio_validated(fresh_settings):
    assert fresh_settings(APPINSIGHTS_SAMPLING_RATIO="0.25").appinsights_sampling_ratio == 0.25
    with pytest.raises(ConfigError, match="APPINSIGHTS_SAMPLING_RATIO"):
        fresh_settings(APPINSIGHTS_SAMPLING_RATIO="2")
