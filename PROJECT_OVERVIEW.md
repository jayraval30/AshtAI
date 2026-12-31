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
Public landing page (`/`), auth (`/login`, `/register`), dashboard (profiles + Today Panchang & Daily Gochara card), birth form with offline place search, North Indian chart diagram (D1 + 16 Shodashvarga D1–D60 selector), clickable houses and planetary table (dignity & combustion), Vimshottari Mahadasha/Antardasha timeline, grounded AI Chart Reading with "Why this?" factor evidence, Kundali Matching (`/matching` with 36-Guna Ashtakoota table, gauge, doshas & cancellations, Manglik from Lagna/Moon/Venus, optional AI summary), and extended Panchang (`/panchang`). Dark/light theme toggle and English, Gujarati, and Hindi switching. *(Planned/stubbed views: timeline page, AI chat page, journal, rectification wizard, pricing, settings.)*

### backend/app/api and services
Auth and JWT refresh, users, birth profiles, place lookup and timezone storage, chart snapshots, timeline entries, ask flow (engine then ai then save), prediction and chat storage, journal and outcome reports, matching, Panchang, subscriptions and entitlements (all free tier; paid billing deferred), rate limiting, admin endpoints for rules and knowledge, audit logs, data export and account deletion.

### backend/app/engine
Deterministic Vedic math (`ENGINE_VERSION = "1.2.0"`): planets, signs, degrees, retrograde, ascendant, whole-sign houses, nakshatra and pada, Shodashvarga divisional charts (all 16 charts D1–D60), Parashari factors (house lords, dignities, combustion, aspects, yogas), Vimshottari dasha, Gochara transits, extended Panchang (sunrise/sunset, topocentric moonrise/moonset, 5 limbs, Muhurtas, Ravi & Sarvartha Siddhi yogas, Bhadra, Chandrabalam, Tarabalam, pada transitions), Ashtakoota matching (36 Gunas, Nadi/Bhakoot/Gana doshas & cancellations, Manglik from Lagna/Moon/Venus), timezone conversion including historical India rules, and offline timezone coordinate resolution. Remaining stub: `rectification.py`. Tested against AstroSage reference charts (`tests/engine/reference_charts/`), AstroSage reference matches (`tests/engine/reference_matches/`), and Drik Panchang values (`tests/engine/test_panchang.py`).

### backend/app/ai
Pipelines: grounded chart reading (`reading_v2`), daily Gochara transit horoscope (`daily_v1`), and Kundli matching summary (`matching_v1`), plus question classification, YAML rules, local RAG retrieval, LLM client (Ollama/Groq/Gemini/OpenRouter), and safety/hedging/native-language validators. Output languages: `en`, `gu`, `hi`.

Chart/Daily/Matching AI responses return structured factor-cited claims (`evidence[]` + localized `evidence_labels[]`) and a disclaimer, with deterministic safe fallbacks and strict prohibitions on certainty, marriage guarantees, fear language, death, medical diagnosis, or legal/financial advice.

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
| chart_readings | cached grounded AI chart readings (snapshot, language, focus, prompt_version) |
| daily_readings | cached daily Gochara horoscopes (profile, date, language, prompt_version) |
| match_results | cached Ashtakoota + Manglik results & optional AI narratives |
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
- Profiles: `POST|GET /profiles`, `GET|PATCH|DELETE /profiles/{id}`, `GET /places?q=` (offline)
- Charts: `POST /charts/preview` (stateless, public), `POST|GET /profiles/{id}/chart`, `GET /profiles/{id}/vargas`, `POST /charts`, `GET /charts/{id}`
- Readings & Daily: `GET|POST /profiles/{id}/reading`, `GET|POST /profiles/{id}/daily`
- Timeline: `GET /profiles/{id}/timeline?from=&to=`
- Ask: `POST /ask`, `GET /chat/sessions`, `GET /chat/sessions/{id}`
- Predictions and journal: `GET /predictions`, `GET /predictions/{id}`, `POST /predictions/{id}/outcome`, `POST /feedback`
- Matching: `POST /matching` (`{profile_a_id, profile_b_id, language, include_narrative}`)
- Panchang: `GET /panchang?date=&place_id=&place=` (public, cached per day + place)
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
- `features/` one folder per product area (landing, auth, dashboard, birth-chart, ai-astrologer, timeline, journal, matching, panchang, rectification, billing, settings)
- `components/ui` reusable UI parts, `components/layout` shell, `components/chart` chart drawings
- `i18n/` setup and `en`/`gu`/`hi` UI translations (`i18n.ts`); `lib/astroLocale.ts` localized signs/planets/nakshatras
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
- `alembic/versions/` migrations 0001 to 0012
- `tests/api`, `tests/engine` (with `reference_charts/` and `reference_matches/`), `tests/ai`

