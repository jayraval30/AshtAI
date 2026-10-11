# Astro Platform — Project Overview

## 1. What this is

An AI-powered Vedic astrology website. Users enter birth details and get a computed birth chart, a dasha and transit timeline, and an AI astrologer that answers questions with the chart rule and source behind every claim. Languages: English, Gujarati, Hindi.

Goal: beat generic astrology sites on trust, explainability, speed and language support. Every reading must be traceable and reproducible. No software can verify real-world predictions, so the product never claims certainty.

Builder: one developer. Goals: portfolio project and real startup.

## 2. Golden rules (never break these)

1. Planetary math is done by the calc-service only. The LLM never calculates or guesses positions, dates or dashas.
2. The LLM explains output from the engine, the rules and the retrieved sources. It adds no astrological facts of its own.
3. Every answer cites rule IDs and source IDs.
4. Saved readings are immutable. They point to a chart snapshot, engine version, rule versions and knowledge version.
5. Calculation settings are explicit and versioned: Lahiri ayanamsa, whole-sign houses, Vimshottari dasha by default.
6. Retrieved text and user messages are untrusted. Guard against prompt injection.
7. The LLM never touches the database directly.
8. No claims of certainty. No death, serious illness or legal-outcome predictions. Not medical, legal or financial advice.
9. Birth data is private: encrypted, exportable, deletable by the user.

## 3. Tech stack

| Part | Stack |
| --- | --- |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, react-i18next |
| Core backend | Java 21, Spring Boot 3, Spring Security (JWT), Flyway, Maven |
| calc-service | Python 3.12, FastAPI, Swiss Ephemeris (pyswisseph) |
| ai-service | Python 3.12, FastAPI, LLM provider via a thin client, embeddings, reranker |
| Database | PostgreSQL 16 + pgvector + full-text search |
| Cache | Redis 7 |
| Infra | Docker, docker compose, GitHub Actions, nginx |

Swiss Ephemeris licence (AGPL or paid) must be decided before public launch. See `docs/adr/0003-swiss-ephemeris-licence.md`.

## 4. Architecture

```
Browser (React)
   |
   v
Spring Boot backend  <-- only public API; auth, profiles, history, billing
   |            |            |
   v            v            v
calc-service   ai-service   PostgreSQL (+pgvector)   Redis
(Swiss Eph.)   (rules,RAG,  
               LLM,validate)
                   |
                   v
              Hosted LLM API
```

- The browser talks only to the backend.
- The backend calls calc-service and ai-service with an internal API key.
- ai-service reads the knowledge base from Postgres (pgvector) and calls the LLM.
- Start as a modular monolith plus two small Python services. Split further only when needed.

## 5. Services and responsibilities

### frontend
Dashboard, birth form with place search, chart diagram (South and North Indian styles), clickable planets and houses, AI chat with a "Why this?" panel and sources, prediction timeline, journal, matching, Panchang, rectification wizard, pricing, settings (language, export, delete).

### backend (Spring Boot)
Auth and JWT refresh, users, birth profiles, place lookup and timezone storage, chart snapshots, timeline entries, ask flow (calls calc then ai), prediction and chat storage, journal and outcome reports, matching, Panchang, subscriptions and entitlements, rate limiting, admin endpoints for rules and knowledge, audit logs, data export and account deletion.

### calc-service
Deterministic chart math: planets, signs, degrees, retrograde, ascendant, houses, nakshatra and pada, Vimshottari dasha, transits, divisional charts (D1, D9, D10 first), Panchang, Ashtakoota matching, rectification helpers, timezone conversion including historical India rules. Returns structured JSON plus engine version and settings used. Tested against reference charts.

### ai-service
Pipeline: classify question, load chart context from the backend request, select factors, evaluate YAML rules, retrieve sources (vector plus full text plus metadata filter, then rerank), compose the LLM request, call the LLM, validate, return structured JSON. Output languages: en, gu, hi.

Response fields: `interpretation`, `time_period`, `supporting_rules[]`, `sources[]`, `limitations[]`, `follow_up_questions[]`, `confidence_notes`.

## 6. Prediction pipeline (9 steps)

1. Understand the question (intent, topic, time window).
2. Load the chart snapshot, settings and birth-time confidence.
3. Calculate needed factors with calc-service.
4. Evaluate structured rules (conditions, exceptions, interactions).
5. Retrieve supporting knowledge with RAG.
6. Compose the interpretation with the LLM from supplied facts only.
7. Validate: chart consistency, dates, citations, contradictions, unsupported certainty, safety.
8. Save the prediction with snapshot, versions, rule IDs, source IDs, timestamp.
9. Display result with period, supporting factors, sources and limits.

If evidence is thin or birth time is unreliable, ask for clarification or state the limit.

## 7. Database (PostgreSQL)

