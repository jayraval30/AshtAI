# Security and Privacy Guidelines

## Golden Rules
1. **Birth Data Privacy**:
   - Birth dates, times, and exact coordinates are sensitive personal information.
   - All birth profile data is encrypted at rest and tied strictly to tenant user IDs.
   - User has full right to export (`GET /api/v1/me/export`) and complete right to erasure (`DELETE /api/v1/me`).

2. **Internal Module Boundary Protection**:
   - `app/engine` and `app/ai` are internal modules with strictly enforced import boundaries via `import-linter`.
   - The AI module does not accept direct arbitrary SQL execution.

3. **Untrusted LLM Inputs & Prompt Injection Guard**:
   - Both user questions and retrieved text chunks are treated as untrusted data.
   - System prompts employ XML boundaries and strict delimiting.
   - An injection guard scanner detects jailbreak attempts, system override instructions, and prompt leaks before forwarding to the LLM.

4. **Zero Direct DB Access for AI**:
   - `app/ai` does not have direct access to database models.
   - All input facts are passed through the service layer.
