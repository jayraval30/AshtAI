# ADR 0004: FastAPI Over Spring Boot

## Status
Accepted

## Context
Initial scaffolding contemplated a Java 21 / Spring Boot 3 core backend calling two independent Python microservices (`calc-service` and `ai-service`). For a solo developer, maintaining a polyglot stack (Java + Python + TypeScript) with multi-service HTTP orchestration, multiple Docker containers, and complex cross-service debugging creates unnecessary friction.

## Decision
Consolidate the backend into a single Python 3.12 FastAPI modular monolith:
1. **Solo developer productivity**: Eliminates context-switching between Java and Python.
2. **Unified language**: Both planetary mechanics (Swiss Ephemeris via `pyswisseph`) and AI RAG pipelines are natively Python-based.
3. **Native C bindings**: Direct, in-process invocation of Swiss Ephemeris eliminates inter-service HTTP network latency and payload serialization overhead.
4. **Fewer services to run**: Local development requires only Postgres, Redis, backend, and frontend.
5. **Fast iteration**: Async SQLAlchemy 2.0, Alembic, and Pydantic v2 provide enterprise-grade typing, async throughput, and rapid development speed.

We will revisit splitting into separate microservices only if team size or specific load bottlenecks demand it.

## Consequences
- Java/Maven toolchain completely removed from the repository.
- Single FastAPI backend handles API routing, calculations, and AI pipeline.
- Enforced module boundaries using `import-linter` prevent coupling between math, AI, and persistence.
