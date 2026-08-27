"""
Revenue Health scoring.

Produces a single 0-100 score plus a ranked "do these today" action list.
Deliberately rule-based (not an LLM call) — it must be fast, deterministic,
and explainable, since it's the number a founder checks every morning.
"""
from datetime import date
from dataclasses import dataclass

from app.db.models import Proposal, Invoice, ProposalStatus, InvoiceStatus


@dataclass
class Action:
    entity_type: str
    entity_id: str
    title: str
    reason: str
    estimated_recovery: float
    minutes_to_close: int
    priority: int


def days_between(d: date | None, today: date | None = None) -> int:
    if d is None:
        return 0
    today = today or date.today()
    return max(0, (today - d).days)


def classify_proposal_status(last_contact: date | None) -> ProposalStatus:
    d = days_between(last_contact)
    if d <= 7:
        return ProposalStatus.active
    if d <= 21:
        return ProposalStatus.cold
    return ProposalStatus.dead


def close_likelihood(status: ProposalStatus, stage: str) -> float:
    base = {"active": 0.65, "cold": 0.35, "dead": 0.1}[status.value]
    stage_boost = {"negotiation": 0.15, "sent": 0.0, "draft": -0.1, "won": 0.0, "lost": -0.5}
    return round(max(0.02, min(0.95, base + stage_boost.get(stage, 0))), 2)


def compute_score(proposals: list[Proposal], invoices: list[Invoice]) -> tuple[int, str]:
    if not proposals and not invoices:
        return 100, "Excellent"

    total_pipeline = sum(p.value for p in proposals if p.stage not in ("won", "lost"))
    dead_value = sum(p.value for p in proposals if p.status == ProposalStatus.dead)
    cold_value = sum(p.value for p in proposals if p.status == ProposalStatus.cold)

    overdue = [i for i in invoices if i.status == InvoiceStatus.overdue]
    overdue_amount = sum(i.amount for i in overdue)
    total_invoiced = sum(i.amount for i in invoices) or 1

    risk_ratio = (dead_value * 1.0 + cold_value * 0.5) / (total_pipeline or 1)
    overdue_ratio = overdue_amount / total_invoiced

    penalty = (risk_ratio * 55) + (overdue_ratio * 45)
    score = max(0, min(100, round(100 - penalty)))

    if score >= 85:
        label = "Excellent"
    elif score >= 65:
        label = "Healthy"
    elif score >= 40:
        label = "Needs attention"
    else:
        label = "At risk"
    return score, label


def rank_actions(proposals: list[Proposal], invoices: list[Invoice], clients_by_id: dict) -> list[Action]:
    actions: list[Action] = []

    for p in proposals:
        if p.stage in ("won", "lost"):
            continue
        d = days_between(p.last_contact_date)
        if d < 5:
            continue
        client_name = clients_by_id.get(p.client_id, "Client")
        urgency = 1 if p.status == ProposalStatus.dead else (2 if p.status == ProposalStatus.cold else 3)
        actions.append(Action(
            entity_type="proposal",
            entity_id=p.id,
            title=f"Follow up with {client_name} on \"{p.title}\"",
            reason=f"Silent for {d} days, worth ₹{p.value:,.0f}, currently {p.status.value}.",
            estimated_recovery=round(p.value * close_likelihood(p.status, p.stage), 2),
            minutes_to_close=3,
            priority=urgency * 1000 + int(p.value),
        ))

    today = date.today()
    for i in invoices:
        if i.status != InvoiceStatus.overdue:
            continue
        d = days_between(i.due_date, today)
        client_name = clients_by_id.get(i.client_id, "Client")
        actions.append(Action(
            entity_type="invoice",
            entity_id=i.id,
            title=f"Chase overdue invoice for {client_name}",
            reason=f"{d} days overdue, ₹{i.amount:,.0f} outstanding.",
            estimated_recovery=round(i.amount * (0.9 if d < 30 else 0.6), 2),
            minutes_to_close=2,
            priority=1500 + int(i.amount),
        ))

    actions.sort(key=lambda a: -a.priority)
    return actions[:5]
