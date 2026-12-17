# Medi-Waypoint

**Team Aethermind** - Department of CSE, International Islamic University Chittagong (IIUC)  
Mushfiqur Rahman | Shahriar Ahmed | Khondaker Ashiqur Rahman

Medi-Waypoint is a bilingual (Bangla and English) patient navigation, clinical triage, and closed-loop referral platform built for Bangladesh. It connects first-contact voice and text triage to right-tier doctor booking, verified OCR lab history, explicit patient-consented referrals, Emergency Department handoffs, and encrypted offline emergency workflows.

## Architecture Overview

- **Frontend (Root - Next.js 15, React 19, TypeScript, Tailwind CSS v4):**
  - Bilingual Bangla (`bn`) and English (`en`) portals for Patients, Clinicians, Receiving ER, Community Health Workers (CHWs), and Facility/Platform Admins
  - Type-safe OpenAPI API client (`openapi-fetch`), Django session cookies with CSRF protection, idempotency keys, and live WebSocket updates
  - Live voice and text triage interface (Vapi / WebRTC / text fallback) with fixed clinician red-flag safety escalation
  - Offline emergency mode backed by WebCrypto AES-GCM 256 encryption, IndexedDB sync queue (`idb`), and printable zero-PII QR referral slips (`MW-REF`)
- **Backend (`backend/` - Django 5, DRF, Channels, Celery):**
  - Modular monolith with 18 domain apps (`accounts`, `identity`, `organizations`, `directory`, `scheduling`, `records`, `consent`, `referrals`, `emergency_dept`, `documents`, `triage`, `knowledge`, `ai`, `fhir`, `notifications`, `workflow`, `audit`, `common`)
  - PostgreSQL 16 with `pgvector` (1,024-dim HNSW + GIN hybrid clinical guideline RAG)
  - Outbox event dispatcher, Celery async workers (OCR, AI drafting, clinical PDF ingestion), and HL7 FHIR R4 integration boundary
  - Automated test suite under `backend/tests/` covering API contracts, RBAC isolation, triage escalation, OCR/RAG, referral lifecycles, and end-to-end journeys
- **Infrastructure:**
  - `docker-compose.yml` (Nginx edge proxy, Next.js web, Django ASGI API, Celery default/ocr/ai/beat workers, PostgreSQL 16 pgvector, Redis, MinIO)
  - `docker-compose.dev.yml` (local PostgreSQL 16 + pgvector database)

## Local Development Setup

### 1. Configure Environment Variables

Copy `.env.example` to `.env` at the repository root and set any optional API keys (`GEMINI_API_KEY`, `CEREBRAS_API_KEY`, `VAPI_*`, or `ELEVENLABS_*`):

```bash
cp .env.example .env
```

### 2. Start Local PostgreSQL (pgvector)

```bash
docker compose -f docker-compose.dev.yml up -d
```

### 3. Run Django Backend

```bash
cd backend
uv sync --extra dev
uv run python manage.py migrate
uv run python manage.py seed_bangladesh
uv run python manage.py runserver 0.0.0.0:8000
```

### 4. Run Next.js Frontend

From the repository root:

```bash
npm install
npm run dev
```

Open `http://localhost:3000` (proxies `/api/*` directly to `http://127.0.0.1:8000`).

### 5. Run Full Stack via Docker Compose

```bash
docker compose up --build
```

The edge proxy serves the full application on `http://localhost:80`.

## Verification & Tests

- **Backend system check:** `cd backend && uv run python manage.py check`
- **Backend tests:** `cd backend && uv run pytest`
- **Frontend typecheck & build:** `npm run typecheck && npm run build`

## Project Documentation

- [Idea Report](docs/IDEA_REPORT.md)
- [7-Slide Lean Canvas and Pitch Deck Contents](docs/PITCH_DECK.md)
- [3-Minute Video Pitch Script](docs/VIDEO_SCRIPT.md)
