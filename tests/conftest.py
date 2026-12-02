"""Test harness: a throwaway PostgreSQL database per run, set up exactly like production.

Needs TEST_ADMIN_DATABASE_URL: an account that can CREATE DATABASE and CREATE ROLE
(for example the local postgres superuser, or a role like Azure's sqladmin), e.g.
    postgresql+psycopg://postgres:postgres@localhost:5432/postgres
Optional: TEST_DB_SSLMODE (default disable) and TEST_DB_SSLROOTCERT.
"""
import os
import secrets
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ADMIN_URL = os.environ.get("TEST_ADMIN_DATABASE_URL", "").strip()
RUN = secrets.token_hex(4)
TEST_DB = f"sdl_test_{RUN}"
MIGRATOR, APP_ROLE = "sdl_test_migrator", "sdl_test_app"
MIGRATOR_PW, APP_PW = secrets.token_urlsafe(18), secrets.token_urlsafe(18)


def _swap_db(url: str, user: str, password: str) -> str:
    from sqlalchemy.engine import make_url

    return make_url(url).set(username=user, password=password, database=TEST_DB).render_as_string(hide_password=False)


BASE_ENV = {
    "SDL_SKIP_DOTENV": "1",
    "ENVIRONMENT": "local",
    "SESSION_SECRET": "test-secret-" + "x" * 32,
    "AUTH_MODE": "dev",
    "ALLOW_DEV_LOGIN": "true",
    "LDAP_HOST": "dc01.cryptiq.internal",
    "LDAP_TLS_MODE": "none",
    "LDAP_DOMAIN": "cryptiq.internal",
    "LDAP_BASE_DN": "DC=cryptiq,DC=internal",
    "STORAGE_ACCOUNT_URL": "https://stsdlprod01.blob.core.windows.net",
    "STORAGE_CONTAINER": "attachments",
    "DB_APP_ROLE": APP_ROLE,
    "DB_SSLMODE": os.environ.get("TEST_DB_SSLMODE", "disable"),
    "LOG_LEVEL": "WARNING",
    "APP_MODE": "internal",
    # V2-3: no background sync threads in tests unless a test turns the scheduler on explicitly
    "DIRECTORY_SYNC_SCHEDULER": "off",
}
if os.environ.get("TEST_DB_SSLROOTCERT"):
    BASE_ENV["DB_SSLROOTCERT"] = os.environ["TEST_DB_SSLROOTCERT"]
for _k in ("LDAP_CA_CERT", "LDAP_BIND_USER", "LDAP_BIND_PASSWORD", "APPLICATIONINSIGHTS_CONNECTION_STRING",
           "MIGRATION_DATABASE_URL", "DB_SCHEMA", "LDAP_PORT", "LDAP_TLS_SERVER_NAME"):
    os.environ.pop(_k, None)
os.environ.update(BASE_ENV)
if ADMIN_URL:
    os.environ["DATABASE_URL"] = _swap_db(ADMIN_URL, APP_ROLE, APP_PW)
    os.environ["MIGRATION_DATABASE_URL"] = _swap_db(ADMIN_URL, MIGRATOR, MIGRATOR_PW)
else:
    os.environ["DATABASE_URL"] = "postgresql+psycopg://nobody:none@127.0.0.1:1/none"


AD_ENV_FILE = ROOT / "tests" / ".samba-test.env"


def load_ad_env() -> dict:
    values = {}
    if AD_ENV_FILE.exists():
        for line in AD_ENV_FILE.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, _, v = line.partition("=")
                values[k.strip()] = v.strip()
    values.update({k: v for k, v in os.environ.items() if k.startswith("TEST_AD_")})
    return values


def _ad_reachable(env: dict) -> bool:
    import socket

    try:
        with socket.create_connection((env["TEST_AD_HOST"], int(env["TEST_AD_LDAPS_PORT"])), timeout=2):
            return True
    except (KeyError, OSError, ValueError):
        return False


AD_ENV = load_ad_env()
AD_AVAILABLE = _ad_reachable(AD_ENV)


def pytest_collection_modifyitems(config, items):
    skip_db = pytest.mark.skip(reason="TEST_ADMIN_DATABASE_URL is not set (PostgreSQL needed)")
    skip_ad = pytest.mark.skip(reason="stand-in AD DC not running (scripts/dev/samba_test_dc.sh)")
    for item in items:
        if "needs_db" in item.keywords and not ADMIN_URL:
            item.add_marker(skip_db)
        if "needs_ad" in item.keywords and not AD_AVAILABLE:
            item.add_marker(skip_ad)
    _blob_markers(config, items)


