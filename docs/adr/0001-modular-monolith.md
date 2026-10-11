# ADR 0001: Modular Monolith Architecture

## Status
Accepted

## Context
We need a robust, maintainable architecture for a single-developer startup with ambition to scale to high traffic. Distributing every domain into separate microservices early introduces high operational friction, complex distributed tracing, network latency, and slow deployment cycles.

## Decision
Adopt a single Modular Monolith in FastAPI (Python 3.12) combining core domain services with dedicated internal modules:
1. `app/engine`: Deterministic planetary math and Swiss Ephemeris (`pyswisseph`) calculations.
2. `app/ai`: Explainable Vedic rules engine and pgvector RAG pipeline.
3. `app/services`: Orchestration and domain business logic.
4. `app/api`: HTTP endpoints.

Architectural boundaries are strictly validated using `import-linter`.

## Consequences
- Single primary database connection pool and transactional consistency.
- Zero network overhead between core API and calculation math.
- Straightforward local setup and rapid development velocity.
- Split into separate microservices only when load or team size demands it.
