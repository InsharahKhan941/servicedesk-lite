"""/portal - employee self-service. Every route requires a signed-in user with an application role;
employees only ever see their own tickets and public comments."""
from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import AccountHistory, Category, Notification, Ticket
from ..models.base import utcnow
from ..security.csrf import verify_csrf
from ..security.permissions import require_employee
from ..security.session import Principal
from ..services import attachments as files_svc
from ..services import tickets as svc
from ..services import workflow
from ..templating import flash, render
from . import requester_views
from .attachments import upload_rules
from .tickets_common import (
    PRIORITY_CHOICES, apply_filters, categories_for, sla_hints, paged_tickets,
)

router = APIRouter(prefix="/portal")


def _mine(p: Principal):
    return select(Ticket).where(Ticket.requester_id == p.id, Ticket.type != "change")


def _categories(db: Session, kind: str = "incident") -> list[Category]:
    return categories_for(db, kind)


@router.get("")
def home(request: Request, p: Principal = Depends(require_employee), db: Session = Depends(get_db)):
    counts = dict(db.execute(select(Ticket.status, func.count()).where(Ticket.requester_id == p.id, Ticket.type != "change")
                             .group_by(Ticket.status)).all())
    recent = list(db.scalars(_mine(p).order_by(Ticket.updated_at.desc()).limit(5)).unique())
    return render(request, "portal/home.html", counts=counts, recent=recent,
                  open_count=sum(counts.get(s, 0) for s in workflow.OPEN_STATUSES))


FORM_FIELDS = ("title", "description", "category_id", "priority", "required_by")


def _new_form(request: Request, db: Session, type: str, form: dict | None = None, error: str | None = None,
              status_code: int = 200):
    """V2-2: two distinct forms. A = Report an incident, B = Raise a service request."""
    type = type if type in svc.TYPE_LABELS else "incident"
    template = "portal/new_request.html" if type == "request" else "portal/new_incident.html"
    return render(request, template, status_code=status_code, type=type, categories=_categories(db, type),
                  form=form or {}, error=error, priorities=PRIORITY_CHOICES, sla_hints=sla_hints(db), **upload_rules())


@router.get("/new")
def new_ticket(request: Request, type: str = "incident", p: Principal = Depends(require_employee),
               db: Session = Depends(get_db)):
    return _new_form(request, db, type)


@router.post("/new", dependencies=[Depends(verify_csrf)])
def create(request: Request, type: str = Form("incident"), title: str = Form(""), description: str = Form(""),
           category_id: str = Form(""), priority: str = Form(""), required_by: str = Form(""),
           files: list[UploadFile | str] = File(default=[]),
           p: Principal = Depends(require_employee), db: Session = Depends(get_db)):
    # Only these fields are read: impact, urgency, status, assignee ... are ignored if forged.
    form = {"title": title, "description": description, "category_id": category_id, "priority": priority,
            "required_by": required_by}
    try:
        items = files_svc.read_uploads(files)  # check the files first: a bad file means no ticket yet
    except files_svc.AttachmentError as exc:
        return _new_form(request, db, type, form, f"{exc.message} Choose the files again, then submit.", 400)
    try:
        t = svc.create_ticket(db, p, type=type, title=title, description=description, category_id=category_id,
                              priority=priority, required_by=required_by)
        db.commit()
    except svc.TicketError as exc:
        db.rollback()
        again = " Choose the files again, then submit." if items else ""
        return _new_form(request, db, type, form, exc.message + again, 400)
    flash(request, f"{t.number} created. You can follow its progress here.")
    if items:  # the ticket exists whatever happens to storage; failures are reported, never half-saved
        message, category = files_svc.describe(files_svc.attach_all(db, p, t, items))
        flash(request, message, category)
    return RedirectResponse(f"/portal/tickets/{t.number}", status_code=303)


@router.get("/tickets")
def tickets(request: Request, status: str | None = None, q: str | None = None, page: int = 1,
            p: Principal = Depends(require_employee), db: Session = Depends(get_db)):
    query = apply_filters(_mine(p), status, None, q)
    data = paged_tickets(db, query, page, {"status": status, "q": q})
    return render(request, "portal/tickets.html", status=status or "", q=q or "", **data)


# V2-2: the employee's ticket view and actions are shared with IT's "My raised tickets"
requester_views.register(router, "/tickets", "/portal/tickets", require_employee)


@router.get("/notifications")
def notifications(request: Request, p: Principal = Depends(require_employee), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(Notification).where(Notification.user_id == p.id)
                           .order_by(Notification.created_at.desc()).limit(50)))
    db.execute(update(Notification).where(Notification.user_id == p.id, Notification.status == "delivered")
               .values(status="read", read_at=utcnow()))
    db.commit()
    return render(request, "portal/notifications.html", notifications=rows)


@router.get("/profile")
def profile(request: Request, p: Principal = Depends(require_employee), db: Session = Depends(get_db)):
    history = list(db.scalars(select(AccountHistory).where(AccountHistory.user_id == p.id)
                              .order_by(AccountHistory.created_at.desc()).limit(20)))
    return render(request, "portal/profile.html", me=p.user, history=history)
