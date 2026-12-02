"""Ticket lifecycle and priority matrix exactly as approved (plan §4.2, §4.3)."""
import pytest

from app.models.tickets import TICKET_STATUSES
from app.services import workflow as wf


def test_statuses_match_database_constraint():
    assert set(wf.STATUS_LABELS) == set(TICKET_STATUSES)
    assert list(wf.STATUS_LABELS.values()) == ["New", "Assigned", "In Progress", "On Hold", "Resolved", "Closed", "Reopened"]


APPROVED = {
    ("new", "assigned", "agent"), ("new", "in_progress", "agent"), ("new", "closed", "requester"),
    ("assigned", "in_progress", "agent"), ("assigned", "on_hold", "agent"), ("assigned", "new", "agent"),
    ("in_progress", "on_hold", "agent"), ("in_progress", "resolved", "agent"),
    ("on_hold", "in_progress", "agent"),
    ("resolved", "closed", "requester"), ("resolved", "closed", "agent"),
    ("resolved", "reopened", "requester"), ("resolved", "reopened", "agent"),
    ("closed", "reopened", "agent"),
    ("reopened", "assigned", "agent"), ("reopened", "in_progress", "agent"),
}


def test_transition_table_is_exactly_the_approved_one():
    assert {(t.source, t.target, t.actor) for t in wf.TRANSITIONS} == APPROVED


@pytest.mark.parametrize("source,target,actor,needs", [
    ("in_progress", "resolved", "agent", "resolution"),
    ("in_progress", "on_hold", "agent", "reason"),
    ("resolved", "reopened", "requester", "comment"),
    ("closed", "reopened", "agent", "comment"),
])
def test_required_inputs(source, target, actor, needs):
    assert needs in wf.find_transition(source, target, actor).requires


def test_requester_cannot_resolve_or_reopen_closed():
    assert wf.find_transition("in_progress", "resolved", "requester") is None
    assert wf.find_transition("closed", "reopened", "requester") is None


@pytest.mark.parametrize("impact,urgency,priority", [
    (1, 1, 1), (1, 2, 2), (2, 1, 2), (1, 3, 3), (2, 2, 3), (3, 1, 3), (2, 3, 4), (3, 2, 4), (3, 3, 4)])
def test_priority_matrix(impact, urgency, priority):
    assert wf.calculate_priority(impact, urgency) == priority


def test_priority_rejects_bad_values():
    with pytest.raises(ValueError):
        wf.calculate_priority(0, 1)
