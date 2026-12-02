"""Basic service desk reporting: plain SQL aggregates over the tickets table (no external tools).

Period filter: tickets CREATED in the last 7 / 30 / 90 days, or all time. "Overdue" is always
the current state: an open ticket whose resolution target has passed. Engineer statistics use
the ticket's assigned engineer (the engineer who holds the ticket, or held it when resolved).
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from ..models import Category, Team, TeamMember, Ticket, User
from . import workflow as wf

PERIODS = {"7": "Last 7 days", "30": "Last 30 days", "90": "Last 90 days", "all": "All time"}


def period_start(period: str) -> datetime | None:
    return None if period == "all" else datetime.now(timezone.utc) - timedelta(days=int(period))


def overdue_clause(now: datetime | None = None):
    """Open incident/request past its resolution target (changes have no SLA)."""
    now = now or datetime.now(timezone.utc)
    return and_(Ticket.type != "change", Ticket.status.in_(wf.OPEN_STATUSES), Ticket.resolution_due_at < now)


@dataclass
class Report:
    period: str
    total: int = 0
    open: int = 0
    resolved: int = 0
    closed: int = 0
    overdue: int = 0
    unassigned_open: int = 0
    sla_met: int = 0
    sla_measured: int = 0
    by_priority: dict = field(default_factory=dict)
    by_status: dict = field(default_factory=dict)
    by_category: list = field(default_factory=list)   # (name, total, open)
    by_group: list = field(default_factory=list)      # (name or None, total, open, overdue)
    engineers: list = field(default_factory=list)     # dicts
    overdue_tickets: list = field(default_factory=list)

    @property
    def sla_percent(self) -> int | None:
        return round(100 * self.sla_met / self.sla_measured) if self.sla_measured else None


def build(db: Session, period: str = "30") -> Report:
    period = period if period in PERIODS else "30"
    start = period_start(period)
    now = datetime.now(timezone.utc)
    # V2-4: incident/request reporting and SLA figures never include change requests
    in_period = and_(Ticket.type != "change", Ticket.created_at >= start) if start else (Ticket.type != "change")
    is_open = Ticket.status.in_(wf.OPEN_STATUSES)
    overdue = overdue_clause(now)
    r = Report(period)

    r.by_status = dict(db.execute(select(Ticket.status, func.count()).where(in_period).group_by(Ticket.status)).all())
    r.total = sum(r.by_status.values())
    r.open = sum(r.by_status.get(s, 0) for s in wf.OPEN_STATUSES)
    r.resolved, r.closed = r.by_status.get(wf.RESOLVED, 0), r.by_status.get(wf.CLOSED, 0)
    r.by_priority = dict(db.execute(select(Ticket.priority, func.count()).where(in_period)
                                    .group_by(Ticket.priority)).all())
    r.overdue = db.scalar(select(func.count()).select_from(Ticket).where(in_period, overdue)) or 0
    r.unassigned_open = db.scalar(select(func.count()).select_from(Ticket).where(
        in_period, is_open, Ticket.assigned_to_id.is_(None))) or 0
    met = db.execute(select(func.count(), func.count().filter(Ticket.resolved_at <= Ticket.resolution_due_at))
                     .where(in_period, Ticket.resolved_at.is_not(None), Ticket.resolution_due_at.is_not(None))).one()
    r.sla_measured, r.sla_met = met[0] or 0, met[1] or 0

    open_n = func.count().filter(is_open)
    r.by_category = [tuple(row) for row in db.execute(
        select(Category.name, func.count(), open_n).join(Ticket, Ticket.category_id == Category.id)
        .where(in_period).group_by(Category.name).order_by(func.count().desc(), Category.name)).all()]
    r.by_group = [tuple(row) for row in db.execute(
        select(Team.name, func.count(), open_n, func.count().filter(overdue))
        .select_from(Ticket).outerjoin(Team, Team.id == Ticket.assignment_group_id)
        .where(in_period).group_by(Team.name).order_by(func.count().desc(), Team.name.nulls_last())).all()]

    # Engineers: current active IT staff in a team, plus anyone holding tickets in the period.
    resolved_hours = func.avg(func.extract("epoch", Ticket.resolved_at - Ticket.created_at) / 3600.0)
    rows = db.execute(
        select(User, func.count().filter(is_open), func.count().filter(overdue),
               func.count().filter(Ticket.status.in_((wf.RESOLVED, wf.CLOSED))),
               resolved_hours.filter(Ticket.resolved_at.is_not(None)))
        .join(Ticket, Ticket.assigned_to_id == User.id)
        .where(in_period).group_by(User.id).order_by(User.display_name)).all()
    stats = {u.id: {"user": u, "open": o, "overdue": od, "resolved": rs,
                    "avg_hours": float(avg) if avg is not None else None} for u, o, od, rs, avg in rows}
    for u in db.scalars(select(User).join(TeamMember, TeamMember.user_id == User.id)
                        .where(TeamMember.is_active, User.enabled).distinct()):
        if not u.is_it_agent:  # V2: only IT agents are engineers
            continue
        stats.setdefault(u.id, {"user": u, "open": 0, "overdue": 0, "resolved": 0, "avg_hours": None})
    r.engineers = sorted(stats.values(), key=lambda s: (-s["open"], s["user"].display_name))

    r.overdue_tickets = list(db.scalars(select(Ticket).where(in_period, overdue)
                                        .order_by(Ticket.resolution_due_at).limit(15)).unique())
    return r


def ticket_rows(db: Session, period: str):
    """Rows for the CSV export (one per ticket created in the period)."""
    start = period_start(period if period in PERIODS else "30")
    query = select(Ticket).where(Ticket.type != "change").order_by(Ticket.created_at)
    if start:
        query = query.where(Ticket.created_at >= start)
    now = datetime.now(timezone.utc)
    for t in db.scalars(query).unique():
        overdue = t.status in wf.OPEN_STATUSES and t.resolution_due_at is not None and t.resolution_due_at < now
        yield [t.number, t.type, t.title, wf.STATUS_LABELS.get(t.status, t.status), wf.PRIORITY_LABELS[t.priority],
               t.category.name, t.assignment_group.name if t.assignment_group else "",
               t.assignee.display_name if t.assignee else "", t.requester.display_name,
               _iso(t.created_at), _iso(t.resolution_due_at), _iso(t.resolved_at), _iso(t.closed_at),
               "yes" if overdue else "no"]


CSV_HEADER = ["Number", "Type", "Short description", "State", "Priority", "Category", "Assignment group",
              "Assigned to", "Requested by", "Created (UTC)", "Resolve by (UTC)", "Resolved (UTC)", "Closed (UTC)",
              "Overdue"]


def _iso(value: datetime | None) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M") if value else ""

