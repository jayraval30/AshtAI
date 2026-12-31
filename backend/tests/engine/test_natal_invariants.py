"""
Invariant & boundary unit tests for NatalSnapshot, AtBirthMoment vs AtSunrise,
and Birth-Time Sensitivity across 500+ seeded charts.
"""
from __future__ import annotations

import datetime
import random

import swisseph as swe

from app.engine.config import CalcSettings
from app.engine.natal import (
    AtBirthMoment,
    AtSunrise,
    compute_natal_snapshot,
    compute_panchang_at_instant,
)
from app.engine.schemas.chart import ChartInput
from app.services.chart_service import compute_chart

_EDGE_CASES = [
    # Midnight, pre-sunrise, post-sunrise, high-latitude North, high-latitude South, equator
    ("1995-08-15", "00:00:00", 23.0225, 72.5714, "Asia/Kolkata"),
    ("1995-08-15", "04:15:00", 23.0225, 72.5714, "Asia/Kolkata"),
    ("1995-08-15", "10:30:00", 23.0225, 72.5714, "Asia/Kolkata"),
    ("2000-06-21", "01:00:00", 64.1466, -21.9426, "Atlantic/Reykjavik"),
    ("2000-12-21", "12:00:00", -54.8019, -68.3030, "America/Argentina/Ushuaia"),
    ("2026-03-20", "23:59:00", 1.3521, 103.8198, "Asia/Singapore"),
]


def _generate_500_cases() -> list[tuple[str, str, float, float, str]]:
    rng = random.Random(20261231)
    zones = ["Asia/Kolkata", "UTC", "Europe/London", "America/New_York", "Asia/Tokyo", "Australia/Sydney"]
    cases = list(_EDGE_CASES)
    start_ord = datetime.date(1940, 1, 1).toordinal()
    end_ord = datetime.date(2040, 12, 31).toordinal()
    while len(cases) < 505:
        d = datetime.date.fromordinal(rng.randint(start_ord, end_ord)).isoformat()
        hh = rng.randint(0, 23)
        mm = rng.randint(0, 59)
        ss = rng.randint(0, 59)
        lat = round(rng.uniform(-64.0, 64.0), 4)
        lon = round(rng.uniform(-179.0, 179.0), 4)
        tz = rng.choice(zones)
        cases.append((d, f"{hh:02d}:{mm:02d}:{ss:02d}", lat, lon, tz))
    return cases


