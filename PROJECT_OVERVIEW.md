# Astro Platform — Project Overview

## 1. What this is

An AI-powered Vedic astrology website. Users enter birth details and get a computed birth chart, a dasha and transit timeline, and an AI astrologer that answers questions with the chart rule and source behind every claim. Languages: English, Gujarati, Hindi.

Goal: beat generic astrology sites on trust, explainability, speed and language support. Every reading must be traceable and reproducible. No software can verify real-world predictions, so the product never claims certainty.

Builder: one developer. Goals: portfolio project and real startup.

## 2. Golden rules (never break these)

1. Planetary math lives only in `backend/app/engine`. The LLM never calculates or guesses positions, dates or dashas.
2. The LLM explains output from the engine, the rules and the retrieved sources. It adds no astrological facts of its own.
3. Every answer cites rule IDs and source IDs.
4. Saved readings are immutable. They point to a chart snapshot, engine version, rule versions and knowledge version.
5. Calculation settings are explicit and versioned: Lahiri ayanamsa, whole-sign houses, Vimshottari dasha by default.
6. Retrieved text and user messages are untrusted. Guard against prompt injection.
7. The `ai` module never touches the database directly. The service layer passes data in and stores results.
8. No claims of certainty. No death, serious illness or legal-outcome predictions. Not medical, legal or financial advice.
9. Birth data is private: encrypted, exportable, deletable by the user.

## 3. Free-tier policy

1. Every external service sits behind a small interface with a free default and a swappable alternative chosen by an env var.
2. Local development needs only Docker. Nothing else to sign up for except one optional free LLM key.
3. Paid features are stubbed and clearly marked `# DEFERRED: paid`, not removed from the plan.

## 4. Tech stack

| Part | Stack |
| --- | --- |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, react-i18next |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, Pydantic v2 |
| Astrology engine | Swiss Ephemeris (pyswisseph) under AGPL-3.0, inside the backend as `app/engine` |
| AI | LLM via thin client (Ollama local offline default, Groq free hosted, Gemini, OpenRouter), local multilingual sentence-transformers, inside backend as `app/ai` |
| Database | PostgreSQL 16 + pgvector + full-text search |
| Cache and rate limits | In-process cache by default; optional Redis 7 if `REDIS_URL` is set |
| Places & timezones | Offline GeoNames cities table + `timezonefinder` (no paid geocoding APIs) |
| Infra | Docker, docker compose, GitHub Actions, nginx |

Swiss Ephemeris licence (AGPL or paid) must be decided before commercial launch. See `docs/adr/0003-swiss-ephemeris-licence.md`.
Why FastAPI and not Spring Boot: see `docs/adr/0004-fastapi-over-spring-boot.md`.
Free-tier only design: see `docs/adr/0005-free-tier-only.md`.

## 5. Architecture

```
Browser (React)
   |
   v
FastAPI backend (modular monolith)
   api  ->  services  ->  engine (math)  /  ai (rules, RAG, LLM)  /  models (DB)
   |                                           |
   v                                           v
PostgreSQL (+pgvector)   (Optional Redis)    Local Ollama / Free Groq API
```

- The browser talks only to the backend.
- Layers: `api` (routes) calls `services` (business logic), which call `engine`, `ai` and `models`.
- `engine` is pure math: no web, no DB, no LLM.
- `ai` never imports `models`. Import rules are enforced by import-linter.
- Redis is optional: in-process caching and rate limiting are used by default.
- Split into separate services only when load or team size demands it.

## 6. Modules and responsibilities

### frontend
Dashboard, birth form with place search, chart diagram (South and North Indian styles), clickable planets and houses, AI chat with a "Why this?" panel and sources, prediction timeline, journal, matching, Panchang, rectification wizard, pricing, settings (language, export, delete).

### backend/app/api and services
Auth and JWT refresh, users, birth profiles, place lookup and timezone storage, chart snapshots, timeline entries, ask flow (engine then ai then save), prediction and chat storage, journal and outcome reports, matching, Panchang, subscriptions and entitlements (all free tier; paid billing deferred), rate limiting, admin endpoints for rules and knowledge, audit logs, data export and account deletion.

