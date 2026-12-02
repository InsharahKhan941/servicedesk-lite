"""Development demo data:  python -m app.seed

Creates development-only users (source='dev', usernames prefixed 'dev-') mirroring the planned AD
test users, team memberships, and demo tickets with comments, work notes and history.
Refuses to run when ENVIRONMENT=production. Safe to run more than once.
Development users can only sign in when AUTH_MODE=dev and ALLOW_DEV_LOGIN=true (never in production).
"""
import random
import sys
import uuid
from datetime import timedelta

from sqlalchemy import select, text

from .config import get_settings
from .db import session_factory
from .models import (
    Category, Notification, Role, SlaPolicy, Team, TeamMember, Ticket, TicketComment, TicketHistory, User, UserRole,
)
from .models.base import utcnow
from .services import workflow

DEV_NS = uuid.UUID("5d1b0c3e-0000-4000-8000-5d15e7a5eed0")
USERS = [  # username, display name, department, title, roles, teams
    ("dev-ali.khan", "Ali Khan", "Finance", "Accountant", ["employee"], []),
    ("dev-sara.ahmed", "Sara Ahmed", "Human Resources", "HR Officer", ["employee"], []),
    ("dev-bilal.it", "Bilal IT", "IT Operations", "Service Desk Engineer", ["agent"], ["Service Desk", "Network Operations"]),
    ("dev-admin.it", "Admin IT", "IT Operations", "Application Administrator", ["admin"], []),  # V2: admins are not team members
    # V2-2: more agents, so team scope (and later two-owner approvals) can be shown
    ("dev-hina.it", "Hina IT", "IT Operations", "Systems Engineer", ["agent"], ["Systems & Applications"]),
    ("dev-usman.it", "Usman IT", "IT Operations", "Network Engineer", ["agent"], ["Network Operations", "Service Desk"]),
    ("dev-farah.it", "Farah IT", "IT Operations", "Change Coordinator", ["agent"], ["Service Desk"]),  # V2-4
]
TICKETS = [  # title, category, impact, urgency, requester, status, team, assignee, description
    ("VPN connection failed from home", "Network / VPN", 2, 2, "dev-ali.khan", "in_progress", "Network Operations", "dev-bilal.it",
     "The VPN client shows 'IKE negotiation failed' since this morning. I cannot reach the finance share."),
    ("Outlook keeps asking for password", "Email", 3, 2, "dev-sara.ahmed", "new", None, None,
     "Every few minutes Outlook shows a sign-in prompt. Entering the password works but it comes back."),
    ("Laptop will not boot after update", "Hardware", 1, 1, "dev-ali.khan", "assigned", "Service Desk", "dev-bilal.it",
     "Blue screen INACCESSIBLE_BOOT_DEVICE after last night's update. Client presentation at 2 pm."),
    ("Request: install Power BI Desktop", "Software", 3, 3, "dev-sara.ahmed", "resolved", "Systems & Applications", None,
     "I need Power BI Desktop for the monthly HR report. I don't have admin rights."),
    ("Suspicious email asking for password", "Email", 1, 2, "dev-sara.ahmed", "new", None, None,
     "An email that looks like Microsoft asks me to verify my password. Two colleagues clicked the link."),
    ("Shared drive very slow", "Network / VPN", 2, 3, "dev-ali.khan", "on_hold", "Network Operations", "dev-bilal.it",
     "Opening files on S: takes over a minute. Colleagues in Finance see the same."),
    ("Printer on 2nd floor jammed", "Printer", 3, 3, "dev-ali.khan", "closed", "Service Desk", "dev-bilal.it",
     "The HP printer near Finance shows a paper jam in tray 2 even after clearing it."),
    ("Locked out after password change", "Account & Access", 2, 1, "dev-sara.ahmed", "reopened", "Service Desk", "dev-bilal.it",
     "My account keeps locking after I changed my password yesterday."),
]


def _user(db, username):
    return db.scalar(select(User).where(User.username == username))


