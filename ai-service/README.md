# AI Service

Explainable AI Astrologer service powered by Python 3.12, FastAPI, versioned YAML rules, and PostgreSQL (`pgvector`) RAG.

## Responsibilities
- 9-step prediction pipeline orchestration
- Classification of astrological intent, topic, and time window
- Deterministic factor selection based on user query
- Evaluation of versioned astrological rules (`rules/*.yaml`)
- Retrieval-Augmented Generation (RAG) over classical Vedic corpus
- Composition and validation of LLM requests (enforces zero arithmetic hallucination and strict citations)
- Multilingual translation and output control (`en`, `gu`, `hi`)
- Safety filtering, fatalistic prediction prevention, and prompt injection defense

## Running Locally

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Configure environment variables in `.env` (refer to root `.env.example`).

3. Start the service:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload
   ```

4. Health check:
   ```bash
   curl http://localhost:8002/health
   ```

5. Run test suite:
   ```bash
   pytest
   ```
