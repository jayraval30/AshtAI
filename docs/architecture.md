# Astro Platform — System Architecture

## Overview
Astro Platform is designed as a modular system adhering strictly to the principle that astronomical and mathematical calculations are deterministic, isolated from LLM operations, and reproducible.

## Component Overview

1. **Frontend (SPA)**:
   - React 18, TypeScript, Vite, Tailwind CSS.
   - Communicates exclusively with the core backend (`/api/v1`).
   - Localization handled via `react-i18next` for English (`en`), Gujarati (`gu`), and Hindi (`hi`).

2. **Core Backend (Spring Boot 3 / Java 21)**:
   - Acts as the central orchestrator and sole public API gateway.
   - Manages user authentication, profile data, immutable chart snapshots, billing, and audit logs.
   - Dispatches computation requests to `calc-service` and explanation/chat requests to `ai-service` using an internal API key.

3. **Calculation Service (`calc-service`, Python 3.12 / FastAPI)**:
   - Encapsulates Swiss Ephemeris (`pyswisseph`) computations.
   - Calculates planetary positions, houses (Whole Sign), dashas (Vimshottari), transits, divisional charts (D1, D9, D10), and Ashtakoota matching.
   - Completely stateless and deterministic.

4. **AI & Knowledge Service (`ai-service`, Python 3.12 / FastAPI)**:
   - Implements the 9-step prediction pipeline.
   - Evaluates versioned YAML rules.
   - Performs RAG retrieval against `PostgreSQL` (`pgvector`).
   - Translates interpretations into English, Gujarati, or Hindi.

5. **Storage Layer**:
   - **PostgreSQL 16**: Primary relational store with `pgvector` for astrological knowledge embeddings and `pg_trgm` for full-text search.
   - **Redis 7**: High-performance cache for sessions, rate limiting, and calculated transit caches.
