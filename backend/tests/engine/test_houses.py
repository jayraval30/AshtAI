"""
Tests for ascendant and whole-sign house calculations.

6. Whole-sign houses:
   - Planet in the ascendant's sign is in house 1.
   - House numbers run 1–12 with no repeats.
9. Polar latitude: latitude 80 raises a readable error.
"""
from __future__ import annotations

import datetime

import pytest

from app.engine.config import DEFAULT_SETTINGS
from app.engine.houses import compute_houses
from app.engine.planets import compute_planets


def _utc(year: int, month: int, day: int, hour: int = 5, minute: int = 0) -> datetime.datetime:
    return datetime.datetime(year, month, day, hour, minute, tzinfo=datetime.timezone.utc)


# Ahmedabad, 1995-08-15 05:00 UTC
_UTC = _utc(1995, 8, 15, 5, 0)
_LAT = 23.0225
_LON = 72.5714


def test_house_numbers_1_to_12() -> None:
    """House map must contain exactly keys 1–12, no repeats."""
    result = compute_houses(_UTC, _LAT, _LON)
    assert sorted(result["house_to_sign"].keys()) == list(range(1, 13))
    # Signs in houses must all be different (whole sign = each house is one sign)
    assert len(set(result["house_to_sign_index"].values())) == 12


def test_planet_in_asc_sign_is_house1() -> None:
    """Any planet in the ascendant's sign must be assigned to house 1."""
    planets_raw, _, _ = compute_planets(_UTC, DEFAULT_SETTINGS)
    planet_lons = {name: pd["longitude"] for name, pd in planets_raw.items()}
    result = compute_houses(_UTC, _LAT, _LON, DEFAULT_SETTINGS, planet_lons)

    asc_sign_idx = result["ascendant"]["sign_index"]

    for pname, pdata in planets_raw.items():
        if pdata["sign_index"] == asc_sign_idx:
            house = result["planet_houses"][pname]
            assert house == 1, (
                f"Planet {pname} in ascendant sign should be house 1, got {house}"
            )


def test_house_sequential_from_ascendant() -> None:
    """Houses should run sequentially from the ascendant sign."""
    result = compute_houses(_UTC, _LAT, _LON)
    asc_sign_idx = result["ascendant"]["sign_index"]
    for h in range(1, 13):
        expected_sign_idx = (asc_sign_idx + h - 1) % 12
        actual_sign_idx = result["house_to_sign_index"][h]
        assert actual_sign_idx == expected_sign_idx, (
            f"House {h}: expected sign index {expected_sign_idx}, got {actual_sign_idx}"
        )


def test_polar_latitude_raises() -> None:
    """Latitude 80° should raise ValueError with a readable message."""
    with pytest.raises(ValueError, match="polar"):
        compute_houses(_UTC, 80.0, 0.0)


def test_polar_latitude_south_raises() -> None:
    """Southern polar latitude -80° should also raise ValueError."""
    with pytest.raises(ValueError, match="polar"):
        compute_houses(_UTC, -80.0, 0.0)
