"""Ticket lifecycle, statuses and priority matrix (approved plan §4.2–4.3).

Single source of truth used by permissions, services and templates.
Status values match the CHECK constraint on tickets.status (migration 0001).
"""
from dataclasses import dataclass

NEW, ASSIGNED, IN_PROGRESS, ON_HOLD, RESOLVED, CLOSED, REOPENED = (
    "new", "assigned", "in_progress", "on_hold", "resolved", "closed", "reopened")

STATUS_LABELS = {
    NEW: "New",
    ASSIGNED: "Assigned",
    IN_PROGRESS: "In Progress",
    ON_HOLD: "On Hold",
    RESOLVED: "Resolved",
    CLOSED: "Closed",
    REOPENED: "Reopened",
}
OPEN_STATUSES = (NEW, ASSIGNED, IN_PROGRESS, ON_HOLD, REOPENED)
# V2-4: change states, so shared history and templates can label them (the change lifecycle itself
# lives in services/changes.py; incident transitions below never apply to changes)
ALL_STATUS_LABELS = {**STATUS_LABELS, "draft": "Draft", "awaiting_approval": "Awaiting Approval",
                     "approved": "Approved", "scheduled": "Scheduled", "implementing": "Implementing",
                     "review": "Review", "rejected": "Rejected", "cancelled": "Cancelled"}

AGENT, REQUESTER = "agent", "requester"


@dataclass(frozen=True)
class Transition:
    source: str
    target: str
    actor: str                 # who may perform it: AGENT (agent/admin) or REQUESTER (ticket's requester)
    requires: tuple[str, ...] = ()   # e.g. ("assignee",), ("resolution",), ("comment",), ("reason",)
    note: str = ""


TRANSITIONS: tuple[Transition, ...] = (
    Transition(NEW, ASSIGNED, AGENT, ("group", "assignee"), "Assigning an engineer moves the ticket to Assigned"),
    Transition(NEW, IN_PROGRESS, AGENT, (), "Assigns to the acting agent if no engineer is set"),
    Transition(NEW, CLOSED, REQUESTER, (), "Cancel (resolution code: Cancelled by requester)"),
    Transition(ASSIGNED, IN_PROGRESS, AGENT),
    Transition(ASSIGNED, ON_HOLD, AGENT, ("reason",)),
    Transition(ASSIGNED, NEW, AGENT, (), "Unassign (clears the engineer)"),
    Transition(IN_PROGRESS, ON_HOLD, AGENT, ("reason",)),
    Transition(IN_PROGRESS, RESOLVED, AGENT, ("resolution",), "Resolution code and notes required"),
    Transition(ON_HOLD, IN_PROGRESS, AGENT),
    Transition(RESOLVED, CLOSED, REQUESTER, (), "Requester confirms the fix"),
    Transition(RESOLVED, CLOSED, AGENT),
    Transition(RESOLVED, REOPENED, REQUESTER, ("comment",)),
    Transition(RESOLVED, REOPENED, AGENT, ("comment",)),
    Transition(CLOSED, REOPENED, AGENT, ("comment",)),
    Transition(REOPENED, ASSIGNED, AGENT, ("group", "assignee")),
    Transition(REOPENED, IN_PROGRESS, AGENT),
)


def allowed_transitions(status: str, actor: str) -> list[Transition]:
    return [t for t in TRANSITIONS if t.source == status and t.actor == actor]


def find_transition(source: str, target: str, actor: str) -> Transition | None:
    return next((t for t in TRANSITIONS if t.source == source and t.target == target and t.actor == actor), None)


# Impact x Urgency -> Priority (1 = Critical ... 4 = Low), plan §4.3
PRIORITY_MATRIX = {
    (1, 1): 1, (1, 2): 2, (1, 3): 3,
    (2, 1): 2, (2, 2): 3, (2, 3): 4,
    (3, 1): 3, (3, 2): 4, (3, 3): 4,
}
PRIORITY_LABELS = {1: "1 - Critical", 2: "2 - High", 3: "3 - Moderate", 4: "4 - Low"}
LEVEL_LABELS = {1: "1 - High", 2: "2 - Medium", 3: "3 - Low"}


def calculate_priority(impact: int, urgency: int) -> int:
    try:
        return PRIORITY_MATRIX[(int(impact), int(urgency))]
    except (KeyError, ValueError, TypeError):
        raise ValueError("impact and urgency must be 1, 2 or 3") from None
