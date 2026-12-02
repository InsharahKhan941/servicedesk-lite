"""Dependency checks shared by `python -m app.cli check` and Admin > System health (admin only)."""
from dataclasses import dataclass
from datetime import datetime, timezone

from ..config import Settings


@dataclass
class Check:
    area: str
    name: str
    status: str          # pass | fail | warn
    detail: str = ""


def _short(exc: Exception) -> str:
    text = str(exc).strip().splitlines()[0] if str(exc).strip() else ""
    return f"{type(exc).__name__}: {text[:200]}" if text else type(exc).__name__


def check_database(settings: Settings) -> list[Check]:
    from sqlalchemy import text

    from ..db import get_engine

    out: list[Check] = []
    try:
        with get_engine().connect() as conn:
            user, version, ssl_on, tls_version, cipher = conn.execute(text(
                "SELECT current_user, current_setting('server_version'), s.ssl, s.version, s.cipher "
                "FROM pg_stat_ssl s WHERE s.pid = pg_backend_pid()")).one()
            root = settings.db_sslrootcert or "-"
            root = "certifi bundle" if root.endswith("cacert.pem") else root
            detail = f"PostgreSQL {version}, user {user}, TLS {tls_version if ssl_on else 'OFF'}"
            if ssl_on:
                detail += f" ({cipher}), sslmode={settings.db_sslmode}, CA={root}"
            out.append(Check("database", "connection", "pass" if ssl_on or settings.db_sslmode == "disable" else "fail", detail))
            if settings.db_sslmode == "verify-full":
                out.append(Check("database", "certificate validation", "pass", "chain and hostname verified (verify-full)"))
            elif settings.is_production:
                out.append(Check("database", "certificate validation", "fail", "production must use DB_SSLMODE=verify-full"))
            else:
                out.append(Check("database", "certificate validation", "warn", f"DB_SSLMODE={settings.db_sslmode} (local only)"))
            schema = settings.db_schema
            has_version = conn.execute(text("SELECT to_regclass(:t)"), {"t": f"{schema}.alembic_version"}).scalar()
            rev = conn.execute(text(f'SELECT version_num FROM "{schema}".alembic_version')).scalar_one_or_none() \
                if has_version else None
            out.append(Check("database", "schema migrations", "pass" if rev else "fail",
                             f"revision {rev}" if rev else "no migrations applied - run dbsetup migrate"))
            if not rev:
                return out
            if user != settings.db_app_role:
                out.append(Check("database", "runtime account", "warn", f"connected as '{user}', expected '{settings.db_app_role}'"))
            for label, (table, priv, expected) in {
                "can write tickets": ("tickets", "UPDATE", True),
                "cannot delete tickets": ("tickets", "DELETE", False),
                "cannot change audit_logs": ("audit_logs", "UPDATE", False),
                "cannot delete audit_logs": ("audit_logs", "DELETE", False),
            }.items():
                has = conn.execute(text("SELECT has_table_privilege(current_user, :t, :p)"),
                                   {"t": f"{schema}.{table}", "p": priv}).scalar()
                out.append(Check("database", f"permission: {label}", "pass" if has == expected else "fail",
                                 "" if has == expected else f"has {priv} on {table} = {has}"))
    except Exception as exc:
        out.append(Check("database", "connection", "fail", _short(exc)))
    return out


