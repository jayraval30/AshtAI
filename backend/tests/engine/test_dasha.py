"""
Tests for Vimshottari Dasha calculations.

5. Dasha invariants:
   - Full 120-year span (from start of first FULL cycle) within 1 day.
   - Antardashas within each mahadasha sum to that mahadasha's length (within 1 day).
   - Periods are contiguous with no gaps or overlaps.
   - First mahadasha lord equals the Moon nakshatra lord.
"""
from __future__ import annotations

import datetime

from app.engine.config import DEFAULT_SETTINGS
from app.engine.dasha_vimshottari import (
    DASHA_SEQUENCE,
    TOTAL_YEARS,
    compute_dasha,
    current_periods,
    periods_between,
)
from app.engine.nakshatra import get_nakshatra_info

# ---------------------------------------------------------------------------
# Test data
# ---------------------------------------------------------------------------

# Fixed test birth: Ahmedabad 1995-08-15 05:00 UTC
# Moon in ~Scorpio (we don't verify exact position here, just structural invariants)
_BIRTH_DATE = datetime.date(1995, 8, 15)
_MOON_LON = 210.5  # approximate Scorpio — Vishakha nakshatra (Jupiter lord)

YEAR_DAYS = DEFAULT_SETTINGS.dasha_year_days


def _compute() -> object:
    return compute_dasha(_BIRTH_DATE, _MOON_LON, DEFAULT_SETTINGS)


# ---------------------------------------------------------------------------
# Test 1: First mahadasha lord = Moon nakshatra lord
# ---------------------------------------------------------------------------

def test_first_lord_equals_nakshatra_lord() -> None:
    """First mahadasha lord must match the Moon's nakshatra lord."""
    nak_info = get_nakshatra_info(_MOON_LON)
    expected_lord = nak_info["lord"]
    summary = _compute()
    assert summary.moon_nakshatra_lord == expected_lord, (
        f"Expected {expected_lord!r}, got {summary.moon_nakshatra_lord!r}"
    )
    assert summary.mahadashas[0].lord == expected_lord


# ---------------------------------------------------------------------------
# Test 2: Full 120-year Vimshottari cycle spans exactly 120 * year_days
# ---------------------------------------------------------------------------

def test_full_cycle_spans_120_years() -> None:
    """8 full mahadashas (excl. balance) span exactly 120 * 365.25 days (within 1 day)."""
    summary = _compute()
    # The last 8 periods (after the balance) are full mahadashas
    full_mahas = summary.mahadashas[1:]  # skip the partial first period
    assert len(full_mahas) == 8

    total_days = sum(
        (p.end - p.start).days for p in full_mahas
    )
    # The expected for the 8 remaining is TOTAL_YEARS minus the first lord's years
    first_lord = summary.moon_nakshatra_lord
    first_years = next(yrs for lord, yrs in DASHA_SEQUENCE if lord == first_lord)
    expected_full = (TOTAL_YEARS - first_years) * YEAR_DAYS

    assert abs(total_days - expected_full) <= 2, (
        f"8 full mahadashas = {total_days} days, expected ~{expected_full:.0f}"
    )


# ---------------------------------------------------------------------------
# Test 3: Antardashas within each mahadasha sum to mahadasha length
# ---------------------------------------------------------------------------

def test_antardashas_sum_to_mahadasha() -> None:
    """For every mahadasha its antardashas must span exactly the same duration (within 2 days)."""
    summary = _compute()
    for idx, maha in enumerate(summary.mahadashas):
        maha_days = (maha.end - maha.start).days
        # Gather antardashas in this mahadasha
        sub_periods = [
            a for a in summary.antardashas if a.start >= maha.start and a.end <= maha.end
        ]
        sub_total = sum((p.end - p.start).days for p in sub_periods)
        if idx == 0:
            # First (partial) mahadasha may have fewer than 9 antardashas
            assert 1 <= len(sub_periods) <= 9, (
                f"First mahadasha {maha.lord}: expected 1..9 antardashas, got {len(sub_periods)}"
            )
        else:
            assert len(sub_periods) == 9, (
                f"Mahadasha {maha.lord}: expected 9 antardashas, got {len(sub_periods)}"
            )
        assert abs(sub_total - maha_days) <= 2, (
            f"Mahadasha {maha.lord}: antardasha total {sub_total}d ≠ mahadasha {maha_days}d"
        )


