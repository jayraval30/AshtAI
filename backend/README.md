# Astro Platform — FastAPI Backend (Modular Monolith)

FastAPI modular monolith backend powering Astro Platform. Combines the core API, the deterministic astrology engine (`app/engine`), and the explainable AI RAG pipeline (`app/ai`).

## Stack
- Python 3.12
- FastAPI
- SQLAlchemy 2.0 (asyncio) + asyncpg
- Alembic
- Pydantic v2
- PostgreSQL 16 with `pgvector`
- Redis 7
- Pytest, Ruff, and Import-Linter

## Module Architecture & Import Rules
- `app/api/v1/`: HTTP endpoints. Calls `services` only.
- `app/services/`: Core business logic and orchestration. Bridges HTTP endpoints, data models, the engine, and the AI pipeline.
- `app/engine/`: Pure deterministic mathematical calculations (Swiss Ephemeris `pyswisseph`). Imports nothing from `ai`, `api`, `services`, or `models`.
- `app/ai/`: Astrological rules, RAG retrieval against pgvector, prompt generation, LLM client, and verification. May import `engine` schemas, never imports `models`.
- `app/models/`: SQLAlchemy 2.0 declarative database entities.
- `app/schemas/`: Pydantic request and response schemas.

## Running Locally

1. Create and activate a Python 3.12 virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Configure environment variables in `.env` (copy from `../.env.example`).

3. Run database migrations:
   ```bash
   alembic upgrade head
   ```

4. Start the development server:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

5. Verify health:
   ```bash
   curl http://localhost:8000/api/v1/health
   ```

6. Run tests and linting:
   ```bash
   pytest
   ruff check .
   lint-imports
   ```