def pytest_configure(config):
    config.addinivalue_line("markers", "needs_db: test needs the PostgreSQL test database")
    config.addinivalue_line("markers", "needs_ad: test needs the stand-in Samba AD DC (scripts/dev/samba_test_dc.sh)")
    config.addinivalue_line("markers", "needs_blob: test needs the Azurite Blob Storage emulator over HTTPS")


def _connect_args() -> dict:
    from app.db import connect_args

    return connect_args(BASE_ENV["DB_SSLMODE"], BASE_ENV.get("DB_SSLROOTCERT"))


def admin_engine(database: str | None = None):
    from sqlalchemy import create_engine
    from sqlalchemy.engine import make_url
    from sqlalchemy.pool import NullPool

    url = make_url(ADMIN_URL)
    if database:
        url = url.set(database=database)
    return create_engine(url, poolclass=NullPool, isolation_level="AUTOCOMMIT", connect_args=_connect_args())


def run_migrations() -> None:
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.attributes["url"] = os.environ["MIGRATION_DATABASE_URL"]
    cfg.attributes["skip_logging_config"] = True
    command.upgrade(cfg, "head")


@pytest.fixture(scope="session")
def database():
    """Create the test database and roles, then apply migrations as the migrator."""
    from sqlalchemy import text

    from app.dbsetup import role_statements

    admin = admin_engine()
    with admin.connect() as conn:
        conn.execute(text(f'CREATE DATABASE "{TEST_DB}"'))
    with admin_engine(TEST_DB).connect() as conn:
        for stmt in role_statements(database=TEST_DB, migrator=MIGRATOR, app=APP_ROLE):
            conn.execute(text(stmt))
        conn.execute(text(f"ALTER ROLE {MIGRATOR} PASSWORD '{MIGRATOR_PW}'"))
        conn.execute(text(f"ALTER ROLE {APP_ROLE} PASSWORD '{APP_PW}'"))
    run_migrations()
    yield TEST_DB
    from app.db import get_engine

    get_engine().dispose()
    with admin.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{TEST_DB}" WITH (FORCE)'))
    # The two test roles are cluster-wide and reused by the next run (passwords are reset each run).


@pytest.fixture
def db(database):
    from app.db import session_factory

    session = session_factory()()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def migrator_engine(database):
    from sqlalchemy import create_engine
    from sqlalchemy.pool import NullPool

    engine = create_engine(os.environ["MIGRATION_DATABASE_URL"], poolclass=NullPool, connect_args=_connect_args())
    yield engine
    engine.dispose()


# --- V2: two web apps from one package ------------------------------------------------------
EMPLOYEE_SECRET = "test-employee-secret-" + "y" * 32  # different from the internal app's SESSION_SECRET
_APPS: dict = {}
EMPLOYEE_NAMES = ("ali", "sara", "disabled.user", "no.groups", "new.starter", "page.", "leaver.", "half.")


def get_app(mode: str):
    """internal = app.main.app (APP_MODE=internal above); employee = a second app from the same package."""
    if mode not in _APPS:
        from app.main import app, create_app

        _APPS[mode] = app if mode == "internal" else create_app("employee", session_secret=EMPLOYEE_SECRET)
    return _APPS[mode]


def site_for(name: str) -> str:
    """Which app a test user signs in to: employees use the public app, IT staff and admins the internal one."""
    low = name.lower().split("\\")[-1].split("@")[0]
    return "employee" if low.startswith(EMPLOYEE_NAMES) or low.startswith("dev-ali") or low.startswith("dev-sara") \
        else "internal"


def client_for(name: str, **kw):
    from fastapi.testclient import TestClient

    return TestClient(get_app(site_for(name)), **kw)


