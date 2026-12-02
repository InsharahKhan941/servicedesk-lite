"""Ticket queries shared by the portal and agent consoles."""
from urllib.parse import urlencode

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, aliased

from ..models import Category, Team, Ticket, TicketAttachment, TicketComment, TicketHistory, User
from ..security import permissions as perm
from ..security.session import Principal
from ..services import workflow

PER_PAGE = 20
# What a requester sees of the field history (never work-note events or internal fields)
PORTAL_HISTORY_ACTIONS = {"created", "status", "resolution", "assignment", "attachment"}
FIELD_LABELS = {"assigned_to": "Assigned to", "assignment_group": "Assignment group", "status": "State",
                "priority": "Priority", "impact": "Impact", "urgency": "Urgency", "category": "Category",
                "resolution": "Resolution"}


PRIORITY_CHOICES = [(1, "P1 - Critical"), (2, "P2 - High"), (3, "P3 - Moderate"), (4, "P4 - Low")]


def _duration(minutes: int) -> str:
    if minutes < 60:
        return f"{minutes} min"
    if minutes % 1440 == 0:
        return f"{minutes // 1440} day{'s' if minutes // 1440 != 1 else ''}"
    return f"{minutes // 60} h" + (f" {minutes % 60} min" if minutes % 60 else "")


def sla_hints(db: Session) -> dict[int, str]:
    """What each priority means for the requester (shown next to the priority choice)."""
    from ..models import SlaPolicy

    return {pol.priority: f"response within {_duration(pol.response_minutes)}, "
                          f"resolution target {_duration(pol.resolution_minutes)}"
            for pol in db.scalars(select(SlaPolicy).where(SlaPolicy.is_active))}


def categories_for(db: Session, kind: str, include_id=None) -> list[Category]:
    """Active incident categories (kind='incident') or request types (kind='request')."""
    query = select(Category).where(Category.kind == kind)
    query = query.where(or_(Category.is_active, Category.id == include_id)) if include_id else query.where(Category.is_active)
    return list(db.scalars(query.order_by(Category.sort_order, Category.name)))


def ticket_by_number(db: Session, p: Principal, number: str) -> Ticket:
    ticket = db.scalar(select(Ticket).where(Ticket.number == number.upper()))
    # 404, not 403: nobody learns which ticket numbers exist outside their scope.
    if ticket is None or not perm.can_view_ticket(db, p, ticket):
        raise HTTPException(status_code=404)
    return ticket


def ticket_activity(db: Session, p: Principal, ticket: Ticket, portal: bool) -> dict:
    internal = not portal and perm.can_see_internal_notes(db, p, ticket)
    comments_q = select(TicketComment).where(TicketComment.ticket_id == ticket.id)
    if not internal:
        comments_q = comments_q.where(TicketComment.visibility == "public")
    comments = list(db.scalars(comments_q.order_by(TicketComment.created_at)).unique())
    history_q = select(TicketHistory, User).outerjoin(User, User.id == TicketHistory.actor_id) \
        .where(TicketHistory.ticket_id == ticket.id, TicketHistory.action.notin_(["comment", "work_note"]))
    if not internal and ticket.type != "change":   # change history (approvals, field edits) is IT-only content anyway
        history_q = history_q.where(TicketHistory.action.in_(PORTAL_HISTORY_ACTIONS))
    history = list(db.execute(history_q.order_by(TicketHistory.created_at)).all())
    attachments = list(db.scalars(select(TicketAttachment)
                                  .where(TicketAttachment.ticket_id == ticket.id, TicketAttachment.status == "active")
                                  .order_by(TicketAttachment.uploaded_at.desc())).unique())
    stream = [{"kind": "work_note" if c.visibility == "internal" else "comment", "who": c.author.display_name,
               "staff": c.author_id != ticket.requester_id and bool(c.author.role_codes & {"agent", "admin"}), "when": c.created_at, "text": c.body}
              for c in comments]
    stream += [{"kind": "field", "who": u.display_name if u else "System", "staff": True, "when": h.created_at,
                "text": history_text(h)} for h, u in history]
    stream.sort(key=lambda a: (a["when"], a["kind"] != "field"), reverse=True)
    return {"activity": stream, "attachments": attachments}


