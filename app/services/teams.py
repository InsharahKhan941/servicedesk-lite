"""Team (assignment group) membership.

Removing a member retires the membership row (is_active = false) instead of deleting it, so
resolved and closed tickets keep the engineer who worked on them. Only the member's OPEN
tickets in that group go back to the group queue. Only active memberships count for new
assignments (services/tickets.is_member).
"""
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import AccountHistory, Team, TeamMember, Ticket, User
from ..models.base import utcnow
from ..security.request_id import current_request_id
from ..security.session import Principal
from . import workflow as wf
from .tickets import TicketError, _history


def add_member(db: Session, p: Principal, team: Team, user: User) -> None:
    if not team.is_active:
        raise TicketError(f"{team.name} is inactive. Activate the team before adding members.")
    if not user.enabled or not user.is_it_agent:
        raise TicketError("Only enabled IT agents (SDL-Agents) can join assignment groups. "
                          "Administrators oversee teams but are not team members.")
    row = db.get(TeamMember, (team.id, user.id))
    if row is not None and row.is_active:
        raise TicketError(f"{user.display_name} is already in {team.name}.")
    if row is None:
        db.add(TeamMember(team_id=team.id, user_id=user.id, added_by_id=p.id))
    else:  # re-joining: reuse the retired row
        row.is_active, row.removed_at, row.removed_by_id = True, None, None
        row.added_by_id, row.added_at = p.id, utcnow()
    db.add(AccountHistory(user_id=user.id, actor_id=p.id, source="admin", field="team", old_value=None,
                          new_value=f"added to {team.name}", request_id=current_request_id()))


def remove_member(db: Session, p: Principal, team: Team, user: User) -> int:
    """Retires the membership. Their open tickets in this group stay in the group's queue, unassigned."""
    row = db.get(TeamMember, (team.id, user.id))
    if row is None or not row.is_active:
        raise TicketError(f"{user.display_name} is not in {team.name}.")
    tickets = list(db.scalars(select(Ticket).where(Ticket.assignment_group_id == team.id,
                                                   Ticket.assigned_to_id == user.id,
                                                   Ticket.status.in_(wf.OPEN_STATUSES))))
    now = utcnow()
    for t in tickets:
        _history(db, t, p.user, "assignment", "assigned_to", user.display_name, None)
        t.assigned_to_id, t.assigned_at, t.updated_at = None, None, now
        if t.status == wf.ASSIGNED:
            _history(db, t, p.user, "status", "status", wf.ASSIGNED, wf.NEW)
            t.status = wf.NEW
    row.is_active, row.removed_at, row.removed_by_id = False, now, p.id
    db.add(AccountHistory(user_id=user.id, actor_id=p.id, source="admin", field="team",
                          old_value=f"member of {team.name}", new_value=None, request_id=current_request_id()))
    db.flush()
    return len(tickets)


def get_team(db: Session, team_id: str) -> Team | None:
    try:
        return db.get(Team, uuid.UUID(team_id))
    except ValueError:
        return None


def active_team_ids(db: Session, user_id) -> list:
    return list(db.scalars(select(TeamMember.team_id).join(Team, Team.id == TeamMember.team_id)
                           .where(TeamMember.user_id == user_id, TeamMember.is_active, Team.is_active)))
