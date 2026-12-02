"""Administration of reference data: assignment groups, categories, SLA policies, AD group mappings.

Every change is validated here, written in the caller's transaction, and recorded in the
append-only audit log with the old and new values. Nothing is ever deleted: teams and
categories are deactivated, so historical tickets keep their group and category.
"""
import re
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Category, Role, SlaPolicy, Team, Ticket
from ..security.session import Principal
from . import workflow as wf
from .audit import audit
from .tickets import TicketError

MAX_SLA_HOURS = 90 * 24
_BAD_GROUP_CHARS = re.compile(r'[\x00-\x1f*()\\"/\[\]:;|=+<>?,]')


class AdminError(TicketError):
    pass


def _text(value: str | None, label: str, max_len: int, required: bool = True, min_len: int = 2) -> str | None:
    value = " ".join((value or "").replace("\x00", "").split())
    if not value:
        if required:
            raise AdminError(f"Enter a {label}.")
        return None
    if len(value) < min_len:
        raise AdminError(f"The {label} must be at least {min_len} characters.")
    if len(value) > max_len:
        raise AdminError(f"The {label} can be at most {max_len} characters.")
    return value


def _description(value: str | None) -> str | None:
    value = (value or "").replace("\x00", "").strip()
    if len(value) > 500:
        raise AdminError("The description can be at most 500 characters.")
    return value or None


def _uuid(value) -> uuid.UUID | None:
    if value in (None, "", "none"):
        return None
    try:
        return uuid.UUID(str(value))
    except ValueError:
        raise AdminError("Choose a valid option.") from None


def _changes(obj, **new) -> dict:
    """{field: [old, new]} for fields whose value changes; applies the new values."""
    out = {}
    for field, value in new.items():
        old = getattr(obj, field)
        if old != value:
            out[field] = [old, value]
            setattr(obj, field, value)
    return out


def _jsonable(changes: dict) -> dict:
    return {k: [v if isinstance(v, (str, int, float, bool, type(None))) else str(v) for v in pair]
            for k, pair in changes.items()}


def _audit(db: Session, request, p: Principal, event: str, target_type: str, target_id, detail: dict) -> None:
    audit(db, event, "success", request=request, actor_id=p.id, actor_username=p.user.username,
          target_type=target_type, target_id=target_id, detail=detail)


def _unique(db: Session, model, name: str, exclude_id=None, label: str = "name", kind: str | None = None) -> None:
    query = select(model.id).where(func.lower(model.name) == name.lower())
    if kind is not None:  # categories: names are unique per kind (incident category / request type)
        query = query.where(model.kind == kind)
    if exclude_id is not None:
        query = query.where(model.id != exclude_id)
    if db.scalar(query):
        raise AdminError(f"Another record already uses the {label} '{name}'.")


# --- teams ---------------------------------------------------------------------------------
def open_ticket_count(db: Session, team: Team) -> int:
    """Tickets that still need the group: anything not Closed (Resolved tickets can be reopened)."""
    return db.scalar(select(func.count()).select_from(Ticket).where(
        Ticket.assignment_group_id == team.id, Ticket.status != wf.CLOSED)) or 0


def create_team(db: Session, request, p: Principal, name: str, description: str | None) -> Team:
    name = _text(name, "team name", 100)
    _unique(db, Team, name)
    team = Team(name=name, description=_description(description), is_active=True)
    db.add(team)
    db.flush()
    _audit(db, request, p, "admin.team_created", "team", team.id, {"name": name})
    return team


def update_team(db: Session, request, p: Principal, team: Team, name: str, description: str | None,
                is_active: bool) -> dict:
    name = _text(name, "team name", 100)
    _unique(db, Team, name, exclude_id=team.id)
    if team.is_active and not is_active:
        pending = open_ticket_count(db, team)
        if pending:
            raise AdminError(f"{team.name} still has {pending} ticket(s) that are not closed. Move them to another "
                             "group (or close them) before deactivating it.")
        defaults = list(db.scalars(select(Category.name).where(Category.default_team_id == team.id,
                                                               Category.is_active).order_by(Category.name)))
        if defaults:
            raise AdminError(f"{team.name} is the default group for: {', '.join(defaults)}. "
                             "Choose another default group for those categories first.")
    changes = _changes(team, name=name, description=_description(description), is_active=is_active)
    if changes:
        _audit(db, request, p, "admin.team_updated", "team", team.id, {"team": team.name, "changes": _jsonable(changes)})
    return changes


