# recoverAI

**AI-powered revenue recovery for Indian B2B service businesses.**
Built for the **Razorpay Buildathon** — theme: *AI Revenue Recovery*.

recoverAI finds the money you've already earned but haven't collected — stalled proposals gone quiet, invoices sitting overdue — ranks it by how much is actually recoverable, and drafts the follow-up message for you. It's not another CRM. It's the 10 minutes every morning a founder spends deciding who to chase, compressed into one screen and one click.

---

## The problem

Small B2B service businesses (agencies, consultancies, studios) lose revenue in two boring, unglamorous ways:

1. **Proposals go quiet.** A deal gets sent, gets read, and then... silence. Nobody follows up because following up feels awkward, and by the time someone remembers, the deal is cold.
2. **Invoices go overdue.** The work is done, the invoice is sent, and it just sits there. Chasing payment feels like it damages the relationship, so it gets put off — and put off again.

Neither of these is a sales problem or a collections problem. It's an **attention** problem. There's no single screen that says "these three things, worth this much money, need you today" — so nothing happens until it's too late.

## The solution

recoverAI gives a founder one number every morning: **revenue health**, a 0–100 score with a ranked list of the highest-leverage things to do today. For each one, it can draft a warm, non-pushy WhatsApp message and email in seconds — and for overdue invoices, generate a Razorpay Payment Link to attach right to the message.

- **Revenue Health Score** — a rule-based, fully explainable 0–100 score computed from how much pipeline value has gone cold/dead and what share of invoiced revenue is overdue.
- **AI follow-up drafts** — WhatsApp + email drafts generated per proposal, with model name, prompt version, latency, and self-reported confidence shown alongside every draft — nothing pretends to be more certain than it is.
- **Razorpay payment links** — one click turns an overdue invoice into a shareable payment link.
- **Spreadsheet import with fuzzy column mapping** — drop in whatever CSV/Excel export you already have; recoverAI guesses the column mapping and you confirm before anything is saved.
- **Hash-chained audit log** — every AI draft, every invoice change, every payment link is appended to a tamper-evident log. Verifiable, not just asserted (see `/api/account/audit/verify`).
- **Runs with zero API keys** — no `ANTHROPIC_API_KEY`? The AI service transparently falls back to a deterministic mock generator so the whole product — dashboard, scoring, drafts — still works out of the box.

---

## Screenshots

> Run the app locally (see Quick Start below) — the seeded demo account populates the dashboard, revenue health, proposals, and invoices with realistic data so there's something to look at immediately.

---

## Architecture

```
recoverAI/
├── backend/                 FastAPI + SQLAlchemy + SQLite (swap for Postgres in prod)
│   ├── app/
│   │   ├── main.py           App entrypoint, router wiring
│   │   ├── config.py         Env-driven settings (AI keys, Razorpay, JWT, DB)
│   │   ├── auth.py           JWT auth, bcrypt password hashing
│   │   ├── schemas.py        Pydantic request/response models
│   │   ├── db/
│   │   │   ├── models.py     SQLAlchemy ORM models
│   │   │   └── session.py    Engine/session setup
│   │   ├── routers/          One router per resource (auth, clients, proposals,
│   │   │                     invoices, ai, dashboard, upload, razorpay, account)
│   │   └── services/
│   │       ├── ai_service.py       Anthropic client + deterministic mock fallback
│   │       ├── revenue_health.py   Scoring engine + action ranking
│   │       ├── import_service.py   CSV/Excel parsing + fuzzy column mapping
│   │       └── audit.py            Hash-chained audit log
│   ├── tests/                 pytest suite covering the full recovery flow
│   └── seed_demo_data.py      Populates a realistic demo account
│
├── frontend/                 React 19 + Vite + Tailwind + React Router
│   └── src/
│       ├── pages/             Dashboard, RevenueHealth, Proposals, ProposalDetail,
│       │                      Invoices, Clients, UploadPage, Settings, Login, Register
│       ├── components/        Layout (sidebar shell), Pulse (signature heartbeat
│       │                      visual), ui.jsx (StatCard, StatusPill, EmptyState)
│       └── lib/                api.js (axios client), auth.jsx (auth context)
│
├── sample-data/               A sample pipeline CSV to try the import flow with
├── docker-compose.yml         One-command local run (backend + frontend, seeded)
└── .github/workflows/ci.yml   Backend tests + frontend build on every push
```

### Design decisions worth knowing about

