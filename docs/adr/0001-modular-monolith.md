# ADR 0001: Modular Monolith Architecture

## Status
Accepted

## Context
We need a robust, maintainable architecture for a single-developer startup with ambition to scale to high traffic. Distributing every domain into separate microservices early introduces high operational friction, complex distributed tracing, and slow deployment cycles.

## Decision
Adopt a Modular Monolith in Spring Boot 3 for all core domain logic (auth, profiles, charts, timeline, billing, admin), paired with two specialized, stateless Python microservices:
1. `calc-service`: Python wrapper for Swiss Ephemeris (`pyswisseph`).
2. `ai-service`: Python FastAPI for RAG, vector retrieval, and LLM orchestration.

## Consequences
- Single primary database and transactional boundary for business data.
- Easy to test and deploy locally via Docker Compose.
- Python services remain lightweight, focused, and independently scalable if computational load increases.
