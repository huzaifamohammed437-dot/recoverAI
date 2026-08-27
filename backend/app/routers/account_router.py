from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import User, Client, Proposal, Invoice, FollowUp, AuditLog
from app.auth import get_current_user
from app.services import audit

router = APIRouter(prefix="/api/account", tags=["account"])


@router.get("/export")
def export_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """One-click export of every record tied to this account — the kind of
    thing India's DPDP Act, 2023 (data-principal access rights) expects a
    product to offer on request."""
    clients = db.query(Client).filter(Client.owner_id == user.id).all()
    proposals = db.query(Proposal).filter(Proposal.owner_id == user.id).all()
    invoices = db.query(Invoice).filter(Invoice.owner_id == user.id).all()
    followups = db.query(FollowUp).filter(FollowUp.owner_id == user.id).all()

    def row(o, fields):
        return {f: str(getattr(o, f)) for f in fields}

    payload = {
        "user": {"id": user.id, "email": user.email, "company_name": user.company_name},
        "clients": [row(c, ["id", "name", "contact_name", "email", "phone", "notes", "created_at"]) for c in clients],
        "proposals": [row(p, ["id", "client_id", "title", "value", "stage", "status", "sent_date", "last_contact_date", "notes"]) for p in proposals],
        "invoices": [row(i, ["id", "client_id", "invoice_number", "amount", "due_date", "status"]) for i in invoices],
        "followups": [row(f, ["id", "proposal_id", "whatsapp_draft", "email_subject", "email_draft", "created_at"]) for f in followups],
    }
    audit.record(db, user.id, "account.export", "user", user.id)
    return payload


@router.delete("")
def delete_account(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Cascade-deletes the account and writes one final signed audit entry
    before the user row itself is removed."""
    audit.record(db, user.id, "account.delete", "user", user.id, {"email": user.email})
    db.delete(user)  # cascades to clients/proposals/invoices via relationship config
    db.commit()
    return {"ok": True}


@router.get("/audit/verify")
def verify_audit_chain(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return audit.verify_chain(db)


@router.get("/audit/recent")
def recent_audit(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.owner_id == user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(25)
        .all()
    )
    return [{"action": r.action, "entity_type": r.entity_type, "created_at": r.created_at, "hash": r.hash[:12]} for r in rows]
