# Astro Platform — API Contracts

## Public API (`backend` :8000)

Base URL: `/api/v1`

### Health
- `GET /health` or `GET /api/v1/health` — Service health check.

### Authentication & User
- `POST /auth/register` — Register a new user account.
- `POST /auth/login` — Authenticate and receive access + refresh tokens.
- `POST /auth/refresh` — Refresh access token using refresh token.
- `POST /auth/logout` — Invalidate current session.
- `GET /me` — Get authenticated user details.
- `PATCH /me` — Update user profile and preferences.
- `GET /me/export` — Export all user data (GDPR / privacy compliance).
- `DELETE /me` — Request complete account deletion.

### Profiles & Places
- `POST /profiles` — Create a birth profile.
- `GET /profiles` — List profiles owned by user.
- `GET /profiles/{id}` — Get profile by ID.
- `PATCH /profiles/{id}` — Update profile.
- `DELETE /profiles/{id}` — Remove profile.
- `GET /places/search?q=` — Geocoding place autocomplete.

### Charts & Timeline
- `POST /charts` — Calculate and create an immutable chart snapshot.
- `GET /charts/{id}` — Retrieve chart snapshot by ID.
- `GET /profiles/{id}/timeline?from=&to=` — Get dasha/transit timeline.

### AI Astrologer & Chat
- `POST /ask` — Submit a question and trigger the 9-step prediction pipeline.
- `GET /chat/sessions` — List user chat sessions.
- `GET /chat/sessions/{id}` — Get chat session message history.
- `GET /predictions` — List user prediction readings.
- `GET /predictions/{id}` — Get prediction detail with citations and rules.
- `POST /predictions/{id}/outcome` — Log user real-world outcome feedback.
- `POST /feedback` — Rate reading quality.

### Ancillary Vedic Tools
- `POST /matching` — Ashtakoota compatibility between two profiles.
- `GET /panchang?date=&place=` — Panchang details for date and location.
- `POST /rectification` — Birth time rectification questionnaire analysis.

### Subscriptions & Admin
- `GET /plans` — List available subscription tiers.
- `POST /subscriptions` — Initialize checkout/subscription.
- `POST /webhooks/payment` — Ingest payment provider webhook.
- `GET|POST|PUT /admin/rules` — Manage rule definitions (Admin role).
- `GET|POST|PUT /admin/knowledge` — Manage knowledge documents (Admin role).

> [!NOTE]
> There are no internal HTTP microservice APIs. Planetary calculations (`app/engine`) and AI pipeline execution (`app/ai`) run in-process within the FastAPI modular monolith.
