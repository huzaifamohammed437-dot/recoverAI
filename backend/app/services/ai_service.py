"""
AI service layer for recoverAI.

Design goals (borrowed deliberately from the reference architecture, and
worth keeping even in a hackathon build):
  1. Provider-abstracted — swap ANTHROPIC_API_KEY out, or unset it entirely,
     and the product still works via a deterministic mock generator.
  2. PII-light prompts — we never send raw email/phone into the prompt;
     only the fields the model actually needs to write a good follow-up.
  3. Every generation is stamped with model name, prompt version, latency,
     and a self-reported confidence — shown in the UI so nothing pretends
     to be more certain than it is.
  4. A kill switch (AI_KILL_SWITCH=true) disables every LLM call instantly
     for cost-runaway / incident response, without a redeploy.
"""
import json
import re
import time
from dataclasses import dataclass

from app.config import settings

PROMPT_VERSION = "followup-v1"
MORNING_BRIEF_PROMPT_VERSION = "brief-v1"


@dataclass
class FollowUpResult:
    whatsapp_draft: str
    email_subject: str
    email_draft: str
    model_name: str
    prompt_version: str
    latency_ms: int
    confidence: float
    is_mock: bool


def _redact(text: str) -> str:
    """Strip emails/phones before anything is logged or echoed back outside
    the immediate request/response cycle."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[email]", text)
    text = re.sub(r"(\+?\d[\d\-\s]{7,}\d)", "[phone]", text)
    return text


def _client():
    if not settings.ANTHROPIC_API_KEY:
        return None
    try:
        import anthropic  # local import: optional dependency
    except ImportError:
        return None
    return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


def _mock_followup(client_name: str, title: str, value: float, days_silent: int, stage: str) -> FollowUpResult:
    urgency = "a quick nudge" if days_silent < 8 else (
        "a check-in before this goes cold" if days_silent < 22 else "one last check before I close this out"
    )
    whatsapp = (
        f"Hi {client_name.split()[0] if client_name else 'there'}, following up on "
        f"\"{title}\" (₹{value:,.0f}) — wanted to send {urgency}. "
        f"Happy to hop on a quick call this week if useful. Let me know!"
    )
    subject = f"Following up: {title}"
    email = (
        f"Hi {client_name},\n\n"
        f"I wanted to check in on \"{title}\" — it's been {days_silent} day(s) since we "
        f"last connected. The proposal is still valid at ₹{value:,.0f}, and I'd love to "
        f"help you move it forward whenever you're ready.\n\n"
        f"Would a short call this week work? Happy to answer any open questions.\n\n"
        f"Best,\nYour team"
    )
    confidence = max(0.3, 0.85 - (days_silent / 100))
    return FollowUpResult(
        whatsapp_draft=whatsapp,
        email_subject=subject,
        email_draft=email,
        model_name="mock-generator",
        prompt_version=PROMPT_VERSION,
        latency_ms=5,
        confidence=round(confidence, 2),
        is_mock=True,
    )


def generate_followup(
    client_name: str, title: str, value: float, days_silent: int, stage: str, notes: str = ""
) -> FollowUpResult:
    if settings.AI_KILL_SWITCH:
        return _mock_followup(client_name, title, value, days_silent, stage)

    client = _client()
    if client is None:
        return _mock_followup(client_name, title, value, days_silent, stage)

    system_prompt = (
        "You are a revenue-recovery assistant for an Indian B2B service business. "
        "Given a stalled proposal, write two short follow-up drafts: one casual "
        "WhatsApp message, one slightly more formal email. Be warm, brief, and "
        "never pushy or guilt-tripping. Respond ONLY with strict JSON: "
        '{"whatsapp": "...", "email_subject": "...", "email_body": "...", '
        '"confidence": 0.0-1.0}. No markdown fences, no preamble.'
    )
    user_prompt = json.dumps({
        "client_name": _redact(client_name),
        "proposal_title": title,
        "value_inr": value,
        "days_since_last_contact": days_silent,
        "stage": stage,
        "notes": _redact(notes)[:400],
    })

    start = time.time()
    try:
        resp = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=500,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        latency_ms = int((time.time() - start) * 1000)
        raw = "".join(
            block.text for block in resp.content if getattr(block, "type", "") == "text"
        )
        raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(raw)
        return FollowUpResult(
            whatsapp_draft=data.get("whatsapp", ""),
            email_subject=data.get("email_subject", f"Following up: {title}"),
            email_draft=data.get("email_body", ""),
            model_name=settings.ANTHROPIC_MODEL,
            prompt_version=PROMPT_VERSION,
            latency_ms=latency_ms,
            confidence=float(data.get("confidence", 0.7)),
            is_mock=False,
        )
    except Exception:
        # Any provider/network/parsing failure degrades gracefully to mock
        # rather than 500ing the whole request — revenue recovery shouldn't
        # go down because a single LLM call hiccuped.
        return _mock_followup(client_name, title, value, days_silent, stage)


def generate_morning_brief(stats: dict) -> str:
    if settings.AI_KILL_SWITCH:
        return _mock_brief(stats)
    client = _client()
    if client is None:
        return _mock_brief(stats)

    system_prompt = (
        "You are a concise revenue-recovery co-pilot. Given today's pipeline "
        "stats for a small B2B service business, write a 2-3 sentence morning "
        "brief: what's at risk, what's worth doing first, one encouraging note. "
        "Plain text only, no markdown, no greeting."
    )
    try:
        resp = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=200,
            system=system_prompt,
            messages=[{"role": "user", "content": json.dumps(stats)}],
        )
        return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
    except Exception:
        return _mock_brief(stats)


def _mock_brief(stats: dict) -> str:
    at_risk = stats.get("revenue_at_risk", 0)
    overdue = stats.get("overdue_invoices_count", 0)
    dead_soon = stats.get("cold_count", 0)
    return (
        f"₹{at_risk:,.0f} is currently sitting at risk across your pipeline, with "
        f"{overdue} invoice(s) overdue and {dead_soon} proposal(s) going cold. "
        f"Start with the highest-value overdue invoice — a short nudge today "
        f"usually beats a long email next week. You've got this."
    )
