from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    company_name: str = ""


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserOut(BaseModel):
    id: str
    email: str
    company_name: str

    class Config:
        from_attributes = True


# ---------- Client ----------
class ClientIn(BaseModel):
    name: str
    contact_name: str = ""
    email: str = ""
    phone: str = ""
    notes: str = ""


class ClientOut(ClientIn):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Proposal ----------
class ProposalIn(BaseModel):
    client_id: str
    title: str
    value: float = 0
    stage: str = "sent"
    sent_date: Optional[date] = None
    last_contact_date: Optional[date] = None
    notes: str = ""


class ProposalOut(BaseModel):
    id: str
    client_id: str
    client_name: Optional[str] = None
    title: str
    value: float
    stage: str
    status: str
    sent_date: Optional[date]
    last_contact_date: Optional[date]
    days_silent: int
    close_likelihood: float
    notes: str
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Invoice ----------
class InvoiceIn(BaseModel):
    client_id: str
    proposal_id: Optional[str] = None
    invoice_number: str = ""
    amount: float = 0
    due_date: Optional[date] = None
    status: str = "pending"


class InvoiceOut(BaseModel):
    id: str
    client_id: str
    client_name: Optional[str] = None
    proposal_id: Optional[str]
    invoice_number: str
    amount: float
    due_date: Optional[date]
    days_overdue: int
    status: str
    payment_link: str
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- AI Follow-up ----------
class FollowUpOut(BaseModel):
    id: str
    proposal_id: str
    whatsapp_draft: str
    email_subject: str
    email_draft: str
    model_name: str
    prompt_version: str
    latency_ms: int
    confidence: float
    is_mock: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Dashboard ----------
class DashboardOut(BaseModel):
    total_pipeline: float
    overdue_invoices_count: int
    overdue_invoices_amount: float
    revenue_at_risk: float
    estimated_recoverable: float
    protected_this_week: float
    active_count: int
    cold_count: int
    dead_count: int
    morning_brief: str


class RevenueHealthAction(BaseModel):
    entity_type: str  # "proposal" | "invoice"
    entity_id: str
    title: str
    reason: str
    estimated_recovery: float
    minutes_to_close: int
    priority: int


class RevenueHealthOut(BaseModel):
    score: int
    label: str
    actions: List[RevenueHealthAction]
    generated_at: datetime


# ---------- Upload / Column mapping ----------
class MappingSuggestion(BaseModel):
    target_field: str
    source_column: Optional[str]
    confidence: float


class UploadPreviewOut(BaseModel):
    upload_id: str
    row_count: int
    columns: List[str]
    suggested_mapping: List[MappingSuggestion]
    sample_rows: List[dict]
    detected_pipeline_value: float
    detected_silent_deals: int


class CommitUploadIn(BaseModel):
    upload_id: str
    mapping: dict  # target_field -> source_column
    entity: str  # "clients" | "proposals" | "invoices"
