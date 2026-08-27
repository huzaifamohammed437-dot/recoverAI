from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import User, Proposal, Client, FollowUp
from app.schemas import FollowUpOut
from app.auth import get_current_user
from app.services import audit
from app.services.ai_service import generate_followup
from app.services.revenue_health import days_between

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/followup/{proposal_id}", response_model=FollowUpOut)
def create_followup(proposal_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Proposal).filter(Proposal.id == proposal_id, Proposal.owner_id == user.id).first()
    if not p:
        raise HTTPException(404, "Proposal not found")
    client = db.query(Client).filter(Client.id == p.client_id).first()

    result = generate_followup(
        client_name=client.name if client else "there",
        title=p.title,
        value=p.value,
        days_silent=days_between(p.last_contact_date),
        stage=p.stage.value if hasattr(p.stage, "value") else p.stage,
        notes=p.notes,
    )

    fu = FollowUp(
        proposal_id=p.id, owner_id=user.id,
        whatsapp_draft=result.whatsapp_draft, email_subject=result.email_subject,
        email_draft=result.email_draft, model_name=result.model_name,
        prompt_version=result.prompt_version, latency_ms=result.latency_ms,
        confidence=result.confidence, is_mock=result.is_mock,
    )
    db.add(fu)
    db.commit()
    db.refresh(fu)

    audit.record(db, user.id, "ai.followup.generate", "proposal", p.id, {
        "model": result.model_name, "is_mock": result.is_mock, "latency_ms": result.latency_ms,
    })
    return fu


@router.get("/followup/{proposal_id}/history", response_model=list[FollowUpOut])
def followup_history(proposal_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(FollowUp)
        .filter(FollowUp.proposal_id == proposal_id, FollowUp.owner_id == user.id)
        .order_by(FollowUp.created_at.desc())
        .all()
    )
