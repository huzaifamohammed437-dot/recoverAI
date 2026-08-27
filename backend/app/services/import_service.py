"""
CSV/Excel import: parses an uploaded file, fuzzy-matches columns against a
known field schema, and returns a preview + confidence-scored mapping the
user confirms before anything is committed to the DB.
"""
import io
from difflib import SequenceMatcher

import pandas as pd

# target_field -> list of likely header aliases (lowercased)
FIELD_ALIASES = {
    "client_name": ["client", "client name", "company", "customer", "account", "company name"],
    "contact_name": ["contact", "contact name", "poc", "point of contact"],
    "email": ["email", "email address", "contact email"],
    "phone": ["phone", "phone number", "mobile", "contact number"],
    "proposal_title": ["proposal", "title", "deal", "deal name", "project"],
    "value": ["value", "amount", "deal value", "proposal value", "price", "quote"],
    "stage": ["stage", "status", "deal stage"],
    "sent_date": ["sent date", "date sent", "proposal date", "created"],
    "last_contact_date": ["last contact", "last contacted", "last touch", "last activity"],
    "invoice_number": ["invoice", "invoice number", "invoice no", "inv no"],
    "due_date": ["due date", "due", "payment due"],
}


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


def suggest_mapping(columns: list[str]) -> list[dict]:
    suggestions = []
    for field, aliases in FIELD_ALIASES.items():
        best_col, best_score = None, 0.0
        for col in columns:
            score = max(_similarity(col, alias) for alias in aliases)
            # exact/substring match gets a strong boost
            if any(alias in col.lower() for alias in aliases):
                score = max(score, 0.9)
            if score > best_score:
                best_col, best_score = col, score
        if best_score >= 0.55:
            suggestions.append({
                "target_field": field,
                "source_column": best_col,
                "confidence": round(best_score, 2),
            })
        else:
            suggestions.append({"target_field": field, "source_column": None, "confidence": 0.0})
    return suggestions


def parse_upload(filename: str, content: bytes) -> pd.DataFrame:
    if filename.lower().endswith(".csv"):
        return pd.read_csv(io.BytesIO(content))
    return pd.read_excel(io.BytesIO(content))


def detect_pipeline_stats(df: pd.DataFrame, mapping: list[dict]) -> dict:
    value_col = next((m["source_column"] for m in mapping if m["target_field"] == "value" and m["source_column"]), None)
    contact_col = next((m["source_column"] for m in mapping if m["target_field"] == "last_contact_date" and m["source_column"]), None)

    total_value = 0.0
    silent_deals = 0

    if value_col and value_col in df.columns:
        cleaned = (
            df[value_col].astype(str)
            .str.replace(r"[₹$,]", "", regex=True)
            .str.strip()
        )
        total_value = pd.to_numeric(cleaned, errors="coerce").fillna(0).sum()

    if contact_col and contact_col in df.columns:
        dates = pd.to_datetime(df[contact_col], errors="coerce")
        today = pd.Timestamp.now()
        silent_deals = int(((today - dates).dt.days > 21).sum())

    return {"detected_pipeline_value": round(float(total_value), 2), "detected_silent_deals": silent_deals}