@pytest.fixture
def client(database):
    from fastapi.testclient import TestClient

    with TestClient(get_app("internal"), raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def employee_client(database):
    from fastapi.testclient import TestClient

    with TestClient(get_app("employee"), raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def fresh_settings(monkeypatch):
    """Rebuild Settings from a modified environment; restores the cache afterwards."""
    from app.config import get_settings

    def build(**env):
        for key, value in env.items():
            if value is None:
                monkeypatch.delenv(key, raising=False)
            else:
                monkeypatch.setenv(key, value)
        get_settings.cache_clear()
        return get_settings()

    yield build
    get_settings.cache_clear()


def make_user(session, name: str = "Test User", **kw):
    from app.models import User

    user = User(ad_object_guid=uuid.uuid4(), username=kw.pop("username", f"u{secrets.token_hex(4)}"),
                display_name=name, source=kw.pop("source", "dev"), **kw)
    session.add(user)
    session.flush()
    return user


# --- Phase 2 helpers ---------------------------------------------------------------------
import re as _re  # noqa: E402

DEV_NAMES = {"ali": "dev-ali.khan", "sara": "dev-sara.ahmed", "bilal": "dev-bilal.it", "admin": "dev-admin.it",
             "hina": "dev-hina.it", "usman": "dev-usman.it", "farah": "dev-farah.it"}


@pytest.fixture(scope="session")
def seeded(database):
    from app.seed import seed

    seed()
    return True


@pytest.fixture(autouse=True)
def _reset_throttle():
    from app.security import throttle

    throttle.clear_all()
    yield
    throttle.clear_all()


def csrf_from(client, path: str = "/login") -> str:
    html = client.get(path).text
    match = _re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, f"no CSRF token on {path}"
    return match.group(1)


def user_id(username: str):
    from sqlalchemy import select

    from app.db import session_factory
    from app.models import User

    with session_factory()() as s:
        return s.scalar(select(User.id).where(User.username == username))


@pytest.fixture
def login_dev(database, seeded):
    """Returns a function that creates a TestClient signed in as a development user."""
    from fastapi.testclient import TestClient

    clients = []

    def make(short: str):
        c = TestClient(get_app(site_for(DEV_NAMES[short])), raise_server_exceptions=False)
        clients.append(c)
        token = csrf_from(c)
        r = c.post("/login", data={"csrf_token": token, "dev_user_id": str(user_id(DEV_NAMES[short]))},
                   follow_redirects=False)
        assert r.status_code == 303, r.text[:300]
        return c

    yield make
    for c in clients:
        c.close()


def audit_rows(event_type: str, **filters):
    from sqlalchemy import select

    from app.db import session_factory
    from app.models import AuditLog

    with session_factory()() as s:
        q = select(AuditLog).where(AuditLog.event_type == event_type)
        for k, v in filters.items():
            q = q.where(getattr(AuditLog, k) == v)
        return list(s.scalars(q.order_by(AuditLog.occurred_at)))


# --- Phase 4: Blob Storage stand-ins -------------------------------------------------------
class MemoryStore:
    """In-memory replacement for app.storage.AzureBlobStore (same four methods, same exceptions)."""

    def __init__(self):
        from datetime import datetime, timezone

        self.blobs: dict[str, dict] = {}
        self.down = False
        self._now = lambda: datetime.now(timezone.utc)

    def _check(self):
        from app.storage import StorageUnavailable

        if self.down:
            raise StorageUnavailable("simulated outage")

    def upload(self, name, data, content_type, filename):
        from app.storage import StorageUnavailable

        self._check()
        if name in self.blobs:
            raise StorageUnavailable("blob name already exists")
        self.blobs[name] = {"data": bytes(data), "content_type": content_type, "filename": filename,
                            "last_modified": self._now()}

    def open(self, name):
        from app.storage import BlobMissing

        self._check()
        if name not in self.blobs:
            raise BlobMissing(name)
        data = self.blobs[name]["data"]
        return len(data), iter([data[i:i + 4096] for i in range(0, len(data), 4096)] or [b""])

    def delete(self, name):
        self._check()
        self.blobs.pop(name, None)

    def list(self, prefix=""):
        from app.storage import BlobInfo

        self._check()
        return [BlobInfo(n, len(b["data"]), b["last_modified"]) for n, b in self.blobs.items() if n.startswith(prefix)]


@pytest.fixture
def memory_store():
    from app import storage

    store = MemoryStore()
    storage.set_store(store)
    yield store
    storage.set_store(None)


# Azurite (the official Azure Storage emulator) for the simulated Blob Storage tests.
AZURITE_URL = os.environ.get("TEST_AZURITE_URL", "https://127.0.0.1:10000/devstoreaccount1")
AZURITE_CA = os.environ.get("TEST_AZURITE_CA", "/tmp/claude-0/azurite/tls/ca.crt")


def _azurite_reachable() -> bool:
    import socket
    from urllib.parse import urlparse

    u = urlparse(AZURITE_URL)
    try:
        with socket.create_connection((u.hostname, u.port or 443), timeout=1):
            return Path(AZURITE_CA).exists()
    except OSError:
        return False


AZURITE_AVAILABLE = _azurite_reachable()


def _blob_markers(config, items):
    skip_blob = pytest.mark.skip(reason="Azurite not running (see docs/TESTING.md § Blob Storage)")
    for item in items:
        if "needs_blob" in item.keywords and not AZURITE_AVAILABLE:
            item.add_marker(skip_blob)


@pytest.fixture(autouse=True)
def _no_live_storage_probe(monkeypatch):
    """The admin dashboard's Blob indicator must never reach a real storage account from the tests."""
    from app.services import health_summary

    monkeypatch.setattr(health_summary, "_blob_status", lambda: (True, "test double"))
