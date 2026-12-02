"""Directory synchronisation with the read-only service account (V2-3).

Full sync (manual "Sync Now" and the automatic schedule) works in three steps, and only the last
one writes:

1. **Scan** (LDAP only). For each mapped SDL group: find the group, then read every member user,
   including members of nested groups (LDAP_MATCHING_RULE_IN_CHAIN, the same rule sign-in uses),
   page by page. AD-linked users we know but did not see are looked up by objectGUID.
   Any directory problem (unreachable, TLS, a missing group, a page that fails, an unreadable
   entry) ends the run as *failed* with **no change at all**: an incomplete scan never disables anyone.
2. **Plan**. Who would be created, updated, disabled or lose roles, and who is in several SDL groups
   (a conflict: such accounts are refused at sign-in). If an unusually large share of active users
   would lose access, the run is *blocked* and nothing is applied, unless an administrator explicitly
   confirms it on a manual run.
3. **Apply**, in one database transaction together with the run record and the audit row.

objectGUID is the identity; usernames, names, e-mail, department and title follow AD. Users are
never deleted, so tickets, assignments, comments and history keep pointing at the same row.
Only one sync runs at a time across all workers and both apps: the transaction holds a PostgreSQL
advisory lock (pg_try_advisory_xact_lock), released automatically at commit or rollback.
"""
import logging
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import AppSetting, DirectorySyncRun, Ticket, User
from ..models.base import utcnow
from ..security.request_id import request_id_var
from ..services import workflow
from ..services.audit import audit
from .directory import DirectoryAccount, DirectoryError, ServiceDirectory
from .identity import apply_directory_account, group_names, mark_missing, role_group_map

log = logging.getLogger("sdl.sync")

LOCK_KEY = 0x5D1D1C5            # application-wide advisory lock id for directory sync
AUTO_ENABLED, INTERVAL = "directory_sync.auto_enabled", "directory_sync.interval_minutes"
MIN_INTERVAL, MAX_INTERVAL, DEFAULT_INTERVAL = 5, 1440, 15
GUARD_MIN_USERS, GUARD_SHARE = 5, 0.25   # block if more than 5 AND more than 25 % of active users would lose access
DETAIL_LIMIT = 200                       # entries kept per list in a run record


@contextmanager
def open_service_directory(db: Session):
    directory = ServiceDirectory(get_settings(), group_names(db))
    try:
        yield directory
    finally:
        directory.conn.unbind()


# --- single-user refresh (admin user page; also what revalidation does) ----------------------------
@dataclass
class SyncReport:
    checked: int = 0
    updated: int = 0
    disabled: int = 0
    roles_revoked: int = 0
    unchanged: int = 0
    details: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"checked": self.checked, "updated": self.updated, "disabled": self.disabled,
                "roles_revoked": self.roles_revoked, "unchanged": self.unchanged}


def sync_users(db: Session, actor_id: uuid.UUID | None, user_ids: list[uuid.UUID]) -> SyncReport:
    """Re-read the given AD-linked users by objectGUID. Caller commits. A lookup error raises
    DirectoryUnavailable (nothing changed); only a confirmed 'not found' removes access."""
    report = SyncReport()
    users = list(db.scalars(select(User).where(User.source == "ad", User.id.in_(user_ids)).order_by(User.username)))
    with open_service_directory(db) as directory:
        for user in users:
            report.checked += 1
            account = directory.by_guid(user.ad_object_guid)
            if account is None:
                if mark_missing(db, user, source="ad_sync", actor_id=actor_id):
                    report.disabled += 1
                    report.details.append(f"{user.username}: not found in AD, access removed")
                else:
                    report.unchanged += 1
                continue
            result = apply_directory_account(db, account, source="ad_sync", actor_id=actor_id, create=False)
            report.disabled += int(result.disabled)
            report.roles_revoked += int(result.roles_removed)
            if result.changes:
                report.updated += 1
            else:
                report.unchanged += 1
    return report


# --- settings ----------------------------------------------------------------------------------------
@dataclass
class SyncSettings:
    auto_enabled: bool
    interval_minutes: int


def get_sync_settings(db: Session) -> SyncSettings:
    rows = dict(db.execute(select(AppSetting.key, AppSetting.value).where(AppSetting.key.in_([AUTO_ENABLED, INTERVAL]))).all())
    interval = rows.get(INTERVAL, DEFAULT_INTERVAL)
    try:
        interval = min(max(int(interval), MIN_INTERVAL), MAX_INTERVAL)
    except (TypeError, ValueError):
        interval = DEFAULT_INTERVAL
    return SyncSettings(auto_enabled=rows.get(AUTO_ENABLED, True) is True, interval_minutes=interval)