# --- categories ----------------------------------------------------------------------------
def _default_team(db: Session, team_id) -> Team | None:
    key = _uuid(team_id)
    if key is None:
        return None
    team = db.get(Team, key)
    if team is None or not team.is_active:
        raise AdminError("Choose an active assignment group as the default (or none).")
    return team


def _sort_order(value) -> int:
    try:
        n = int(str(value or "0").strip())
    except ValueError:
        raise AdminError("The order must be a whole number.") from None
    if not 0 <= n <= 9999:
        raise AdminError("The order must be between 0 and 9999.")
    return n


def create_category(db: Session, request, p: Principal, name: str, description: str | None, default_team_id,
                    sort_order, kind: str = "incident") -> Category:
    if kind not in ("incident", "request"):
        raise AdminError("Choose incident category or request type.")
    label = "request type name" if kind == "request" else "category name"
    name = _text(name, label, 100)
    _unique(db, Category, name, kind=kind)
    team = _default_team(db, default_team_id)
    cat = Category(name=name, kind=kind, description=_description(description),
                   default_team_id=team.id if team else None, sort_order=_sort_order(sort_order), is_active=True)
    db.add(cat)
    db.flush()
    _audit(db, request, p, "admin.category_created", "category", cat.id,
           {"name": name, "kind": kind, "default_team": team.name if team else None})
    return cat


def update_category(db: Session, request, p: Principal, cat: Category, name: str, description: str | None,
                    default_team_id, sort_order, is_active: bool) -> dict:
    name = _text(name, "request type name" if cat.kind == "request" else "category name", 100)
    _unique(db, Category, name, exclude_id=cat.id, kind=cat.kind)
    team = _default_team(db, default_team_id) if _uuid(default_team_id) != cat.default_team_id else \
        (db.get(Team, cat.default_team_id) if cat.default_team_id else None)
    if is_active and team is not None and not team.is_active:
        raise AdminError(f"The default group {team.name} is inactive. Choose an active group.")
    old_team = db.get(Team, cat.default_team_id).name if cat.default_team_id else None
    changes = _changes(cat, name=name, description=_description(description),
                       default_team_id=team.id if team else None, sort_order=_sort_order(sort_order),
                       is_active=is_active)
    if "default_team_id" in changes:
        changes["default_team"] = [old_team, team.name if team else None]
        del changes["default_team_id"]
    if changes:
        _audit(db, request, p, "admin.category_updated", "category", cat.id,
               {"category": cat.name, "changes": _jsonable(changes)})
    return changes


# --- SLA policies ----------------------------------------------------------------------------
def _minutes(value, label: str) -> int:
    try:
        hours = float(str(value).strip().replace(",", "."))
    except ValueError:
        raise AdminError(f"Enter the {label} in hours, for example 4 or 0.5.") from None
    minutes = round(hours * 60)
    if minutes < 1 or hours > MAX_SLA_HOURS:
        raise AdminError(f"The {label} must be between 1 minute and {MAX_SLA_HOURS} hours.")
    return minutes


def update_sla(db: Session, request, p: Principal, policy: SlaPolicy, name: str, response_hours,
               resolution_hours, is_active: bool) -> dict:
    name = _text(name, "policy name", 64)
    response, resolution = _minutes(response_hours, "response target"), _minutes(resolution_hours, "resolution target")
    if resolution < response:
        raise AdminError("The resolution target cannot be shorter than the response target.")
    changes = _changes(policy, name=name, response_minutes=response, resolution_minutes=resolution,
                       is_active=is_active)
    if changes:
        _audit(db, request, p, "admin.sla_updated", "sla_policy", policy.id,
               {"priority": policy.priority, "changes": _jsonable(changes)})
    return changes


# --- AD group -> role mapping ------------------------------------------------------------------
def update_role_group(db: Session, request, p: Principal, role: Role, group: str) -> dict:
    group = _text(group, "group name", 64, min_len=2)
    if _BAD_GROUP_CHARS.search(group):
        raise AdminError("Enter the group's name (sAMAccountName or CN) only, without a distinguished name or "
                         "special characters such as * ( ) \\ / , = ; : | [ ] < > ? \" +.")
    clash = db.scalar(select(Role).where(func.lower(Role.ad_group_name) == group.lower(), Role.id != role.id))
    if clash:
        raise AdminError(f"{group} is already mapped to the {clash.name} role. Each role needs its own group.")
    changes = _changes(role, ad_group_name=group)
    if changes:
        _audit(db, request, p, "admin.role_mapping_updated", "role", role.id,
               {"role": role.code, "changes": _jsonable(changes)})
    return changes
