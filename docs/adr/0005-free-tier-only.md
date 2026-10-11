# ADR 0005: Free-Tier Only Local Development and Resource Policy

## Status
Accepted

## Context
Running and developing Vedic astrology and AI applications frequently introduces cost friction:
- Hosted LLM APIs (OpenAI, Anthropic) require credit cards and per-token charges.
- Vector database services (Pinecone) and embedding APIs create ongoing operational expenses.
- Geocoding and timezone APIs (Google Maps, Mapbox) charge per lookup.
- External cache and message brokers (managed Redis, paid payment webhooks) add complexity.

For local development and initial open deployment, the platform must run completely on free, open-source resources with zero credit card requirements.

## Decision
1. **LLM Provider Abstraction:**
   - Default provider is `ollama` (100% local, offline, free).
   - Hosted free option is `groq` (instant, free tier).
   - Swappable alternatives supported: `gemini`, `openrouter`.
   - Swap via environment variable: `LLM_PROVIDER=groq`.
2. **Local Multilingual Embeddings:**
   - Replaced hosted embedding APIs with local `sentence-transformers` (`paraphrase-multilingual-MiniLM-L12-v2`).
   - pgvector dimension configured to 384 by default.
   - Optional local cross-encoder reranker (`RERANKER_ENABLED=false` by default).
3. **Offline Geocoding and Timezones:**
   - City coordinates and timezones are resolved offline using a local `places` Postgres table loaded from GeoNames (`scripts/load_places.py`).
   - Timezones determined offline via `timezonefinder` and Python `zoneinfo` with historical Indian rules.
4. **Pluggable In-Process Caching & Rate Limiting:**
   - In-memory `TTLCache` and sliding window counters by default.
   - Redis is completely optional and started only if `--profile redis` or `REDIS_URL` is set.
5. **Deferred Paid Features:**
   - Paid subscriptions, Stripe/Razorpay webhooks, and WhatsApp digests are stubbed and marked `# DEFERRED: paid`, returning `501 Not Implemented`.
   - Free notification stubs provide `none`, `email`, and `telegram` providers.
6. **Licensing:**
   - Swiss Ephemeris is utilized under GNU AGPL-3.0 for free-resource and open-source operations.

## How to Swap Providers Later
- **To switch LLM:** Change `LLM_PROVIDER` in `.env` to `groq`, `gemini`, or `openrouter` and supply `LLM_API_KEY`.
- **To enable Redis:** Set `REDIS_URL=redis://localhost:6379` in `.env` and run `docker compose --profile redis up`.
- **To enable Reranking:** Set `RERANKER_ENABLED=true` in `.env`.
- **To enable Notifications:** Set `NOTIFY_PROVIDER=telegram` or `email` in `.env`.

## Consequences
- Zero financial barrier for local setup; local development only requires Docker.
- High privacy and offline capability when running with Ollama.
- Seamless upgrade path to paid or high-scale hosted tiers whenever needed.