class SyncSettingsError(ValueError):
    pass


def update_sync_settings(db: Session, request, actor: User, auto_enabled: bool, interval_raw) -> dict:
    """Validates, saves and audits. Caller commits."""
    try:
        interval = int(str(interval_raw).strip())
    except ValueError:
        raise SyncSettingsError("Enter the interval as a whole number of minutes.") from None
    if not MIN_INTERVAL <= interval <= MAX_INTERVAL:
        raise SyncSettingsError(f"The interval must be between {MIN_INTERVAL} and {MAX_INTERVAL} minutes.")
    current = get_sync_settings(db)
    changes = {}
    for key, old, new in ((AUTO_ENABLED, current.auto_enabled, auto_enabled), (INTERVAL, current.interval_minutes, interval)):
        if old != new:
            changes[key] = [old, new]
            row = db.get(AppSetting, key)
            if row is None:
                db.add(AppSetting(key=key, value=new, updated_by_id=actor.id))
            else:
                row.value, row.updated_by_id = new, actor.id
    if changes:
        audit(db, "admin.directory_sync_settings", "success", request=request, actor_id=actor.id,
              actor_username=actor.username, target_type="app_settings", detail={"changes": changes})
    return changes


def last_run(db: Session, status: str | None = None) -> DirectorySyncRun | None:
    query = select(DirectorySyncRun).order_by(DirectorySyncRun.started_at.desc()).limit(1)
    if status:
        query = query.where(DirectorySyncRun.status == status)
    return db.scalar(query)


def next_due(db: Session) -> datetime | None:
    """When the automatic sync runs next (None = automatic sync is off)."""
    s = get_sync_settings(db)
    if not s.auto_enabled:
        return None
    previous = last_run(db)
    return (previous.started_at + timedelta(minutes=s.interval_minutes)) if previous else utcnow()


def is_running(db: Session) -> bool:
    """True while some worker holds the sync lock (pg_locks is readable by every role)."""
    return bool(db.scalar(text("SELECT EXISTS (SELECT 1 FROM pg_locks WHERE locktype = 'advisory' "
                               "AND granted AND ((classid::bigint << 32) | objid::bigint) = :k)"), {"k": LOCK_KEY}))


# --- full synchronisation ------------------------------------------------------------------------------
@dataclass
class Scan:
    accounts: dict[uuid.UUID, DirectoryAccount] = field(default_factory=dict)
    looked_up: dict[uuid.UUID, DirectoryAccount | None] = field(default_factory=dict)  # known users not in any group
    groups: dict[str, int] = field(default_factory=dict)
    pages: int = 0


@dataclass
class SyncOutcome:
    status: str                      # success | failed | blocked | already_running | not_due
    run: DirectorySyncRun | None = None
    message: str = ""


class _Lists:
    def __init__(self):
        self.data: dict[str, list] = {}
        self.totals: dict[str, int] = {}

    def add(self, name: str, item: dict) -> None:
        self.totals[name] = self.totals.get(name, 0) + 1
        bucket = self.data.setdefault(name, [])
        if len(bucket) < DETAIL_LIMIT:
            bucket.append(item)

    def count(self, name: str) -> int:
        return self.totals.get(name, 0)

    def as_dict(self) -> dict:
        out = dict(self.data)
        truncated = {k: v - DETAIL_LIMIT for k, v in self.totals.items() if v > DETAIL_LIMIT}
        if truncated:
            out["truncated"] = truncated
        return out


def _scan(db: Session, directory: ServiceDirectory, page_size: int) -> Scan:
    scan = Scan()
    entries, member_of = {}, {}
    for role in sorted(role_group_map(db).values(), key=lambda r: r.code):
        dn = directory.group_dn(role.ad_group_name)
        count = 0
        for entry, page in directory.member_entries(dn, page_size):
            raw = entry.entry_raw_attributes.get("objectGUID", [b""])[0]
            if len(raw) != 16:
                raise DirectoryError("directory_data", f"an entry in {role.ad_group_name} has no objectGUID: {entry.entry_dn}")
            guid = uuid.UUID(bytes_le=raw)
            entries.setdefault(guid, entry)
            member_of.setdefault(guid, set()).add(role.ad_group_name)
            count += 1
        scan.groups[role.ad_group_name] = count
        scan.pages += directory.last_pages
    for guid, entry in entries.items():
        scan.accounts[guid] = directory.account_from_entry(entry, member_of[guid])
    known = list(db.scalars(select(User.ad_object_guid).where(User.source == "ad")))
    for guid in known:
        if guid not in scan.accounts:
            scan.looked_up[guid] = directory.by_guid(guid)   # None only when AD confirms it is gone
    return scan


