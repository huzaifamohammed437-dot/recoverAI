import enum
import uuid
from datetime import datetime, date

from sqlalchemy import (
    Column, String, Float, Integer, DateTime, Date, ForeignKey, Text,
    Boolean, Enum as SAEnum,
)
from sqlalchemy.orm import relationship

from app.db.session import Base


def gen_id() -> str:
    return uuid.uuid4().hex


class ProposalStage(str, enum.Enum):
    draft = "draft"
    sent = "sent"
    negotiation = "negotiation"
    won = "won"
    lost = "lost"


class ProposalStatus(str, enum.Enum):
    active = "active"   # <= 7 days silent
    cold = "cold"        # 8-21 days silent
    dead = "dead"         # 22+ days silent


class InvoiceStatus(str, enum.Enum):
    pending = "pending"
    paid = "paid"
    overdue = "overdue"


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_id)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    company_name = Column(String, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    token_version = Column(Integer, default=0)  # bump to revoke all JWTs

    clients = relationship("Client", back_populates="owner", cascade="all, delete-orphan")
    proposals = relationship("Proposal", back_populates="owner", cascade="all, delete-orphan")
    invoices = relationship("Invoice", back_populates="owner", cascade="all, delete-orphan")


class Client(Base):
    __tablename__ = "clients"

    id = Column(String, primary_key=True, default=gen_id)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    contact_name = Column(String, default="")
    email = Column(String, default="")
    phone = Column(String, default="")
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="clients")
    proposals = relationship("Proposal", back_populates="client", cascade="all, delete-orphan")
    invoices = relationship("Invoice", back_populates="client", cascade="all, delete-orphan")


class Proposal(Base):
    __tablename__ = "proposals"

    id = Column(String, primary_key=True, default=gen_id)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    client_id = Column(String, ForeignKey("clients.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    value = Column(Float, default=0)
    stage = Column(SAEnum(ProposalStage), default=ProposalStage.sent)
    status = Column(SAEnum(ProposalStatus), default=ProposalStatus.active)
    sent_date = Column(Date, default=date.today)
    last_contact_date = Column(Date, default=date.today)
    notes = Column(Text, default="")
    close_likelihood = Column(Float, default=0.5)  # 0-1, heuristic
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="proposals")
    client = relationship("Client", back_populates="proposals")
    followups = relationship("FollowUp", back_populates="proposal", cascade="all, delete-orphan")


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(String, primary_key=True, default=gen_id)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    client_id = Column(String, ForeignKey("clients.id"), nullable=False, index=True)
    proposal_id = Column(String, ForeignKey("proposals.id"), nullable=True)
    invoice_number = Column(String, default="")
    amount = Column(Float, default=0)
    due_date = Column(Date, default=date.today)
    status = Column(SAEnum(InvoiceStatus), default=InvoiceStatus.pending)
    paid_date = Column(Date, nullable=True)
    payment_link = Column(String, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="invoices")
    client = relationship("Client", back_populates="invoices")


class FollowUp(Base):
    __tablename__ = "followups"

    id = Column(String, primary_key=True, default=gen_id)
    proposal_id = Column(String, ForeignKey("proposals.id"), nullable=False, index=True)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    whatsapp_draft = Column(Text, default="")
    email_subject = Column(String, default="")
    email_draft = Column(Text, default="")
    model_name = Column(String, default="")
    prompt_version = Column(String, default="")
    latency_ms = Column(Integer, default=0)
    confidence = Column(Float, default=0.0)
    is_mock = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    proposal = relationship("Proposal", back_populates="followups")


class AuditLog(Base):
    """Append-only, hash-chained audit trail. Each row's `hash` is
    sha256(prev_hash + payload), so any historical tamper breaks the chain
    from that point forward — verifiable with `services.audit.verify_chain`.
    """
    __tablename__ = "audit_log"

    id = Column(String, primary_key=True, default=gen_id)
    owner_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String, nullable=False)
    entity_type = Column(String, default="")
    entity_id = Column(String, default="")
    payload = Column(Text, default="")
    prev_hash = Column(String, default="")
    hash = Column(String, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
