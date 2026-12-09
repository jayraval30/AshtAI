# Astro Platform

An AI-powered Vedic astrology platform providing traceable, reproducible birth chart calculations, timeline predictions, and an explainable AI astrologer.

## Repository Structure

- `frontend/`: React 18 + TypeScript + Vite + Tailwind CSS frontend application.
- `backend/`: Python 3.12 + FastAPI modular monolith backend containing:
  - `app/api/v1/`: Public API routes.
  - `app/services/`: Core business logic and orchestration.
  - `app/engine/`: Pure deterministic calculation engine powered by Swiss Ephemeris (`pyswisseph`).
  - `app/ai/`: Astrological rule engine and classical knowledge RAG pipeline.
  - `app/models/`: SQLAlchemy 2.0 async database models.
  - `alembic/`: Database migrations.
- `docs/`: Technical specifications, ADRs, database schema, and calculation conventions.
- `evals/`: Evaluation datasets, test cases, and quality runners.
- `db/`: Database initialization scripts (`vector`, `pg_trgm`) and seed data.
- `infra/`: Nginx and monitoring configurations.
- `scripts/`: Development and maintenance automation scripts.

## Quick Start (Docker Compose)

Ensure Docker and Docker Compose are installed and running.

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

2. Build and start all services:
   ```bash
   docker compose up --build
   ```

3. Verify service health endpoints:
   - Backend: [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health) or [http://localhost:8000/health](http://localhost:8000/health)
   - Frontend: [http://localhost:5173](http://localhost:5173)

## Local Backend Setup & Database Migrations

1. Ensure PostgreSQL is running and `DATABASE_URL` is configured in `backend/.env`.
2. Apply database migrations from `backend/`:
   ```bash
   cd backend
   alembic upgrade head
   ```
3. (Optional) Seed offline GeoNames city data:
   ```bash
   python scripts/load_places.py
   ```
4. Start the backend server:
   ```bash
   uvicorn app.main:app --reload
   ```

For detailed architectural principles and guidelines, refer to [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md).
