"""/admin - application administration (SDL-Admins only)."""
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, aliased

from ..auth.directory import DirectoryError
from ..auth.identity import group_names
from ..auth import sync as dirsync
from ..services import changes as chg
from ..auth.sync import sync_users
from ..config import get_settings
from ..db import get_db
from ..models import (
    AccountHistory, ApprovalDecision, ApprovalRound, AuditLog, ChangeDetail, DirectorySyncRun, Category, Role, SlaPolicy, Team, TeamMember, Ticket, TicketHistory, User, UserRole,
)
from ..models.history import ACCOUNT_SOURCES
from ..security.csrf import verify_csrf
from ..security.permissions import require_admin
from ..security.session import Principal
from ..services import admin_config as config
from ..services import diagnostics, reports, workflow
from ..services import teams as team_svc
from ..services.tickets import TicketError
from ..services.workflow import PRIORITY_LABELS
from .tickets_common import (
    apply_filters, history_text, order_for, paged_tickets, sortable, ticket_activity, ticket_by_number,
)
from ..services.audit import audit, audit_now
from ..templating import flash, render
from .attachments import upload_rules

router = APIRouter(prefix="/admin")
PER_PAGE = 30


@router.get("")
def dashboard(request: Request, p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    """Design I: six KPI cards, one open-vs-closed overview, compact health, last directory sync.
    Configuration counts, role counts, sign-in statistics and audit tables live on their own pages."""
    open_t = Ticket.status.in_(workflow.OPEN_STATUSES)

    def count(*where):
        return db.scalar(select(func.count()).select_from(Ticket).where(*where)) or 0

    kpis = {
        "incidents": count(Ticket.type == "incident", open_t),
        "requests": count(Ticket.type == "request", open_t),
        "changes": count(Ticket.type == "change", Ticket.status.in_(chg.OPEN)),
        "approvals": chg.pending_approvals_total(db),
        "overdue": count(reports.overdue_clause()),
        "users": db.scalar(select(func.count(func.distinct(User.id))).select_from(User)
                           .join(UserRole, UserRole.user_id == User.id).where(User.enabled)) or 0,
    }
    overview = []   # (label, kind, open, resolved, closed) - "open" matches the KPI cards exactly
    for kind, label in (("incident", "Incidents"), ("request", "Service requests"), ("change", "Changes")):
        rows = dict(db.execute(select(Ticket.status, func.count()).where(Ticket.type == kind)
                               .group_by(Ticket.status)).all())
        if kind == "change":
            overview.append((label, kind, sum(rows.get(s, 0) for s in chg.OPEN), None,
                             rows.get("closed", 0) + rows.get("cancelled", 0)))
        else:
            overview.append((label, kind, sum(rows.get(s, 0) for s in workflow.OPEN_STATUSES),
                             rows.get(workflow.RESOLVED, 0), rows.get(workflow.CLOSED, 0)))
    last_sync, last_any = dirsync.last_run(db, "success"), dirsync.last_run(db)
    from ..services import health_summary

    return render(request, "admin/home.html", kpis=kpis, overview=overview, last_sync=last_sync, last_run=last_any,
                  health=health_summary.indicators(last_sync, last_any))


@router.get("/users")
def users(request: Request, role: str | None = None, state: str | None = None, q: str | None = None,
          department: str | None = None, p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    query = select(User).order_by(User.display_name)
    if role in ("employee", "agent", "admin"):
        query = query.join(UserRole, UserRole.user_id == User.id).join(Role).where(Role.code == role)
    if state == "disabled":
        query = query.where(User.enabled.is_(False))
    elif state == "enabled":
        query = query.where(User.enabled.is_(True))
    if department:
        query = query.where(User.department == department[:128])
    if q and q.strip():
        term = f"%{q.strip()[:100]}%"
        query = query.where(or_(User.username.ilike(term), User.display_name.ilike(term), User.email.ilike(term),
                                User.department.ilike(term)))
    rows = list(db.scalars(query))
    departments = [d for (d,) in db.execute(select(User.department).where(User.department.is_not(None))
                                            .distinct().order_by(User.department))]
    open_requested = dict(db.execute(select(Ticket.requester_id, func.count()).where(
        Ticket.status.in_(workflow.OPEN_STATUSES)).group_by(Ticket.requester_id)).all())
    open_assigned = dict(db.execute(select(Ticket.assigned_to_id, func.count()).where(
        Ticket.status.in_(workflow.OPEN_STATUSES)).group_by(Ticket.assigned_to_id)).all())
    return render(request, "admin/users.html", users=rows, role=role or "", state=state or "", q=q or "",
                  department=department or "", departments=departments, open_requested=open_requested,
                  open_assigned=open_assigned, sync_enabled=get_settings().directory_sync_enabled)


def _user_or_404(db: Session, user_id: str) -> User:
    try:
        user = db.get(User, uuid.UUID(user_id))
    except ValueError:
        user = None
    if user is None:
        raise HTTPException(status_code=404)
    return user


@router.get("/users/{user_id}")
def user_detail(user_id: str, request: Request, p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    user = _user_or_404(db, user_id)
    history = list(db.scalars(select(AccountHistory).where(AccountHistory.user_id == user.id)
                              .order_by(AccountHistory.created_at.desc()).limit(100)))
    events = list(db.scalars(select(AuditLog).where(or_(AuditLog.actor_id == user.id,
                                                         AuditLog.target_id == str(user.id)))
                             .order_by(AuditLog.occurred_at.desc()).limit(50)))
    teams_rows = db.execute(select(Team, TeamMember).join(TeamMember, TeamMember.team_id == Team.id)
                            .where(TeamMember.user_id == user.id).order_by(TeamMember.is_active.desc(), Team.name)).all()
    requested = dict(db.execute(select(Ticket.status, func.count()).where(Ticket.requester_id == user.id)
                                .group_by(Ticket.status)).all())
    assigned_open = db.scalar(select(func.count()).select_from(Ticket).where(
        Ticket.assigned_to_id == user.id, Ticket.status.in_(workflow.OPEN_STATUSES)))
    return render(request, "admin/user.html", u=user, history=history, events=events, teams=teams_rows,
                  requested_total=sum(requested.values()),
                  requested_open=sum(requested.get(s, 0) for s in workflow.OPEN_STATUSES),
                  assigned_open=assigned_open, sync_enabled=get_settings().directory_sync_enabled)


def _refresh_user(request: Request, db: Session, p: Principal, user: User):
    """Re-read ONE user by objectGUID (user page). A lookup error changes nothing."""
    try:
        report = sync_users(db, p.id, [user.id])
    except DirectoryError as exc:
        db.rollback()
        audit_now(db, "directory.refresh_user", "failure", request=request, actor_id=p.id,
                  actor_username=p.user.username, target_type="user", target_id=user.id, detail={"reason": exc.category})
        flash(request, "Refresh from AD failed: " + ("the service account is not configured (LDAP_BIND_USER)."
                                                     if exc.category == "not_configured"
                                                     else f"the directory could not be reached ({exc.category}). "
                                                          "Nothing was changed."), "error")
        return RedirectResponse(f"/admin/users/{user.id}", status_code=303)
    audit(db, "directory.refresh_user", "success", request=request, actor_id=p.id, actor_username=p.user.username,
          target_type="user", target_id=user.id, detail=report.as_dict())
    db.commit()
    flash(request, "Refreshed from AD: " + ("access removed." if report.disabled or report.roles_revoked
                                             else "updated." if report.updated else "no changes."))
    return RedirectResponse(f"/admin/users/{user.id}", status_code=303)


@router.post("/users/{user_id}/sync", dependencies=[Depends(verify_csrf)])
def sync_one(user_id: str, request: Request, p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    user = _user_or_404(db, user_id)
    if user.source != "ad":
        flash(request, "Only AD-linked users can be refreshed from AD.", "info")
        return RedirectResponse(f"/admin/users/{user.id}", status_code=303)
    return _refresh_user(request, db, p, user)


# --- V2-3 Directory Synchronization (Users -> Directory Synchronization) -----------------------------
@router.get("/directory-sync")
def directory_sync(request: Request, page: int = 1, p: Principal = Depends(require_admin),
                   db: Session = Depends(get_db)):
    per_page = 20
    page = max(1, page)
    total = db.scalar(select(func.count()).select_from(DirectorySyncRun)) or 0
    runs = list(db.scalars(select(DirectorySyncRun).order_by(DirectorySyncRun.started_at.desc())
                           .offset((page - 1) * per_page).limit(per_page)))
    actors = {u.id: u for u in db.scalars(select(User).where(User.id.in_({r.actor_id for r in runs if r.actor_id})))}
    settings = get_settings()
    return render(request, "admin/directory_sync.html", runs=runs, actors=actors, page=page,
                  pages=max(1, -(-total // per_page)), total=total, sync=dirsync.get_sync_settings(db),
                  last_success=dirsync.last_run(db, "success"), last=dirsync.last_run(db),
                  next_due=dirsync.next_due(db), running=dirsync.is_running(db),
                  sync_enabled=settings.directory_sync_enabled, scheduler_on=settings.directory_sync_scheduler,
                  groups=sorted(dirsync.group_names(db)), page_size=settings.ldap_page_size,
                  min_interval=dirsync.MIN_INTERVAL, max_interval=dirsync.MAX_INTERVAL,
                  bind_user=settings.ldap_bind_user, ldap_host=settings.ldap_host, ldap_tls=settings.ldap_tls_mode)


@router.post("/directory-sync/run", dependencies=[Depends(verify_csrf)])
def directory_sync_now(request: Request, confirm_large_removal: str | None = Form(None),
                       p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    outcome = dirsync.run_directory_sync(db, trigger="manual", actor=p.user, request=request,
                                         allow_large_removal=confirm_large_removal == "yes")
    if outcome.status == "already_running":
        audit_now(db, "directory.sync", "failure", request=request, actor_id=p.id, actor_username=p.user.username,
                  detail={"trigger": "manual", "status": "already_running"})
        flash(request, "A directory synchronization is already running. Try again when it has finished.", "info")
        return RedirectResponse("/admin/directory-sync", status_code=303)
    run = outcome.run
    if outcome.status == "success":
        flash(request, f"Directory synchronization complete: {run.scanned} users in SDL groups, {run.created} new, "
                       f"{run.updated} updated, {run.disabled} disabled, {run.roles_removed} lost roles, "
                       f"{run.conflicts} conflicts.", "warning" if run.conflicts else "success")
    else:
        flash(request, outcome.message, "error" if outcome.status == "failed" else "warning")
    return RedirectResponse(f"/admin/directory-sync/runs/{run.id}" if run else "/admin/directory-sync", status_code=303)


@router.post("/directory-sync/settings", dependencies=[Depends(verify_csrf)])
def directory_sync_settings(request: Request, auto_enabled: str | None = Form(None), interval_minutes: str = Form(""),
                            p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    try:
        changes = dirsync.update_sync_settings(db, request, p.user, auto_enabled == "on", interval_minutes)
    except dirsync.SyncSettingsError as exc:
        db.rollback()
        flash(request, str(exc), "error")
        return RedirectResponse("/admin/directory-sync", status_code=303)
    db.commit()
    flash(request, "Synchronization settings saved." if changes else "No changes to save.",
          "success" if changes else "info")
    return RedirectResponse("/admin/directory-sync", status_code=303)


@router.get("/directory-sync/runs/{run_id}")
def directory_sync_run(run_id: str, request: Request, p: Principal = Depends(require_admin),
                       db: Session = Depends(get_db)):
    try:
        run = db.get(DirectorySyncRun, uuid.UUID(run_id))
    except ValueError:
        run = None
    if run is None:
        raise HTTPException(status_code=404)
    actor = db.get(User, run.actor_id) if run.actor_id else None
    return render(request, "admin/directory_sync_run.html", run=run, actor=actor, d=run.details or {})


@router.post("/users/{user_id}/revoke-sessions", dependencies=[Depends(verify_csrf)])
def revoke_sessions(user_id: str, request: Request, p: Principal = Depends(require_admin),
                    db: Session = Depends(get_db)):
    user = _user_or_404(db, user_id)
    user.session_epoch += 1
    db.add(AccountHistory(user_id=user.id, actor_id=p.id, source="admin", field="sessions", old_value=None,
                          new_value="revoked by administrator"))
    audit(db, "admin.revoke_sessions", "success", request=request, actor_id=p.id, actor_username=p.user.username,
          target_type="user", target_id=user.id, detail={"username": user.username})
    db.commit()
    if user.id == p.id:
        return RedirectResponse("/login", status_code=303)
    flash(request, f"All sessions for {user.display_name} were ended. They must sign in again.")
    return RedirectResponse(f"/admin/users/{user.id}", status_code=303)


@router.get("/roles")
def roles(request: Request, p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.execute(select(Role, func.count(UserRole.user_id)).outerjoin(UserRole).group_by(Role.id)
                      .order_by(Role.code)).all()
    return render(request, "admin/roles.html", rows=rows)


@router.get("/audit")
def audit_log(request: Request, event: str | None = None, outcome: str | None = None, who: str | None = None,
              date_from: str | None = None, date_to: str | None = None, page: int = 1,
              p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    query = select(AuditLog)
    if event and event.endswith(".*"):
        query = query.where(AuditLog.event_type.like(event[:62].replace("%", "").replace("_", r"\_")[:-1] + "%"))
    elif event:
        query = query.where(AuditLog.event_type == event[:64])
    if outcome in ("success", "failure", "denied"):
        query = query.where(AuditLog.outcome == outcome)
    if who and who.strip():
        query = query.where(AuditLog.actor_username.ilike(f"%{who.strip()[:100]}%"))
    for value, op in ((date_from, ">="), (date_to, "<")):
        try:
            day = datetime.strptime(value or "", "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        query = query.where(AuditLog.occurred_at >= day if op == ">=" else AuditLog.occurred_at < day + timedelta(days=1))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    pages = max((total + PER_PAGE - 1) // PER_PAGE, 1)
    page = min(max(page, 1), pages)
    rows = list(db.scalars(query.order_by(AuditLog.occurred_at.desc()).offset((page - 1) * PER_PAGE).limit(PER_PAGE)))
    events = [e for (e,) in db.execute(select(AuditLog.event_type).distinct().order_by(AuditLog.event_type))]
    params = {"event": event, "outcome": outcome, "who": who, "date_from": date_from, "date_to": date_to}
    return render(request, "admin/audit.html", rows=rows, events=events, total=total, page=page, pages=pages,
                  first=(page - 1) * PER_PAGE + 1 if total else 0, last=min(page * PER_PAGE, total),
                  base_qs=urlencode({k: v for k, v in params.items() if v}), f=params)


@router.get("/health")
def health(request: Request, p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    settings = get_settings()
    checks = (diagnostics.check_database(settings) + diagnostics.check_ldap(settings)
              + diagnostics.check_service_account(settings, group_names(db)) + diagnostics.check_storage(settings))
    return render(request, "admin/health.html", checks=checks, settings=settings)


# --- teams (assignment groups) ---------------------------------------------------------------
def _team_or_404(db: Session, team_id: str) -> Team:
    team = team_svc.get_team(db, team_id)
    if team is None:
        raise HTTPException(status_code=404)
    return team


def _checkbox(value: str | None) -> bool:
    return value in ("on", "true", "1", "yes")


def _apply(request: Request, db: Session, action, success: str, back: str, error_back: str | None = None):
    """Run an admin change: commit and flash on success; roll back and flash the reason on failure."""
    try:
        result = action()
        db.commit()
    except TicketError as exc:  # AdminError is a TicketError
        db.rollback()
        flash(request, exc.message, "error")
        return RedirectResponse(error_back or back, status_code=303)
    if result == {}:
        flash(request, "No changes to save.", "info")
    else:
        flash(request, success.format(result=result) if "{result" in success else success)
    return RedirectResponse(back, status_code=303)


@router.get("/teams")
def teams(request: Request, show: str = "active", p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    query = select(Team).order_by(Team.name)
    if show != "all":
        query = query.where(Team.is_active)
    team_rows = list(db.scalars(query))
    member_counts = dict(db.execute(select(TeamMember.team_id, func.count()).where(TeamMember.is_active)
                                    .group_by(TeamMember.team_id)).all())
    open_counts = dict(db.execute(select(Ticket.assignment_group_id, func.count()).where(
        Ticket.status.in_(workflow.OPEN_STATUSES)).group_by(Ticket.assignment_group_id)).all())
    overdue_counts = dict(db.execute(select(Ticket.assignment_group_id, func.count()).where(
        reports.overdue_clause()).group_by(Ticket.assignment_group_id)).all())
    defaults = {}
    for name, team_id in db.execute(select(Category.name, Category.default_team_id).where(Category.is_active)
                                    .order_by(Category.sort_order, Category.name)):
        defaults.setdefault(team_id, []).append(name)
    inactive = db.scalar(select(func.count()).select_from(Team).where(Team.is_active.is_(False)))
    return render(request, "admin/teams.html", teams=team_rows, member_counts=member_counts, open_counts=open_counts,
                  overdue_counts=overdue_counts, defaults=defaults, show=show, inactive=inactive)


@router.post("/teams", dependencies=[Depends(verify_csrf)])
def create_team(request: Request, name: str = Form(""), description: str = Form(""),
                p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    try:
        team = config.create_team(db, request, p, name, description)
        db.commit()
    except TicketError as exc:
        db.rollback()
        flash(request, exc.message, "error")
        return RedirectResponse("/admin/teams", status_code=303)
    flash(request, f"Assignment group '{team.name}' created. Add its members below.")
    return RedirectResponse(f"/admin/teams/{team.id}", status_code=303)


@router.get("/teams/{team_id}")
def team_detail(team_id: str, request: Request, p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    team = _team_or_404(db, team_id)
    rows = db.execute(select(TeamMember, User).join(User, User.id == TeamMember.user_id)
                      .where(TeamMember.team_id == team.id).order_by(User.display_name)).all()
    members = [(m, u) for m, u in rows if m.is_active]
    former = [(m, u) for m, u in rows if not m.is_active]
    workload = dict(db.execute(select(Ticket.assigned_to_id, func.count()).where(
        Ticket.assignment_group_id == team.id, Ticket.status.in_(workflow.OPEN_STATUSES))
        .group_by(Ticket.assigned_to_id)).all())
    tickets = list(db.scalars(select(Ticket).where(Ticket.assignment_group_id == team.id,
                                                   Ticket.status.in_(workflow.OPEN_STATUSES))
                              .order_by(Ticket.priority, Ticket.resolution_due_at.nulls_last()).limit(25)).unique())
    open_total = db.scalar(select(func.count()).select_from(Ticket).where(
        Ticket.assignment_group_id == team.id, Ticket.status.in_(workflow.OPEN_STATUSES)))
    member_ids = {u.id for _, u in members}
    staff = [u for u in db.scalars(select(User).where(User.enabled).order_by(User.display_name))
             if u.is_it_agent and u.id not in member_ids]
    categories = list(db.scalars(select(Category).where(Category.default_team_id == team.id)
                                 .order_by(Category.sort_order, Category.name)))
    approver_cfg = chg.team_config(db, team.id)
    return render(request, "admin/team.html", team=team, members=members, former=former, workload=workload,
                  tickets=tickets, open_total=open_total, staff=staff, categories=categories,
                  approver_cfg=approver_cfg, approver_problems=chg.config_problems(db, approver_cfg) if approver_cfg else [],
                  eligible_approvers=chg.eligible_approvers(db, team.id),
                  blocking=config.open_ticket_count(db, team), now_utc=datetime.now(timezone.utc))


@router.post("/teams/{team_id}", dependencies=[Depends(verify_csrf)])
def update_team(team_id: str, request: Request, name: str = Form(""), description: str = Form(""),
                is_active: str = Form(None), p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    team = _team_or_404(db, team_id)
    return _apply(request, db, lambda: config.update_team(db, request, p, team, name, description, _checkbox(is_active)),
                  "Assignment group saved.", f"/admin/teams/{team.id}")


@router.post("/teams/{team_id}/members", dependencies=[Depends(verify_csrf)])
def add_team_member(team_id: str, request: Request, user_id: str = Form(""), p: Principal = Depends(require_admin),
                    db: Session = Depends(get_db)):
    team = _team_or_404(db, team_id)
    user = _user_or_404(db, user_id)

    def run():
        team_svc.add_member(db, p, team, user)
        audit(db, "admin.team_member_added", "success", request=request, actor_id=p.id,
              actor_username=p.user.username, target_type="team", target_id=team.id,
              detail={"team": team.name, "member": user.username})
        return True

    return _apply(request, db, run, f"{user.display_name} added to {team.name}.", f"/admin/teams/{team.id}")


@router.post("/teams/{team_id}/members/{user_id}/remove", dependencies=[Depends(verify_csrf)])
def remove_team_member(team_id: str, user_id: str, request: Request, p: Principal = Depends(require_admin),
                       db: Session = Depends(get_db)):
    team = _team_or_404(db, team_id)
    user = _user_or_404(db, user_id)

    def run():
        moved = team_svc.remove_member(db, p, team, user)
        audit(db, "admin.team_member_removed", "success", request=request, actor_id=p.id,
              actor_username=p.user.username, target_type="team", target_id=team.id,
              detail={"team": team.name, "member": user.username, "tickets_unassigned": moved})
        return moved

    return _apply(request, db, run, f"{user.display_name} removed from {team.name}. "
                  "{result} open ticket(s) returned to the group queue; closed tickets keep their engineer.",
                  f"/admin/teams/{team.id}")


# --- categories ----------------------------------------------------------------------------
def _category_or_404(db: Session, category_id: str) -> Category:
    try:
        cat = db.get(Category, uuid.UUID(category_id))
    except ValueError:
        cat = None
    if cat is None:
        raise HTTPException(status_code=404)
    return cat


@router.get("/categories")
def categories(request: Request, edit: str | None = None, p: Principal = Depends(require_admin),
               db: Session = Depends(get_db)):
    cats = list(db.scalars(select(Category).order_by(Category.kind, Category.is_active.desc(), Category.sort_order,
                                                     Category.name)))
    counts = dict(db.execute(select(Ticket.category_id, func.count()).group_by(Ticket.category_id)).all())
    open_counts = dict(db.execute(select(Ticket.category_id, func.count()).where(
        Ticket.status.in_(workflow.OPEN_STATUSES)).group_by(Ticket.category_id)).all())
    team_rows = list(db.scalars(select(Team).order_by(Team.name)))
    return render(request, "admin/categories.html", categories=cats, counts=counts, open_counts=open_counts,
                  teams=team_rows, team_names={t.id: t for t in team_rows}, edit=edit)


@router.post("/categories", dependencies=[Depends(verify_csrf)])
def create_category(request: Request, name: str = Form(""), description: str = Form(""),
                    default_team_id: str = Form(""), sort_order: str = Form("100"), kind: str = Form("incident"),
                    p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    label = "Request type" if kind == "request" else "Category"
    return _apply(request, db, lambda: bool(config.create_category(db, request, p, name, description,
                                                                   default_team_id, sort_order, kind)),
                  f"{label} '{' '.join(name.split())}' created.", "/admin/categories")


@router.post("/categories/{category_id}", dependencies=[Depends(verify_csrf)])
def update_category(category_id: str, request: Request, name: str = Form(""), description: str = Form(""),
                    default_team_id: str = Form(""), sort_order: str = Form("0"), is_active: str = Form(None),
                    p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    cat = _category_or_404(db, category_id)
    return _apply(request, db, lambda: config.update_category(db, request, p, cat, name, description, default_team_id,
                                                              sort_order, _checkbox(is_active)),
                  "Category saved. Changes apply to new tickets; existing tickets keep their category and group.",
                  "/admin/categories", error_back=f"/admin/categories?edit={cat.id}")


# --- SLA policies ----------------------------------------------------------------------------
@router.get("/sla")
def sla(request: Request, p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    policies = list(db.scalars(select(SlaPolicy).order_by(SlaPolicy.priority)))
    open_by_priority = dict(db.execute(select(Ticket.priority, func.count()).where(
        Ticket.status.in_(workflow.OPEN_STATUSES)).group_by(Ticket.priority)).all())
    overdue_by_priority = dict(db.execute(select(Ticket.priority, func.count()).where(reports.overdue_clause())
                                          .group_by(Ticket.priority)).all())
    overdue = list(db.scalars(select(Ticket).where(reports.overdue_clause())
                              .order_by(Ticket.resolution_due_at).limit(10)).unique())
    return render(request, "admin/sla.html", policies=policies, open_by_priority=open_by_priority,
                  overdue_by_priority=overdue_by_priority, overdue=overdue,
                  overdue_total=sum(overdue_by_priority.values()), now_utc=datetime.now(timezone.utc))


@router.post("/sla/{priority}", dependencies=[Depends(verify_csrf)])
def update_sla(priority: int, request: Request, name: str = Form(""), response_hours: str = Form(""),
               resolution_hours: str = Form(""), is_active: str = Form(None),
               p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    policy = db.scalar(select(SlaPolicy).where(SlaPolicy.priority == priority))
    if policy is None:
        raise HTTPException(status_code=404)
    return _apply(request, db, lambda: config.update_sla(db, request, p, policy, name, response_hours,
                                                         resolution_hours, _checkbox(is_active)),
                  f"{PRIORITY_LABELS[priority]} SLA saved. New targets apply to new tickets and priority changes; "
                  "existing due dates are not recalculated.", "/admin/sla")


# --- role mapping ----------------------------------------------------------------------------
@router.post("/roles/{code}", dependencies=[Depends(verify_csrf)])
def update_role(code: str, request: Request, ad_group_name: str = Form(""), p: Principal = Depends(require_admin),
                db: Session = Depends(get_db)):
    role = db.scalar(select(Role).where(Role.code == code))
    if role is None:
        raise HTTPException(status_code=404)
    return _apply(request, db, lambda: config.update_role_group(db, request, p, role, ad_group_name),
                  f"{role.name} now maps to the AD group '{' '.join(ad_group_name.split())}'. Users get the change at "
                  "their next sign-in, at the next revalidation, or at the next directory synchronization.", "/admin/roles")


# --- history search ------------------------------------------------------------------------
def _day_bounds(query, column, date_from: str | None, date_to: str | None):
    for value, lower in ((date_from, True), (date_to, False)):
        try:
            day = datetime.strptime(value or "", "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        query = query.where(column >= day if lower else column < day + timedelta(days=1))
    return query


def _page(db: Session, query, page: int, order) -> tuple[list, dict]:
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    pages = max((total + PER_PAGE - 1) // PER_PAGE, 1)
    page = min(max(page, 1), pages)
    rows = db.execute(query.order_by(order).offset((page - 1) * PER_PAGE).limit(PER_PAGE)).all()
    return rows, {"total": total, "page": page, "pages": pages,
                  "first": (page - 1) * PER_PAGE + 1 if total else 0, "last": min(page * PER_PAGE, total)}


@router.get("/account-history")
def account_history(request: Request, who: str | None = None, field: str | None = None, source: str | None = None,
                    date_from: str | None = None, date_to: str | None = None, page: int = 1,
                    p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    Actor = aliased(User)
    query = (select(AccountHistory, User, Actor).join(User, User.id == AccountHistory.user_id)
             .outerjoin(Actor, Actor.id == AccountHistory.actor_id))
    if who and who.strip():
        term = f"%{who.strip()[:100]}%"
        query = query.where(or_(User.username.ilike(term), User.display_name.ilike(term)))
    if field:
        query = query.where(AccountHistory.field == field[:64])
    if source in ACCOUNT_SOURCES:
        query = query.where(AccountHistory.source == source)
    query = _day_bounds(query, AccountHistory.created_at, date_from, date_to)
    rows, paging = _page(db, query, page, AccountHistory.created_at.desc())
    fields = [f for (f,) in db.execute(select(AccountHistory.field).distinct().order_by(AccountHistory.field))]
    params = {"who": who, "field": field, "source": source, "date_from": date_from, "date_to": date_to}
    return render(request, "admin/account_history.html", rows=rows, fields=fields, sources=ACCOUNT_SOURCES, f=params,
                  base_qs=urlencode({k: v for k, v in params.items() if v}), **paging)


@router.get("/ticket-history")
def ticket_history(request: Request, number: str | None = None, field: str | None = None, who: str | None = None,
                   date_from: str | None = None, date_to: str | None = None, page: int = 1,
                   p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    query = (select(TicketHistory, Ticket.number, User).join(Ticket, Ticket.id == TicketHistory.ticket_id)
             .outerjoin(User, User.id == TicketHistory.actor_id)
             .where(TicketHistory.action.notin_(["comment", "work_note"])))
    if number and number.strip():
        query = query.where(Ticket.number.ilike(f"%{number.strip()[:20]}%"))
    if field == "created":
        query = query.where(TicketHistory.action == "created")
    elif field == "attachment":
        query = query.where(TicketHistory.action == "attachment")
    elif field:
        query = query.where(TicketHistory.field == field[:64])
    if who and who.strip():
        term = f"%{who.strip()[:100]}%"
        query = query.where(or_(User.username.ilike(term), User.display_name.ilike(term)))
    query = _day_bounds(query, TicketHistory.created_at, date_from, date_to)
    rows, paging = _page(db, query, page, TicketHistory.created_at.desc())
    params = {"number": number, "field": field, "who": who, "date_from": date_from, "date_to": date_to}
    return render(request, "admin/ticket_history.html", rows=rows, f=params, history_text=history_text,
                  fields=TICKET_HISTORY_FIELDS, base_qs=urlencode({k: v for k, v in params.items() if v}), **paging)


TICKET_HISTORY_FIELDS = [("created", "Ticket created"), ("status", "State"), ("assignment_group", "Assignment group"),
                         ("assigned_to", "Assigned to"), ("priority", "Priority"), ("impact", "Impact"),
                         ("urgency", "Urgency"), ("category", "Category"), ("resolution", "Resolution"),
                         ("attachment", "Attachment")]


# --- reports -------------------------------------------------------------------------------
@router.get("/reports")
def report_page(request: Request, period: str = "30", p: Principal = Depends(require_admin),
                db: Session = Depends(get_db)):
    report = reports.build(db, period)
    return render(request, "admin/reports.html", r=report, periods=reports.PERIODS, now_utc=datetime.now(timezone.utc))


@router.get("/reports/tickets.csv")
def report_csv(request: Request, period: str = "30", p: Principal = Depends(require_admin),
               db: Session = Depends(get_db)):
    import csv
    import io

    period = period if period in reports.PERIODS else "30"
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(reports.CSV_HEADER)
    for row in reports.ticket_rows(db, period):
        # neutralise spreadsheet formulas in free text (=, +, -, @ at the start of a cell)
        writer.writerow([("'" + v) if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v for v in row])
    audit(db, "admin.report_exported", "success", request=request, actor_id=p.id, actor_username=p.user.username,
          target_type="report", target_id="tickets.csv", detail={"period": period})
    db.commit()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    return Response(buffer.getvalue().encode("utf-8-sig"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="servicedesk-tickets-{period}-{stamp}.csv"',
                             "Cache-Control": "private, no-store"})


# --- read-only oversight of operational records (V2: admins never edit tickets) ---------------
@router.get("/tickets")
def tickets_oversight(request: Request, status: str | None = None, priority: str | None = None,
                      category: str | None = None, group: str | None = None, q: str | None = None,
                      sla: str | None = None, assignee: str | None = None, sort: str | None = None,
                      dir: str | None = None, page: int = 1, type: str | None = None,
                      p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    query = apply_filters(sortable(select(Ticket)), status, priority, q, category, group, sla, assignee)
    if type in ("incident", "request"):
        query = query.where(Ticket.type == type)
    sort_key, sort_dir, order = order_for(sort, dir, ("updated", "desc"))
    params = {"type": type if type in ("incident", "request") else None,
              "status": status, "priority": priority, "category": category, "group": group, "q": q,
              "sla": sla if sla == "overdue" else None, "assignee": assignee, "sort": sort_key, "dir": sort_dir}
    data = paged_tickets(db, query, page, params, sort=order)
    title = {"incident": "All Incidents", "request": "All Service Requests"}.get(type, "All Tickets")
    return render(request, "agent/queue.html", queue="all", title=title, list_url="/admin/tickets",
                  ticket_url="/admin/tickets", readonly=True, status=status or "", priority=priority or "",
                  category=category or "", group=group or "", q=q or "", sla=sla if sla == "overdue" else "",
                  assignee=assignee or "", sort=sort_key, dir=sort_dir,
                  filters={k: v for k, v in params.items() if v and k not in ("sort", "dir")},
                  categories=list(db.scalars(select(Category.name).order_by(Category.sort_order, Category.name))),
                  groups=list(db.scalars(select(Team.name).order_by(Team.name))), **data)


@router.get("/tickets/{number}")
def ticket_oversight(number: str, request: Request, p: Principal = Depends(require_admin),
                     db: Session = Depends(get_db)):
    t = ticket_by_number(db, p, number)
    if t.type == "change":
        return RedirectResponse(f"/admin/changes/{t.number}", status_code=303)
    return render(request, "admin/ticket.html", ticket=t, **ticket_activity(db, p, t, portal=False))


# --- V2-4 change approval configuration (form G) and read-only change oversight ------------------------
@router.post("/teams/{team_id}/approvers", dependencies=[Depends(verify_csrf)])
def save_team_approvers(team_id: str, request: Request, primary_id: str = Form(""), secondary_id: str = Form(""),
                        p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    team = _team_or_404(db, team_id)
    return _apply(request, db, lambda: chg.set_team_approvers(db, request, p, team, primary_id, secondary_id),
                  f"Approval configuration for {team.name} saved. Open approval rounds keep the approvers they were "
                  "submitted with.", f"/admin/teams/{team.id}#approvers")


@router.post("/teams/{team_id}/approvers/clear", dependencies=[Depends(verify_csrf)])
def clear_team_approvers(team_id: str, request: Request, p: Principal = Depends(require_admin),
                         db: Session = Depends(get_db)):
    team = _team_or_404(db, team_id)
    return _apply(request, db, lambda: chg.clear_team_approvers(db, request, p, team) or {},
                  f"Approval configuration for {team.name} removed.", f"/admin/teams/{team.id}#approvers")


@router.get("/approval-owners")
def approval_owners(request: Request, p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    teams = list(db.scalars(select(Team).where(Team.is_active).order_by(Team.name)))
    configs = {t.id: chg.team_config(db, t.id) for t in teams}
    pending = db.execute(select(ApprovalDecision, ApprovalRound, Ticket)
                         .join(ApprovalRound, ApprovalRound.id == ApprovalDecision.round_id)
                         .join(Ticket, Ticket.id == ApprovalRound.change_id)
                         .where(ApprovalDecision.status == "pending", ApprovalRound.status == "pending")
                         .order_by(ApprovalRound.submitted_at)).unique().all()
    blocked = [(d, r, t, chg.approver_problem(db, d.approver, t.assignment_group_id)) for d, r, t in pending]
    return render(request, "admin/approval_owners.html", teams=teams, configs=configs,
                  problems={k: chg.config_problems(db, v) for k, v in configs.items() if v}, pending=blocked)


@router.get("/changes")
def changes_oversight(request: Request, status: str | None = None, q: str | None = None, view: str = "all",
                      p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    query = select(Ticket).where(Ticket.type == "change")
    view = "active" if view == "active" else "all"
    if view == "active":
        query = query.where(Ticket.status.in_(chg.OPEN))
    if status in chg.STATUS_LABELS:
        query = query.where(Ticket.status == status)
    if q and q.strip():
        term = f"%{q.strip()[:100]}%"
        query = query.where(or_(Ticket.number.ilike(term), Ticket.title.ilike(term)))
    rows = list(db.scalars(query.order_by(Ticket.updated_at.desc()).limit(300)).unique())
    details = {d.ticket_id: d for d in db.scalars(select(ChangeDetail).where(ChangeDetail.ticket_id.in_([t.id for t in rows])))}
    return render(request, "agent/changes.html", rows=rows, details=details, view=view,
                  views={"active": "Active Changes (read-only)", "all": "All Changes (read-only)"}, status=status or "", q=q or "", labels=chg.STATUS_LABELS,
                  risks=chg.RISK_LABELS, base="/admin/changes")


def _admin_change(db: Session, number: str) -> Ticket:
    t = db.scalar(select(Ticket).where(Ticket.number == number.upper(), Ticket.type == "change"))
    if t is None:
        raise HTTPException(status_code=404)
    return t


def _admin_change_page(request: Request, db: Session, p: Principal, t: Ticket, status_code: int = 200, **ctx):
    d = db.get(ChangeDetail, t.id)
    rnd = chg.current_round(db, t, d)
    ineligible = {dd.id: chg.approver_problem(db, dd.approver, t.assignment_group_id)
                  for dd in (chg.live_decisions(rnd) if rnd else []) if dd.status == "pending"}
    candidates = [u for u in chg.eligible_approvers(db, t.assignment_group_id) if u.id not in (t.requester_id,)]
    return render(request, "agent/change.html", status_code=status_code, t=t, d=d, rounds=chg.rounds(db, t),
                  current=rnd, mine=None, my_problem=None, manage=False, approvals_valid=chg.approvals_valid(db, t, d),
                  labels=chg.STATUS_LABELS, risks=chg.RISK_LABELS, outcomes=chg.OUTCOME_LABELS,
                  actions=chg.ACTION_LABELS, transitions=chg.TRANSITIONS, editable=chg.EDITABLE,
                  cancellable=chg.CANCELLABLE, submittable=chg.SUBMITTABLE, flow=chg.FLOW, implementers=[],
                  config=chg.team_config(db, t.assignment_group_id), base="/admin/changes", readonly=True,
                  can_attach=False, can_internal=False, can_comment=False, reassign_candidates=candidates,
                  ineligible={k: v for k, v in ineligible.items() if v}, **upload_rules(),
                  **ticket_activity(db, p, t, portal=False), **ctx)


@router.get("/changes/{number}")
def change_oversight(number: str, request: Request, p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    return _admin_change_page(request, db, p, _admin_change(db, number))


@router.post("/changes/{number}/reassign", dependencies=[Depends(verify_csrf)])
def reassign_approval(number: str, request: Request, decision_id: str = Form(""), approver_id: str = Form(""),
                      reason: str = Form(""), p: Principal = Depends(require_admin), db: Session = Depends(get_db)):
    t = _admin_change(db, number)
    try:
        new = chg.reassign(db, request, p, t, decision_id, approver_id, reason)
        db.commit()
    except TicketError as exc:
        db.rollback()
        db.expire_all()
        return _admin_change_page(request, db, p, db.get(Ticket, t.id), status_code=400, error=exc.message)
    flash(request, f"Approval reassigned to {new.approver.display_name}. The two-approval requirement is unchanged.")
    return RedirectResponse(f"/admin/changes/{t.number}#approvals", status_code=303)
