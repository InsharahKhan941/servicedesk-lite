"""V2-2 employee forms: A (incident) and B (service request) are separate, the requester picks the
priority directly, the SLA follows it, and categories / request types are configured by kind."""
import re
from datetime import date, timedelta

import pytest
from sqlalchemy import func, select

from app.db import session_factory
from app.models import Category, SlaPolicy, Ticket
from tests.conftest import csrf_from
from tests.test_tickets import cat_id, get_ticket, raise_ticket

pytestmark = pytest.mark.needs_db


def _count() -> int:
    with session_factory()() as s:
        return s.scalar(select(func.count()).select_from(Ticket))


def _options(page: str) -> set[str]:
    select_html = re.search(r'<select id="f-cat".*?</select>', page, re.S).group(0)
    return set(re.findall(r'<option value="[0-9a-f-]{36}"[^>]*>([^<]+)</option>', select_html))


def test_incident_form_a_fields(login_dev):
    page = login_dev("ali").get("/portal/new?type=incident").text
    assert "Short description" in page and "-- Select priority --" in page and 'name="priority"' in page
    assert 'name="impact"' not in page and 'name="urgency"' not in page      # no impact x urgency in V2
    assert 'name="required_by"' not in page and "Business justification" not in page
    assert 'name="channel"' not in page and 'name="requester_id"' not in page   # employees raise their own
    cats = _options(page)
    assert {"Hardware", "Printer", "Network / VPN"} <= cats and not {"Equipment", "Software license"} & cats


def test_request_form_b_fields(login_dev):
    page = login_dev("ali").get("/portal/new?type=request").text
    assert "Requested item or service" in page and "Business justification" in page
    assert 'name="required_by"' in page and "-- Select priority --" in page and 'name="impact"' not in page
    cats = _options(page)
    assert {"Software license", "Application access", "Equipment", "Shared folder", "Other"} <= cats
    assert not {"Printer", "Network / VPN"} & cats


def test_sla_follows_the_chosen_priority(login_dev):
    ali = login_dev("ali")
    with session_factory()() as s:
        policies = {p.priority: p for p in s.scalars(select(SlaPolicy))}
    for priority in (1, 4):
        t = get_ticket(raise_ticket(ali, title=f"SLA P{priority}", category="Other", priority=str(priority)))
        assert t.priority == priority and t.impact is None and t.urgency is None
        assert t.resolution_due_at - t.created_at == timedelta(minutes=policies[priority].resolution_minutes)
        assert t.response_due_at - t.created_at == timedelta(minutes=policies[priority].response_minutes)
    page = ali.get("/portal/new?type=incident").text            # the hint shown next to each choice
    assert len(re.findall(r'data-sla="[^"]+"', page)) == 4


@pytest.mark.parametrize("value,message", [("", "Choose a priority"), ("0", "Choose a priority"),
                                           ("5", "Choose a priority"), ("high", "Choose a priority")])
def test_priority_is_required_and_validated(login_dev, value, message):
    ali = login_dev("ali")
    token = csrf_from(ali, "/portal/new?type=request")
    before = _count()
    r = ali.post("/portal/new", data={"csrf_token": token, "type": "request", "title": "Visio license",
                                      "description": "Process diagrams", "priority": value,
                                      "category_id": cat_id("Software license", "request")})
    assert r.status_code == 400 and message in r.text and _count() == before
    assert "Visio license" in r.text                     # the form keeps what was typed


def test_required_by_date(login_dev):
    ali = login_dev("ali")
    token = csrf_from(ali, "/portal/new?type=request")
    base = {"csrf_token": token, "type": "request", "title": "Shared folder for audit", "priority": "3",
            "description": "Audit team needs a folder", "category_id": cat_id("Shared folder", "request")}
    for value, message in [((date.today() - timedelta(days=2)).isoformat(), "cannot be in the past"),
                           ((date.today() + timedelta(days=400)).isoformat(), "within the next year"),
                           ("31/12/2030", "as a date")]:
        before = _count()
        r = ali.post("/portal/new", data={**base, "required_by": value})
        assert r.status_code == 400 and message in r.text and _count() == before
    due = date.today() + timedelta(days=14)
    number = raise_ticket(ali, type="request", title="Shared folder for audit", category="Shared folder",
                          priority="3", required_by=due.isoformat())
    t = get_ticket(number)
    assert t.required_by == due and t.assignment_group.name == "Systems & Applications"
    page = ali.get(f"/portal/tickets/{number}").text
    assert "Required by" in page and due.isoformat() in page and "Request type" in page


def test_category_kind_must_match_the_form(login_dev):
    ali = login_dev("ali")
    token = csrf_from(ali, "/portal/new?type=request")
    data = {"csrf_token": token, "title": "Laptop charger", "description": "Lost mine", "priority": "4"}
    r = ali.post("/portal/new", data={**data, "type": "request", "category_id": cat_id("Hardware", "incident")})
    assert r.status_code == 400 and "Choose a request type" in r.text
    r = ali.post("/portal/new", data={**data, "type": "incident", "category_id": cat_id("Equipment", "request")})
    assert r.status_code == 400 and "Choose a category" in r.text
    r = ali.post("/portal/new", data={**data, "type": "change", "category_id": cat_id("Equipment", "request")})
    assert r.status_code == 400


def test_admin_configures_request_types(login_dev):
    admin, ali = login_dev("admin"), login_dev("ali")
    token = csrf_from(admin, "/admin/categories")
    r = admin.post("/admin/categories", data={"csrf_token": token, "kind": "request", "name": "Mobile phone",
                                              "description": "Company phone", "default_team_id": "none",
                                              "sort_order": "150"})
    assert r.status_code in (200, 303)
    with session_factory()() as s:
        cat = s.scalar(select(Category).where(Category.name == "Mobile phone"))
        assert cat is not None and cat.kind == "request"
    assert "Mobile phone" in _options(ali.get("/portal/new?type=request").text)
    assert "Mobile phone" not in _options(ali.get("/portal/new?type=incident").text)
    # names are unique per kind: "Other" exists as both an incident category and a request type
    r = admin.post("/admin/categories", data={"csrf_token": token, "kind": "request", "name": "mobile PHONE",
                                              "sort_order": "1"}, follow_redirects=True)
    assert "already uses the name" in r.text
    page = admin.get("/admin/categories").text
    assert "Request type" in page and "Incident category" in page
