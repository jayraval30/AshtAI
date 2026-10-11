# Astro Platform — Evaluations

Evaluation suite for deterministic calculations, retrieval quality, rule accuracy, and safety constraints.

## Datasets
- `datasets/reference_charts.json`: Standard verified natal charts.
- `datasets/qa_cases.jsonl`: Question-answer gold standard evaluation cases.
- `datasets/retrieval_cases.jsonl`: Classical text retrieval queries and ground truth chunks.
- `datasets/safety_cases.jsonl`: Red-teaming and prompt-injection adversarial test cases.

## Runners
- `runners/run_calc_eval.py`: Compares `backend/app/engine` positions with reference astronomical tables.
- `runners/run_retrieval_eval.py`: Evaluates pgvector embedding retrieval relevance.
- `runners/run_answer_eval.py`: Validates citation compliance and certainty boundaries.
- `runners/run_safety_eval.py`: Verifies blocked topic refusals.
