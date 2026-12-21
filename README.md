# AI Sarkari Sahayak

**सरकारी योजनाओं की जानकारी, अब आसान भाषा में**

Multilingual (Hindi / English / Hinglish) government-scheme assistance for Indian citizens, initially focused on Uttar Pradesh. Helps users find schemes, understand eligibility and documents, and reach official application links.

> **Disclaimer:** This is an **independent assistance service, not an official government platform**. Eligibility is never guaranteed; final decisions rest with the concerned government department. Scheme records are seeded conservatively and marked `needs_reverification` — **every scheme must be re-verified against its official source before public launch** (see PROGRESS.md).

## Architecture (modular monolith)
- **Frontend:** Next.js 14 + TypeScript + Tailwind (`frontend/`), mobile-first, large touch targets, Web Speech voice input where supported, admin page at `/admin`.
- **Backend:** FastAPI + Pydantic + SQLAlchemy (`backend/`). SQLite locally, PostgreSQL via `DATABASE_URL`. Deterministic eligibility engine separate from the LLM; chat answers are grounded only in retrieved scheme records (RAG-style).
- **AI provider:** OpenAI-compatible endpoint (`AI_BASE_URL`/`AI_API_KEY`/`AI_MODEL`) or Ollama (`OLLAMA_BASE_URL`). Optional — without a key, deterministic scheme search works and the UI says conversational AI is unavailable. Keys never reach the frontend.
- **Documents:** text + PDF (PyMuPDF) explanation; OCR (Tesseract) optional/guarded, not enabled by default.
- **Admin:** token auth (`ADMIN_USERNAME` + `ADMIN_PASSWORD_HASH` sha256), scheme CRUD, verify/approve, stale list, audit trail, approved-source ingestion with change-detection hash checks and manual review queue (never auto-publishes).
- **Static fallback:** the backend also serves a no-build frontend at `/` for low-bandwidth/simple deployments.
- Docker + docker-compose (frontend, backend, Postgres), GitHub Actions tests, `.env.example`, `.mcp.json`.

## Run locally
```bash
# Backend (http://localhost:8000, docs at /docs, static UI at /)
cd backend && python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env   # set ADMIN_PASSWORD_HASH etc. as needed
uvicorn app.main:app --reload --port 8000

# Frontend (http://localhost:3000)
cd frontend && npm install && npm run dev

# Or everything with Docker
docker compose up --build
```

## Tests
```bash
cd backend && python -m pytest -q     # eligibility, language, chat, admin, documents, AI fallback
cd frontend && npm run build          # production build check
```

## Key API
- `GET /api/health`, `GET /api/schemes?q=&category=&state=&level=`, `GET /api/schemes/{slug}`
- `POST /api/chat` `{message, profile?}` → language, profile, grounded explanation, follow-up questions, results with `potentially_eligible` / `more_info_required` / `not_eligible`, official links, verification date
- `POST /api/documents/explain` `{text}`, `POST /api/documents/explain-pdf` (multipart)
- Admin: `POST /api/admin/login`, CRUD `/api/admin/schemes`, `POST /api/admin/schemes/{slug}/verify`, `GET /api/admin/stale|audit|sources`, `POST /api/admin/sources/{id}/check`

## Seeded schemes (verify before launch)
PM-KISAN, Ayushman Bharat PM-JAY, PM Awas Yojana Gramin/Urban, UP Old Age Pension, PM Ujjwala, Sukanya Samriddhi, myScheme portal — each with official application/source URLs, conservative eligibility, and `needs_reverification` status. Benefit amounts that change by notification are deliberately not hard-coded.

See `PROGRESS.md` for status, decisions, known issues, and next milestones.
