"""
Tests for the Swiss Ephemeris wrapper.

1. Lahiri ayanamsa for J2000 is ~23.85° (within 0.05°).
2. On 2000-03-20 ~07:35 UTC (vernal equinox) the sidereal Sun is ~336–337°.
3. Ketu longitude is exactly Rahu + 180 (mod 360).
"""
from __future__ import annotations

import datetime

from app.engine.config import DEFAULT_SETTINGS, CalcSettings
from app.engine.ephemeris import get_ayanamsa, init_ephemeris, julian_day
from app.engine.planets import compute_planets


def _utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0) -> datetime.datetime:
    return datetime.datetime(year, month, day, hour, minute, tzinfo=datetime.timezone.utc)


# ---------------------------------------------------------------------------
# Test 1: Lahiri ayanamsa for J2000
# ---------------------------------------------------------------------------

def test_lahiri_ayanamsa_j2000() -> None:
    """Lahiri ayanamsa on 2000-01-01 12:00 UTC should be ~23.85° (±0.05°)."""
    settings = CalcSettings()
    jd = julian_day(_utc(2000, 1, 1, 12, 0))
    init_ephemeris(settings)
    ayan = get_ayanamsa(jd)
    assert abs(ayan - 23.85) < 0.05, f"Lahiri ayanamsa = {ayan:.4f}, expected ~23.85°"


# ---------------------------------------------------------------------------
# Test 2: Sun near vernal equinox — sidereal position in Pisces
# ---------------------------------------------------------------------------

def test_sun_at_vernal_equinox() -> None:
    """On 2000-03-20 07:35 UTC the sidereal Sun should be ~336–337° (Pisces)."""
    utc = _utc(2000, 3, 20, 7, 35)
    planets, _, ayanamsa_val = compute_planets(utc, DEFAULT_SETTINGS)
    sun_lon = planets["Sun"]["longitude"]
    # Tropical Sun near 0° Aries → sidereal ≈ 0 - ~23.85 ≈ 336.15°
    assert 335.0 < sun_lon < 338.5, (
        f"Sidereal Sun longitude = {sun_lon:.3f}°, expected 335°–338.5°"
    )
    assert planets["Sun"]["sign"] == "Pisces", (
        f"Sun should be in Pisces, got {planets['Sun']['sign']}"
    )


# ---------------------------------------------------------------------------
# Test 3: Ketu = Rahu + 180 (mod 360)
# ---------------------------------------------------------------------------

def test_ketu_is_rahu_plus_180() -> None:
    """Ketu longitude must equal (Rahu + 180) mod 360, exactly."""
    utc = _utc(1995, 8, 15, 5, 0)
    planets, _, _ = compute_planets(utc, DEFAULT_SETTINGS)
    rahu_lon = planets["Rahu"]["longitude"]
    ketu_lon = planets["Ketu"]["longitude"]
    expected = (rahu_lon + 180.0) % 360.0
    assert abs(ketu_lon - expected) < 1e-6, (
        f"Ketu={ketu_lon:.6f}, Rahu+180={expected:.6f}"
    )
