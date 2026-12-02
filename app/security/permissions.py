"""Central authorization. Every protected route depends on these; templates only mirror them.

Roles (from AD groups): employee (SDL-Employees), agent (SDL-Agents), admin (SDL-Admins).
V2: every user has exactly ONE role and roles do not inherit each other:
  employee  own tickets only, on the public employee app
  agent     operational ticket work, on the internal app
  admin     configuration plus READ-ONLY oversight of all records, on the internal app
            (never edits operational tickets, is never an engineer or approver)
"""
import logging

from fastapi import Depends, Request
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import TeamMember, Ticket, TicketAttachment
from ..services import workflow
from ..services.audit import audit_now
from .session import Principal, load_principal

log = logging.getLogger("sdl.permissions")


class LoginRequired(Exception):
    pass


class Forbidden(Exception):
    def __init__(self, message: str = "You do not have permission to do that."):
        super().__init__(message)
        self.message = message


def get_principal(request: Request, db: Session = Depends(get_db)) -> Principal | None:
    principal = load_principal(request, db)
    request.state.user = principal
    return principal


def require_login(principal: Principal | None = Depends(get_principal)) -> Principal:
    if principal is None:
        raise LoginRequired()
    return principal


def require_role(role: str):
    def dependency(request: Request, principal: Principal = Depends(require_login),
                   db: Session = Depends(get_db)) -> Principal:
        if not principal.has(role):
            audit_now(db, "permission.denied", "denied", request=request, actor_id=principal.id,
                      actor_username=principal.user.username, target_type="route", target_id=request.url.path[:64],
                      detail={"required_role": role, "roles": sorted(principal.roles), "method": request.method})
            raise Forbidden()
        return principal

    dependency.__name__ = f"require_{role}"
    return dependency


require_employee = require_role("employee")
require_agent = require_role("agent")
require_admin = require_role("admin")


# --- record-level rules ---------------------------------------------------------------------------
# V2-2: an IT agent acts on a ticket in one of two capacities.
#   engineer   the ticket is in one of the agent's ACTIVE teams, is not yet routed to any team
#              (shared triage pool), or is assigned to the agent. Operational rights: assignment,
#              state, resolution, internal work notes.
#   requester  the agent raised the ticket (requester) or logged it for someone else (created_by).
#              View, track, public comments and attachments only. Never operational fields and never
#              internal work notes, unless the agent ALSO has engineer scope.
# Employees only ever have requester capacity on their own tickets. Admins have read-only oversight.
def _active_member(db: Session, team_id, user_id) -> bool:
    row = db.get(TeamMember, (team_id, user_id))
    return row is not None and row.is_active


def is_oversight(p: Principal) -> bool:
    """Administrators may read every record but change none of them."""
    return p.is_admin


def engineer_scope(db: Session, p: Principal, ticket: Ticket) -> bool:
    """Incidents and service requests only. Changes have their own rules (below) and never open in
    the incident engineer view."""
    if not p.is_agent or ticket.type == "change":
        return False
    if ticket.assignment_group_id is None or ticket.assigned_to_id == p.id:
        return True
    return _active_member(db, ticket.assignment_group_id, p.id)


def requester_capacity(p: Principal, ticket: Ticket) -> bool:
    return ticket.requester_id == p.id or ticket.created_by_id == p.id


def can_view_ticket(db: Session, p: Principal, ticket: Ticket) -> bool:
    if ticket.type == "change":
        return can_view_change(db, p, ticket)
    return is_oversight(p) or requester_capacity(p, ticket) or engineer_scope(db, p, ticket)


def can_see_internal_notes(db: Session, p: Principal, ticket: Ticket) -> bool:
    if ticket.type == "change":
        return is_oversight(p) or change_team_member(db, p, ticket)
    return is_oversight(p) or engineer_scope(db, p, ticket)


def can_operate(db: Session, p: Principal, ticket: Ticket) -> bool:
    """Assignment, state, resolution: engineer scope only (being the requester is not enough)."""
    return engineer_scope(db, p, ticket)


