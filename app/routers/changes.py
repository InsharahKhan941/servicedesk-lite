"""/agent/changes and /agent/approvals - change management in the IT workspace (V2-4, internal app only).

Every rule lives in services/changes.py and security/permissions.py; these routes only read forms and
render. Changes outside the agent's scope are 404 (page, actions, attachments).
"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import ChangeDetail, Team, Ticket
from ..security import permissions as perm
from ..security.csrf import verify_csrf
from ..security.permissions import require_agent
from ..security.session import Principal
from ..services import attachments as files_svc
from ..services import changes as chg
from ..services import tickets as svc
from ..services.teams import active_team_ids
from ..templating import flash, render
from .attachments import handle_upload, upload_rules
from .tickets_common import PRIORITY_CHOICES, ticket_activity

router = APIRouter(prefix="/agent")
VIEWS = {"active": "Active Changes in My Scope", "team": "My Team's Changes", "mine": "Changes I Requested",
         "assigned": "Assigned to Me", "all": "All Changes in My Scope"}
FORM_FIELDS = ("title", "description", "team_id", "affected_system", "risk", "priority", "planned_start",
               "planned_end", "implementation_plan", "backout_plan", "test_plan")


def _form(**values) -> chg.ChangeForm:
    return chg.ChangeForm(**{k: values.get(k) or "" for k in FORM_FIELDS})


def _change(db: Session, p: Principal, number: str) -> Ticket:
    t = db.scalar(select(Ticket).where(Ticket.number == number.upper(), Ticket.type == "change"))
    if t is None or not perm.can_view_change(db, p, t):
        raise HTTPException(status_code=404)   # nobody learns which change numbers exist outside their scope
    return t


def _teams(db: Session):
    return list(db.scalars(select(Team).where(Team.is_active).order_by(Team.name)))


def _form_page(request: Request, db: Session, p: Principal, form: dict, error: str | None = None, t: Ticket | None = None,
               status_code: int = 200):
    teams = _teams(db)
    configs = {tm.id: chg.team_config(db, tm.id) for tm in teams}
    return render(request, "agent/change_form.html", status_code=status_code, form=form, error=error, t=t,
                  teams=teams, configs=configs, problems={k: chg.config_problems(db, v) for k, v in configs.items()},
                  my_teams=set(active_team_ids(db, p.id)), priorities=PRIORITY_CHOICES, risks=chg.RISK_LABELS,
                  **upload_rules())


def _local(dt) -> str:
    from zoneinfo import ZoneInfo

    from ..config import get_settings

    return dt.astimezone(ZoneInfo(get_settings().display_tz)).strftime("%Y-%m-%dT%H:%M") if dt else ""


# --- lists ----------------------------------------------------------------------------------------------
@router.get("/changes")
def change_list(request: Request, view: str = "active", status: str | None = None, q: str | None = None,
                p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    view = view if view in VIEWS else "active"
    query = select(Ticket).where(chg.scope_clause(db, p))
    team_ids = active_team_ids(db, p.id)
    if view == "active":
        query = query.where(Ticket.status.in_(chg.OPEN))
    elif view == "team":
        query = query.where(Ticket.assignment_group_id.in_(team_ids) if team_ids else Ticket.id.is_(None))
    elif view == "mine":
        query = query.where(or_(Ticket.requester_id == p.id, Ticket.created_by_id == p.id))
    elif view == "assigned":
        query = query.where(Ticket.assigned_to_id == p.id)
    if status in chg.STATUS_LABELS:
        query = query.where(Ticket.status == status)
    if q and q.strip():
        term = f"%{q.strip()[:100]}%"
        query = query.where(or_(Ticket.number.ilike(term), Ticket.title.ilike(term)))
    rows = list(db.scalars(query.order_by(Ticket.updated_at.desc()).limit(200)).unique())
    details = {d.ticket_id: d for d in db.scalars(select(ChangeDetail).where(ChangeDetail.ticket_id.in_([t.id for t in rows])))}
    return render(request, "agent/changes.html", rows=rows, details=details, view=view, views=VIEWS, status=status or "",
                  q=q or "", labels=chg.STATUS_LABELS, risks=chg.RISK_LABELS, base="/agent/changes")


@router.get("/approvals")
def pending_approvals(request: Request, p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    rows = chg.pending_for(db, p)
    problems = {d.id: chg.approver_problem(db, p.user, t.assignment_group_id) for d, _, t in rows}
    return render(request, "agent/approvals.html", rows=rows, problems=problems, history=False,
                  labels=chg.STATUS_LABELS, details={t.id: db.get(ChangeDetail, t.id) for _, _, t in rows})


@router.get("/approvals/history")
def approval_history(request: Request, p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    rows = chg.history_for(db, p)
    return render(request, "agent/approvals.html", rows=rows, problems={}, history=True, labels=chg.STATUS_LABELS,
                  details={})


# --- form F ---------------------------------------------------------------------------------------------------
@router.get("/changes/new")
def new_change(request: Request, p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    team_ids = active_team_ids(db, p.id)
    return _form_page(request, db, p, {"team_id": str(team_ids[0]) if len(team_ids) == 1 else "", "risk": "",
                                       "priority": ""})


@router.post("/changes/new", dependencies=[Depends(verify_csrf)])
def create_change(request: Request, action: str = Form("draft"), title: str = Form(""), description: str = Form(""),
                  team_id: str = Form(""), affected_system: str = Form(""), risk: str = Form(""),
                  priority: str = Form(""), planned_start: str = Form(""), planned_end: str = Form(""),
                  implementation_plan: str = Form(""), backout_plan: str = Form(""), test_plan: str = Form(""),
                  files: list[UploadFile | str] = File(default=[]), p: Principal = Depends(require_agent),
                  db: Session = Depends(get_db)):
    form = dict(title=title, description=description, team_id=team_id, affected_system=affected_system, risk=risk,
                priority=priority, planned_start=planned_start, planned_end=planned_end,
                implementation_plan=implementation_plan, backout_plan=backout_plan, test_plan=test_plan)
    try:
        items = files_svc.read_uploads(files)
    except files_svc.AttachmentError as exc:
        return _form_page(request, db, p, form, f"{exc.message} Choose the files again.", status_code=400)
    try:
        t = chg.create_change(db, request, p, _form(**form), submit=False)
        db.commit()
    except svc.TicketError as exc:
        db.rollback()
        return _form_page(request, db, p, form, exc.message + (" Choose the files again." if items else ""),
                          status_code=400)
    if items:
        message, category = files_svc.describe(files_svc.attach_all(db, p, t, items))
        flash(request, message, category)
    if action == "submit":       # saved first, so a refused submission never loses the draft
        try:
            chg.submit_change(db, request, p, t, t.version)
            db.commit()
            flash(request, f"{t.number} created and submitted for approval.")
        except svc.TicketError as exc:
            db.rollback()
            flash(request, f"{t.number} was saved as a draft, but not submitted: {exc.message}", "warning")
    else:
        flash(request, f"{t.number} saved as a draft.")
    return RedirectResponse(f"/agent/changes/{t.number}", status_code=303)


@router.get("/changes/{number}/edit")
def edit_change(number: str, request: Request, p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    t = _change(db, p, number)
    if not perm.can_manage_change(db, p, t) or t.status not in chg.EDITABLE:
        flash(request, "This change can't be edited now.", "info")
        return RedirectResponse(f"/agent/changes/{t.number}", status_code=303)
    d = db.get(ChangeDetail, t.id)
    form = dict(title=t.title, description=t.description, team_id=str(t.assignment_group_id),
                affected_system=d.affected_system, risk=d.risk, priority=str(t.priority),
                planned_start=_local(d.planned_start), planned_end=_local(d.planned_end),
                implementation_plan=d.implementation_plan, backout_plan=d.backout_plan, test_plan=d.test_plan)
    return _form_page(request, db, p, form, t=t)


@router.post("/changes/{number}/edit", dependencies=[Depends(verify_csrf)])
def save_change(number: str, request: Request, version: str = Form(""), title: str = Form(""),
                description: str = Form(""), team_id: str = Form(""), affected_system: str = Form(""),
                risk: str = Form(""), priority: str = Form(""), planned_start: str = Form(""),
                planned_end: str = Form(""), implementation_plan: str = Form(""), backout_plan: str = Form(""),
                test_plan: str = Form(""), p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    t = _change(db, p, number)
    form = dict(title=title, description=description, team_id=team_id, affected_system=affected_system, risk=risk,
                priority=priority, planned_start=planned_start, planned_end=planned_end,
                implementation_plan=implementation_plan, backout_plan=backout_plan, test_plan=test_plan)
    was = t.status
    try:
        changed = chg.update_change(db, request, p, t, _form(**form), version)
        db.commit()
    except svc.TicketError as exc:
        db.rollback()
        return _form_page(request, db, p, form, exc.message, t=t,
                          status_code=409 if isinstance(exc, chg.ChangeConflict) else 400)
    if not changed:
        flash(request, "No changes to save.", "info")
    elif was != chg.DRAFT:
        flash(request, f"{t.number} updated ({', '.join(changed)}). This was a material change: the previous approvals "
                       "no longer apply and the change is back in Draft. Submit it for a new approval round.", "warning")
    else:
        flash(request, f"{t.number} updated: {', '.join(changed)}.")
    return RedirectResponse(f"/agent/changes/{t.number}", status_code=303)


# --- change detail and actions ----------------------------------------------------------------------------------
def _detail_page(request: Request, db: Session, p: Principal, t: Ticket, status_code: int = 200, **ctx):
    d = db.get(ChangeDetail, t.id)
    rnd = chg.current_round(db, t, d)
    manage = perm.can_manage_change(db, p, t)
    team_members = [u for u in chg.eligible_approvers(db, t.assignment_group_id)]
    return render(request, "agent/change.html", status_code=status_code, t=t, d=d, rounds=chg.rounds(db, t),
                  current=rnd, mine=chg.my_decision(rnd, p), my_problem=chg.approver_problem(db, p.user, t.assignment_group_id),
                  manage=manage, approvals_valid=chg.approvals_valid(db, t, d), labels=chg.STATUS_LABELS,
                  risks=chg.RISK_LABELS, outcomes=chg.OUTCOME_LABELS, actions=chg.ACTION_LABELS,
                  transitions=chg.TRANSITIONS, editable=chg.EDITABLE, cancellable=chg.CANCELLABLE,
                  submittable=chg.SUBMITTABLE, flow=chg.FLOW, implementers=team_members,
                  config=chg.team_config(db, t.assignment_group_id), base="/agent/changes", readonly=False,
                  can_attach=perm.can_upload(db, p, t),
                  can_internal=perm.can_post(db, p, t, "internal"), can_comment=perm.can_post(db, p, t, "public"),
                  **upload_rules(), **ticket_activity(db, p, t, portal=False), **ctx)


@router.get("/changes/{number}")
def change_detail(number: str, request: Request, p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    return _detail_page(request, db, p, _change(db, p, number))


def _run(request: Request, db: Session, p: Principal, t: Ticket, fn, success: str, anchor: str = ""):
    try:
        result = fn()
        db.commit()
    except svc.TicketError as exc:
        db.rollback()
        db.expire_all()
        t = db.get(Ticket, t.id)
        return _detail_page(request, db, p, t, status_code=409 if isinstance(exc, chg.ChangeConflict) else 400,
                            error=exc.message)
    flash(request, success.format(result=result, number=t.number))
    return RedirectResponse(f"/agent/changes/{t.number}{anchor}", status_code=303)


@router.post("/changes/{number}/submit", dependencies=[Depends(verify_csrf)])
def submit(number: str, request: Request, version: str = Form(""), p: Principal = Depends(require_agent),
           db: Session = Depends(get_db)):
    t = _change(db, p, number)
    return _run(request, db, p, t, lambda: chg.submit_change(db, request, p, t, version).round_no,
                "{number} submitted for approval (round {result}). Both approvers have been notified.")


@router.post("/changes/{number}/decision", dependencies=[Depends(verify_csrf)])
def decision(number: str, request: Request, decision_id: str = Form(""), action: str = Form(""),
             comment: str = Form(""), p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    t = _change(db, p, number)
    return _run(request, db, p, t, lambda: chg.decide(db, request, p, t, decision_id, action, comment).status,
                "Your decision on {number} is recorded: {result}.", "#approvals")


@router.post("/changes/{number}/transition", dependencies=[Depends(verify_csrf)])
def change_transition(number: str, request: Request, action: str = Form(""), version: str = Form(""),
                      outcome: str = Form(""), notes: str = Form(""), p: Principal = Depends(require_agent),
                      db: Session = Depends(get_db)):
    t = _change(db, p, number)
    return _run(request, db, p, t, lambda: chg.STATUS_LABELS[chg.transition(db, request, p, t, action, version, outcome, notes)],
                "{number} is now {result}.")


@router.post("/changes/{number}/cancel", dependencies=[Depends(verify_csrf)])
def change_cancel(number: str, request: Request, version: str = Form(""), reason: str = Form(""),
                  p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    t = _change(db, p, number)
    return _run(request, db, p, t, lambda: chg.cancel(db, request, p, t, version, reason), "{number} was cancelled.")


@router.post("/changes/{number}/implementer", dependencies=[Depends(verify_csrf)])
def change_implementer(number: str, request: Request, assignee_id: str = Form(""), version: str = Form(""),
                       p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    t = _change(db, p, number)
    return _run(request, db, p, t, lambda: chg.assign_implementer(db, request, p, t, assignee_id, version),
                "Implementer of {number} updated.")


@router.post("/changes/{number}/post", dependencies=[Depends(verify_csrf)])
def change_post(number: str, request: Request, visibility: str = Form("public"), body: str = Form(""),
                p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    t = _change(db, p, number)
    try:
        kind = chg.post(db, p, t, visibility, body)
        db.commit()
    except svc.TicketError as exc:
        db.rollback()
        return _detail_page(request, db, p, t, status_code=400, error=exc.message, draft=body, draft_visibility=visibility)
    flash(request, f"{'Work note' if kind == 'work note' else 'Comment'} added to {t.number}.")
    return RedirectResponse(f"/agent/changes/{t.number}#activity", status_code=303)


@router.post("/changes/{number}/attachments", dependencies=[Depends(verify_csrf)])
def change_upload(number: str, request: Request, files: list[UploadFile | str] = File(default=[]),
                  p: Principal = Depends(require_agent), db: Session = Depends(get_db)):
    t = _change(db, p, number)
    return handle_upload(request, db, p, t, files, f"/agent/changes/{t.number}")
