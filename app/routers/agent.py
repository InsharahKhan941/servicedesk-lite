"""/agent - IT workspace on the internal app (SDL-Agents only; admins have read-only oversight in /admin).

V2-2 team scope: an agent works (engineer capacity) only on tickets in one of their active teams,
tickets not yet routed to any team, and tickets assigned to them. Tickets they raised or logged for
someone else are available read-and-comment under "My raised tickets" (requester capacity).
Everything else is 404, including direct URLs, attachments, search and actions.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from ..db import get_db
from ..models import Category, Notification, Team, Ticket
from ..models.base import utcnow
from ..security import permissions as perm
from ..security.csrf import verify_csrf
from ..security.permissions import require_agent
from ..security.session import Principal
from ..services import attachments as files_svc
from ..services import tickets as svc
from ..services import workflow
from ..services.teams import active_team_ids
from ..templating import flash, render
from . import requester_views
from .attachments import handle_upload, upload_rules
from .tickets_common import (
    PRIORITY_CHOICES, apply_filters, categories_for, sla_hints, order_for, paged_tickets, sortable, ticket_activity,
)

router = APIRouter(prefix="/agent")
QUEUES = {"mine": "My Assignments", "team": "My Team Queue", "unassigned": "Unassigned Tickets",
          "incidents": "Incidents", "requests": "Service Requests", "all": "All Tickets in My Scope"}


def _team_ids(db: Session, p: Principal) -> list:
    return active_team_ids(db, p.id)


# --- dashboard and queues (always within engineer scope) ------------------------------------------
@router.get("")
def home(request: Request, p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    """Four KPI cards, my recent active assignments and my pending approvals - all inside my scope."""
    from ..services import changes as chg

    team_ids = _team_ids(db, p)
    scope = perm.scope_clause(p, team_ids)
    open_only = Ticket.status.in_(workflow.OPEN_STATUSES)

    def count(*where):
        return db.scalar(select(func.count()).select_from(Ticket).where(*where)) or 0

    now = datetime.now(timezone.utc)
    pending = chg.pending_for(db, p)
    kpis = {"mine": count(perm.queue_filter(p, "mine", team_ids), open_only),
            "team": count(perm.queue_filter(p, "team", team_ids), open_only),
            "overdue": count(scope, open_only, Ticket.resolution_due_at < now),
            "approvals": len(pending)}
    assignments = list(db.scalars(select(Ticket).where(perm.queue_filter(p, "mine", team_ids), open_only)
                                  .order_by(Ticket.updated_at.desc()).limit(6)).unique())
    teams = list(db.scalars(select(Team).where(Team.id.in_(team_ids)).order_by(Team.name))) if team_ids else []
    return render(request, "agent/home.html", kpis=kpis, assignments=assignments, pending=pending[:6], teams=teams,
                  now_utc=now)


def _filter_lists(db: Session) -> dict:
    return {"categories": list(dict.fromkeys(db.scalars(select(Category.name).order_by(Category.sort_order, Category.name)))),
            "groups": list(db.scalars(select(Team.name).where(Team.is_active).order_by(Team.name)))}


@router.get("/queue/{queue}")
def queue(queue: str, request: Request, status: str | None = None, priority: str | None = None,
          category: str | None = None, group: str | None = None, q: str | None = None,
          sla: str | None = None, assignee: str | None = None,
          sort: str | None = None, dir: str | None = None, page: int = 1,
          p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    if queue not in QUEUES:
        raise HTTPException(status_code=404)
    query = sortable(select(Ticket).where(perm.queue_filter(p, queue, _team_ids(db, p))))
    query = apply_filters(query, status, priority, q, category, group, sla, assignee)
    default = ("priority", "asc") if queue in ("unassigned", "mine", "team") else ("updated", "desc")
    sort_key, sort_dir, order = order_for(sort, dir, default)
    params = {"status": status, "priority": priority, "category": category, "group": group, "q": q,
              "sla": sla if sla == "overdue" else None, "assignee": assignee, "sort": sort_key, "dir": sort_dir}
    data = paged_tickets(db, query, page, params, sort=order)
    filters = {k: v for k, v in params.items() if v and k not in ("sort", "dir")}
    return render(request, "agent/queue.html", queue=queue, title=QUEUES[queue], status=status or "",
                  list_url=f"/agent/queue/{queue}", ticket_url="/agent/tickets", readonly=False,
                  priority=priority or "", category=category or "", group=group or "", q=q or "",
                  sla=sla if sla == "overdue" else "", assignee=assignee or "",
                  sort=sort_key, dir=sort_dir, filters=filters, **_filter_lists(db), **data)


# --- My raised tickets (requester capacity) --------------------------------------------------------
def _raised_clause(p: Principal):
    return and_(Ticket.type != "change", or_(Ticket.requester_id == p.id, Ticket.created_by_id == p.id))


@router.get("/raised")
def raised(request: Request, status: str | None = None, q: str | None = None, page: int = 1,
           p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    query = apply_filters(sortable(select(Ticket).where(_raised_clause(p))), status, None, q)
    sort_key, sort_dir, order = order_for(None, None, ("updated", "desc"))
    data = paged_tickets(db, query, page, {"status": status, "q": q}, sort=order)
    return render(request, "agent/queue.html", queue="raised", title="My Raised Tickets", status=status or "",
                  list_url="/agent/raised", ticket_url="/agent/raised", readonly=False, raised=True,
                  priority="", category="", group="", q=q or "", sla="", assignee="", sort=sort_key, dir=sort_dir,
                  filters={k: v for k, v in {"status": status, "q": q}.items() if v}, **_filter_lists(db), **data)


requester_views.register(router, "/raised", "/agent/raised", require_agent)


# --- form C: IT creates an incident or a service request -------------------------------------------
def _new_form(request: Request, db: Session, p: Principal, type: str, form: dict | None = None,
              error: str | None = None, status_code: int = 200):
    type = type if type in svc.TYPE_LABELS else "incident"
    teams = list(db.scalars(select(Team).where(Team.is_active).order_by(Team.name)))
    return render(request, "agent/new.html", status_code=status_code, type=type, form=form or {}, error=error,
                  categories=categories_for(db, type), priorities=PRIORITY_CHOICES, sla_hints=sla_hints(db), teams=teams,
                  engineers=svc.assignable_engineers(db), requesters=svc.eligible_requesters(db),
                  channels=svc.CHANNEL_LABELS, **upload_rules())


@router.get("/new")
def new_ticket(request: Request, type: str = "incident", p: Principal = Depends(require_agent),
               db: Session = Depends(get_db)):
    return _new_form(request, db, p, type)


@router.post("/new", dependencies=[Depends(verify_csrf)])
def create(request: Request, type: str = Form("incident"), requester_id: str = Form("self"),
           channel: str = Form(""), title: str = Form(""), description: str = Form(""), category_id: str = Form(""),
           priority: str = Form(""), required_by: str = Form(""), group_id: str = Form(""),
           assignee_id: str = Form(""), files: list[UploadFile | str] = File(default=[]),
           p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    form = {"requester_id": requester_id, "channel": channel, "title": title, "description": description,
            "category_id": category_id, "priority": priority, "required_by": required_by, "group_id": group_id,
            "assignee_id": assignee_id}
    try:
        items = files_svc.read_uploads(files)
    except files_svc.AttachmentError as exc:
        return _new_form(request, db, p, type, form, f"{exc.message} Choose the files again, then create.", 400)
    try:
        t = svc.create_ticket(db, p, type=type, title=title, description=description, category_id=category_id,
                              priority=priority, required_by=required_by, requester_id=requester_id,
                              channel=channel, group_id=group_id, assignee_id=assignee_id)
        db.commit()
    except svc.TicketError as exc:
        db.rollback()
        return _new_form(request, db, p, type, form, exc.message + (" Choose the files again." if items else ""), 400)
    flash(request, f"{t.number} created.")
    if items:
        message, category = files_svc.describe(files_svc.attach_all(db, p, t, items))
        flash(request, message, category)
    if perm.engineer_scope(db, p, t):
        return RedirectResponse(f"/agent/tickets/{t.number}", status_code=303)
    flash(request, f"{t.number} was routed to a team you are not in. You can follow it under My raised tickets.", "info")
    return RedirectResponse(f"/agent/raised/{t.number}", status_code=303)


# --- form D (Update, fields only) and form E (Post, message only) -----------------------------------
def _engineer_ticket(db: Session, p: Principal, number: str) -> Ticket | RedirectResponse:
    """The ticket if this agent has engineer scope on it. An agent who only raised it is sent to the
    requester view (/agent/raised); anyone else gets 404 so ticket numbers outside the scope stay hidden."""
    t = db.scalar(select(Ticket).where(Ticket.number == number.upper()))
    if t is not None and t.type == "change":      # changes have their own pages and rules
        if perm.can_view_change(db, p, t):
            return RedirectResponse(f"/agent/changes/{t.number}", status_code=303)
        raise HTTPException(status_code=404)
    if t is not None and perm.engineer_scope(db, p, t):
        return t
    if t is not None and perm.requester_capacity(p, t):
        return RedirectResponse(f"/agent/raised/{t.number}", status_code=303)
    raise HTTPException(status_code=404)


def _ticket_page(request: Request, db: Session, p: Principal, t: Ticket, status_code: int = 200, **ctx):
    engineers = svc.assignable_engineers(db)
    return render(request, "agent/ticket.html", status_code=status_code, ticket=t, **upload_rules(),
                  can_attach=perm.can_upload(db, p, t),
                  teams=list(db.scalars(select(Team).where(or_(Team.is_active, Team.id == t.assignment_group_id))
                                        .order_by(Team.name))),
                  engineers=engineers, my_teams=set(_team_ids(db, p)),
                  transitions=workflow.allowed_transitions(t.status, workflow.AGENT),
                  resolution_codes=svc.RESOLUTION_CODES, channels=svc.CHANNEL_LABELS,
                  **ticket_activity(db, p, t, portal=False), **ctx)


@router.get("/tickets/{number}")
def ticket(number: str, request: Request, p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    t = _engineer_ticket(db, p, number)
    if isinstance(t, RedirectResponse):
        return t
    return _ticket_page(request, db, p, t, form={})


@router.post("/tickets/{number}", dependencies=[Depends(verify_csrf)])
def update_fields(number: str, request: Request, version: str = Form(""), group_id: str = Form(None),
                  assignee_id: str = Form(None), status: str = Form(None), resolution_code: str = Form(None),
                  resolution_notes: str = Form(None), state_reason: str = Form(""), action: str = Form("update"),
                  p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    """Update = ticket fields only (server-side allowlist). Message fields, priority, category, title,
    description or requester sent here are not even read."""
    t = _engineer_ticket(db, p, number)
    if isinstance(t, RedirectResponse):
        return t
    u = svc.AgentUpdate(version=version, group_id=group_id, assignee_id=assignee_id, status=status,
                        resolution_code=resolution_code, resolution_notes=resolution_notes,
                        state_reason=state_reason, assign_to_me=action == "assign_me")
    try:
        changes = svc.agent_update(db, p, t, u)
        db.commit()
    except (svc.TicketError, StaleDataError) as exc:
        db.rollback()
        db.expire_all()
        t = db.scalar(select(Ticket).where(Ticket.id == t.id))
        conflict = isinstance(exc, (svc.TicketConflict, StaleDataError))
        message = exc.message if isinstance(exc, svc.TicketError) else \
            f"{t.number} was changed by someone else. Review the latest version and try again."
        form = {} if conflict else {"group_id": group_id, "assignee_id": assignee_id, "status": status,
                                    "resolution_code": resolution_code, "resolution_notes": resolution_notes,
                                    "state_reason": state_reason}
        return _ticket_page(request, db, p, t, status_code=409 if conflict else 400, error=message, form=form)
    if not changes:
        flash(request, "No changes to save.", "info")
        return RedirectResponse(f"/agent/tickets/{t.number}", status_code=303)
    flash(request, f"{t.number} updated: {', '.join(dict.fromkeys(changes))}.")
    if not perm.engineer_scope(db, p, t):  # handed off to a team this agent is not in
        group = t.assignment_group.name if t.assignment_group else "another team"
        flash(request, f"{t.number} is now with {group}; it has left your queues.", "info")
        if perm.requester_capacity(p, t):
            return RedirectResponse(f"/agent/raised/{t.number}", status_code=303)
        return RedirectResponse("/agent/queue/team", status_code=303)
    return RedirectResponse(f"/agent/tickets/{t.number}", status_code=303)


@router.post("/tickets/{number}/post", dependencies=[Depends(verify_csrf)])
def post(number: str, request: Request, visibility: str = Form("public"), body: str = Form(""),
         p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    """Post = a public comment or an internal work note. Never reads or changes ticket fields."""
    t = _engineer_ticket(db, p, number)
    if isinstance(t, RedirectResponse):
        return t
    try:
        kind = svc.post_message(db, p, t, visibility, body)
        db.commit()
    except svc.TicketError as exc:
        db.rollback()
        return _ticket_page(request, db, p, t, status_code=400, error=exc.message, form={},
                            draft=body, draft_visibility=visibility)
    flash(request, f"{'Work note' if kind == 'work note' else 'Comment'} added to {t.number}.")
    return RedirectResponse(f"/agent/tickets/{t.number}#activity", status_code=303)


@router.post("/tickets/{number}/attachments", dependencies=[Depends(verify_csrf)])
def upload(number: str, request: Request, files: list[UploadFile | str] = File(default=[]),
           p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    t = _engineer_ticket(db, p, number)
    if isinstance(t, RedirectResponse):
        return t
    return handle_upload(request, db, p, t, files, f"/agent/tickets/{t.number}")


@router.get("/notifications")
def notifications(request: Request, p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    """V2: IT staff read their in-app notifications in the IT workspace (no switching to the portal)."""
    rows = list(db.scalars(select(Notification).where(Notification.user_id == p.id)
                           .order_by(Notification.created_at.desc()).limit(50)))
    db.execute(update(Notification).where(Notification.user_id == p.id, Notification.status == "delivered")
               .values(status="read", read_at=utcnow()))
    db.commit()
    return render(request, "portal/notifications.html", notifications=rows)
