# Astro Platform — System Architecture

## Overview
Astro Platform is designed as a single FastAPI modular monolith adhering strictly to the principle that astronomical and mathematical calculations are deterministic, isolated from LLM operations, and reproducible. The system runs 100% on free resources with zero paid API dependencies for local development.

## Free-Tier Principles
1. **Interface-Driven External Services**: Every external service sits behind an interface with a free default (Ollama, local sentence-transformers, GeoNames, in-memory cache) and swappable alternatives (Groq, Gemini, OpenRouter, Redis).
2. **Zero-Setup Local Dev**: Local development needs only Docker (PostgreSQL with pgvector). All inference and geocoding can run offline.
3. **Deferred Paid Modules**: Paid features (Stripe/Razorpay billing, WhatsApp digest) are stubbed and marked `# DEFERRED: paid`.

## Component Overview

1. **Frontend (SPA)**:
   - React 18, TypeScript, Vite, Tailwind CSS.
   - Communicates exclusively with the FastAPI backend (`/api/v1`).
   - Localization handled via `react-i18next` for English (`en`), Gujarati (`gu`), and Hindi (`hi`).

2. **Modular Monolith Backend (FastAPI / Python 3.12)**:
   - Acts as the central API, calculation engine, and AI RAG pipeline in a single deployable service.
   - **`app/api/v1`**: HTTP route handlers. Calls `services` only. Paid billing endpoints return `501 Not Implemented`.
   - **`app/services`**: Business logic orchestration. Bridges HTTP endpoints, models, the engine, and the AI pipeline. Offline place search via local `places` table.
   - **`app/engine`**: Pure deterministic astrological calculations wrapping Swiss Ephemeris (`pyswisseph`). Stateless, with zero DB, web, or LLM dependencies.
   - **`app/ai`**: 9-step explainable prediction pipeline, YAML rules evaluation, and local pgvector RAG retrieval.
     - **LLM**: Provider interface dispatching to Ollama (default local), Groq (hosted free), Gemini, or OpenRouter. Response cache avoids duplicate inference.
     - **Embedder**: Local multilingual `sentence-transformers` (384 dimensions).
     - **Reranker**: Optional local cross-encoder (`RERANKER_ENABLED=false` by default, ranks by combined vector + full-text score).
   - **`app/models`**: SQLAlchemy 2.0 async declarative entities.
   - **`app/core`**: Pluggable in-memory cache and rate limiter; optional Redis if `REDIS_URL` is set.
   - **`app/notifications`**: Free notification interface with `none`, `email`, and `telegram` stubs.

3. **Storage Layer**:
   - **PostgreSQL 16**: Primary relational store with `pgvector` for astrological knowledge embeddings and `pg_trgm` for full-text search. Migrations managed via Alembic (including `places` table).
   - **Redis 7 (Optional)**: In-memory cache is used by default. Redis container runs only under `--profile redis`.