def check_ldap(settings: Settings) -> list[Check]:
    from ldap3 import Connection

    from ..auth.ldap_tls import ldap_server, ldaps_handshake

    target = f"{settings.ldap_host}:{settings.ldap_port}"
    if settings.ldap_tls_mode == "none":
        return [Check("ldap", "TLS", "fail" if settings.is_production else "warn",
                      "LDAP_TLS_MODE=none (allowed locally only); certificate checks skipped")]
    ca = settings.ldap_ca
    out = [Check("ldap", "CA certificate", "pass",
                 f"{len(ca.fingerprints)} certificate(s), SHA-256 {ca.fingerprints[0][:16]}...")]
    if settings.ldap_tls_mode == "ldaps":
        try:
            cert = ldaps_handshake(settings)
            days = (cert.not_after - datetime.now(timezone.utc)).days
            out.append(Check("ldap", "LDAPS handshake", "pass",
                             f"{target}, {cert.tls_version}, name '{settings.ldap_tls_server_name}' verified"))
            out.append(Check("ldap", "DC certificate", "warn" if days < 30 else "pass",
                             f"subject [{cert.subject}], issuer [{cert.issuer}], expires in {days} days"))
        except Exception as exc:
            out.append(Check("ldap", "LDAPS handshake", "fail", f"{target}: {_short(exc)}"))
    try:
        conn = Connection(ldap_server(settings), receive_timeout=settings.ldap_timeout)
        conn.open()
        if settings.ldap_tls_mode == "starttls" and not conn.start_tls():
            raise RuntimeError(f"StartTLS refused: {conn.result}")
        conn.unbind()
        out.append(Check("ldap", "ldap3 TLS connection", "pass", f"{settings.ldap_tls_mode}, same validation as sign-in"))
    except Exception as exc:
        out.append(Check("ldap", "ldap3 TLS connection", "fail", _short(exc)))
    return out


def check_service_account(settings: Settings, group_names: set[str]) -> list[Check]:
    from ..auth.directory import DirectoryError, ServiceDirectory

    if not settings.directory_sync_enabled:
        return [Check("directory", "service account", "warn",
                      "LDAP_BIND_USER/LDAP_BIND_PASSWORD not set: directory synchronization and revalidation are off")]
    try:
        with ServiceDirectory(settings, group_names) as d:
            ok = d.base_reachable()
            conn = d.conn
            found = []
            for name in sorted(group_names):
                from ldap3.utils.conv import escape_filter_chars

                conn.search(settings.ldap_base_dn, f"(&(objectClass=group)(cn={escape_filter_chars(name)}))",
                            attributes=["cn"])
                if conn.entries:
                    found.append(name)
        out = [Check("directory", "service account bind", "pass" if ok else "fail",
                     f"{settings.ldap_bind_user} over {settings.ldap_tls_mode}")]
        missing = sorted(set(group_names) - set(found))
        out.append(Check("directory", "mapped AD groups", "fail" if missing else "pass",
                         f"missing: {', '.join(missing)}" if missing else ", ".join(found)))
        return out
    except DirectoryError as exc:
        return [Check("directory", "service account bind", "fail", exc.category)]


def check_storage(settings: Settings) -> list[Check]:
    """Round trip with the app's own identity (upload, download, delete a tiny probe blob), then confirm
    the container refuses anonymous access. The probe lives under _diagnostics/ and is removed at once."""
    import uuid

    from ..storage import AzureBlobStore, credential_name

    store, name = AzureBlobStore(retries=0), f"_diagnostics/probe-{uuid.uuid4()}.txt"
    out = []
    try:
        how = credential_name()
        store.upload(name, b"servicedesk-lite storage probe", "text/plain", "probe.txt")
        _, chunks = store.open(name)
        ok = b"".join(chunks) == b"servicedesk-lite storage probe"
        store.delete(name)
        out.append(Check("storage", "Blob write/read/delete", "pass" if ok else "fail",
                         f"container '{settings.storage_container}' with {how}" if ok else "content mismatch"))
    except Exception as exc:
        cause = exc.__cause__ or exc
        out.append(Check("storage", "Blob write/read/delete", "fail", _short(cause)))
    try:
        from azure.core.exceptions import HttpResponseError
        from azure.storage.blob import ContainerClient

        anonymous = ContainerClient(account_url=settings.storage_account_url,  # deliberately no credential
                                    container_name=settings.storage_container, retry_total=0,
                                    connection_timeout=5, read_timeout=10)
        try:
            next(iter(anonymous.list_blobs()), None)
            out.append(Check("storage", "Container is private", "fail", "anonymous listing was allowed"))
        except HttpResponseError as exc:
            out.append(Check("storage", "Container is private", "pass",
                             f"anonymous access refused (HTTP {exc.status_code})"))
    except Exception as exc:
        out.append(Check("storage", "Container is private", "warn", f"could not test: {_short(exc)}"))
    return out