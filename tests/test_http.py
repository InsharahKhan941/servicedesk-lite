"""Health endpoints, error pages, request IDs, security headers, CSRF and dependency failures."""
import pytest
from fastapi import Depends, Request
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from app.main import app
from app.security.csrf import csrf_token, verify_csrf

pytestmark = pytest.mark.needs_db


@app.get("/_test/boom")
def _boom():
    raise RuntimeError("secret internal detail")


@app.get("/_test/db-down")
def _db_down():
    raise OperationalError("SELECT 1", {}, Exception("connection refused"))


@app.get("/_test/token")
def _token(request: Request):
    return {"token": csrf_token(request)}


@app.post("/_test/form", dependencies=[Depends(verify_csrf)])
def _form():
    return {"ok": True}


def test_liveness_and_readiness(client):
    assert client.get("/health/live").json() == {"status": "alive"}
    assert client.get("/health").json() == {"status": "alive"}
    r = client.get("/health/ready")
    assert r.status_code == 200 and r.json() == {"status": "ready"}


def test_readiness_reports_503_without_details_when_database_down(client, monkeypatch):
    from app.routers import health

    dead = create_engine("postgresql+psycopg://x:y@127.0.0.1:1/none", connect_args={"connect_timeout": 1})
    health.reset_cache()
    monkeypatch.setattr(health, "_probe_engine", lambda: dead)
    r = client.get("/health/ready")
    assert r.status_code == 503 and r.json() == {"status": "not_ready"}
    assert client.get("/health/live").status_code == 200
    health.reset_cache()


def test_not_found_page_is_friendly(client):
    r = client.get("/does-not-exist")
    assert r.status_code == 404 and "Not found" in r.text and "Traceback" not in r.text
    assert r.headers["x-request-id"] in r.text


def test_unexpected_error_hides_internals(client):
    r = client.get("/_test/boom")
    assert r.status_code == 500
    assert "secret internal detail" not in r.text and "Traceback" not in r.text and "RuntimeError" not in r.text


def test_database_outage_gives_503_page(client):
    r = client.get("/_test/db-down")
    assert r.status_code == 503 and "temporarily unavailable" in r.text


def test_request_id_propagation(client):
    assert client.get("/health/live", headers={"X-Request-ID": "trace-abc-12345"}).headers["x-request-id"] == "trace-abc-12345"
    replaced = client.get("/health/live", headers={"X-Request-ID": "<script>bad</script>"}).headers["x-request-id"]
    assert replaced != "<script>bad</script>" and len(replaced) == 32


def test_security_headers(client):
    h = client.get("/health/live").headers
    assert h["x-frame-options"] == "DENY" and h["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in h["content-security-policy"]


def test_csrf_required_on_posts(client):
    assert client.post("/_test/form", data={"x": "1"}).status_code == 403
    assert client.post("/_test/form", data={"x": "1", "csrf_token": "forged"}).status_code == 403
    token = client.get("/_test/token").json()["token"]
    assert client.post("/_test/form", data={"x": "1", "csrf_token": token}).json() == {"ok": True}
    assert client.post("/_test/form", headers={"X-CSRF-Token": token}).json() == {"ok": True}
