# Astro Platform

An AI-powered Vedic astrology platform providing traceable, reproducible birth chart calculations, timeline predictions, and an explainable AI astrologer.

## Repository Structure

- `frontend/`: React 18 + TypeScript + Vite + Tailwind CSS frontend application.
- `backend/`: Java 21 + Spring Boot 3 core backend API, authentication, snapshots, and service orchestration.
- `calc-service/`: Python 3.12 + FastAPI deterministic calculation engine powered by Swiss Ephemeris (`pyswisseph`).
- `ai-service/`: Python 3.12 + FastAPI intelligent pipeline for rule evaluation, knowledge retrieval (pgvector RAG), and explainable prediction generation.
- `docs/`: Technical specifications, ADRs, database schema, and calculation conventions.
- `evals/`: Evaluation datasets, test cases, and quality runners.
- `db/`: Database initialization scripts (pgvector, pg_trgm) and seed data.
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
   - Backend: [http://localhost:8080/health](http://localhost:8080/health) or [http://localhost:8080/actuator/health](http://localhost:8080/actuator/health)
   - Calc Service: [http://localhost:8001/health](http://localhost:8001/health)
   - AI Service: [http://localhost:8002/health](http://localhost:8002/health)
   - Frontend: [http://localhost:5173](http://localhost:5173)

For detailed architectural principles and guidelines, refer to [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md).
