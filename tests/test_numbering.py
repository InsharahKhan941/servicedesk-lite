"""V2-2 ticket numbering: INC / REQ / CHG from independent PostgreSQL sequences, unique and
concurrency-safe across both web apps (they share the database, so they share the sequences)."""
import re
import threading

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from app.db import session_factory
from app.models import Ticket
from app.services import tickets as svc
from tests.conftest import csrf_from
from tests.test_tickets import cat_id, get_ticket, raise_ticket

pytestmark = pytest.mark.needs_db
FORMAT = {"incident": r"INC\d{6,}", "request": r"REQ\d{6,}", "change": r"CHG\d{6,}"}


def test_each_type_has_its_own_prefix_and_sequence(database):
    with session_factory()() as s:
        first = {t: svc.next_number(s, t) for t in FORMAT}
        second = {t: svc.next_number(s, t) for t in FORMAT}
        s.rollback()
    for t, pattern in FORMAT.items():
        assert re.fullmatch(pattern, first[t]) and re.fullmatch(pattern, second[t])
        assert int(second[t][3:]) == int(first[t][3:]) + 1      # each type advances on its own
    assert svc.number_prefix("request") == "REQ" and svc.number_prefix("change") == "CHG"
    assert svc.number_prefix("incident") == "INC"


def test_rolled_back_numbers_are_never_reused(database):
    """Gaps are acceptable (no gapless numbering); reuse is not."""
    with session_factory()() as s:
        burned = svc.next_number(s, "request")
        s.rollback()
    with session_factory()() as s:
        after = svc.next_number(s, "request")
        s.rollback()
    assert int(after[3:]) > int(burned[3:])


def test_the_database_refuses_a_duplicate_number(login_dev):
    number = raise_ticket(login_dev("ali"), type="request", title="Monitor arm", category="Hardware", priority="4")
    with session_factory()() as s:
        t = s.scalar(select(Ticket).where(Ticket.number == number))
        other = s.scalar(select(Ticket).where(Ticket.number != number))
        other.number = t.number
        with pytest.raises(IntegrityError):
            s.flush()
        s.rollback()


def test_concurrent_creation_on_both_sites_gives_unique_numbers(login_dev):
    """Employees (public site) and IT (internal site) create incidents and requests at the same time."""
    clients = [("employee", login_dev("ali")), ("employee", login_dev("sara")),
               ("internal", login_dev("bilal")), ("internal", login_dev("usman"))]
    tokens = [csrf_from(c, "/portal/new" if site == "employee" else "/agent/new") for site, c in clients]
    created, errors = [], []
    lock = threading.Lock()

    def work(index: int):
        site, c = clients[index]
        for i in range(4):
            type_ = "request" if (index + i) % 2 else "incident"
            data = {"csrf_token": tokens[index], "type": type_, "title": f"Concurrent {index}-{i}",
                    "description": "Created in parallel", "priority": "3",
                    "category_id": cat_id("Equipment" if type_ == "request" else "Hardware",
                                          "request" if type_ == "request" else "incident")}
            if site == "internal":
                data.update(requester_id="self", channel="email")
            r = c.post("/portal/new" if site == "employee" else "/agent/new", data=data, follow_redirects=False)
            with lock:
                if r.status_code == 303:
                    created.append((type_, r.headers["location"].rsplit("/", 1)[1]))
                else:
                    errors.append(r.status_code)

    threads = [threading.Thread(target=work, args=(i,)) for i in range(len(clients))]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=120)
    assert not errors and len(created) == 16
    numbers = [n for _, n in created]
    assert len(set(numbers)) == len(numbers)
    for type_, number in created:
        assert re.fullmatch(FORMAT[type_], number) and get_ticket(number).type == type_
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(Ticket).where(Ticket.number.in_(numbers))) == 16


def test_sequences_belong_to_the_schema_and_the_app_role_can_use_them(database):
    with session_factory()() as s:
        names = set(s.scalars(text("SELECT sequence_name FROM information_schema.sequences "
                                   "WHERE sequence_schema = current_schema()")))
    assert {"ticket_number_seq", "req_number_seq", "chg_number_seq"} <= names