## 11. Languages

UI strings live in `frontend/src/i18n/i18n.ts`, with localized zodiac/planet/nakshatra lookup tables in `frontend/src/lib/astroLocale.ts`. AI answers are generated in `en`, `gu`, or `hi` and normalized via `backend/app/ai/pipeline/translate.py`. Keep Sanskrit terms (dasha, nakshatra, yoga) consistent across languages using the translation tables and `backend/ai_assets/knowledge/`.

## 12. Evaluation

Measure separately: calculation match rate against reference charts, retrieval relevance, citation correctness, rule firing accuracy, unsupported-certainty rate, multilingual quality. User satisfaction is not accuracy. Real-world outcome tests define outcomes before testing and compare against a chance baseline. See `evals/` and `docs/evaluation-plan.md`.

## 13. Build order (no time estimates)

1. **Phase 1–2 — Engine & Core**: Implemented (`ENGINE_VERSION = "1.2.0"`).
   Implemented: `ephemeris.py`, `planets.py`, `houses.py`, `nakshatra.py`, `divisional.py` (D1–D60 Shodashvarga), `factors.py`, `dasha_vimshottari.py`, `transits.py`, `timezone.py`, `config.py`, chart service, `POST /api/v1/charts/preview`, and `POST|GET /api/v1/profiles/{id}/chart`. All 3 AstroSage reference charts in `tests/engine/reference_charts/` are verified and passing.
2. **Phase 3 — Grounded AI Readings & Multilingual UI**: Implemented.
   Implemented: `GET|POST /api/v1/profiles/{id}/reading`, `chart_readings` DB cache, safety/hedging/native-language validators, deterministic safe fallback, Birth Chart & Dashboard UI in `en`/`gu`/`hi`.
3. **Phase 4A–4B — Extended Panchang & Daily Gochara**: Implemented.
   Implemented: `panchang.py` (sunrise/sunset via `swe.rise_trans` upper-limb + refraction, topocentric moonrise/moonset, 5 limbs, Brahma/Abhijit/Vijaya/Godhuli/Nishita/Dur Muhurtam, Bhadra, Ravi & Sarvartha Siddhi yogas, Chandrabalam, Tarabalam, Sun/Moon pada transitions; verified against Drik Panchang), `GET /api/v1/panchang`, `GET|POST /api/v1/profiles/{id}/daily`, `daily_readings` DB cache, Panchang page, and Dashboard Today card.
4. **Phase 4C — Kundli Matching & Public Landing**: Implemented.
   Implemented: `ashtakoota.py` (36-point Ashtakoota, Nadi/Bhakoot/Gana doshas + cancellations, Manglik from Lagna/Moon/Venus + cancellations), `POST /api/v1/matching`, `match_results` DB cache, optional grounded matching narrative, Matching UI (`/matching`), and public Landing Page (`/`) with SEO/Open Graph tags. 1 of 3 AstroSage reference matches in `tests/engine/reference_matches/` verified; 2 placeholders pending user data.
5. **Next / Remaining**: Verify remaining 2 AstroSage match examples, complete `rectification.py` & Rectification Wizard, wire Prediction Timeline / Journal / Settings pages, paid billing (when ready to monetize), and production hardening.

## 14. Out of scope for now

Western astrology, fine-tuning a model, astrologer professional tools, mobile native apps, separate microservices, paid payments, WhatsApp, hosted paid LLMs.