def seed() -> str:
    settings = get_settings()
    if settings.is_production:
        raise SystemExit("Refusing to seed demo data when ENVIRONMENT=production.")
    rnd = random.Random(7)
    with session_factory()() as db:
        roles = {r.code: r for r in db.scalars(select(Role))}
        teams = {t.name: t for t in db.scalars(select(Team))}
        cats = {c.name: c for c in db.scalars(select(Category))}
        slas = {s.priority: s for s in db.scalars(select(SlaPolicy))}
        if not roles or not teams or not cats:
            raise SystemExit("Reference data missing - run the migrations first (python -m app.dbsetup migrate).")
        created_users = 0
        for username, name, dept, title, role_codes, team_names in USERS:
            user = _user(db, username)
            if user is None:
                user = User(ad_object_guid=uuid.uuid5(DEV_NS, username), username=username, display_name=name,
                            email=f"{username.removeprefix('dev-')}@cryptiq.internal", department=dept, title=title,
                            source="dev", enabled=True)
                db.add(user)
                db.flush()
                created_users += 1
            have = set(user.role_codes)
            for code in role_codes:
                if code not in have:
                    db.add(UserRole(user_id=user.id, role_id=roles[code].id, source="dev"))
            for team in team_names:
                if not db.get(TeamMember, (teams[team].id, user.id)):
                    db.add(TeamMember(team_id=teams[team].id, user_id=user.id))
        db.flush()

        demo_users = [u[0] for u in USERS]
        if db.scalar(select(Ticket).join(User, Ticket.requester_id == User.id)
                     .where(User.username.in_(demo_users)).limit(1)):
            db.commit()
            return f"Demo tickets already present ({created_users} new users)."

        now = utcnow()
        agent = _user(db, "dev-bilal.it")
        for i, (title, cat, impact, urgency, req, status, team, assignee, desc) in enumerate(TICKETS):
            requester = _user(db, req)
            created = now - timedelta(days=rnd.randint(0, 6), hours=rnd.randint(1, 20))
            priority = workflow.calculate_priority(impact, urgency)
            sla = slas[priority]
            seq = db.execute(text(f'SELECT nextval(\'"{settings.db_schema}".ticket_number_seq\')')).scalar()
            t = Ticket(number=f"{settings.ticket_prefix}{seq:06d}", title=title, description=desc, category_id=cats[cat].id,
                       impact=impact, urgency=urgency, priority=priority, status=status, requester_id=requester.id,
                       created_by_id=requester.id,  # V1-style demo data: raised by the requester on the portal
                       assignment_group_id=teams[team].id if team else None,
                       assigned_to_id=_user(db, assignee).id if assignee else None, sla_policy_id=sla.id,
                       response_due_at=created + timedelta(minutes=sla.response_minutes),
                       resolution_due_at=created + timedelta(minutes=sla.resolution_minutes),
                       created_at=created, updated_at=created)
            if status in ("resolved", "closed"):
                t.resolution_code, t.resolution_notes = "Solved", "Installed and verified with the user."
                t.resolved_at = created + timedelta(hours=5)
            if status == "closed":
                t.closed_at = created + timedelta(hours=8)
            db.add(t)
            db.flush()
            db.add(TicketHistory(ticket_id=t.id, actor_id=requester.id, action="created", created_at=created))
            if status != "new":
                db.add(TicketHistory(ticket_id=t.id, actor_id=agent.id, action="status", field="status",
                                     old_value="new", new_value=status, created_at=created + timedelta(hours=1)))
                db.add(TicketComment(ticket_id=t.id, author_id=agent.id, visibility="public",
                                     body="Thanks for reporting this. I'm looking into it now.",
                                     created_at=created + timedelta(minutes=50)))
                db.add(TicketComment(ticket_id=t.id, author_id=agent.id, visibility="internal",
                                     body="INTERNAL: checked DC01 event log and VPN gateway; no errors yet. Remote session planned.",
                                     created_at=created + timedelta(hours=1, minutes=10)))
                db.add(Notification(user_id=requester.id, ticket_id=t.id, event_type="ticket.updated",
                                    title=f"{t.number} is now {workflow.STATUS_LABELS[status]}",
                                    body=title, created_at=created + timedelta(hours=1)))
        db.commit()
        return f"Seeded {created_users} development users and {len(TICKETS)} demo tickets."


if __name__ == "__main__":
    print(seed())
    sys.exit(0)