def _has_access(user: User) -> bool:
    return user.enabled and bool(user.roles)


def _open_assigned(db: Session, user: User) -> int:
    return db.scalar(select(func.count()).select_from(Ticket).where(
        Ticket.assigned_to_id == user.id, Ticket.status.in_(workflow.OPEN_STATUSES))) or 0


def _plan_removals(db: Session, scan: Scan) -> tuple[int, int]:
    """(users who would lose access, users who currently have access) among AD-linked users."""
    mapping = role_group_map(db)
    users = {u.ad_object_guid: u for u in db.scalars(select(User).where(User.source == "ad"))}
    active = sum(1 for u in users.values() if _has_access(u))
    losing = 0
    for guid, user in users.items():
        if not _has_access(user):
            continue
        account = scan.accounts.get(guid) or scan.looked_up.get(guid)
        if account is None or not account.enabled or not any(g.lower() in mapping for g in account.groups):
            losing += 1
    return losing, active


def _updated_fields(result) -> list[str]:
    """Attribute changes worth listing as 'updated'. A disable or a role removal is listed in its own
    section, so it is not counted twice."""
    return [name for name, *_ in result.changes
            if not (name == "enabled" and result.disabled) and not (name == "roles" and result.roles_removed)]


def _apply(db: Session, scan: Scan, actor_id: uuid.UUID | None, lists: _Lists) -> None:
    for account in sorted(scan.accounts.values(), key=lambda a: a.username.lower()):
        existing = db.scalar(select(User).where(User.ad_object_guid == account.object_guid))
        if existing is None and not account.enabled:
            lists.add("skipped_disabled", {"username": account.username, "display_name": account.display_name})
            continue
        had_access = existing is not None and _has_access(existing)
        result = apply_directory_account(db, account, source="ad_sync", actor_id=actor_id, create=True)
        user = result.user
        roles = sorted(user.role_codes)
        if result.created:
            lists.add("created", {"username": user.username, "display_name": user.display_name, "roles": roles,
                                  "department": user.department})
        elif _updated_fields(result):
            lists.add("updated", {"username": user.username, "fields": _updated_fields(result)})
        if result.disabled:
            lists.add("disabled", {"username": user.username, "reason": "disabled in AD",
                                   "open_assigned": _open_assigned(db, user)})
        elif result.roles_removed:
            lost_all = had_access and not user.roles
            lists.add("roles_removed", {"username": user.username,
                                        "reason": "no longer in an SDL group" if lost_all else "SDL group membership changed",
                                        "roles": roles, "open_assigned": _open_assigned(db, user)})
        if len(roles) > 1:
            lists.add("conflicts", {"username": user.username, "groups": sorted(account.groups)})
    for guid, account in scan.looked_up.items():
        user = db.scalar(select(User).where(User.ad_object_guid == guid))
        if user is None:
            continue
        if account is None:
            if mark_missing(db, user, source="ad_sync", actor_id=actor_id):
                lists.add("disabled", {"username": user.username, "reason": "not found in AD",
                                       "open_assigned": _open_assigned(db, user)})
            continue
        had_roles = bool(user.roles)
        result = apply_directory_account(db, account, source="ad_sync", actor_id=actor_id, create=False)
        if result.disabled:
            lists.add("disabled", {"username": user.username, "reason": "disabled in AD",
                                   "open_assigned": _open_assigned(db, user)})
        if result.roles_removed and had_roles:
            lists.add("roles_removed", {"username": user.username, "reason": "no longer in an SDL group",
                                        "open_assigned": _open_assigned(db, user)})
        if _updated_fields(result):
            lists.add("updated", {"username": user.username, "fields": _updated_fields(result)})


def _message(message: str | None, error: DirectoryError | None) -> str | None:
    text_ = message or (str(error) if error else "")
    return text_[:2000] or None


