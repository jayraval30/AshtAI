# Astro Platform — System Architecture

## Overview
Astro Platform is designed as a single FastAPI modular monolith adhering strictly to the principle that astronomical and mathematical calculations are deterministic, isolated from LLM operations, and reproducible.

## Component Overview

1. **Frontend (SPA)**:
   - React 18, TypeScript, Vite, Tailwind CSS.
   - Communicates exclusively with the FastAPI backend (`/api/v1`).
   - Localization handled via `react-i18next` for English (`en`), Gujarati (`gu`), and Hindi (`hi`).

2. **Modular Monolith Backend (FastAPI / Python 3.12)**:
   - Acts as the central API, calculation engine, and AI RAG pipeline in a single deployable service.
   - **`app/api/v1`**: HTTP route handlers. Calls `services` only.
   - **`app/services`**: Business logic orchestration. Bridges HTTP endpoints, models, the engine, and the AI pipeline.
   - **`app/engine`**: Pure deterministic astrological calculations wrapping Swiss Ephemeris (`pyswisseph`). Stateless, with zero DB, web, or LLM dependencies.
   - **`app/ai`**: 9-step explainable prediction pipeline, YAML rules evaluation, and pgvector RAG retrieval. Never touches DB models directly; data is passed in and persisted by `services`.
   - **`app/models`**: SQLAlchemy 2.0 async declarative entities.

3. **Storage Layer**:
   - **PostgreSQL 16**: Primary relational store with `pgvector` for astrological knowledge embeddings and `pg_trgm` for full-text search. Migrations managed via Alembic.
   - **Redis 7**: Distributed caching for sessions, rate limiting, and calculated transit caches.
