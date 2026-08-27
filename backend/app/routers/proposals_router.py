from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import User, Proposal, Client
from app.schemas import ProposalIn, ProposalOut
from app.auth import get_current_user
from app.services import audit
from app.services.revenue_health import classify_proposal_status, close_likelihood, days_between

router = APIRouter(prefix="/api/proposals", tags=["proposals"])


def _to_out(p: Proposal, client_name: str) -> ProposalOut:
    return ProposalOut(
        id=p.id, client_id=p.client_id, client_name=client_name, title=p.title,
        value=p.value, stage=p.stage.value if hasattr(p.stage, "value") else p.stage,
        status=p.status.value if hasattr(p.status, "value") else p.status,
        sent_date=p.sent_date, last_contact_date=p.last_contact_date,
        days_silent=days_between(p.last_contact_date), close_likelihood=p.close_likelihood,
        notes=p.notes, created_at=p.created_at,
    )


def _refresh_status(p: Proposal):
    p.status = classify_proposal_status(p.last_contact_date)
    p.close_likelihood = close_likelihood(p.status, p.stage.value if hasattr(p.stage, "value") else p.stage)


@router.get("", response_model=list[ProposalOut])
def list_proposals(status_filter: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Proposal).filter(Proposal.owner_id == user.id)
    proposals = q.all()
    for p in proposals:
        _refresh_status(p)
    db.commit()
    if status_filter:
        proposals = [p for p in proposals if p.status.value == status_filter]
    proposals.sort(key=lambda p: days_between(p.last_contact_date), reverse=True)
    clients = {c.id: c.name for c in db.query(Client).filter(Client.owner_id == user.id).all()}
    return [_to_out(p, clients.get(p.client_id, "")) for p in proposals]


@router.post("", response_model=ProposalOut)
def create_proposal(data: ProposalIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == data.client_id, Client.owner_id == user.id).first()
    if not client:
        raise HTTPException(404, "Client not found")

    p = Proposal(
        owner_id=user.id, client_id=data.client_id, title=data.title, value=data.value,
        stage=data.stage, sent_date=data.sent_date or date.today(),
        last_contact_date=data.last_contact_date or date.today(), notes=data.notes,
    )
    _refresh_status(p)
    db.add(p)
    db.commit()
    db.refresh(p)
    audit.record(db, user.id, "proposal.create", "proposal", p.id, {"title": p.title, "value": p.value})
    return _to_out(p, client.name)


@router.get("/{proposal_id}", response_model=ProposalOut)
def get_proposal(proposal_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Proposal).filter(Proposal.id == proposal_id, Proposal.owner_id == user.id).first()
    if not p:
        raise HTTPException(404, "Proposal not found")
    _refresh_status(p)
    db.commit()
    client = db.query(Client).filter(Client.id == p.client_id).first()
    return _to_out(p, client.name if client else "")


@router.put("/{proposal_id}", response_model=ProposalOut)
def update_proposal(proposal_id: str, data: ProposalIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Proposal).filter(Proposal.id == proposal_id, Proposal.owner_id == user.id).first()
    if not p:
        raise HTTPException(404, "Proposal not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    _refresh_status(p)
    db.commit()
    db.refresh(p)
    audit.record(db, user.id, "proposal.update", "proposal", p.id)
    client = db.query(Client).filter(Client.id == p.client_id).first()
    return _to_out(p, client.name if client else "")


@router.post("/{proposal_id}/touch", response_model=ProposalOut)
def touch_proposal(proposal_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Marks a proposal as contacted today (used after sending a follow-up)."""
    p = db.query(Proposal).filter(Proposal.id == proposal_id, Proposal.owner_id == user.id).first()
    if not p:
        raise HTTPException(404, "Proposal not found")
    p.last_contact_date = date.today()
    _refresh_status(p)
    db.commit()
    db.refresh(p)
    audit.record(db, user.id, "proposal.touch", "proposal", p.id)
    client = db.query(Client).filter(Client.id == p.client_id).first()
    return _to_out(p, client.name if client else "")


@router.delete("/{proposal_id}")
def delete_proposal(proposal_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Proposal).filter(Proposal.id == proposal_id, Proposal.owner_id == user.id).first()
    if not p:
        raise HTTPException(404, "Proposal not found")
    db.delete(p)
    db.commit()
    audit.record(db, user.id, "proposal.delete", "proposal", proposal_id)
    return {"ok": True}
