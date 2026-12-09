"""
Vimshottari Dasha calculation engine.

120-year planetary period system based on the natal Moon's nakshatra.

Dasha order and years
---------------------
Ketu 7, Venus 20, Sun 6, Moon 10, Mars 7, Rahu 18, Jupiter 16, Saturn 19, Mercury 17
Total = 120 years

Algorithm
---------
1. Determine which nakshatra the natal Moon occupies.
2. The lord of that nakshatra is the *first mahadasha lord*.
3. The elapsed fraction of that nakshatra gives the *balance* of the first mahadasha.
4. From the end of the balance the full 9-lord cycle repeats in Vimshottari order.
5. Antardashas within each mahadasha run in the same lord order starting with the
   mahadasha lord, each proportional to the standard year ratios.

Year length
-----------
``dasha_year_days`` (default 365.25) controls all date arithmetic.
"""
from __future__ import annotations

import datetime
from typing import NamedTuple

from app.engine.config import DEFAULT_SETTINGS, CalcSettings
from app.engine.nakshatra import get_nakshatra_info

__all__ = [
    "DashaPeriod",
    "DashaSummary",
    "compute_dasha",
    "current_periods",
    "periods_between",
]

# Vimshottari order: (lord, total_years)
DASHA_SEQUENCE: list[tuple[str, int]] = [
    ("Ketu", 7),
    ("Venus", 20),
    ("Sun", 6),
    ("Moon", 10),
    ("Mars", 7),
    ("Rahu", 18),
    ("Jupiter", 16),
    ("Saturn", 19),
    ("Mercury", 17),
]
TOTAL_YEARS: int = 120  # sum of all dasha years


class DashaPeriod(NamedTuple):
    """A single mahadasha or antardasha period."""

    lord: str
    level: int          # 1 = mahadasha, 2 = antardasha
    start: datetime.date
    end: datetime.date
    years: float        # duration in dasha years (may be fractional for first period)


class DashaSummary(NamedTuple):
    """Complete Vimshottari dasha output for one chart."""

    moon_nakshatra: str
    moon_nakshatra_lord: str
    balance_days: float             # days remaining in first partial mahadasha
    mahadashas: list[DashaPeriod]   # up to 9 mahadashas covering ~120 years
    antardashas: list[DashaPeriod]  # all sub-periods within those mahadashas


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _add_days(d: datetime.date, days: float) -> datetime.date:
    """Add a fractional number of days to a date."""
    return d + datetime.timedelta(days=round(days))


def _lord_index(lord: str) -> int:
    """Return the 0-based position of *lord* in DASHA_SEQUENCE."""
    for i, (seq_lord, _) in enumerate(DASHA_SEQUENCE):
        if seq_lord == lord:
            return i
    raise ValueError(f"Unknown dasha lord: {lord!r}")


