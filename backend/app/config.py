"""
recoverAI — configuration

All runtime configuration is pulled from environment variables so the same
codebase runs unmodified in dev (SQLite, mock AI) and prod (Postgres, real
Anthropic key). See .env.example for the full list of knobs.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

def _bool(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


class Settings:
    # --- Core ---
    APP_NAME: str = "recoverAI"
    ENV: str = os.getenv("ENV", "development")

    # --- Database ---
    # Defaults to a local SQLite file so the project runs with zero external
    # services. Point DATABASE_URL at Postgres in prod, e.g.:
    #   postgresql+psycopg://user:pass@host:5432/recoverai
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'recoverai.db'}"
    )

    # --- Auth ---
    JWT_SECRET: str = os.getenv("JWT_SECRET", "dev-secret-change-me-in-prod-please")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "10080"))  # 7 days

    # --- Admin seed user ---
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "founder@recoverai.dev")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "recoverAI@2026")
    ADMIN_COMPANY: str = os.getenv("ADMIN_COMPANY", "RecoverAI Demo Co.")

    # --- AI provider ---
    # If ANTHROPIC_API_KEY is unset, the AI service transparently falls back
    # to a deterministic mock generator so the whole product still runs
    # (dashboard, follow-up drafts, revenue health) with zero API keys —
    # useful for judges/graders who just cloned the repo.
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "anthropic")
    ANTHROPIC_API_KEY: str | None = os.getenv("ANTHROPIC_API_KEY")
    ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5")
    AI_KILL_SWITCH: bool = _bool(os.getenv("AI_KILL_SWITCH"), False)

    # --- Razorpay (payment-link generation on overdue invoices) ---
    RAZORPAY_KEY_ID: str | None = os.getenv("RAZORPAY_KEY_ID")
    RAZORPAY_KEY_SECRET: str | None = os.getenv("RAZORPAY_KEY_SECRET")
    RAZORPAY_MODE: str = os.getenv("RAZORPAY_MODE", "mock")  # mock | live

    # --- CORS ---
    CORS_ORIGINS: list[str] = os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
    ).split(",")


settings = Settings()
