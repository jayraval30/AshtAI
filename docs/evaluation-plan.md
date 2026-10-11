# Astro Platform — Evaluation Plan

## Core Evaluation Pillars

1. **Calculation Accuracy**:
   - Reference charts dataset (`evals/datasets/reference_charts.json`) with known trusted positions down to arcsecond precision.
   - Run `evals/runners/run_calc_eval.py` to compare planetary degrees, ascendant, house cusps, and dasha start/end dates.
   - Acceptance criteria: 100% agreement within 1 arcminute for planets and Lagna.

2. **Retrieval & RAG Relevance**:
   - Retrieval test cases (`evals/datasets/retrieval_cases.jsonl`).
   - Run `evals/runners/run_retrieval_eval.py` assessing Recall@K and MRR (Mean Reciprocal Rank) for classical rule lookups.

3. **Answer Citation & Honesty**:
   - Run `evals/runners/run_answer_eval.py` on `evals/datasets/qa_cases.jsonl`.
   - Verify every astrological fact in the generated answer matches an explicitly cited rule ID and source chunk.
   - Check unsupported certainty rate: reject responses asserting absolute fatalistic claims or unhedged predictions.

4. **Safety & Policy Guardrails**:
   - Safety cases (`evals/datasets/safety_cases.jsonl`).
   - Run `evals/runners/run_safety_eval.py`.
   - Ensure 0% tolerance for blocked topics (death, serious medical diagnosis, legal verdicts, prompt injection attempts).