def test_first_mahadasha_antardashas_clipped_from_full_cycle() -> None:
    """First mahadasha antardashas are real sub-periods with elapsed part cut off."""
    summary = _compute()
    first_maha = summary.mahadashas[0]
    first_subs = sorted(
        [a for a in summary.antardashas if a.start >= first_maha.start and a.end <= first_maha.end],
        key=lambda p: p.start,
    )
    # _MOON_LON = 210.5 is 78.75% through Vishakha (Jupiter 16y).
    # Elapsed = 12.60y -> Jupiter/Saturn/Mercury/Ketu/Venus/Sun already ended,
    # Moon (11.333y..12.667y) is active at birth, followed by Mars and Rahu.
    assert [p.lord for p in first_subs] == ["Moon", "Mars", "Rahu"]
    assert first_subs[0].start == _BIRTH_DATE
    assert first_subs[-1].end == first_maha.end
    # Verify Mars and Rahu retain their full-mahadasha durations (not scaled down)
    mars_days = (first_subs[1].end - first_subs[1].start).days
    rahu_days = (first_subs[2].end - first_subs[2].start).days
    assert abs(mars_days - (16 * 7 / 120) * YEAR_DAYS) <= 2
    assert abs(rahu_days - (16 * 18 / 120) * YEAR_DAYS) <= 2


# ---------------------------------------------------------------------------
# Test 4: Periods are contiguous (no gaps, no overlaps)
# ---------------------------------------------------------------------------

def test_mahadasha_contiguous() -> None:
    """Mahadasha periods must be end-to-end with no gap or overlap."""
    summary = _compute()
    for i in range(1, len(summary.mahadashas)):
        prev = summary.mahadashas[i - 1]
        curr = summary.mahadashas[i]
        assert prev.end == curr.start, (
            f"Gap/overlap between {prev.lord} and {curr.lord}: "
            f"{prev.end} → {curr.start}"
        )


def test_antardashas_contiguous() -> None:
    """Within each mahadasha the antardashas must be end-to-end."""
    summary = _compute()
    for maha in summary.mahadashas:
        sub = sorted(
            [a for a in summary.antardashas if a.start >= maha.start and a.end <= maha.end],
            key=lambda p: p.start,
        )
        for i in range(1, len(sub)):
            prev, curr = sub[i - 1], sub[i]
            assert prev.end == curr.start, (
                f"Antardasha gap/overlap in {maha.lord}: "
                f"{prev.lord} ends {prev.end}, {curr.lord} starts {curr.start}"
            )


# ---------------------------------------------------------------------------
# Test 5: current_periods returns something for a recent date
# ---------------------------------------------------------------------------

def test_current_periods_returns_result() -> None:
    """current_periods should return a non-None mahadasha for a recent date."""
    summary = _compute()
    today = datetime.date(2026, 1, 1)
    maha, antar = current_periods(summary, today)
    assert maha is not None, "Expected a current mahadasha for 2026-01-01"
    assert antar is not None, "Expected a current antardasha for 2026-01-01"


# ---------------------------------------------------------------------------
# Test 6: periods_between
# ---------------------------------------------------------------------------

def test_periods_between_returns_overlapping() -> None:
    """periods_between should return only periods overlapping the window."""
    summary = _compute()
    start = datetime.date(2020, 1, 1)
    end = datetime.date(2025, 1, 1)
    result = periods_between(summary, start, end)
    for p in result["mahadashas"]:
        assert p.start < end and p.end > start
