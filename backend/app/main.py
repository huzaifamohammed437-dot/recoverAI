from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db.session import Base, engine
from app.db import models  # noqa: F401 — ensures models are registered on Base
from app.routers import (
    auth_router, clients_router, proposals_router, invoices_router,
    ai_router, dashboard_router, upload_router, razorpay_router, account_router,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="recoverAI",
    description="AI-powered revenue recovery for Indian B2B service businesses — built for the Razorpay Buildathon.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(clients_router.router)
app.include_router(proposals_router.router)
app.include_router(invoices_router.router)
app.include_router(ai_router.router)
app.include_router(dashboard_router.router)
app.include_router(upload_router.router)
app.include_router(razorpay_router.router)
app.include_router(account_router.router)


@app.get("/")
def root():
    return {"service": "recoverAI", "status": "ok", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok", "ai_kill_switch": settings.AI_KILL_SWITCH, "ai_provider": settings.AI_PROVIDER}