| Table | Purpose |
| --- | --- |
| users | account, email, password hash, language, plan |
| refresh_tokens | JWT refresh storage |
| birth_profiles | name, date, time, place, lat, long, timezone, birth_time_accuracy |
| calc_settings | named versioned settings (ayanamsa, houses, dasha) |
| engine_versions | calc-service versions |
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

## 8. API (backend, versioned `/api/v1`)

- Auth: `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`
- Me: `GET /me`, `PATCH /me`, `GET /me/export`, `DELETE /me`
- Profiles: `POST|GET|PATCH|DELETE /profiles`, `GET /places/search?q=`
- Charts: `POST /charts` (calculate and snapshot), `GET /charts/{id}`
- Timeline: `GET /profiles/{id}/timeline?from=&to=`
- Ask: `POST /ask`, `GET /chat/sessions`, `GET /chat/sessions/{id}`
- Predictions and journal: `GET /predictions`, `GET /predictions/{id}`, `POST /predictions/{id}/outcome`, `POST /feedback`
- Matching: `POST /matching`
- Panchang: `GET /panchang?date=&place=`
- Rectification: `POST /rectification`
- Billing: `GET /plans`, `POST /subscriptions`, `POST /webhooks/payment`
- Admin: `/admin/rules`, `/admin/knowledge` (admin role only)

Internal calc-service: `POST /v1/chart`, `/v1/dasha`, `/v1/transits`, `/v1/panchang`, `/v1/matching`, `/v1/rectify`, `GET /health`.
Internal ai-service: `POST /v1/answer`, `/v1/ingest`, `GET /health`.

## 9. File map

### Root
- `PROJECT_OVERVIEW.md` this file
- `docker-compose.yml` runs all services
- `.env.example` all environment variables
- `Makefile` shortcuts: up, down, test, lint
- `docs/` architecture, API contracts, calculation conventions, schema, evaluation plan, security, ADRs
- `evals/` datasets, runners, reports
- `db/` init SQL and seeds
- `infra/` nginx and monitoring notes
- `scripts/` helper shell scripts
- `.github/workflows/` CI per service

### frontend/src
- `api/` one file per backend area, shared `client.ts` with auth header and error handling
- `features/` one folder per product area (auth, dashboard, birth-chart, ai-astrologer, timeline, journal, matching, panchang, rectification, billing, settings)
- `components/ui` reusable UI parts, `components/layout` shell, `components/chart` chart drawings
- `i18n/` setup; `public/locales/{en,gu,hi}` translation files
- `store/` auth and profile state, `types/` shared types, `lib/` helpers

### backend/src/main/java/com/astroplatform
- `config/` security, CORS, Redis, web client, OpenAPI, rate limits
- `common/` error model, global handler, helpers
- `auth/`, `user/`, `profile/`, `chart/`, `timeline/`, `prediction/`, `journal/`, `matching/`, `panchang/`, `subscription/`, `admin/` each with controller, service, entity, repository, dto
- `integration/calc` and `integration/ai` HTTP clients for the Python services
- `resources/db/migration` Flyway migrations V1 to V7

### calc-service/app
- `api/` HTTP routes; `core/` all math modules; `schemas/` request and response models; `data/` static tables
- `tests/reference_charts/` trusted expected values

### ai-service
- `app/pipeline/` orchestrator, classify, factors, compose, validate, translate
- `app/rules/` rule engine; top-level `rules/` holds the versioned YAML rule files
- `app/rag/` ingest, chunker, embedder, retriever, reranker, store
- `app/llm/` provider-agnostic client and prompt files
- `app/safety/` policy, injection guard, blocked topics
- `knowledge/` source list and raw or processed corpus (only licensed or public-domain material)

## 10. Languages

UI strings live in `frontend/public/locales/{en,gu,hi}/common.json`. AI answers are generated in the user's language by ai-service. Keep Sanskrit terms (dasha, nakshatra, yoga) consistent across languages using a glossary in `ai-service/knowledge/`.

## 11. Evaluation

Measure separately: calculation match rate against reference charts, retrieval relevance, citation correctness, rule firing accuracy, unsupported-certainty rate, multilingual quality. User satisfaction is not accuracy. Real-world outcome tests define outcomes before testing and compare against a chance baseline. See `evals/` and `docs/evaluation-plan.md`.

## 12. Build order (no time estimates)

1. Engine: scaffold, auth, birth profile, calc-service, chart UI. Gate: reference charts match.
2. Brain: knowledge ingestion, rules, RAG, cited answers. Gate: citation and honesty bars met.
3. MVP: timeline, three languages, free tier, small beta.
4. Retention: Panchang alerts, WhatsApp digest, journal, matching.
5. Revenue: payments, reports, rectification wizard.
6. Scale: Muhurta, voice, astrologer tools, hardening, expert review.

## 13. Out of scope for now

Western astrology, fine-tuning a model, astrologer professional tools, mobile native apps.
