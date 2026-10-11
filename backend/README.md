# Core Backend (Spring Boot 3 + Java 21)

Central orchestrator and sole public API gateway for Astro Platform.

## Responsibilities
- Public REST API versioned under `/api/v1`
- JWT authentication, session refresh, and BCrypt security
- User account lifecycle, data export (`/me/export`), and account deletion (`/me`)
- Birth profiles, coordinates, and timezone management
- Immutable chart snapshots and dasha timeline persistence
- Internal orchestration calling `calc-service` (:8001) and `ai-service` (:8002)
- Subscription plans, entitlements, and payment webhook handling
- Audit logging and admin rule/knowledge management

## Running Locally

1. Prerequisites:
   - Java 21 JDK
   - Apache Maven 3.9+
   - PostgreSQL 16 (with pgvector) and Redis 7 running locally or via Docker

2. Build and run tests:
   ```bash
   mvn clean test
   ```

3. Run Spring Boot application:
   ```bash
   mvn spring-boot:run -Dspring-boot.run.profiles=dev
   ```

4. Health check:
   - Custom health endpoint: [http://localhost:8080/health](http://localhost:8080/health)
   - Spring Boot Actuator: [http://localhost:8080/actuator/health](http://localhost:8080/actuator/health)