def history_text(h: TicketHistory) -> str:
    if h.action == "created":
        return f"Ticket created: {h.new_value}" if h.new_value else "Ticket created"
    if h.action == "attachment":
        return f"Attachment added: {h.new_value}"
    if h.action == "state_reason":
        return f"State change reason: {h.new_value}"
    if h.action == "approval":
        return f"Approval: {h.new_value}"
    if h.action == "change_field":
        return f"{h.field}: {h.old_value or '(empty)'} → {h.new_value or '(empty)'}"
    if h.field == "status":
        return (f"State: {workflow.ALL_STATUS_LABELS.get(h.old_value, h.old_value or '-')} → "
                f"{workflow.ALL_STATUS_LABELS.get(h.new_value, h.new_value)}")
    if h.field == "resolution":
        return f"Resolution: {h.new_value}"
    if h.field:
        label = FIELD_LABELS.get(h.field, h.field.replace("_", " ").capitalize())
        return f"{label}: {h.old_value or '(empty)'} → {h.new_value or '(empty)'}"
    return h.action.replace("_", " ").capitalize()


Requester, Assignee = aliased(User), aliased(User)
SORTS = {
    "number": Ticket.number, "title": Ticket.title, "priority": Ticket.priority, "state": Ticket.status,
    "category": Category.name, "group": Team.name, "assignee": Assignee.display_name,
    "requester": Requester.display_name, "created": Ticket.created_at, "updated": Ticket.updated_at,
    "due": Ticket.resolution_due_at,
}


def sortable(query):
    return (query.join(Category, Category.id == Ticket.category_id)
            .join(Requester, Requester.id == Ticket.requester_id)
            .outerjoin(Team, Team.id == Ticket.assignment_group_id)
            .outerjoin(Assignee, Assignee.id == Ticket.assigned_to_id))


def order_for(sort: str | None, direction: str | None, default=("updated", "desc")):
    key = sort if sort in SORTS else default[0]
    desc = (direction or (default[1] if key == default[0] else "asc")) == "desc"
    col = SORTS[key]
    return key, "desc" if desc else "asc", [col.desc().nulls_last() if desc else col.asc().nulls_last(),
                                             Ticket.number.desc()]


def paged_tickets(db: Session, query, page: int, params: dict, sort=None) -> dict:
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    pages = max((total + PER_PAGE - 1) // PER_PAGE, 1)
    page = min(max(page, 1), pages)
    rows = list(db.scalars(query.order_by(*(sort or [Ticket.updated_at.desc()]))
                           .offset((page - 1) * PER_PAGE).limit(PER_PAGE)).unique())
    return {"tickets": rows, "page": page, "pages": pages, "total": total,
            "first": (page - 1) * PER_PAGE + 1 if total else 0, "last": min(page * PER_PAGE, total),
            "base_qs": urlencode({k: v for k, v in params.items() if v})}


def apply_filters(query, status: str | None, priority: str | None, q: str | None,
                  category: str | None = None, group: str | None = None, sla: str | None = None,
                  assignee: str | None = None):
    if status == "open":
        query = query.where(Ticket.status.in_(workflow.OPEN_STATUSES))
    elif status in workflow.STATUS_LABELS:
        query = query.where(Ticket.status == status)
    if priority and priority.isdigit() and 1 <= int(priority) <= 4:
        query = query.where(Ticket.priority == int(priority))
    if category:
        query = query.where(Ticket.category.has(Category.name == category))
    if group == "none":
        query = query.where(Ticket.assignment_group_id.is_(None))
    elif group:
        query = query.where(Ticket.assignment_group.has(Team.name == group))
    if sla == "overdue":
        from datetime import datetime, timezone

        query = query.where(Ticket.status.in_(workflow.OPEN_STATUSES),
                            Ticket.resolution_due_at < datetime.now(timezone.utc))
    if assignee == "none":
        query = query.where(Ticket.assigned_to_id.is_(None))
    elif assignee:
        query = query.where(Ticket.assignee.has(User.username == assignee[:256]))
    if q and q.strip():
        term = q.strip()[:100]
        query = query.where(or_(Ticket.title.ilike(f"%{term}%"), Ticket.description.ilike(f"%{term}%"),
                                Ticket.number == term.upper()))
    return query