def can_post(db: Session, p: Principal, ticket: Ticket, visibility: str) -> bool:
    if ticket.type == "change":
        if not p.is_agent or ticket.status in ("closed", "cancelled"):
            return False
        if visibility == "internal":
            return change_team_member(db, p, ticket)
        return can_view_change(db, p, ticket)
    if visibility == "internal":
        return engineer_scope(db, p, ticket)
    if ticket.status == workflow.CLOSED:
        return False
    return engineer_scope(db, p, ticket) or requester_capacity(p, ticket)


def can_upload(db: Session, p: Principal, ticket: Ticket) -> bool:
    if ticket.type == "change":
        return can_manage_change(db, p, ticket) and ticket.status not in ("closed", "cancelled")
    return (engineer_scope(db, p, ticket) or requester_capacity(p, ticket)) and ticket.status != workflow.CLOSED


def can_download(db: Session, p: Principal, ticket: Ticket, attachment: TicketAttachment) -> bool:
    return attachment.ticket_id == ticket.id and attachment.status == "active" and can_view_ticket(db, p, ticket)


def can_assign(p: Principal) -> bool:
    return p.is_agent


def can_transition(p: Principal, ticket: Ticket, target: str) -> bool:
    kinds = {workflow.AGENT} if p.is_agent else set()
    if ticket.requester_id == p.id:
        kinds.add(workflow.REQUESTER)
    return any(workflow.find_transition(ticket.status, target, kind) for kind in kinds)


def scope_clause(p: Principal, team_ids: list):
    """SQL form of engineer_scope, for queues and search (incidents and requests; never changes)."""
    conditions = [Ticket.assignment_group_id.is_(None), Ticket.assigned_to_id == p.id]
    if team_ids:
        conditions.append(Ticket.assignment_group_id.in_(team_ids))
    return and_(Ticket.type != "change", or_(*conditions))


def queue_filter(p: Principal, queue: str, team_ids: list):
    """Agent queues, always inside the agent's engineer scope (never another team's tickets)."""
    scope = scope_clause(p, team_ids)
    if queue == "unassigned":
        return and_(scope, Ticket.assigned_to_id.is_(None), Ticket.status.in_(workflow.OPEN_STATUSES))
    if queue == "mine":
        return and_(Ticket.type != "change", Ticket.assigned_to_id == p.id)
    if queue == "team":
        return and_(Ticket.type != "change", Ticket.assignment_group_id.in_(team_ids)) if team_ids else Ticket.id.is_(None)
    if queue in ("incidents", "requests"):
        return and_(scope, Ticket.type == ("incident" if queue == "incidents" else "request"))
    return scope


# --- V2-4 change requests -----------------------------------------------------------------------------
# Viewers: administrators (read-only), and IT agents who requested/created the change, implement it,
# belong to the implementing team, or are (or were) one of its approvers. Managers (edit, submit,
# progress, cancel, assign the implementer, upload): the requester/creator and ACTIVE members of the
# implementing team (D5). Internal work notes: the implementing team only. Employees: never (the
# employee app doesn't even mount the IT workspace).
def change_team_member(db: Session, p: Principal, ticket: Ticket) -> bool:
    return p.is_agent and ticket.assignment_group_id is not None and _active_member(db, ticket.assignment_group_id, p.id)


def is_change_approver(db: Session, p: Principal, ticket: Ticket) -> bool:
    from sqlalchemy import select

    from ..models import ApprovalDecision, ApprovalRound

    return bool(db.scalar(select(ApprovalDecision.id).join(ApprovalRound, ApprovalRound.id == ApprovalDecision.round_id)
                          .where(ApprovalRound.change_id == ticket.id, ApprovalDecision.approver_id == p.id).limit(1)))


def can_view_change(db: Session, p: Principal, ticket: Ticket) -> bool:
    if ticket.type != "change":
        return False
    if is_oversight(p):
        return True
    if not p.is_agent:
        return False
    return (requester_capacity(p, ticket) or ticket.assigned_to_id == p.id or change_team_member(db, p, ticket)
            or is_change_approver(db, p, ticket))


def can_manage_change(db: Session, p: Principal, ticket: Ticket) -> bool:
    return ticket.type == "change" and p.is_agent and (requester_capacity(p, ticket) or change_team_member(db, p, ticket))
