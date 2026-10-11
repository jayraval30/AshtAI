# Security and Privacy Guidelines

## Golden Rules
1. **Birth Data Privacy**:
   - Birth dates, times, and exact coordinates are sensitive personal information.
   - All birth profile data is encrypted at rest and tied strictly to tenant user IDs.
   - User has full right to export (`GET /api/v1/me/export`) and complete right to erasure (`DELETE /api/v1/me`).

2. **Internal API Protection**:
   - `calc-service` and `ai-service` are internal microservices not exposed to the public internet.
   - All backend-to-service calls carry an `X-Internal-Api-Key` header verified by FastAPI middleware.

3. **Untrusted LLM Inputs & Prompt Injection Guard**:
   - Both user questions and retrieved text chunks are treated as untrusted data.
   - System prompts employ XML boundaries and strict delimiting.
   - An injection guard scanner detects jailbreak attempts, system override instructions, and prompt leaks before forwarding to the LLM.

4. **Zero Direct DB Access for AI**:
   - `ai-service` does not have write access to operational user data.
   - Reads against Postgres are scoped strictly to `knowledge_chunks` and embeddings.
