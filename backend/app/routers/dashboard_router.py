from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import User, Proposal, Invoice, Client, ProposalStatus, InvoiceStatus
from app.schemas import DashboardOut, RevenueHealthOut, RevenueHealthAction
from app.auth import get_current_user
from app.services.ai_service import generate_morning_brief
from app.services import revenue_health as rh

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _load(db: Session, user_id: str):
    proposals = db.query(Proposal).filter(Proposal.owner_id == user_id).all()
    invoices = db.query(Invoice).filter(Invoice.owner_id == user_id).all()
    for p in proposals:
        p.status = rh.classify_proposal_status(p.last_contact_date)
    for inv in invoices:
        if inv.status != InvoiceStatus.paid and inv.due_date and inv.due_date < date.today():
            inv.status = InvoiceStatus.overdue
    db.commit()
    return proposals, invoices


@router.get("", response_model=DashboardOut)
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    proposals, invoices = _load(db, user.id)

    total_pipeline = sum(p.value for p in proposals if p.stage not in ("won", "lost"))
    overdue = [i for i in invoices if i.status == InvoiceStatus.overdue]
    overdue_amount = sum(i.amount for i in overdue)

    dead_value = sum(p.value for p in proposals if p.status == ProposalStatus.dead)
    cold_value = sum(p.value for p in proposals if p.status == ProposalStatus.cold)
    revenue_at_risk = dead_value + cold_value + overdue_amount

    estimated_recoverable = sum(
        p.value * rh.close_likelihood(p.status, p.stage.value if hasattr(p.stage, "value") else p.stage)
        for p in proposals if p.stage not in ("won", "lost")
    ) + overdue_amount * 0.75

    week_ago = date.today() - timedelta(days=7)
    protected_this_week = sum(
        i.amount for i in invoices if i.status == InvoiceStatus.paid and i.paid_date and i.paid_date >= week_ago
    )

    active_count = sum(1 for p in proposals if p.status == ProposalStatus.active)
    cold_count = sum(1 for p in proposals if p.status == ProposalStatus.cold)
    dead_count = sum(1 for p in proposals if p.status == ProposalStatus.dead)

    stats = {
        "revenue_at_risk": revenue_at_risk, "overdue_invoices_count": len(overdue),
        "cold_count": cold_count, "dead_count": dead_count, "total_pipeline": total_pipeline,
    }
    brief = generate_morning_brief(stats)

    return DashboardOut(
        total_pipeline=round(total_pipeline, 2),
        overdue_invoices_count=len(overdue),
        overdue_invoices_amount=round(overdue_amount, 2),
        revenue_at_risk=round(revenue_at_risk, 2),
        estimated_recoverable=round(estimated_recoverable, 2),
        protected_this_week=round(protected_this_week, 2),
        active_count=active_count, cold_count=cold_count, dead_count=dead_count,
        morning_brief=brief,
    )


@router.get("/revenue-health", response_model=RevenueHealthOut)
def revenue_health(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    proposals, invoices = _load(db, user.id)
    clients = {c.id: c.name for c in db.query(Client).filter(Client.owner_id == user.id).all()}

    score, label = rh.compute_score(proposals, invoices)
    ranked = rh.rank_actions(proposals, invoices, clients)

    return RevenueHealthOut(
        score=score, label=label,
        actions=[RevenueHealthAction(
            entity_type=a.entity_type, entity_id=a.entity_id, title=a.title, reason=a.reason,
            estimated_recovery=a.estimated_recovery, minutes_to_close=a.minutes_to_close, priority=a.priority,
        ) for a in ranked],
        generated_at=date.today(),
    )


@router.get("/impact")
def impact(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.db.models import FollowUp
    proposals, invoices = _load(db, user.id)
    followups = db.query(FollowUp).filter(FollowUp.owner_id == user.id).all()

    revenue_protected = sum(i.amount for i in invoices if i.status == InvoiceStatus.paid)
    by_state = {"active": 0, "cold": 0, "dead": 0}
    for p in proposals:
        by_state[p.status.value] += 1

    top_at_risk = sorted(
        [p for p in proposals if p.stage not in ("won", "lost")],
        key=lambda p: rh.days_between(p.last_contact_date), reverse=True,
    )[:5]
    clients = {c.id: c.name for c in db.query(Client).filter(Client.owner_id == user.id).all()}

    return {
        "followups_generated": len(followups),
        "hours_saved": round(len(followups) * 0.25, 1),
        "revenue_protected": round(revenue_protected, 2),
        "response_rate": round(
            (sum(1 for p in proposals if p.status == ProposalStatus.active) / len(proposals) * 100) if proposals else 0, 1
        ),
        "by_state": by_state,
        "top_at_risk": [
            {"id": p.id, "title": p.title, "client_name": clients.get(p.client_id, ""),
             "value": p.value, "days_silent": rh.days_between(p.last_contact_date)}
            for p in top_at_risk
        ],
    }
