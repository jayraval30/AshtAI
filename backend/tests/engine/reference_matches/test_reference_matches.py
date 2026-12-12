"""
Reference match regression tests against AstroSage Kundli Milan examples.

Loads ``reference_matches.json`` and executes assertions only for entries
where ``"verified": true``. Unverified placeholders are skipped.
"""
from __future__ import annotations

import json
import pathlib

import pytest

from app.engine.ashtakoota import compute_kundli_match
from app.engine.config import CalcSettings
from app.engine.divisional import compute_divisional
from app.engine.houses import compute_houses
from app.engine.planets import compute_planets
from app.engine.timezone import local_to_utc

_REF_FILE = pathlib.Path(__file__).parent / "reference_matches.json"


def _load_entries() -> list[dict]:
    with _REF_FILE.open(encoding="utf-8") as f:
        return json.load(f)


def _compute_chart_dict(inp: dict) -> dict:
    settings = CalcSettings()
    tz = local_to_utc(inp["date"], inp["time"], inp.get("tz", "Asia/Kolkata"))
    planets, _, _ = compute_planets(tz.utc, settings)
    lons = {name: p["longitude"] for name, p in planets.items()}
    houses = compute_houses(tz.utc, inp["lat"], inp["lon"], settings, lons)
    div = compute_divisional(lons, houses["ascendant"]["longitude"])
    return {
        "ascendant": houses["ascendant"],
        "planets": planets,
        "d9": div["D9"],
    }


@pytest.mark.parametrize("entry", _load_entries(), ids=lambda e: e.get("name", "unnamed"))
def test_reference_match(entry: dict) -> None:
    if not entry.get("verified"):
        pytest.skip(f"Reference match '{entry.get('name', '?')}' is not yet verified")

    chart_a = _compute_chart_dict(entry["partner_a"])
    chart_b = _compute_chart_dict(entry["partner_b"])
    result = compute_kundli_match(chart_a, chart_b)
    expected = entry["expected"]

    if "total_obtained" in expected:
        assert result["obtained_points"] == pytest.approx(expected["total_obtained"], abs=1e-6)

    koota_map = {k["key"]: k["obtained_points"] for k in result["kootas"]}
    for key, exp_val in expected.get("kootas", {}).items():
        assert koota_map[key] == pytest.approx(exp_val, abs=1e-6), f"Koota {key} mismatch"

    if "active_doshas" in expected:
        assert sorted(result["active_doshas"]) == sorted(expected["active_doshas"])

    if "manglik" in expected:
        exp_m = expected["manglik"]
        pa = result["manglik"]["partner_a"]
        pb = result["manglik"]["partner_b"]
        if "partner_a_is_manglik" in exp_m:
            assert pa["is_manglik"] == exp_m["partner_a_is_manglik"]
        if "partner_a_effective_manglik" in exp_m:
            assert pa["effective_manglik"] == exp_m["partner_a_effective_manglik"]
        if "partner_a_cancelled" in exp_m:
            assert pa["cancelled"] == exp_m["partner_a_cancelled"]
        if "partner_a_status" in exp_m:
            assert pa["status"] == exp_m["partner_a_status"]
        if "partner_b_is_manglik" in exp_m:
            assert pb["is_manglik"] == exp_m["partner_b_is_manglik"]
        if "partner_b_effective_manglik" in exp_m:
            assert pb["effective_manglik"] == exp_m["partner_b_effective_manglik"]
        if "partner_b_cancelled" in exp_m:
            assert pb["cancelled"] == exp_m["partner_b_cancelled"]
        if "partner_b_status" in exp_m:
            assert pb["status"] == exp_m["partner_b_status"]
