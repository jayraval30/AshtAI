# Monitoring & Observability

## Infrastructure Metrics
- FastAPI Health: exposed at `/health` and `/api/v1/health`.
- PostgreSQL & Redis monitoring: via standard exporters (Prometheus node/postgres/redis exporters).

## Logging Standards
- Structured JSON logging across all backend routes and modules.
- Trace propagation via `X-Correlation-ID` header.
