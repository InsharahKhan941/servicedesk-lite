"""V2-4 minimalist dashboards: real values, the agreed cards only, and scope-respecting content."""
import re

import pytest
from sqlalchemy import func, select

from app.db import session_factory
from app.models import Ticket, User, UserRole
from app.services import reports, workflow
from tests.conftest import DEV_NAMES
from tests.test_changes import admin as admin_fixture, new_change
from tests.test_tickets import agent_post, raise_ticket

pytestmark = pytest.mark.needs_db
admin = admin_fixture


def cards(html: str) -> dict:
    return {label.strip(): int(num) for num, label in
            re.findall(r'<span class="kpi-num">(\d+)</span><span class="kpi-label">([^<]+)</span>', html)}


def test_admin_dashboard_has_six_real_kpis_and_no_clutter(login_dev, admin):
    hina = login_dev("hina")
    raise_ticket(login_dev("ali"), title="Dashboard incident", category="Hardware")
    new_change(hina, action="submit")
    page = admin.get("/admin").text
    k = cards(page)
    assert list(k) == ["Open incidents", "Open service requests", "Active changes", "Pending approvals",
                       "Overdue tickets", "Active users"]
    with session_factory()() as s:
        open_t = Ticket.status.in_(workflow.OPEN_STATUSES)
        assert k["Open incidents"] == s.scalar(select(func.count()).select_from(Ticket).where(Ticket.type == "incident", open_t))
        assert k["Open service requests"] == s.scalar(select(func.count()).select_from(Ticket).where(Ticket.type == "request", open_t))
        assert k["Overdue tickets"] == s.scalar(select(func.count()).select_from(Ticket).where(reports.overdue_clause()))
        assert k["Active users"] == s.scalar(select(func.count(func.distinct(User.id))).join(UserRole, UserRole.user_id == User.id)
                                             .where(User.enabled))
    assert k["Pending approvals"] >= 2 and k["Active changes"] >= 1
    for gone in ("Recent administrative changes", "Recent audit events", "Failed sign-ins", "Active assignment groups",
                 "IT Agents", "Administrators", "Sign-ins (24 h)"):
        assert gone not in page, gone
    for present in ("Open and closed", "PostgreSQL", "Active Directory", "Blob Storage", "/admin/directory-sync"):
        assert present in page, present
    for href in ("/admin/tickets?type=incident&amp;status=open", "/admin/changes?view=active", "/admin/approval-owners",
                 "/admin/users?state=enabled"):
        assert href in page
    assert admin.get("/admin/tickets?type=incident&status=open").status_code == 200
    assert admin.get("/admin/changes?view=active").status_code == 200


def test_it_dashboard_four_kpis_inside_scope(login_dev, admin):
    ali, bilal, hina = login_dev("ali"), login_dev("bilal"), login_dev("hina")
    sd = raise_ticket(ali, title="Scoped dashboard ticket", category="Hardware")       # Service Desk
    agent_post(bilal, sd, action="assign_me")
    other = raise_ticket(ali, title="Not hina's team", category="Hardware")
    number = new_change(hina, action="submit")
    page = bilal.get("/agent").text
    k = cards(page)
    assert list(k) == ["My assigned tickets", "My team queue", "Overdue in my scope", "My pending approvals"]
    assert k["My pending approvals"] >= 1 and sd in page
    assert page.count('#approvals">CHG') <= 6 and number in bilal.get("/agent/approvals").text   # compact list, full list
    hina_page = hina.get("/agent").text
    assert other not in hina_page and sd not in hina_page                       # never another team's tickets
    assert cards(hina_page)["My pending approvals"] == 0


def test_employee_portal_two_actions_three_metrics(login_dev):
    ali = login_dev("ali")
    number = raise_ticket(ali, title="Portal dashboard ticket", category="Other")
    page = ali.get("/portal").text
    k = cards(page)
    assert list(k) == ["Open", "Resolved, awaiting your confirmation", "Closed"]
    assert "Report an incident" in page and "Raise a service request" in page and number in page
    for gone in ("PostgreSQL", "Blob", "Active Directory", "approval", "Administrators"):
        assert gone not in page, gone
    with session_factory()() as s:
        mine = s.scalar(select(func.count()).select_from(Ticket).where(
            Ticket.requester.has(User.username == DEV_NAMES["ali"]), Ticket.status.in_(workflow.OPEN_STATUSES)))
    assert k["Open"] == mine


def test_blob_indicator_uses_the_app_store_and_is_cached(memory_store, monkeypatch):
    from app.services import health_summary

    monkeypatch.setattr(health_summary, "_blob_status", health_summary._real_blob_status)
    health_summary.reset_cache()
    assert health_summary._blob_status()[0] is True
    memory_store.down = True                              # storage goes down: the cached value is kept ...
    assert health_summary._blob_status()[0] is True
    health_summary.reset_cache()                          # ... until the cache expires
    ok, detail = health_summary._blob_status()
    assert ok is False and "not reachable" in detail
    health_summary.reset_cache()
