"""The requester's view of a ticket, shared by:
  * employees on the public app:              /portal/tickets/{number}
  * IT agents on the internal app (V2-2):     /agent/raised/{number}   ("My raised tickets")
Requester capacity = the user raised the ticket or logged it for someone else. It allows viewing,
tracking, public comments and attachments. It never shows internal work notes and never allows
operational changes (assignment, state, resolution); confirming or cancelling stays with the
actual requester, exactly as for employees.
"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from ..db import get_db
from ..models import Ticket
from ..security import permissions as perm
from ..security.csrf import verify_csrf
from ..security.session import Principal
from ..services import tickets as svc
from ..services import workflow
from ..templating import flash, render
from .attachments import handle_upload, upload_rules
from .tickets_common import ticket_activity


def register(router: APIRouter, route_base: str, url_base: str, require) -> None:
    """Adds GET {route_base}/{number} and its POST actions (comment, attachments, close, reopen)."""

    def lookup(db: Session, p: Principal, number: str) -> Ticket:
        t = db.scalar(select(Ticket).where(Ticket.number == number.upper()))
        # 404 (not 403): nobody learns which other ticket numbers exist
        if t is None or t.type == "change" or not perm.requester_capacity(p, t):
            raise HTTPException(status_code=404)
        return t

    def page(request: Request, db: Session, p: Principal, t: Ticket, status_code: int = 200, **ctx):
        is_requester = t.requester_id == p.id
        return render(request, "portal/ticket.html", status_code=status_code, ticket=t, **upload_rules(),
                      can_attach=perm.can_upload(db, p, t), base=f"{url_base}/{t.number}", list_url=url_base,
                      can_close=is_requester and bool(workflow.find_transition(t.status, workflow.CLOSED, workflow.REQUESTER)),
                      can_reopen=is_requester and bool(workflow.find_transition(t.status, workflow.REOPENED, workflow.REQUESTER)),
                      engineer_url=(f"/agent/tickets/{t.number}" if perm.engineer_scope(db, p, t) else None),
                      **ticket_activity(db, p, t, portal=True), **ctx)

    def run(request: Request, db: Session, p: Principal, t: Ticket, action, success: str, **err_ctx):
        try:
            result = action()
            db.commit()
        except (svc.TicketError, StaleDataError) as exc:
            db.rollback()
            db.expire_all()
            t = db.scalar(select(Ticket).where(Ticket.id == t.id))
            message = exc.message if isinstance(exc, svc.TicketError) else \
                f"{t.number} was changed by someone else. Review the latest version and try again."
            status = 409 if isinstance(exc, (svc.TicketConflict, StaleDataError)) else 400
            return page(request, db, p, t, status_code=status, error=message, **err_ctx)
        flash(request, success.format(number=t.number, result=result))
        return RedirectResponse(f"{url_base}/{t.number}", status_code=303)

    @router.get(route_base + "/{number}")
    def view(number: str, request: Request, p: Principal = Depends(require), db: Session = Depends(get_db)):
        return page(request, db, p, lookup(db, p, number))

    @router.post(route_base + "/{number}/comment", dependencies=[Depends(verify_csrf)])
    def comment(number: str, request: Request, body: str = Form(""), p: Principal = Depends(require),
                db: Session = Depends(get_db)):
        t = lookup(db, p, number)
        return run(request, db, p, t, lambda: svc.post_message(db, p, t, "public", body),
                   "Comment added to {number}.", draft=body)

    @router.post(route_base + "/{number}/attachments", dependencies=[Depends(verify_csrf)])
    def upload(number: str, request: Request, files: list[UploadFile | str] = File(default=[]),
               p: Principal = Depends(require), db: Session = Depends(get_db)):
        t = lookup(db, p, number)
        return handle_upload(request, db, p, t, files, f"{url_base}/{t.number}")

    @router.post(route_base + "/{number}/close", dependencies=[Depends(verify_csrf)])
    def close(number: str, request: Request, version: str = Form(""), p: Principal = Depends(require),
              db: Session = Depends(get_db)):
        t = lookup(db, p, number)
        return run(request, db, p, t, lambda: svc.requester_close(db, p, t, version), "{number} {result}. Thank you.")

    @router.post(route_base + "/{number}/reopen", dependencies=[Depends(verify_csrf)])
    def reopen(number: str, request: Request, reason: str = Form(""), version: str = Form(""),
               p: Principal = Depends(require), db: Session = Depends(get_db)):
        t = lookup(db, p, number)
        return run(request, db, p, t, lambda: svc.requester_reopen(db, p, t, reason, version),
                   "{number} reopened. The service desk has been notified.", reopen_draft=reason)
