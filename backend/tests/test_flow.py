"""
End-to-end tests for the core recovery flow: register -> add client ->
create proposal -> AI follow-up -> revenue health -> invoice -> payment
link -> audit chain integrity.

Run with: pytest -v (from backend/)
"""
import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mktemp(suffix='.db')}"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["AI_KILL_SWITCH"] = "true"  # force mock AI in tests, no network calls

import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@pytest.fixture
def auth():
    email = f"test-{uuid.uuid4().hex[:8]}@recoverai.dev"
    r = client.post("/api/auth/register", json={"email": email, "password": "testpass123", "company_name": "Test Co"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    return email, {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_headers(auth):
    return auth[1]


def test_register_and_login(auth):
    email, headers = auth
    r = client.get("/api/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == email


def test_duplicate_register_rejected():
    client.post("/api/auth/register", json={"email": "dupe@recoverai.dev", "password": "testpass123"})
    r = client.post("/api/auth/register", json={"email": "dupe@recoverai.dev", "password": "testpass123"})
    assert r.status_code == 400


def test_client_proposal_followup_flow(auth_headers):
    r = client.post("/api/clients", json={"name": "Acme Corp", "email": "a@acme.com"}, headers=auth_headers)
    assert r.status_code == 200
    client_id = r.json()["id"]

    r = client.post("/api/proposals", json={
        "client_id": client_id, "title": "Website Revamp", "value": 100000,
        "last_contact_date": "2026-06-01",
    }, headers=auth_headers)
    assert r.status_code == 200
    proposal = r.json()
    assert proposal["status"] in ("active", "cold", "dead")

    r = client.post(f"/api/ai/followup/{proposal['id']}", headers=auth_headers)
    assert r.status_code == 200
    followup = r.json()
    assert followup["is_mock"] is True
    assert "Acme" in followup["whatsapp_draft"] or "Corp" in followup["whatsapp_draft"]
    assert len(followup["email_draft"]) > 0

    r = client.get(f"/api/ai/followup/{proposal['id']}/history", headers=auth_headers)
    assert len(r.json()) == 1


def test_dashboard_and_revenue_health(auth_headers):
    r = client.get("/api/dashboard", headers=auth_headers)
    assert r.status_code == 200
    assert "revenue_at_risk" in r.json()

    r = client.get("/api/dashboard/revenue-health", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert 0 <= body["score"] <= 100


def test_invoice_and_payment_link(auth_headers):
    r = client.post("/api/clients", json={"name": "Beta LLC"}, headers=auth_headers)
    client_id = r.json()["id"]

    r = client.post("/api/invoices", json={
        "client_id": client_id, "amount": 50000, "due_date": "2020-01-01",  # deliberately overdue
    }, headers=auth_headers)
    assert r.status_code == 200
    invoice = r.json()
    assert invoice["status"] == "overdue"

    r = client.post(f"/api/razorpay/payment-link/{invoice['id']}", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["payment_link"].startswith("https://rzp.io/l/mock-")

    r = client.post(f"/api/invoices/{invoice['id']}/mark-paid", headers=auth_headers)
    assert r.json()["status"] == "paid"


def test_audit_chain_stays_valid(auth_headers):
    r = client.get("/api/account/audit/verify", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["valid"] is True


def test_unauthenticated_requests_rejected():
    r = client.get("/api/dashboard")
    assert r.status_code == 401
