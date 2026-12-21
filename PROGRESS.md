# PROGRESS — AI Sarkari Sahayak

## Completed (2026-12-21, Phase 1)
- Backend FastAPI + Pydantic + SQLAlchemy; SQLite local / PostgreSQL via DATABASE_URL; rate limiting, CORS, validation.
- Scheme model (name/Hindi name, department, central/state, states, structured eligibility JSON, documents, benefits, procedure, official application + source URLs, last_verified, verification_status, version) + audit trail + approved-sources table.
- Seeded 8 real schemes with official URLs (PM-KISAN, PM-JAY, PMAY-G, PMAY-U, UP Old Age Pension, PM Ujjwala, Sukanya Samriddhi, myScheme), all `needs_reverification`, conservative eligibility, no fabricated amounts.
- Deterministic eligibility engine (potentially_eligible / more_info_required / not_eligible + reasons + missing questions), separate from LLM. Age-58 UP pension example correctly returns not_eligible vs age_min 60; never guarantees.
- Chat: Hindi/English/Hinglish detection, entity extraction (age/state/income/occupation/gender), category/keyword retrieval, follow-up questions, grounded answers with sources; AI provider abstraction (OpenAI-compatible + Ollama, timeouts) with deterministic fallback + clear "AI unavailable" note.
- Document explanation: text + PDF (PyMuPDF); kind/dates/amounts/actions; scanned-PDF message (OCR not enabled).
- Admin: env-configured hashed credentials + bearer token, scheme CRUD, verify, stale list, audit log, source list + change-detection check (manual review, no auto-publish).
- Frontend Next.js + TypeScript + Tailwind: spec Hindi headline/subheading/CTA, language toggle, question input, Web Speech voice button (graceful unsupported message), scheme browse + filters, chat results with eligibility labels/official links/verification date, document explanation UI, disclaimer, admin login + verify UI. Backend also serves static fallback UI at `/`.
- Dockerfiles + docker-compose (frontend/backend/Postgres), .env.example, GitHub Actions (backend tests + frontend build), .mcp.json, README.

## Test results
- Backend pytest: **9 passed, 0 failed** (language, extraction, eligibility incl. age-58, seeding, Hindi chat, AI-unavailable fallback, follow-ups, admin auth/CRUD/audit, document explanation).
- Frontend: `npm run build` succeeded (routes `/`, `/admin` static).
- Smoke: `/api/health` ok, Hinglish chat returned UP pension with correct profile extraction, static UI 200.

## Technical decisions
- Modular monolith; eligibility deterministic, LLM only phrases retrieved records.
- Migrations: `create_all` for MVP + documented Alembic path (`backend/alembic/README.md`) — initialise Alembic before production schema changes.
- pgvector deferred until semantic search is needed; keyword/category retrieval first.
- Admin tokens in-memory (single-instance MVP); move to JWT/DB sessions for multi-instance.

## Known issues / limitations
- **Scheme data must be re-verified against official sources before launch**; eligibility/benefits change by notification.
- No AI key configured in this environment — conversational phrasing untested live; deterministic path fully tested.
- OCR (Tesseract) not installed/enabled; scanned PDFs return guidance to paste text.
- Ingestion is manual-trigger change detection only; scheduled checks + review-queue UI are next.
- Not deployed, not pushed to GitHub (per instructions).

## Next milestone
1. Verify each seeded scheme on its official site; admin-verify records; expand UP scheme set.
2. Configure an AI provider and test grounded Hindi answers; add pgvector semantic retrieval if keyword recall is weak.
3. Alembic migrations, persistent admin sessions, scheduled source checks.
4. Only then: deployment decision (free/low-cost host) with Nikhil's explicit approval.
