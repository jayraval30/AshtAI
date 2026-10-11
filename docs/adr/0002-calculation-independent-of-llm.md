# ADR 0002: Calculation Independent of LLM

## Status
Accepted

## Context
Large Language Models (LLMs) hallucinate mathematical calculations, orbital mechanics, planetary longitudes, and dasha dates with high frequency. Astrology users require exact mathematical reliability and reproducibility.

## Decision
All astronomical, planetary, house, and dasha computations are strictly offloaded to the deterministic `app/engine` module. The LLM is never allowed or prompted to compute planetary positions or dates. It receives structured, immutable chart factors as input facts and is constrained to explaining those facts against codified rules.

## Consequences
- 100% mathematical reproducibility.
- Saved readings are immutable snapshots linked to exact calculation engine versions.
- Zero arithmetic hallucination in predictions.
