"""
Seeds a demo account with realistic clients, proposals (some active, some
cold, some dead), and invoices (some overdue) so the dashboard, revenue
health score, and AI follow-up flow are populated the moment you run the
app — no manual data entry needed to demo it.

Usage:
    cd backend && python -m seed_demo_data
"""
import random
from datetime import date, timedelta

from app.db.session import SessionLocal, Base, engine
from app.db.models import User, Client, Proposal, Invoice
from app.auth import hash_password
from app.config import settings

Base.metadata.create_all(bind=engine)

CLIENTS = [
    ("Bytehubble Technologies", "Rohan Mehta", "rohan@bytehubble.example", "9876543210"),
    ("Kesari Textiles Pvt Ltd", "Anjali Kesari", "anjali@kesari.example", "9812345670"),
    ("Nimbus Logistics", "Farhan Sheikh", "farhan@nimbuslog.example", "9900112233"),
    ("Greenleaf Organics", "Priya Nair", "priya@greenleaf.example", "9765432180"),
    ("Vertex Analytics", "Suresh Rao", "suresh@vertexanalytics.example", "9845098450"),
    ("Sundar Furnishings", "Meena Iyer", "meena@sundarfurn.example", "9988776655"),
]

PROPOSAL_TITLES = [
    "Website Revamp — Phase 1", "Annual SEO Retainer", "Brand Identity Package",
    "Mobile App MVP", "Q3 Marketing Campaign", "ERP Integration Support",
    "Social Media Management — 6 mo", "Warehouse Automation Consult",
]


def seed():
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == settings.ADMIN_EMAIL).first()
        if existing:
            print(f"Demo user {settings.ADMIN_EMAIL} already exists — skipping seed.")
            return

        user = User(
            email=settings.ADMIN_EMAIL,
            password_hash=hash_password(settings.ADMIN_PASSWORD),
            company_name=settings.ADMIN_COMPANY,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        clients = []
        for name, contact, email, phone in CLIENTS:
            c = Client(owner_id=user.id, name=name, contact_name=contact, email=email, phone=phone)
            db.add(c)
            clients.append(c)
        db.commit()

        today = date.today()
        for i in range(14):
            client = random.choice(clients)
            days_silent = random.choice([2, 5, 9, 14, 18, 25, 32, 40])
            stage = random.choice(["sent", "negotiation", "sent", "draft"])
            p = Proposal(
                owner_id=user.id, client_id=client.id,
                title=random.choice(PROPOSAL_TITLES),
                value=round(random.uniform(25000, 450000), -3),
                stage=stage,
                sent_date=today - timedelta(days=days_silent + random.randint(0, 15)),
                last_contact_date=today - timedelta(days=days_silent),
                notes="Seeded demo proposal.",
            )
            db.add(p)
        db.commit()

        for i in range(10):
            client = random.choice(clients)
            days_offset = random.choice([-20, -5, 3, 10, 25, 40, -2, 15])
            inv = Invoice(
                owner_id=user.id, client_id=client.id,
                invoice_number=f"INV-{1000 + i}",
                amount=round(random.uniform(15000, 200000), -3),
                due_date=today + timedelta(days=days_offset),
                status="paid" if days_offset < -10 and random.random() > 0.5 else "pending",
            )
            if inv.status == "paid":
                inv.paid_date = inv.due_date + timedelta(days=random.randint(0, 5))
            db.add(inv)
        db.commit()

        print(f"Seeded demo account: {settings.ADMIN_EMAIL} / {settings.ADMIN_PASSWORD}")
        print(f"  {len(clients)} clients, 14 proposals, 10 invoices")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
