import logging
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .pem import CaBundle, PemError, parse_ca_bundle

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"

REQUIRED = [
    "DATABASE_URL",
    "SESSION_SECRET",
    "AUTH_MODE",
    "ENVIRONMENT",
    "LDAP_HOST",
    "LDAP_DOMAIN",
    "LDAP_BASE_DN",
    "STORAGE_ACCOUNT_URL",
    "STORAGE_CONTAINER",
]
SSL_MODES = ("disable", "require", "verify-ca", "verify-full")
APP_MODES = ("employee", "internal")
LDAP_TLS_MODES = ("ldaps", "starttls", "none")
_IDENT = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")


class ConfigError(RuntimeError):
    pass


def _load_dotenv() -> None:
    """Read .env for local development. Real environment variables always win."""
    if os.environ.get("SDL_SKIP_DOTENV") == "1" or not ENV_FILE.exists():
        return
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if value[:1] in ('"', "'") and not (len(value) > 1 and value.endswith(value[0])):
            quote, parts = value[0], [value[1:]]
            while i < len(lines):
                nxt = lines[i]
                i += 1
                if nxt.rstrip().endswith(quote):
                    parts.append(nxt.rstrip()[:-1])
                    break
                parts.append(nxt)
            value = "\n".join(parts)
        elif value[:1] in ('"', "'"):
            value = value[1:-1]
        os.environ.setdefault(key, value)


def _identifier(name: str, default: str) -> str:
    _load_dotenv()
    value = os.environ.get(name, default).strip()
    if not _IDENT.match(value):
        raise ConfigError(f"{name} must be a lowercase SQL identifier (got '{value}')")
    return value


def schema_name() -> str:
    return _identifier("DB_SCHEMA", "sdl")


def app_role_name() -> str:
    return _identifier("DB_APP_ROLE", "sdl_app")


@dataclass(frozen=True)
class Settings:
    environment: str
    app_mode: str
    log_level: str
    database_url: str
    db_schema: str
    db_app_role: str
    db_sslmode: str
    db_sslrootcert: str | None
    db_pool_size: int
    db_max_overflow: int
    db_pool_timeout: int
    session_secret: str
    session_max_hours: int
    authz_revalidate_minutes: int
    auth_mode: str
    allow_dev_login: bool
    ldap_host: str
    ldap_port: int
    ldap_tls_mode: str
    ldap_tls_server_name: str
    ldap_ca: CaBundle | None
    ldap_domain: str
    ldap_netbios_domain: str
    ldap_base_dn: str
    ldap_timeout: int
    ldap_bind_user: str | None
    ldap_bind_password: str | None
    ldap_page_size: int
    directory_sync_scheduler: bool
    directory_sync_check_seconds: int
    storage_account_url: str
    storage_container: str
    max_upload_mb: int
    display_tz: str
    ticket_prefix: str
    appinsights_connection_string: str | None
    appinsights_sampling_ratio: float

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def dev_login_enabled(self) -> bool:
        return self.auth_mode == "dev" and self.allow_dev_login and not self.is_production

    @property
    def directory_sync_enabled(self) -> bool:
        return bool(self.ldap_bind_user and self.ldap_bind_password)


def _int(name: str, default: int, errors: list[str], minimum: int = 0) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        errors.append(f"{name} must be a whole number (got '{raw}')")
        return default
    if value < minimum:
        errors.append(f"{name} must be at least {minimum}")
    return value


def _opt(name: str) -> str | None:
    return os.environ.get(name, "").strip() or None


def tool_db_tls() -> tuple[str, str | None]:
    """TLS for database tools (dbsetup, Alembic). Defaults to verify-full; production requires it."""
    _load_dotenv()
    errors: list[str] = []
    sslmode = os.environ.get("DB_SSLMODE", "verify-full").strip().lower()
    if sslmode not in SSL_MODES:
        errors.append(f"DB_SSLMODE must be one of {', '.join(SSL_MODES)}")
    if os.environ.get("ENVIRONMENT", "").strip().lower() == "production" and sslmode != "verify-full":
        errors.append("DB_SSLMODE must be verify-full when ENVIRONMENT=production "
                      "(unset DB_SSLMODE, or set it to verify-full)")
    root = resolve_sslrootcert(os.environ.get("DB_SSLROOTCERT", "certifi").strip(), errors) \
        if sslmode in ("verify-ca", "verify-full") else None
    if errors:
        raise ConfigError("; ".join(errors))
    return sslmode, root


