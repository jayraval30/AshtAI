# Monitoring & Observability

## Infrastructure Metrics
- Spring Boot Actuator: exposed at `/actuator/health`, `/actuator/metrics`, `/actuator/prometheus`.
- FastAPI Health: exposed at `/health`.
- PostgreSQL & Redis monitoring: via standard exporters (Prometheus node/postgres/redis exporters).

## Logging Standards
- Structured JSON logging across all backend and microservice endpoints.
- Trace propagation via `X-Correlation-ID` header.