- **SQLite by default, Postgres-ready.** Zero external services needed to run the project; set `DATABASE_URL` to a Postgres DSN in production and nothing else changes (SQLAlchemy handles the rest).
- **AI provider abstraction with graceful degradation.** If the Anthropic API key is missing, unset, rate-limited, or the call fails for any reason, `ai_service.py` degrades to a deterministic mock generator rather than 500ing — revenue recovery shouldn't go down because one LLM call hiccuped. There's also an `AI_KILL_SWITCH` env var to instantly disable all LLM calls without a redeploy.
- **Revenue Health is rule-based, not an LLM call.** It has to be fast, deterministic, and explainable — it's the number a founder checks first thing every morning, so it can't be a black box.
- **PII-light AI prompts.** Emails and phone numbers are redacted before anything is sent to the model or logged.
- **Hash-chained audit log.** Every mutating action writes an entry whose hash commits to the previous entry's hash (`sha256(prev_hash + payload)`), so tampering with history is detectable, not just theoretically prevented. Check it yourself at `/api/account/audit/verify`.
- **DPDP-aware account controls.** One-click data export and account deletion, in line with what India's Digital Personal Data Protection Act, 2023 expects a product handling personal data to offer.

---

## Tech stack

| Layer          | Choice                                                         |
|-----------------|------------------------------------------------------------------|
| Backend         | FastAPI, SQLAlchemy 2, Pydantic v2, PyJWT, bcrypt                |
| Database        | SQLite (dev, zero-config) / Postgres (prod-ready via `DATABASE_URL`) |
| AI              | Anthropic API (`claude-haiku-4-5` by default), mock fallback     |
| Payments        | Razorpay Payment Links API (mock mode by default)                |
| Frontend        | React 19, Vite, React Router, Tailwind CSS, Recharts, Lucide     |
| Testing         | pytest (backend), `vite build` (frontend, CI-checked)            |
| CI              | GitHub Actions                                                    |

---

## Quick start

### Option A — Docker (fastest)

```bash
git clone https://github.com/<your-username>/recoverAI.git
cd recoverAI
docker compose up --build
```

- Backend: http://localhost:8000 (docs at `/docs`)
- Frontend: http://localhost:4173
- Demo login: `founder@recoverai.dev` / `recoverAI@2026` (auto-seeded on first boot)

### Option B — Run locally

**Backend:**

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # edit if you have real API keys
python -m seed_demo_data                               # optional but recommended
uvicorn app.main:app --reload --port 8000
```

**Frontend** (in a second terminal):

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open http://localhost:5173, sign in with the seeded demo account, and everything — dashboard, revenue health, proposals, invoices — is already populated.

### Enabling real AI drafts

By default recoverAI runs on a deterministic mock AI generator (no keys needed). To generate real drafts:

```bash
# backend/.env
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL=claude-haiku-4-5
```

### Enabling live Razorpay payment links

```bash
# backend/.env
RAZORPAY_KEY_ID=rzp_test_...
RAZORPAY_KEY_SECRET=...
RAZORPAY_MODE=live
```

Leave `RAZORPAY_MODE=mock` (the default) to get realistic fake payment links with zero setup — useful for demos and judging.

---

## Running tests

```bash
cd backend
pytest -v
```

The suite covers register → login → client → proposal → AI follow-up (mock) → revenue health → invoice → Razorpay payment link → mark paid → audit chain verification, end to end.

---

## API overview

Full interactive docs at `/docs` (Swagger) once the backend is running. Highlights:

| Endpoint | What it does |
|---|---|
| `POST /api/auth/register`, `/login` | Account creation & auth (JWT) |
| `GET /api/dashboard` | Today's numbers + an AI-written morning brief |
| `GET /api/dashboard/revenue-health` | 0–100 score + ranked "do these today" actions |
| `GET/POST /api/proposals`, `/clients`, `/invoices` | Core CRUD |
| `POST /api/ai/followup/{proposal_id}` | Generates a WhatsApp + email follow-up draft |
| `POST /api/razorpay/payment-link/{invoice_id}` | Generates a payment link for an overdue invoice |
| `POST /api/upload/preview`, `/commit` | CSV/Excel import with fuzzy column mapping |
| `GET /api/account/export` | Full data export (DPDP-style) |
| `GET /api/account/audit/verify` | Confirms the audit log's hash chain is intact |

---

## What's next

- WhatsApp Business API integration to send drafts directly, not just copy them
- Scheduled/automated follow-up cadences (with explicit opt-in per proposal)
- Team accounts and role-based access
- Postgres + pgvector for semantic search across proposal notes
- Webhook-based Razorpay payment status sync (auto mark-as-paid)

---

## License

MIT — see [LICENSE](./LICENSE).

Built for the Razorpay Buildathon 2026.
