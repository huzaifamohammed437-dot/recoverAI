"""
Append-only, hash-chained audit log.

Every entry commits to the hash of the previous entry, so re-writing or
deleting a historical row breaks the chain from that point forward. Any
client (or the /audit/verify endpoint) can walk the table and confirm the
chain is intact — this is what makes recoverAI's "every AI draft and every
money-moving action is logged" claim checkable rather than just asserted.
"""
import hashlib
import json
from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models import AuditLog

GENESIS_HASH = "0" * 64


def _row_hash(prev_hash: str, action: str, entity_type: str, entity_id: str, payload: str, created_at: str) -> str:
    material = f"{prev_hash}|{action}|{entity_type}|{entity_id}|{payload}|{created_at}"
    return hashlib.sha256(material.encode()).hexdigest()


def record(
    db: Session,
    owner_id: str | None,
    action: str,
    entity_type: str = "",
    entity_id: str = "",
    payload: dict | None = None,
) -> AuditLog:
    last = (
        db.query(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .first()
    )
    prev_hash = last.hash if last else GENESIS_HASH
    created_at = datetime.utcnow()
    payload_str = json.dumps(payload or {}, sort_keys=True, default=str)

    row_hash = _row_hash(
        prev_hash, action, entity_type, entity_id, payload_str, created_at.isoformat()
    )

    entry = AuditLog(
        owner_id=owner_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload_str,
        prev_hash=prev_hash,
        hash=row_hash,
        created_at=created_at,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def verify_chain(db: Session) -> dict:
    """Walk every row in creation order and recompute hashes. Returns a
    report the frontend can render as a trust badge."""
    rows = db.query(AuditLog).order_by(AuditLog.created_at.asc()).all()
    prev_hash = GENESIS_HASH
    for row in rows:
        expected = _row_hash(
            prev_hash, row.action, row.entity_type, row.entity_id,
            row.payload, row.created_at.isoformat(),
        )
        if expected != row.hash or row.prev_hash != prev_hash:
            return {"valid": False, "checked": rows.index(row) + 1, "total": len(rows)}
        prev_hash = row.hash
    return {"valid": True, "checked": len(rows), "total": len(rows), "tip_hash": prev_hash}
