"""Database-level guarantees the ticket workflow relies on."""
import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from app.models import Category, Team, TeamMember, Ticket
from tests.conftest import make_user

pytestmark = pytest.mark.needs_db


@pytest.fixture
def setup(db):
    requester = make_user(db, "Ali Khan")
    engineer = make_user(db, "Bilal IT")
    outsider = make_user(db, "Sara Ahmed")
    network = Team(name=f"Net {engineer.username}")
    desk = Team(name=f"Desk {engineer.username}")
    db.add_all([network, desk])
    db.flush()
    db.add(TeamMember(team_id=network.id, user_id=engineer.id))
    category = db.scalar(select(Category).where(Category.name == "Network / VPN"))
    db.commit()
    return dict(db=db, requester=requester, engineer=engineer, outsider=outsider,
                network=network, desk=desk, category=category)


def new_ticket(ctx, **kw) -> Ticket:
    db = ctx["db"]
    seq = db.execute(text("SELECT nextval('ticket_number_seq')")).scalar()
    t = Ticket(number=f"INC{seq:06d}", title="VPN fails", description="IKE error", category_id=ctx["category"].id,
               requester_id=ctx["requester"].id, created_by_id=ctx["requester"].id, **kw)
    db.add(t)
    db.flush()
    return t


def test_engineer_must_belong_to_assignment_group(setup):
    db = setup["db"]
    new_ticket(setup, assignment_group_id=setup["network"].id, assigned_to_id=setup["engineer"].id)
    db.commit()
    with pytest.raises(IntegrityError, match="fk_tickets_assignee_in_group"):
        new_ticket(setup, assignment_group_id=setup["desk"].id, assigned_to_id=setup["engineer"].id)
    db.rollback()


def test_engineer_needs_a_group(setup):
    with pytest.raises(IntegrityError, match="assignee_needs_group"):
        new_ticket(setup, assigned_to_id=setup["engineer"].id)
    setup["db"].rollback()


def test_removing_member_unassigns_but_keeps_group(setup):
    db = setup["db"]
    t = new_ticket(setup, assignment_group_id=setup["network"].id, assigned_to_id=setup["engineer"].id)
    db.commit()
    db.execute(text("DELETE FROM team_members WHERE team_id=:t AND user_id=:u"),
               {"t": setup["network"].id, "u": setup["engineer"].id})
    db.commit()
    db.refresh(t)
    assert t.assigned_to_id is None and t.assignment_group_id == setup["network"].id


@pytest.mark.parametrize("field,value", [("impact", 0), ("urgency", 4), ("priority", 5), ("status", "bogus"),
                                         ("type", "problem")])
def test_invalid_values_rejected(setup, field, value):
    with pytest.raises(IntegrityError):
        new_ticket(setup, **{field: value})
    setup["db"].rollback()


def test_ticket_numbers_are_unique(setup):
    db = setup["db"]
    t = new_ticket(setup)
    db.commit()
    dup = Ticket(number=t.number, title="x", description="x", category_id=setup["category"].id,
                 requester_id=setup["requester"].id, created_by_id=setup["requester"].id)
    db.add(dup)
    with pytest.raises(IntegrityError, match="uq_tickets_number"):
        db.flush()
    db.rollback()


def test_concurrent_edit_is_detected(setup, database):
    from app.db import session_factory

    db = setup["db"]
    t = new_ticket(setup)
    db.commit()
    first, second = session_factory()(), session_factory()()
    try:
        a = first.get(Ticket, t.id)
        b = second.get(Ticket, t.id)
        a.priority = 2
        first.commit()
        b.priority = 3
        with pytest.raises(StaleDataError):
            second.commit()
        second.rollback()
        assert second.get(Ticket, t.id).priority == 2
        assert second.get(Ticket, t.id).version == 2
    finally:
        first.close()
        second.close()
