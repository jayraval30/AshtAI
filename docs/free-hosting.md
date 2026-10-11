# Free-Tier Hosting Guide — Astro Platform

> **Warning:** Free-tier limits, quotas, and terms of service change frequently across cloud providers. Always check the latest provider pricing and usage caps before deploying.

This guide outlines a 100% free deployment architecture for Astro Platform. No credit cards or paid API subscriptions are necessary to deploy and run the system.

---

## 1. Architecture Overview

| Component | Free Provider Options | Free Tier Details | Notes & Limitations |
| :--- | :--- | :--- | :--- |
| **Frontend** | Vercel, Netlify, Cloudflare Pages | Free static site hosting & unlimited bandwidth | Connects to GitHub repository with automatic CI/CD preview builds. |
| **Backend** | Render, Koyeb, Fly.io | Free container runtime (0.1–0.5 vCPU, 512MB RAM) | Subject to cold starts after inactivity. Memory constraints require embedding optimization. |
| **Database** | Neon, Supabase | Free serverless PostgreSQL 16 with `pgvector` & `pg_trgm` | Neon provides 0.5 GiB storage and branching; Supabase provides 500MB DB. |
| **CI / CD** | GitHub Actions | 2,000 free minutes/month (unlimited for public repos) | Runs linting (`ruff`), import boundary checks, and automated unit tests (`pytest`). |
| **Local Dev** | Docker Desktop / Podman | Local containers | Runs PostgreSQL + pgvector and optional local Ollama offline. |

---

## 2. Component Details & Free-Tier Optimization

### Frontend (React + TypeScript + Vite)
- Deploy using **Cloudflare Pages** or **Vercel**.
- Build command: `npm run build` (output directory: `dist`).
- Environment variable:
  - `VITE_API_BASE_URL`: URL of the hosted backend (e.g. `https://astro-backend.onrender.com/api/v1`).

### Backend (FastAPI Modular Monolith)
- Deploy as a Docker container on **Render** (Free Web Service) or **Koyeb** (Free Eco instance).
- **Cold Starts:** Free instances spin down when idle for 15 minutes. The initial request may take 30–50 seconds to warm up.
- **Memory Limits (512MB RAM):**
  - Running a full local `sentence-transformers` embedding model alongside PyTorch inside 512MB RAM can trigger an Out-Of-Memory (OOM) error on low-tier hosts.
  - **Optimization Strategy:**
    1. **Precompute Chunk Embeddings Offline:** Generate chunk embeddings on your local machine using `scripts/` and upload pre-computed vectors to the remote Neon/Supabase database.
    2. **Runtime Query Embedding:** At runtime, either use a lightweight model (e.g. `all-MiniLM-L6-v2` or `paraphrase-multilingual-MiniLM-L12-v2` with quantized CPU execution) or delegate short query inference to a free hosted provider.
    3. **LLM Provider:** Configure `LLM_PROVIDER=groq` with a free Groq API key for zero-cost cloud inference without hosting a local model on the container.

### Database (PostgreSQL with pgvector)
- **Neon Serverless Postgres** or **Supabase Free Tier**:
  - Both natively support `pgvector` and `pg_trgm` extensions.
  - Run database migrations:
    ```bash
    alembic upgrade head
    ```
  - Connection string format:
    `postgresql+asyncpg://user:password@ep-xyz.neon.tech/astro_db?ssl=require`

### Offline Place Resolution
- Run `python scripts/load_places.py` against the remote database once during deployment to seed cities, eliminating any need for Google Maps, Mapbox, or paid geocoding APIs.

---

## 3. Deployment Checklist

- [ ] Create free PostgreSQL instance on Neon or Supabase and enable `pgvector`.
- [ ] Configure `DATABASE_URL` and `JWT_SECRET` on backend host.
- [ ] Set `LLM_PROVIDER=groq` and provide free `LLM_API_KEY` (or connect to hosted Ollama).
- [ ] Run `alembic upgrade head`.
- [ ] Deploy frontend to Cloudflare Pages / Vercel pointing to backend `/api/v1`.