def resolve_sslrootcert(value: str, errors: list[str]) -> str | None:
    """'certifi' (default) -> bundled Mozilla CA file; 'system' -> OS store; otherwise a file path.

    psycopg's bundled libpq ships its own OpenSSL whose default CA directory is a build path,
    so 'system' only works when SSL_CERT_FILE or SSL_CERT_DIR points at the OS bundle.
    """
    if value == "certifi":
        import certifi

        return certifi.where()
    if value == "system":
        if not (os.environ.get("SSL_CERT_FILE") or os.environ.get("SSL_CERT_DIR")):
            errors.append(
                "DB_SSLROOTCERT=system needs SSL_CERT_FILE or SSL_CERT_DIR to be set "
                "(the PostgreSQL driver's bundled OpenSSL does not find the OS store by itself); "
                "use DB_SSLROOTCERT=certifi instead"
            )
        return "system"
    if not Path(value).is_file():
        errors.append(f"DB_SSLROOTCERT file not found: {value}")
    return value


@lru_cache
def get_settings() -> Settings:
    _load_dotenv()
    env = {k: os.environ.get(k, "").strip() for k in REQUIRED}
    errors = [f"{k} is not set" for k, v in env.items() if not v]

    environment = env["ENVIRONMENT"].lower()
    production = environment == "production"
    auth_mode = env["AUTH_MODE"].lower()
    allow_dev_login = os.environ.get("ALLOW_DEV_LOGIN", "false").strip().lower() == "true"
    log_level = os.environ.get("LOG_LEVEL", "INFO").strip().upper()

    if environment and environment not in ("local", "production"):
        errors.append(f"ENVIRONMENT must be 'local' or 'production' (got '{environment}')")
    if auth_mode and auth_mode not in ("ldap", "dev"):
        errors.append(f"AUTH_MODE must be 'ldap' or 'dev' (got '{auth_mode}')")
    if production and auth_mode == "dev":
        errors.append("AUTH_MODE=dev is not allowed when ENVIRONMENT=production")
    if production and allow_dev_login:
        errors.append("ALLOW_DEV_LOGIN must be false when ENVIRONMENT=production")
    if auth_mode == "dev" and not production and not allow_dev_login:
        errors.append("AUTH_MODE=dev also requires ALLOW_DEV_LOGIN=true (dev login is disabled by default)")
    # V2: one package, two web apps. employee = public self-service; internal = IT staff + admins.
    app_mode = os.environ.get("APP_MODE", "").strip().lower()
    if app_mode and app_mode not in APP_MODES:
        errors.append(f"APP_MODE must be 'employee' or 'internal' (got '{app_mode}')")
    elif not app_mode:
        if production:
            errors.append("APP_MODE is not set (use 'employee' for the public app, 'internal' for the IT/admin app)")
        app_mode = "internal"  # local development default
    if log_level not in logging.getLevelNamesMapping():
        errors.append(f"LOG_LEVEL '{log_level}' is not a valid logging level")

    if env["DATABASE_URL"] and not env["DATABASE_URL"].startswith("postgresql+psycopg://"):
        errors.append("DATABASE_URL must start with postgresql+psycopg://")
    db_schema = os.environ.get("DB_SCHEMA", "sdl").strip()
    db_app_role = os.environ.get("DB_APP_ROLE", "sdl_app").strip()
    for name, value in (("DB_SCHEMA", db_schema), ("DB_APP_ROLE", db_app_role)):
        if not _IDENT.match(value):
            errors.append(f"{name} must be a lowercase SQL identifier (got '{value}')")
    db_sslmode = os.environ.get("DB_SSLMODE", "verify-full" if production else "require").strip().lower()
    if db_sslmode not in SSL_MODES:
        errors.append(f"DB_SSLMODE must be one of {', '.join(SSL_MODES)}")
    if production and db_sslmode != "verify-full":
        errors.append("DB_SSLMODE must be verify-full when ENVIRONMENT=production")
    db_sslrootcert = None
    if db_sslmode in ("verify-ca", "verify-full"):
        db_sslrootcert = resolve_sslrootcert(os.environ.get("DB_SSLROOTCERT", "certifi").strip(), errors)

    session_secret = env["SESSION_SECRET"]
    if production and session_secret and len(session_secret) < 32:
        errors.append("SESSION_SECRET must be at least 32 characters in production")

    ldap_tls_mode = os.environ.get("LDAP_TLS_MODE", "ldaps").strip().lower()
    if ldap_tls_mode not in LDAP_TLS_MODES:
        errors.append(f"LDAP_TLS_MODE must be one of {', '.join(LDAP_TLS_MODES)}")
    if production and ldap_tls_mode == "none":
        errors.append("LDAP_TLS_MODE=none is not allowed when ENVIRONMENT=production (use ldaps)")
    ldap_ca = None
    if ldap_tls_mode in ("ldaps", "starttls"):
        raw_ca = os.environ.get("LDAP_CA_CERT", "")
        if not raw_ca.strip():
            errors.append(f"LDAP_CA_CERT is required when LDAP_TLS_MODE={ldap_tls_mode}")
        else:
            try:
                ldap_ca = parse_ca_bundle(raw_ca)
            except PemError as exc:
                errors.append(f"LDAP_CA_CERT is not a valid PEM certificate: {exc}")
    ldap_port = _int("LDAP_PORT", 636 if ldap_tls_mode == "ldaps" else 389, errors, minimum=1)
    ldap_bind_user, ldap_bind_password = _opt("LDAP_BIND_USER"), _opt("LDAP_BIND_PASSWORD")
    if bool(ldap_bind_user) != bool(ldap_bind_password):
        errors.append("LDAP_BIND_USER and LDAP_BIND_PASSWORD must be set together (or both left empty)")

    storage_url = env["STORAGE_ACCOUNT_URL"]
    if storage_url and not storage_url.startswith("https://"):
        errors.append("STORAGE_ACCOUNT_URL must start with https://")

    display_tz = os.environ.get("DISPLAY_TZ", "Asia/Karachi").strip()
    try:
        from zoneinfo import ZoneInfo

        ZoneInfo(display_tz)
    except Exception:
        errors.append(f"DISPLAY_TZ '{display_tz}' is not a known time zone")

    sampling_raw = os.environ.get("APPINSIGHTS_SAMPLING_RATIO", "0.5").strip()
    try:
        sampling = float(sampling_raw)
        if not 0 < sampling <= 1:
            raise ValueError
    except ValueError:
        errors.append(f"APPINSIGHTS_SAMPLING_RATIO must be a number above 0 and at most 1 (got '{sampling_raw}')")
        sampling = 0.5

    ticket_prefix = os.environ.get("TICKET_PREFIX", "INC").strip().upper()
    if not re.fullmatch(r"[A-Z]{2,5}", ticket_prefix):
        errors.append("TICKET_PREFIX must be 2-5 letters")

    settings_kwargs = dict(
        db_pool_size=_int("DB_POOL_SIZE", 2, errors, minimum=1),  # V2: 2 apps x 2 workers x 3 = 12 <= 15
        db_max_overflow=_int("DB_MAX_OVERFLOW", 1, errors),
        db_pool_timeout=_int("DB_POOL_TIMEOUT", 10, errors, minimum=1),
        session_max_hours=_int("SESSION_MAX_HOURS", 8, errors, minimum=1),
        authz_revalidate_minutes=_int("AUTHZ_REVALIDATE_MINUTES", 15, errors, minimum=1),
        ldap_timeout=_int("LDAP_TIMEOUT", 5, errors, minimum=1),
        max_upload_mb=_int("MAX_UPLOAD_MB", 5, errors, minimum=1),
        # V2-3 directory sync: AD answers at most MaxPageSize (1000) entries per page
        ldap_page_size=min(_int("LDAP_PAGE_SIZE", 500, errors, minimum=1), 1000),
        # how often each internal-app worker checks whether an automatic sync is due (the interval
        # itself is an admin setting in the database; the PostgreSQL lock lets only one run at a time)
        directory_sync_check_seconds=_int("DIRECTORY_SYNC_CHECK_SECONDS", 60, errors, minimum=5),
    )
    scheduler_raw = os.environ.get("DIRECTORY_SYNC_SCHEDULER", "on").strip().lower()
    if scheduler_raw not in ("on", "off", "true", "false", "1", "0"):
        errors.append(f"DIRECTORY_SYNC_SCHEDULER must be on or off (got '{scheduler_raw}')")
    settings_kwargs["directory_sync_scheduler"] = scheduler_raw in ("on", "true", "1")

    if errors:
        raise ConfigError(
            "ServiceDesk Lite cannot start, configuration problems found:\n  - "
            + "\n  - ".join(errors)
            + "\nSet these as environment variables (App Service: Settings > Environment variables)"
            " or in .env for local development. See .env.example."
        )

    domain = env["LDAP_DOMAIN"].lower()
    return Settings(
        environment=environment,
        app_mode=app_mode,
        log_level=log_level,
        database_url=env["DATABASE_URL"],
        db_schema=db_schema,
        db_app_role=db_app_role,
        db_sslmode=db_sslmode,
        db_sslrootcert=db_sslrootcert,
        session_secret=session_secret,
        auth_mode=auth_mode,
        allow_dev_login=allow_dev_login,
        ldap_host=env["LDAP_HOST"],
        ldap_port=ldap_port,
        ldap_tls_mode=ldap_tls_mode,
        ldap_tls_server_name=(_opt("LDAP_TLS_SERVER_NAME") or env["LDAP_HOST"]).lower(),
        ldap_ca=ldap_ca,
        ldap_domain=domain,
        ldap_netbios_domain=(_opt("LDAP_NETBIOS_DOMAIN") or domain.split(".")[0]).upper(),
        ldap_base_dn=env["LDAP_BASE_DN"],
        ldap_bind_user=ldap_bind_user,
        ldap_bind_password=ldap_bind_password,
        storage_account_url=storage_url.rstrip("/"),
        storage_container=env["STORAGE_CONTAINER"],
        display_tz=display_tz,
        ticket_prefix=ticket_prefix,
        appinsights_connection_string=_opt("APPLICATIONINSIGHTS_CONNECTION_STRING"),
        appinsights_sampling_ratio=sampling,
        **settings_kwargs,
    )
