from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import User, Invoice, Client, InvoiceStatus
from app.schemas import InvoiceIn, InvoiceOut
from app.auth import get_current_user
from app.services import audit
from app.services.revenue_health import days_between

router = APIRouter(prefix="/api/invoices", tags=["invoices"])


def _to_out(inv: Invoice, client_name: str) -> InvoiceOut:
    return InvoiceOut(
        id=inv.id, client_id=inv.client_id, client_name=client_name, proposal_id=inv.proposal_id,
        invoice_number=inv.invoice_number, amount=inv.amount, due_date=inv.due_date,
        days_overdue=days_between(inv.due_date) if inv.status != InvoiceStatus.paid else 0,
        status=inv.status.value if hasattr(inv.status, "value") else inv.status,
        payment_link=inv.payment_link, created_at=inv.created_at,
    )


def _refresh_status(inv: Invoice):
    if inv.status == InvoiceStatus.paid:
        return
    if inv.due_date and inv.due_date < date.today():
        inv.status = InvoiceStatus.overdue
    else:
        inv.status = InvoiceStatus.pending


@router.get("", response_model=list[InvoiceOut])
def list_invoices(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    invoices = db.query(Invoice).filter(Invoice.owner_id == user.id).all()
    for inv in invoices:
        _refresh_status(inv)
    db.commit()
    invoices.sort(key=lambda i: (i.status != InvoiceStatus.overdue, i.due_date or date.max))
    clients = {c.id: c.name for c in db.query(Client).filter(Client.owner_id == user.id).all()}
    return [_to_out(i, clients.get(i.client_id, "")) for i in invoices]


@router.post("", response_model=InvoiceOut)
def create_invoice(data: InvoiceIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == data.client_id, Client.owner_id == user.id).first()
    if not client:
        raise HTTPException(404, "Client not found")
    inv = Invoice(
        owner_id=user.id, client_id=data.client_id, proposal_id=data.proposal_id,
        invoice_number=data.invoice_number, amount=data.amount,
        due_date=data.due_date or date.today(), status=data.status,
    )
    _refresh_status(inv)
    db.add(inv)
    db.commit()
    db.refresh(inv)
    audit.record(db, user.id, "invoice.create", "invoice", inv.id, {"amount": inv.amount})
    return _to_out(inv, client.name)


@router.put("/{invoice_id}", response_model=InvoiceOut)
def update_invoice(invoice_id: str, data: InvoiceIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.owner_id == user.id).first()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(inv, k, v)
    _refresh_status(inv)
    db.commit()
    db.refresh(inv)
    audit.record(db, user.id, "invoice.update", "invoice", inv.id)
    client = db.query(Client).filter(Client.id == inv.client_id).first()
    return _to_out(inv, client.name if client else "")


@router.post("/{invoice_id}/mark-paid", response_model=InvoiceOut)
def mark_paid(invoice_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.owner_id == user.id).first()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    inv.status = InvoiceStatus.paid
    inv.paid_date = date.today()
    db.commit()
    db.refresh(inv)
    audit.record(db, user.id, "invoice.mark_paid", "invoice", inv.id)
    client = db.query(Client).filter(Client.id == inv.client_id).first()
    return _to_out(inv, client.name if client else "")


@router.delete("/{invoice_id}")
def delete_invoice(invoice_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.owner_id == user.id).first()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    db.delete(inv)
    db.commit()
    audit.record(db, user.id, "invoice.delete", "invoice", invoice_id)
    return {"ok": True}
