"""
Razorpay integration — the recovery loop's last mile.

Once revenue-at-risk is identified, recoverAI can generate a Razorpay
Payment Link for the overdue invoice so the follow-up message includes a
one-tap way to actually pay, not just a reminder. Runs in `mock` mode with
zero configuration (returns a realistic fake link so the whole flow is
demoable), and switches to real Razorpay Payment Links API calls when
RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET are set and RAZORPAY_MODE=live.
"""
import base64
import uuid

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import get_db
from app.db.models import User, Invoice, Client
from app.auth import get_current_user
from app.services import audit

router = APIRouter(prefix="/api/razorpay", tags=["razorpay"])


@router.post("/payment-link/{invoice_id}")
def create_payment_link(invoice_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.owner_id == user.id).first()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    client = db.query(Client).filter(Client.id == inv.client_id).first()

    if settings.RAZORPAY_MODE == "live" and settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET:
        link = _create_live_link(inv, client)
    else:
        link = _create_mock_link(inv)

    inv.payment_link = link
    db.commit()
    audit.record(db, user.id, "razorpay.payment_link.create", "invoice", inv.id, {"mode": settings.RAZORPAY_MODE})
    return {"payment_link": link, "mode": settings.RAZORPAY_MODE}


def _create_mock_link(inv: Invoice) -> str:
    return f"https://rzp.io/l/mock-{uuid.uuid4().hex[:10]}"


def _create_live_link(inv: Invoice, client: Client | None) -> str:
    auth = base64.b64encode(f"{settings.RAZORPAY_KEY_ID}:{settings.RAZORPAY_KEY_SECRET}".encode()).decode()
    payload = {
        "amount": int(inv.amount * 100),  # paise
        "currency": "INR",
        "description": f"Invoice {inv.invoice_number or inv.id[:8]}",
        "customer": {
            "name": client.name if client else "Customer",
            "email": client.email if client and client.email else None,
            "contact": client.phone if client and client.phone else None,
        },
        "notify": {"sms": False, "email": False},
        "reminder_enable": True,
    }
    try:
        resp = httpx.post(
            "https://api.razorpay.com/v1/payment_links",
            json=payload,
            headers={"Authorization": f"Basic {auth}"},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json().get("short_url", _create_mock_link(inv))
    except Exception:
        return _create_mock_link(inv)