def test_natal_invariants_over_500_seeded_charts() -> None:
    cases = _generate_500_cases()
    assert len(cases) >= 500

    nak_span = 360.0 / 27.0
    pada_span = 360.0 / 108.0

    for date_str, time_str, lat, lon, tz in cases:
        res = compute_chart(
            ChartInput(
                name="Invariant",
                date=date_str,
                time=time_str,
                lat=lat,
                lon=lon,
                tz=tz,
            )
        )
        assert res.natal_panchang is not None
        assert res.sensitivity is not None
        assert res.julian_day > 2400000.0
        assert len(res.sidereal_time) == 8

        at_birth = res.natal_panchang.at_birth
        moon = res.planets["Moon"]
        sun = res.planets["Sun"]
        asc = res.ascendant

        # 1. Birth-instant panchang nakshatra & pada == chart Moon nakshatra & pada == dasha Moon nakshatra
        assert at_birth.moon_nakshatra == moon.nakshatra
        assert at_birth.moon_pada == moon.pada
        assert res.dasha.moon_nakshatra == moon.nakshatra
        assert res.dasha.moon_nakshatra_lord == moon.nakshatra_lord

        # 2. Tithi == floor(((moon - sun) mod 360) / 12) + 1
        expected_tithi = int(((moon.longitude - sun.longitude) % 360.0) // 12.0) + 1
        assert at_birth.tithi_number == expected_tithi

        # 3. Nakshatra == floor(moon / 13.3333...) with exact pada
        expected_nak_idx = min(int(moon.longitude / nak_span), 26)
        expected_pada = min(int((moon.longitude % nak_span) / pada_span) + 1, 4)
        assert at_birth.moon_nakshatra_index == expected_nak_idx
        assert at_birth.moon_pada == expected_pada

        # 4. Sign, house, and degree consistency
        for pname, pdata in res.planets.items():
            assert pdata.sign_index == int(pdata.longitude // 30.0) % 12
            assert 0.0 <= pdata.deg_in_sign < 30.0
            expected_house = ((pdata.sign_index - asc.sign_index) % 12) + 1
            assert pdata.house == expected_house
            assert res.d1[pname].d1_sign == pdata.sign

        for h in res.houses:
            assert h.sign_index == (asc.sign_index + h.house - 1) % 12


def test_at_birth_moment_and_at_sunrise_types_are_distinct() -> None:
    assert not hasattr(AtBirthMoment, "vara_at_sunrise")
    assert not hasattr(AtSunrise, "tithi_number")
    assert not hasattr(AtSunrise, "moon_nakshatra")

    # Pre-sunrise vs post-sunrise in Ahmedabad on 1995-08-15 (Tuesday)
    pre = compute_natal_snapshot(
        datetime.datetime(1995, 8, 14, 22, 30, 0, tzinfo=datetime.timezone.utc),  # 04:00 IST Tue
        23.0225,
        72.5714,
        "Asia/Kolkata",
    )
    post = compute_natal_snapshot(
        datetime.datetime(1995, 8, 15, 4, 30, 0, tzinfo=datetime.timezone.utc),   # 10:00 IST Tue
        23.0225,
        72.5714,
        "Asia/Kolkata",
    )
    # 04:00 IST is before sunrise -> Vedic weekday is Monday (0), 10:00 IST is Tuesday (1)
    assert pre.at_sunrise.vara_at_sunrise["weekday_index"] == 0
    assert post.at_sunrise.vara_at_sunrise["weekday_index"] == 1


def test_nakshatra_exact_boundary_and_birth_time_sensitivity_warning() -> None:
    # Exact nakshatra boundary check: 293.333333...° is Shravana/Dhanishta boundary
    boundary_lon = 22 * (360.0 / 27.0)
    b_before = compute_panchang_at_instant(0.0, boundary_lon - 0.001)
    b_at = compute_panchang_at_instant(0.0, boundary_lon + 0.001)
    assert b_before.moon_nakshatra == "Shravana"
    assert b_before.moon_pada == 4
    assert b_at.moon_nakshatra == "Dhanishta"
    assert b_at.moon_pada == 1

    # Find a real UTC instant where Moon is within ~0.23° (~25 min) of Shravana/Dhanishta (293.3333°)
    swe.set_ephe_path("")
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    base = datetime.datetime(2026, 12, 14, 0, 0, 0, tzinfo=datetime.timezone.utc)
    # Scan forward by 6h steps until Moon crosses 293.3333°
    target_lon = 22 * (360.0 / 27.0)
    prev_dt = base
    prev_lon = compute_natal_snapshot(prev_dt, 23.0225, 72.5714, "Asia/Kolkata").at_birth.moon_longitude
    found_dt = None
    for step in range(1, 120):
        cur_dt = base + datetime.timedelta(hours=6 * step)
        cur_lon = compute_natal_snapshot(cur_dt, 23.0225, 72.5714, "Asia/Kolkata").at_birth.moon_longitude
        if prev_lon < target_lon <= cur_lon:
            # Binary search to ~15 minutes before boundary
            lo, hi = prev_dt, cur_dt
            for _ in range(16):
                mid = lo + (hi - lo) / 2
                m_lon = compute_natal_snapshot(mid, 23.0225, 72.5714, "Asia/Kolkata").at_birth.moon_longitude
                if m_lon < target_lon:
                    lo = mid
                else:
                    hi = mid
            found_dt = lo - datetime.timedelta(minutes=15)
            break
        prev_dt, prev_lon = cur_dt, cur_lon

    assert found_dt is not None
    snap = compute_natal_snapshot(found_dt, 23.0225, 72.5714, "Asia/Kolkata", CalcSettings())
    assert snap.at_birth.moon_nakshatra == "Shravana"
    assert snap.sensitivity.moon_nakshatra.within_30m is True
    assert snap.sensitivity.dasha_lord.within_30m is True
    assert snap.sensitivity.any_within_30m is True
    assert 5.0 <= snap.sensitivity.moon_nakshatra.minutes_to_change <= 25.0
    assert any("Shravana/Dhanishta" in w for w in snap.sensitivity.warnings)