def _build_antardashas(
    maha_lord: str,
    maha_start: datetime.date,
    maha_end: datetime.date,
    maha_years: float,
    year_days: float,
) -> list[DashaPeriod]:
    """Build 9 contiguous antardashas that exactly fill the mahadasha."""
    maha_idx = _lord_index(maha_lord)
    total_days = (maha_end - maha_start).days
    periods: list[DashaPeriod] = []
    cum_years = 0.0
    start = maha_start
    for offset in range(9):
        idx = (maha_idx + offset) % 9
        sub_lord, sub_total_years = DASHA_SEQUENCE[idx]
        ad_years = maha_years * sub_total_years / TOTAL_YEARS
        cum_years += sub_total_years
        if offset == 8:
            end = maha_end
        else:
            end = maha_start + datetime.timedelta(
                days=round(total_days * cum_years / TOTAL_YEARS)
            )
        periods.append(
            DashaPeriod(lord=sub_lord, level=2, start=start, end=end, years=ad_years)
        )
        start = end
    return periods


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def compute_dasha(
    birth_date: datetime.date,
    moon_longitude: float,
    settings: CalcSettings = DEFAULT_SETTINGS,
) -> DashaSummary:
    """Compute the full Vimshottari dasha sequence from birth.

    Parameters
    ----------
    birth_date:
        Date of birth (or UTC birth date).
    moon_longitude:
        Sidereal Moon longitude in degrees [0, 360).
    settings:
        Calculation settings (uses ``dasha_year_days``).

    Returns
    -------
    DashaSummary
        Contains Moon nakshatra, first lord, balance days, mahadashas (level 1)
        and all antardashas (level 2).
    """
    year_days = settings.dasha_year_days

    nak_info = get_nakshatra_info(moon_longitude)
    moon_nak = nak_info["nakshatra"]
    first_lord = nak_info["lord"]
    progress = nak_info["progress"]  # fraction of nakshatra already elapsed at birth

    # Balance = fraction REMAINING in the birth nakshatra x mahadasha years
    first_idx = _lord_index(first_lord)
    first_total_years = DASHA_SEQUENCE[first_idx][1]
    balance_years = (1.0 - progress) * first_total_years
    balance_days = balance_years * year_days

    mahadashas: list[DashaPeriod] = []
    antardashas: list[DashaPeriod] = []
    cursor = birth_date

    # First (partial) mahadasha: the balance period
    first_end = _add_days(cursor, balance_days)
    mahadashas.append(
        DashaPeriod(lord=first_lord, level=1, start=cursor, end=first_end, years=balance_years)
    )
    # Build real antardashas for the FULL first mahadasha, then cut off elapsed part
    full_first_days = round(first_total_years * year_days)
    full_first_start = first_end - datetime.timedelta(days=full_first_days)
    raw_first_ads = _build_antardashas(
        first_lord, full_first_start, first_end, float(first_total_years), year_days
    )
    for ad in raw_first_ads:
        if ad.end <= birth_date:
            continue
        if ad.start < birth_date:
            clipped_days = (ad.end - birth_date).days
            antardashas.append(
                DashaPeriod(
                    lord=ad.lord,
                    level=2,
                    start=birth_date,
                    end=ad.end,
                    years=clipped_days / year_days,
                )
            )
        else:
            antardashas.append(ad)
    cursor = first_end

    # Remaining 8 lords in full-cycle order
    for offset in range(1, 9):
        idx = (first_idx + offset) % 9
        lord, total_years = DASHA_SEQUENCE[idx]
        days = total_years * year_days
        end = _add_days(cursor, days)
        mahadashas.append(
            DashaPeriod(lord=lord, level=1, start=cursor, end=end, years=total_years)
        )
        antardashas.extend(
            _build_antardashas(lord, cursor, end, float(total_years), year_days)
        )
        cursor = end

    return DashaSummary(
        moon_nakshatra=moon_nak,
        moon_nakshatra_lord=first_lord,
        balance_days=balance_days,
        mahadashas=mahadashas,
        antardashas=antardashas,
    )


def current_periods(
    summary: DashaSummary,
    on_date: datetime.date,
) -> tuple[DashaPeriod | None, DashaPeriod | None]:
    """Return the mahadasha and antardasha active on *on_date*."""
    maha = next(
        (p for p in summary.mahadashas if p.start <= on_date < p.end),
        None,
    )
    antar = next(
        (p for p in summary.antardashas if p.start <= on_date < p.end),
        None,
    )
    return maha, antar


def periods_between(
    summary: DashaSummary,
    start: datetime.date,
    end: datetime.date,
) -> dict[str, list[DashaPeriod]]:
    """Return all periods that overlap with the window ``[start, end)``."""

    def _overlaps(p: DashaPeriod) -> bool:
        return p.start < end and p.end > start

    return {
        "mahadashas": [p for p in summary.mahadashas if _overlaps(p)],
        "antardashas": [p for p in summary.antardashas if _overlaps(p)],
    }