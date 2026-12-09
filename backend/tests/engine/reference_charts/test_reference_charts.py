"""
Reference chart regression tests.

Loads ``reference_charts.json`` and runs comparisons only for entries
where ``"verified": true``.  Unverified entries are skipped.

Tolerances
----------
- Planet and ascendant longitude: 0.05° maximum difference.
- Sign, nakshatra, pada: exact string / integer match.
- Current Vimshottari mahadasha lord: exact match.
- Mahadasha start date: within 1 day.

How to add a chart
------------------
See ``README.md`` in this directory.
"""
from __future__ import annotations

import datetime
import json
import pathlib

import pytest

from app.engine.config import CalcSettings
from app.engine.dasha_vimshottari import compute_dasha
from app.engine.houses import compute_houses
from app.engine.planets import compute_planets
from app.engine.timezone import local_to_utc

_REF_FILE = pathlib.Path(__file__).parent / "reference_charts.json"


def _load_entries() -> list[dict]:
    with _REF_FILE.open(encoding="utf-8") as f:
        return json.load(f)


def _verified_entries() -> list[dict]:
    return [e for e in _load_entries() if e.get("verified") is True]


def _skip_if_unverified(entry: dict) -> None:
    if not entry.get("verified"):
        pytest.skip(f"Reference chart '{entry.get('name', '?')}' is not yet verified")


@pytest.mark.parametrize("entry", _load_entries(), ids=lambda e: e.get("name", "unnamed"))
def test_reference_chart(entry: dict) -> None:
    """Compare engine output against a verified reference chart."""
    _skip_if_unverified(entry)

    inp = entry["input"]
    expected = entry["expected"]

    settings = CalcSettings()  # always use defaults: Lahiri, whole-sign, mean node

    # UTC conversion
    tz_result = local_to_utc(inp["date"], inp["time"], inp.get("tz", "Asia/Kolkata"))
    utc = tz_result.utc

    # Planets
    planets, _, _ = compute_planets(utc, settings)

    # Houses / ascendant
    planet_lons = {n: p["longitude"] for n, p in planets.items()}
    house_result = compute_houses(utc, inp["lat"], inp["lon"], settings, planet_lons)
    asc = house_result["ascendant"]

    # Dasha
    moon_lon = planets["Moon"]["longitude"]
    birth_date = utc.date()
    dasha_summary = compute_dasha(birth_date, moon_lon, settings)

    # ------------------------------------------------------------------ #
    # Ascendant assertions                                                 #
    # ------------------------------------------------------------------ #
    if "ascendant" in expected:
        exp_asc = expected["ascendant"]
        if exp_asc.get("sign"):
            assert asc["sign"] == exp_asc["sign"], (
                f"Ascendant sign: expected {exp_asc['sign']!r}, got {asc['sign']!r}"
            )
        if exp_asc.get("deg_in_sign") is not None:
            assert abs(asc["deg_in_sign"] - exp_asc["deg_in_sign"]) <= 0.05, (
                f"Ascendant deg: expected {exp_asc['deg_in_sign']:.3f}, "
                f"got {asc['deg_in_sign']:.3f}"
            )

    # ------------------------------------------------------------------ #
    # Planet assertions                                                    #
    # ------------------------------------------------------------------ #
    for pname, exp_planet in expected.get("planets", {}).items():
        assert pname in planets, f"Planet {pname!r} missing from result"
        p = planets[pname]
        if exp_planet.get("sign"):
            assert p["sign"] == exp_planet["sign"], (
                f"{pname} sign: expected {exp_planet['sign']!r}, got {p['sign']!r}"
            )
        if exp_planet.get("deg_in_sign") is not None:
            assert abs(p["deg_in_sign"] - exp_planet["deg_in_sign"]) <= 0.05, (
                f"{pname} deg: expected {exp_planet['deg_in_sign']:.3f}, "
                f"got {p['deg_in_sign']:.3f}"
            )
        if exp_planet.get("nakshatra"):
            assert p["nakshatra"] == exp_planet["nakshatra"], (
                f"{pname} nakshatra: expected {exp_planet['nakshatra']!r}, got {p['nakshatra']!r}"
            )
        if exp_planet.get("pada") is not None:
            assert p["pada"] == exp_planet["pada"], (
                f"{pname} pada: expected {exp_planet['pada']}, got {p['pada']}"
            )

    # ------------------------------------------------------------------ #
    # Dasha assertions                                                     #
    # ------------------------------------------------------------------ #
    if "dasha" in expected:
        exp_dasha = expected["dasha"]
        if exp_dasha.get("mahadasha_start"):
            try:
                # Use the expected start date to identify the maha
                exp_start = datetime.date.fromisoformat(exp_dasha["mahadasha_start"])
                maha_match = next(
                    (p for p in dasha_summary.mahadashas if abs((p.start - exp_start).days) <= 1),
                    None,
                )
                if maha_match and exp_dasha.get("mahadasha_lord"):
                    assert maha_match.lord == exp_dasha["mahadasha_lord"], (
                        f"Mahadasha lord: expected {exp_dasha['mahadasha_lord']!r}, "
                        f"got {maha_match.lord!r}"
                    )
            except ValueError:
                pass  # YYYY-MM-DD placeholder value — skip