def _record(db: Session, *, run_id, trigger, status, started, actor: User | None, scan: Scan | None,
            lists: _Lists | None, error: DirectoryError | None = None, message: str | None = None, request=None) -> DirectorySyncRun:
    lists = lists or _Lists()
    details = lists.as_dict()
    if scan is not None:
        details["groups"], details["pages"] = scan.groups, scan.pages
    run = DirectorySyncRun(
        id=run_id, trigger=trigger, status=status, started_at=started, finished_at=max(utcnow(), started),
        actor_id=actor.id if actor else None, scanned=len(scan.accounts) if scan else 0,
        created=lists.count("created"), updated=lists.count("updated"), disabled=lists.count("disabled"),
        roles_removed=lists.count("roles_removed"), conflicts=lists.count("conflicts"),
        errors=lists.count("errors") + (1 if error else 0),
        error_category=error.category if error else None,
        error_message=_message(message, error),
        details=details)
    db.add(run)
    audit(db, "directory.sync", "success" if status == "success" else "failure", request=request,
          actor_id=actor.id if actor else None,
          actor_username=actor.username if actor else "system:directory-sync",
          target_type="directory_sync_run", target_id=run_id,
          detail={"trigger": trigger, "status": status, "scanned": run.scanned, "created": run.created,
                  "updated": run.updated, "disabled": run.disabled, "roles_removed": run.roles_removed,
                  "conflicts": run.conflicts, "reason": run.error_category})
    return run


def run_directory_sync(db: Session, *, trigger: str, actor: User | None = None, request=None,
                       allow_large_removal: bool = False) -> SyncOutcome:
    """Runs one full synchronisation in `db` (which must have no pending changes). Commits.
    Returns already_running if another worker holds the lock, not_due for an automatic run that
    another worker has just done."""
    settings = get_settings()
    db.rollback()                                 # start a clean transaction for the lock
    run_id, started = uuid.uuid4(), utcnow()
    token = request_id_var.set(f"dirsync-{run_id.hex[:20]}")   # history rows written by this run carry its id
    try:
        if not db.scalar(text("SELECT pg_try_advisory_xact_lock(:k)"), {"k": LOCK_KEY}):
            db.rollback()
            return SyncOutcome("already_running", message="A directory synchronisation is already running.")
        if trigger == "automatic":
            due = next_due(db)
            if due is None or due > utcnow():
                db.rollback()
                return SyncOutcome("not_due")
        actor_id = actor.id if actor else None
        scan, lists = None, _Lists()
        t0 = time.monotonic()
        try:
            if not settings.directory_sync_enabled:
                raise DirectoryError("not_configured", "LDAP_BIND_USER / LDAP_BIND_PASSWORD are not set")
            with open_service_directory(db) as directory:
                scan = _scan(db, directory, settings.ldap_page_size)
            losing, active = _plan_removals(db, scan)
            if losing and not allow_large_removal and (
                    losing == active or (losing > GUARD_MIN_USERS and losing > GUARD_SHARE * active)):
                db.rollback()
                message = (f"{losing} of {active} active users would lose access. Nothing was changed. Check the "
                           "AD groups; if this is intended, run Sync Now and confirm the large removal.")
                run = _record(db, run_id=run_id, trigger=trigger, status="blocked", started=started, actor=actor,
                              scan=scan, lists=None, message=message, request=request)
                run.details = {**run.details, "guard": {"losing_access": losing, "active": active}}
                db.commit()
                log.warning("Directory sync blocked: %s", message)
                return SyncOutcome("blocked", run, message)
            _apply(db, scan, actor_id, lists)
        except DirectoryError as exc:
            db.rollback()
            run = _record(db, run_id=run_id, trigger=trigger, status="failed", started=started, actor=actor,
                          scan=None, lists=None, error=exc, request=request)
            db.commit()
            log.error("Directory sync failed (%s): %s", exc.category, str(exc)[:300])
            return SyncOutcome("failed", run, f"The directory could not be read completely ({exc.category}). "
                                              "Nothing was changed.")
        run = _record(db, run_id=run_id, trigger=trigger, status="success", started=started, actor=actor,
                      scan=scan, lists=lists, request=request)
        run.details = {**run.details, "seconds": round(time.monotonic() - t0, 2),
                       **({"large_removal_confirmed": True} if allow_large_removal else {})}
        db.commit()                                  # changes + run record + audit; releases the lock
        log.info("Directory sync %s: scanned=%s created=%s updated=%s disabled=%s roles_removed=%s conflicts=%s",
                 trigger, run.scanned, run.created, run.updated, run.disabled, run.roles_removed, run.conflicts)
        return SyncOutcome("success", run)
    except Exception as exc:                          # never let the scheduler thread die; record the failure
        db.rollback()
        log.exception("Directory sync crashed")
        try:
            run = _record(db, run_id=run_id, trigger=trigger, status="failed", started=started, actor=actor,
                          scan=None, lists=None, error=DirectoryError("internal_error", type(exc).__name__),
                          request=request)
            db.commit()
        except Exception:
            db.rollback()
            run = None
        return SyncOutcome("failed", run, "The synchronisation stopped because of an internal error. Nothing was changed.")
    finally:
        request_id_var.reset(token)
