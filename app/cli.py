"""Operational commands. Safe to run from the App Service SSH console.

    python -m app.cli check                 config, database, LDAPS, service account, Blob container
    python -m app.cli check database        (or: ldap, directory, storage)
    python -m app.cli check-login ali.khan  real AD sign-in test: prompts for the password,
                                            shows objectGUID, groups and mapped roles.
                                            Read-only: creates no session and changes no data.
    python -m app.cli attachments           compare attachment rows with the blobs in the container
    python -m app.cli attachments --delete-orphans
                                            also delete blobs that have no attachment row
                                            (only blobs older than one hour)
No secrets are printed.
"""
import getpass
import sys

TTY = sys.stdout.isatty()
COLORS = {"pass": "\033[32m", "fail": "\033[31m", "warn": "\033[33m"} if TTY else {}
RESET = "\033[0m" if TTY else ""


def show(check) -> None:
    color = COLORS.get(check.status, "")
    print(f"{color}{check.status.upper():4}{RESET}  {check.area}: {check.name}" + (f"  - {check.detail}" if check.detail else ""))


def _settings():
    from .config import ConfigError, get_settings

    try:
        return get_settings()
    except ConfigError as exc:
        print("FAIL  configuration")
        print(exc)
        raise SystemExit(1) from None


def _group_names() -> set[str]:
    """Mapped AD groups from the database; defaults if the database cannot be read."""
    try:
        from .auth.identity import group_names
        from .db import session_factory

        with session_factory()() as db:
            names = group_names(db)
            if names:
                return names
    except Exception:
        pass
    return {"SDL-Employees", "SDL-Agents", "SDL-Admins"}


def check(areas: list[str]) -> int:
    from .services import diagnostics as d

    settings = _settings()
    print(f"PASS  configuration  - app_mode={settings.app_mode}, environment={settings.environment}, "
          f"auth_mode={settings.auth_mode}")
    wanted = set(areas) or {"database", "ldap", "directory", "storage"}
    results = []
    if "database" in wanted:
        results += d.check_database(settings)
    if "ldap" in wanted:
        results += d.check_ldap(settings)
    if "directory" in wanted:
        results += d.check_service_account(settings, _group_names())
    if "storage" in wanted:
        results += d.check_storage(settings)
    for c in results:
        show(c)
    failed = any(c.status == "fail" for c in results)
    print("\nSome checks failed." if failed else "\nAll checks passed.")
    return 1 if failed else 0


def check_login(username: str) -> int:
    from .auth.directory import DirectoryError, authenticate

    settings = _settings()
    if settings.ldap_tls_mode == "none" and settings.is_production:
        print("FAIL  LDAP_TLS_MODE=none is not allowed in production")
        return 1
    groups = _group_names()
    password = getpass.getpass(f"AD password for {username} (not stored or logged): ")
    try:
        account = authenticate(username, password, settings, groups)
    except DirectoryError as exc:
        print(f"FAIL  sign-in for {username}: {exc.category}")
        return 1
    finally:
        password = None
    mapping = {"sdl-employees": "employee", "sdl-agents": "agent", "sdl-admins": "admin"}
    try:
        from .auth.identity import role_group_map
        from .db import session_factory

        with session_factory()() as db:
            mapping = {k: r.code for k, r in role_group_map(db).items()}
    except Exception:
        pass
    roles = sorted({mapping[g.lower()] for g in account.groups if g.lower() in mapping})
    print(f"PASS  AD sign-in over {settings.ldap_tls_mode} to {settings.ldap_host}:{settings.ldap_port} "
          f"(certificate verified for {settings.ldap_tls_server_name})")
    print(f"      objectGUID   {account.object_guid}")
    print(f"      username     {account.username}   UPN {account.upn}")
    print(f"      name         {account.display_name}   mail {account.email or '-'}   department {account.department or '-'}")
    print(f"      enabled      {account.enabled}")
    print(f"      SDL groups   {', '.join(sorted(account.groups)) or '(none)'}   (nested membership included)")
    print(f"      app roles    {', '.join(roles) or '(none - sign-in would be refused)'}")
    return 0


def attachments(delete_orphans: bool) -> int:
    from datetime import datetime, timedelta, timezone

    from sqlalchemy import select

    from .db import session_factory
    from .models import TicketAttachment
    from .storage import StorageUnavailable, get_store

    _settings()
    store = get_store()
    with session_factory()() as db:
        rows = {name: status for name, status in db.execute(select(TicketAttachment.blob_name, TicketAttachment.status))}
    try:
        blobs = {b.name: b for b in store.list("tickets/")}
    except StorageUnavailable as exc:
        print(f"FAIL  storage: {exc}")
        return 1
    active = {n for n, s in rows.items() if s == "active"}
    missing = sorted(active - blobs.keys())
    cutoff = datetime.now(timezone.utc) - timedelta(hours=1)
    orphans = sorted(n for n, b in blobs.items() if n not in rows and b.last_modified < cutoff)
    print(f"Attachment rows: {len(rows)} ({len(active)} active).  Blobs under tickets/: {len(blobs)}.")
    print(f"{'FAIL' if missing else 'PASS'}  active rows whose blob is missing: {len(missing)}")
    for n in missing:
        print(f"      {n}")
    print(f"{'WARN' if orphans else 'PASS'}  blobs with no row (older than 1 hour): {len(orphans)}")
    for n in orphans:
        print(f"      {n}  ({blobs[n].size} bytes)")
    if delete_orphans and orphans:
        for n in orphans:
            store.delete(n)
        print(f"Deleted {len(orphans)} orphaned blob(s).")
    return 1 if missing else 0


def main(argv: list[str]) -> int:
    if argv and argv[0] == "check":
        return check(argv[1:])
    if argv and argv[0] == "attachments" and set(argv[1:]) <= {"--delete-orphans"}:
        return attachments("--delete-orphans" in argv[1:])
    if len(argv) == 2 and argv[0] == "check-login":
        return check_login(argv[1])
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
