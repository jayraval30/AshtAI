# NAKS / AshtAI Master Upgrade Progress Log

Tradition: **Parashari, Lahiri, whole-sign, mean node** | Languages: **EN / GU / HI**
Current `ENGINE_VERSION`: **`1.4.0`**

---

## Stage 1: Correctness & Canonical Natal Snapshot — **DONE**
- Created [natal.py](file:///e:/NAKS/backend/app/engine/natal.py) with frozen `NatalSnapshot`, explicitly separating `AtBirthMoment` (tithi, nakshatra, pada, yoga, karana at exact birth instant) from `AtSunrise` (`vara_at_sunrise`, sunrise, sunset).
- Shared `VARA_INFO`, `TITHI_NAMES`, `YOGA_NAMES`, `MOVABLE_KARANAS`, and `karana_name` between `natal.py` and `panchang.py` (removed duplicate constants in `panchang.py`).
- Added `compute_birth_time_sensitivity` (exact Lagna boundary binary search + Moon nakshatra/pada/dasha lord minutes-to-change + 30-minute warnings).
- Wired `NatalSnapshot` into [chart_service.py](file:///e:/NAKS/backend/app/services/chart_service.py) and [chart.py](file:///e:/NAKS/backend/app/engine/schemas/chart.py) (`julian_day`, `sidereal_time`, `natal_panchang`, `sensitivity`), and bumped `ENGINE_VERSION` to `1.4.0`.
- Fixed [LifeReportPage.tsx](file:///e:/NAKS/frontend/src/features/birth-chart/LifeReportPage.tsx) to read "Panchang at Birth" strictly from `chart.natal_panchang` instead of sunrise-based daily Panchang.
- Added [CalculationPassportCard.tsx](file:///e:/NAKS/frontend/src/features/birth-chart/CalculationPassportCard.tsx) and [BirthTimeSensitivityCard.tsx](file:///e:/NAKS/frontend/src/features/birth-chart/BirthTimeSensitivityCard.tsx) to [BirthChartPage.tsx](file:///e:/NAKS/frontend/src/features/birth-chart/BirthChartPage.tsx) with full EN/GU/HI translations in [i18n.ts](file:///e:/NAKS/frontend/src/i18n/i18n.ts).
- Added 500+ seeded invariant & boundary tests ([test_natal_invariants.py](file:///e:/NAKS/backend/tests/engine/test_natal_invariants.py)) and cross-surface API consistency tests ([test_natal_consistency_api.py](file:///e:/NAKS/backend/tests/api/test_natal_consistency_api.py)).
- Created [VERIFICATION.md](file:///e:/NAKS/docs/VERIFICATION.md) with `UNVERIFIED` reference entries.

---

## Stage 2: Design System & Complete Visual Redesign — **OPEN**
- Design tokens, typography (fontsource serif/sans + Noto Gujarati/Devanagari), sidebar/bottom-tab app shell, command palette (Ctrl+K), reusable UI primitives, framer-motion transitions, ambient starfield SVG, full page redesigns, tabbed chart workspace, interactive North/South Indian charts.

## Stage 3: Parity Features — **OPEN**
- Bhava table & Chalit, Vimshottari pratyantar + Yogini dasha, Ashtakavarga, Shadbala, Yogas, Avakahada & Namakshar, Remedies & gemstones, Rashifal, Panchang additions (Choghadiya, Hora, festivals/vrat), Muhurta finder, Numerology.

## Stage 4: Differentiators — **OPEN**
- Evidence chips everywhere, unified Life Timeline, Today For You, Ask Your Chart, Synastry overlay, `.ics` calendar export, Share card, Privacy tools.

## Stage 5: Life Report (PDF) Upgrade — **OPEN**
- Add Calculation Passport, Bhava/Chalit, Yogas, Shadbala/Ashtakavarga, Remedies sections to `/profiles/:id/report`.

## Stage 6: Quality Pass — **OPEN**
- i18n completeness script, accessibility pass, code-splitting & lazy loading, SEO basics, `PROJECT_OVERVIEW.md` & `VERIFICATION.md` finalization.
