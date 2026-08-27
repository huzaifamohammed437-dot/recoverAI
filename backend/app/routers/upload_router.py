import uuid
from datetime import date, datetime

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import User, Client, Proposal, Invoice
from app.schemas import UploadPreviewOut, CommitUploadIn
from app.auth import get_current_user
from app.services import audit
from app.services.import_service import parse_upload, suggest_mapping, detect_pipeline_stats

router = APIRouter(prefix="/api/upload", tags=["upload"])

# In-process cache of parsed uploads between /preview and /commit, keyed by
# a random upload_id. Fine for a single-instance hackathon deployment;
# swap for Redis/S3 if this ever needs to run behind multiple workers.
_UPLOAD_CACHE: dict[str, dict] = {}


@router.post("/preview", response_model=UploadPreviewOut)
async def preview_upload(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    content = await file.read()
    try:
        df = parse_upload(file.filename, content)
    except Exception as e:
        raise HTTPException(400, f"Could not parse file: {e}")

    df = df.dropna(how="all")
    columns = [str(c) for c in df.columns]
    mapping = suggest_mapping(columns)
    stats = detect_pipeline_stats(df, mapping)

    sample = df.head(5).fillna("").astype(str).to_dict(orient="records")

    upload_id = uuid.uuid4().hex
    _UPLOAD_CACHE[upload_id] = {
        "owner_id": user.id,
        "rows": df.fillna("").astype(str).to_dict(orient="records"),
    }

    return UploadPreviewOut(
        upload_id=upload_id, row_count=len(df), columns=columns, suggested_mapping=mapping,
        sample_rows=sample, **stats,
    )


def _parse_date(val):
    if not val or (isinstance(val, float) and pd.isna(val)):
        return date.today()
    try:
        return pd.to_datetime(val).date()
    except Exception:
        return date.today()


def _parse_amount(val):
    try:
        return float(str(val).replace("₹", "").replace("$", "").replace(",", "").strip() or 0)
    except Exception:
        return 0.0


@router.post("/commit")
def commit_upload(data: CommitUploadIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Commits mapped rows as clients + proposals (+ invoices if invoice
    fields were mapped). Idempotent-ish: matches clients by name."""
    cached = _UPLOAD_CACHE.get(data.upload_id)
    if not cached or cached["owner_id"] != user.id:
        raise HTTPException(400, "This upload has expired — please re-upload the file.")
    rows = cached["rows"]

    created = {"clients": 0, "proposals": 0, "invoices": 0}
    m = data.mapping  # target_field -> source_column

    existing_clients = {c.name.strip().lower(): c for c in db.query(Client).filter(Client.owner_id == user.id).all()}

    for row in rows:
        client_name = str(row.get(m.get("client_name", ""), "")).strip()
        if not client_name or client_name.lower() == "nan":
            continue

        client = existing_clients.get(client_name.lower())
        if not client:
            client = Client(
                owner_id=user.id, name=client_name,
                contact_name=str(row.get(m.get("contact_name", ""), "") or ""),
                email=str(row.get(m.get("email", ""), "") or ""),
                phone=str(row.get(m.get("phone", ""), "") or ""),
            )
            db.add(client)
            db.flush()
            existing_clients[client_name.lower()] = client
            created["clients"] += 1

        if data.entity in ("proposals", "clients"):
            title = str(row.get(m.get("proposal_title", ""), "") or f"{client_name} deal")
            value = _parse_amount(row.get(m.get("value", ""), 0))
            if title and title.lower() != "nan":
                proposal = Proposal(
                    owner_id=user.id, client_id=client.id, title=title, value=value,
                    stage=str(row.get(m.get("stage", ""), "sent") or "sent").lower() if str(row.get(m.get("stage", ""), "")).lower() in
                    ("draft", "sent", "negotiation", "won", "lost") else "sent",
                    sent_date=_parse_date(row.get(m.get("sent_date", ""))),
                    last_contact_date=_parse_date(row.get(m.get("last_contact_date", ""))),
                )
                db.add(proposal)
                created["proposals"] += 1

        if data.entity == "invoices":
            amount = _parse_amount(row.get(m.get("value", ""), 0))
            invoice = Invoice(
                owner_id=user.id, client_id=client.id,
                invoice_number=str(row.get(m.get("invoice_number", ""), "") or ""),
                amount=amount, due_date=_parse_date(row.get(m.get("due_date", ""))),
            )
            db.add(invoice)
            created["invoices"] += 1

    db.commit()
    audit.record(db, user.id, "upload.commit", "upload", "", created)
    _UPLOAD_CACHE.pop(data.upload_id, None)
    return {"ok": True, "created": created}
