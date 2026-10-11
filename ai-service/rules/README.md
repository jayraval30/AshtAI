# Astrological Rules Directory

This directory stores versioned, human-auditable YAML rule sets evaluated deterministically by `ai-service/app/rules/engine.py`.

## Files
- `career.yaml`: Professional status, authority, 10th house combinations.
- `marriage.yaml`: 7th house, Venus, Jupiter aspects, relationship harmony.
- `education.yaml`: 4th & 5th houses, Mercury, Jupiter, learning.
- `dasha_effects.yaml`: Classical effects for Mahadashas and sub-periods.
- `yogas.yaml`: Major planetary yogas (Gaja Kesari, Budhaditya, Raja Yogas).

## Standards
Every rule must include:
- Unique `id`
- `version`
- `tradition` (e.g. Parashari, Jaimini)
- `condition`
- `interpretation`
- `source_reference` matching a known classical text