### backend/app/engine
Deterministic chart math: planets, signs, degrees, retrograde, ascendant, houses, nakshatra and pada, Vimshottari dasha, transits, divisional charts (D1, D9, D10 first), Panchang, Ashtakoota matching, rectification helpers, timezone conversion including historical India rules and offline timezone coordinate resolution. Returns structured data plus engine version and settings used. Tested against reference charts in `tests/engine/reference_charts`.

### backend/app/ai
Pipeline: classify question, select factors, evaluate YAML rules, retrieve sources (local vector plus full text plus metadata filter, then optional local reranker), compose the LLM request, call the LLM (Ollama/Groq/Gemini/OpenRouter with response cache), validate, return structured output. Output languages: en, gu, hi.

Response fields: `interpretation`, `time_period`, `supporting_rules[]`, `sources[]`, `limitations[]`, `follow_up_questions[]`, `confidence_notes`.

## 7. Prediction pipeline (9 steps)

1. Understand the question (intent, topic, time window).
2. Load the chart snapshot, settings and birth-time confidence.
3. Calculate needed factors with the engine.
4. Evaluate structured rules (conditions, exceptions, interactions).
5. Retrieve supporting knowledge with RAG (local embeddings).
6. Compose the interpretation with the LLM from supplied facts only.
7. Validate: chart consistency, dates, citations, contradictions, unsupported certainty, safety.
8. Save the prediction with snapshot, versions, rule IDs, source IDs, timestamp.
9. Display result with period, supporting factors, sources and limits.

If evidence is thin or birth time is unreliable, ask for clarification or state the limit.

## 8. Database (PostgreSQL, migrations with Alembic)

| Table | Purpose |
| --- | --- |
| users | account, email, password hash, language, plan |
| refresh_tokens | JWT refresh storage |
| birth_profiles | name, date, time, place, lat, long, timezone, birth_time_accuracy |
| places | offline GeoNames cities catalog with lat, long, timezone |
| calc_settings | named versioned settings (ayanamsa, houses, dasha) |
| engine_versions | engine versions |
| chart_snapshots | immutable chart JSON, settings id, engine version, profile id |
| dasha_periods | computed periods per snapshot |
| timeline_entries | dated entries with interpretation and rule IDs |
| astro_rules | rule id, tradition, topic |
| rule_versions | versioned rule body, review status |
| knowledge_documents | source, author, edition, tradition, language, licence, review status |
| knowledge_chunks | text, metadata, embedding (vector), tsvector |
| predictions | question, answer JSON, snapshot id, versions, timestamp |
| prediction_evidence | prediction id, rule ids, chunk ids |
| chat_sessions, chat_messages | conversations |
| feedback | ratings, comments |
| outcome_reports | user-reported outcomes for predictions |
| subscriptions, entitlements, payment_refs | billing |
| audit_logs | admin and sensitive actions |

Rules: UUID primary keys, created_at and updated_at everywhere, snapshots and predictions never updated after insert.

## 9. API (versioned `/api/v1`)

- Health: `GET /health`
- Auth: `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`
- Me: `GET /me`, `PATCH /me`, `GET /me/export`, `DELETE /me`
- Profiles: `POST|GET|PATCH|DELETE /profiles`, `GET /places/search?q=` (offline)
- Charts: `POST /charts` (calculate and snapshot), `GET /charts/{id}`
- Timeline: `GET /profiles/{id}/timeline?from=&to=`
- Ask: `POST /ask`, `GET /chat/sessions`, `GET /chat/sessions/{id}`
- Predictions and journal: `GET /predictions`, `GET /predictions/{id}`, `POST /predictions/{id}/outcome`, `POST /feedback`
- Matching: `POST /matching`
- Panchang: `GET /panchang?date=&place=`
- Rectification: `POST /rectification`
- Billing (Deferred): `GET /plans`, `POST /subscriptions` (`# DEFERRED: paid`, returns 501), `POST /webhooks/payment` (`# DEFERRED: paid`, returns 501)
- Admin: `/admin/rules`, `/admin/knowledge` (admin role only)

There are no internal HTTP APIs. Engine and AI are Python modules called by services.

## 10. File map

### Root
- `PROJECT_OVERVIEW.md` this file
- `docker-compose.yml` runs postgres, backend, frontend (optional profiles: redis, ollama)
- `.env.example` all environment variables with free-tier defaults
- `Makefile` shortcuts: up, down, migrate, test, lint, seed
- `docs/` architecture, API contracts, calculation conventions, schema, evaluation plan, security, ADRs, free-hosting guide
- `evals/` datasets, runners, reports
- `db/` init SQL (extensions, roles) and seeds
- `infra/` nginx and monitoring notes
- `scripts/` helper shell scripts and `load_places.py`
- `.github/workflows/` CI for frontend and backend

### frontend/src
- `api/` one file per backend area, shared `client.ts` with auth header and error handling
- `features/` one folder per product area (auth, dashboard, birth-chart, ai-astrologer, timeline, journal, matching, panchang, rectification, billing, settings)
- `components/ui` reusable UI parts, `components/layout` shell, `components/chart` chart drawings
- `i18n/` setup; `public/locales/{en,gu,hi}` translation files
- `store/` auth and profile state, `types/` shared types, `lib/` helpers

### backend
- `app/main.py`, `config.py`, `deps.py`, `version.py` app entry, settings, dependency injection
- `app/core/` database, in-process cache, optional redis, security, rate limits, errors, logging
- `app/api/v1/` one router file per area (billing deferred)
- `app/models/` SQLAlchemy models (including `places`); `app/schemas/` Pydantic models
- `app/services/` business logic (offline place service, free-tier subscription service)
- `app/engine/` astrology math (pure), with `data/` static tables and offline timezone resolution
- `app/ai/` pipeline, rules, rag (local embeddings, optional reranker), llm (Ollama/Groq/Gemini/OpenRouter), safety
- `app/notifications/` notification stubs (none, email, telegram)
- `ai_assets/rules/` versioned YAML rules; `ai_assets/knowledge/` source list and corpus
- `alembic/versions/` migrations 0001 to 0008
- `tests/api`, `tests/engine` (with `reference_charts/`), `tests/ai`

## 11. Languages

UI strings live in `frontend/public/locales/{en,gu,hi}/common.json`. AI answers are generated in the user's language by the `ai` module. Keep Sanskrit terms (dasha, nakshatra, yoga) consistent across languages using a glossary in `backend/ai_assets/knowledge/`.

## 12. Evaluation

Measure separately: calculation match rate against reference charts, retrieval relevance, citation correctness, rule firing accuracy, unsupported-certainty rate, multilingual quality. User satisfaction is not accuracy. Real-world outcome tests define outcomes before testing and compare against a chance baseline. See `evals/` and `docs/evaluation-plan.md`.

## 13. Build order (no time estimates)

1. Engine: auth, birth profile, `app/engine`, chart UI. Gate: reference charts match.
   **Status: Engine core implemented (v1.0.0); reference chart verification pending user data.**
   Implemented: `ephemeris.py`, `planets.py`, `houses.py`, `nakshatra.py`, `divisional.py`,
   `dasha_vimshottari.py`, `transits.py`, `timezone.py`, `config.py`, schemas, chart service,
   `POST /api/v1/charts/preview` (stateless, public).
   Stubs (planned): `panchang.py`, `ashtakoota.py`, `rectification.py`, D10.
2. Brain: knowledge ingestion, rules, RAG, cited answers. Gate: citation and honesty bars met.
3. MVP: timeline, three languages, free tier, small beta.
4. Retention: Panchang alerts, journal, matching.
5. Revenue: reports, rectification wizard, paid billing (when ready to monetize).
6. Scale: Muhurta, voice, astrologer tools, hardening, expert review.

## 14. Out of scope for now

Western astrology, fine-tuning a model, astrologer professional tools, mobile native apps, separate microservices, paid payments, WhatsApp, hosted paid LLMs.
