"""
Unit tests for deterministic Parashari factors (app.engine.factors).
Covers all 3 verified reference charts and synthetic edge cases for:
- House lords & placements
- Planetary dignity (exalted, moolatrikona, own, friendly, neutral, enemy, debilitated)
- Functional nature per lagna
- Conjunctions and whole-sign graha drishti
- Combustion orbs (including Mercury/Venus retrograde orbs)
- Real-planet-only retrograde (never Rahu/Ketu)
- Yogas: Gajakesari, Budhaditya, Chandra-Mangala, 5 Panch Mahapurusha, Viparita Raja
- Current Mahadasha & Antardasha lord analysis & relation
"""
from __future__ import annotations

import json
import pathlib
from typing import Any, Dict

from app.engine.factors import (
    compute_parashari_factors,
    compute_planet_dignity,
    is_planet_combust,
)
from app.engine.schemas.chart import ChartInput
from app.services.chart_service import compute_chart

_REF_FILE = pathlib.Path(__file__).parent / "reference_charts" / "reference_charts.json"


def _compute_ref_chart(index: int) -> Dict[str, Any]:
    entries = json.loads(_REF_FILE.read_text(encoding="utf-8"))
    inp_raw = entries[index]["input"]
    chart_input = ChartInput(
        name=entries[index]["name"],
        date=inp_raw["date"],
        time=inp_raw["time"],
        lat=inp_raw["lat"],
        lon=inp_raw["lon"],
        tz=inp_raw["tz"],
        birth_time_accuracy="exact",
    )
    return compute_chart(chart_input).model_dump(mode="json")


def test_ahmedabad_1995_1030_known_truths():
    """Ahmedabad 1995-08-15 10:30: Virgo lagna, Mercury lord 1 in 12, Saturn own Aquarius, Venus combust."""
    chart = _compute_ref_chart(0)
    res = compute_parashari_factors(chart)

    assert res["lagna_sign"] == "Virgo"
    # Mercury is 1st and 10th lord, placed in Leo (house 12)
    assert res["house_lords"][1]["lord"] == "Mercury"
    assert res["house_lords"][1]["placed_house"] == 12
    assert "lord_1_in_12" in res["factors"]
    assert "lord_10_in_12" in res["factors"]

    # Saturn in Aquarius (29.68 deg -> own sign) in house 6
    assert res["planet_details"]["Saturn"]["sign"] == "Aquarius"
    assert res["planet_details"]["Saturn"]["dignity"] == "own"
    assert "dignity_own_saturn" in res["factors"]

    # Venus is combust (within 10 deg of Sun in Cancer)
    assert res["planet_details"]["Venus"]["combust"] is True
    assert "combust_venus" in res["factors"]
    assert chart["planets"]["Venus"]["combust"] is True
    assert chart["planets"]["Saturn"]["dignity"] == "own"

    # Mercury is NOT combust (Cancer 28 vs Leo 15 -> > 14 deg)
    assert res["planet_details"]["Mercury"]["combust"] is False
    assert "combust_mercury" not in res["factors"]

    # Rahu/Ketu NEVER reported as retrograde factors
    assert res["planet_details"]["Rahu"]["retrograde"] is False
    assert res["planet_details"]["Ketu"]["retrograde"] is False
    assert "retro_rahu" not in res["factors"]
    assert "retro_ketu" not in res["factors"]

    # Functional nature for Virgo lagna: Mercury & Venus benefic; Mars, Moon, Jupiter malefic
    assert res["planet_details"]["Mercury"]["functional_nature"] == "benefic"
    assert res["planet_details"]["Venus"]["functional_nature"] == "benefic"
    assert res["planet_details"]["Mars"]["functional_nature"] == "malefic"

    # Whole-sign aspects: Mars in house 1 aspects 4, 7, 8
    assert set(res["aspects"]["Mars"]) == {4, 7, 8}
    assert "aspect_mars_h7" in res["factors"]
    assert "aspect_mars_on_moon" in res["factors"]  # Moon in Pisces (house 7)

    # Conjunction: Sun & Venus in Cancer (house 11)
    assert "conj_sun_venus_h11" in res["factors"]

    # Viparita Raja Yoga (6th lord Saturn in 6; 12th lord Sun in 11? Wait: Sun is in 11, Saturn is 6th lord in 6 -> Harsha)
    assert "yoga_viparita_raja" in res["factors"]


def test_ahmedabad_1995_2230_night_birth():
    """Ahmedabad 1995-08-15 22:30: Aries lagna, Moon in Aries (1), Venus combust, Saturn own."""
    chart = _compute_ref_chart(1)
    res = compute_parashari_factors(chart)

    assert res["lagna_sign"] == "Aries"
    assert res["house_lords"][1]["lord"] == "Mars"
    assert res["house_lords"][1]["placed_house"] == 6  # Virgo is 6th from Aries
    assert "lord_1_in_6" in res["factors"]
    assert res["planet_details"]["Venus"]["combust"] is True
    assert "combust_venus" in res["factors"]
    assert res["planet_details"]["Saturn"]["dignity"] == "own"
    # Aries lagna functional benefics: Mars, Sun, Jupiter
    assert res["planet_details"]["Jupiter"]["functional_nature"] == "benefic"
    assert res["planet_details"]["Saturn"]["functional_nature"] == "malefic"
    # Ketu in Aries (house 1) conjunct Moon in Aries (house 1)
    assert "conj_moon_ketu_h1" in res["factors"]
    assert "retro_rahu" not in res["factors"]
    assert "retro_ketu" not in res["factors"]


def test_mumbai_1985_known_truths():
    """Mumbai 1985-08-15 10:30: Virgo lagna, Mars & Mercury combust, Gajakesari/Budhaditya/Chandra-Mangala."""
    chart = _compute_ref_chart(2)
    res = compute_parashari_factors(chart)

    assert res["lagna_sign"] == "Virgo"
    # Mars and Mercury are combust
    assert res["planet_details"]["Mars"]["combust"] is True
    assert res["planet_details"]["Mercury"]["combust"] is True
    assert "combust_mars" in res["factors"]
    assert "combust_mercury" in res["factors"]
    assert res["planet_details"]["Moon"]["combust"] is False

    # Dignities: Moon own (Cancer), Mars debilitated (Cancer), Jupiter debilitated (Capricorn), Saturn exalted (Libra)
    assert res["planet_details"]["Moon"]["dignity"] == "own"
    assert res["planet_details"]["Mars"]["dignity"] == "debilitated"
    assert res["planet_details"]["Jupiter"]["dignity"] == "debilitated"
    assert res["planet_details"]["Saturn"]["dignity"] == "exalted"

    # Yogas: Gajakesari (Moon Cancer, Jupiter Capricorn = 7th), Budhaditya (Sun+Merc Cancer), Chandra-Mangala (Moon+Mars Cancer)
    assert "yoga_gajakesari" in res["factors"]
    assert "yoga_budhaditya" in res["factors"]
    assert "yoga_chandra_mangala" in res["factors"]


def test_dignity_and_combustion_tables():
    assert compute_planet_dignity("Sun", "Aries", 10.0) == "exalted"
    assert compute_planet_dignity("Sun", "Leo", 10.0) == "moolatrikona"
    assert compute_planet_dignity("Sun", "Leo", 25.0) == "own"
    assert compute_planet_dignity("Sun", "Libra", 10.0) == "debilitated"
    assert compute_planet_dignity("Mercury", "Virgo", 10.0) == "exalted"
    assert compute_planet_dignity("Mercury", "Virgo", 18.0) == "moolatrikona"
    assert compute_planet_dignity("Mercury", "Virgo", 25.0) == "own"
    assert compute_planet_dignity("Jupiter", "Sagittarius", 5.0) == "moolatrikona"
    assert compute_planet_dignity("Jupiter", "Sagittarius", 20.0) == "own"

    # Retrograde tighter orbs for Mercury (12 vs 14) and Venus (8 vs 10)
    assert is_planet_combust("Mercury", 113.0, 100.0, retrograde=False) is True
    assert is_planet_combust("Mercury", 113.0, 100.0, retrograde=True) is False
    assert is_planet_combust("Venus", 109.0, 100.0, retrograde=False) is True
    assert is_planet_combust("Venus", 109.0, 100.0, retrograde=True) is False


def test_panch_mahapurusha_yogas_and_dasha_analysis():
    """Verifies all 5 Panch Mahapurusha yogas and dasha lord analysis/relation."""
    synthetic_chart: Dict[str, Any] = {
        "ascendant": {"sign": "Virgo", "sign_index": 5},
        "planets": {
            "Sun": {"name": "Sun", "sign": "Leo", "sign_index": 4, "deg_in_sign": 10.0, "house": 12, "retrograde": False},
            "Moon": {"name": "Moon", "sign": "Cancer", "sign_index": 3, "deg_in_sign": 15.0, "house": 11, "retrograde": False},
            "Mars": {"name": "Mars", "sign": "Capricorn", "sign_index": 9, "deg_in_sign": 10.0, "house": 5, "retrograde": False},
            "Mercury": {"name": "Mercury", "sign": "Virgo", "sign_index": 5, "deg_in_sign": 10.0, "house": 1, "retrograde": False},
            "Jupiter": {"name": "Jupiter", "sign": "Sagittarius", "sign_index": 8, "deg_in_sign": 5.0, "house": 4, "retrograde": False},
            "Venus": {"name": "Venus", "sign": "Pisces", "sign_index": 11, "deg_in_sign": 12.0, "house": 7, "retrograde": False},
            "Saturn": {"name": "Saturn", "sign": "Aquarius", "sign_index": 10, "deg_in_sign": 25.0, "house": 6, "retrograde": True},
            "Rahu": {"name": "Rahu", "sign": "Taurus", "sign_index": 1, "deg_in_sign": 5.0, "house": 9, "retrograde": True},
            "Ketu": {"name": "Ketu", "sign": "Scorpio", "sign_index": 7, "deg_in_sign": 5.0, "house": 3, "retrograde": True},
        },
        "dasha": {
            "current_mahadasha": {"lord": "Mercury", "start": "2020-01-01", "end": "2037-01-01"},
            "current_antardasha": {"lord": "Jupiter", "start": "2025-01-01", "end": "2027-04-01"},
        },
    }
    res = compute_parashari_factors(synthetic_chart)
    # Mercury in Virgo H1 -> Bhadra; Jupiter in Sagittarius H4 -> Hamsa; Venus in Pisces H7 -> Malavya
    assert "yoga_panch_mahapurusha_bhadra" in res["factors"]
    assert "yoga_panch_mahapurusha_hamsa" in res["factors"]
    assert "yoga_panch_mahapurusha_malavya" in res["factors"]
    # Mars in H5 (not Kendra) -> no Ruchaka; Saturn in H6 -> no Shasha
    assert "yoga_panch_mahapurusha_ruchaka" not in res["factors"]
    assert "yoga_panch_mahapurusha_shasha" not in res["factors"]
    assert "retro_saturn" in res["factors"]

    # Dasha analysis
    maha = res["dasha_analysis"]["mahadasha"]
    antar = res["dasha_analysis"]["antardasha"]
    rel = res["dasha_analysis"]["relation"]
    assert maha["houses_owned"] == [1, 10]
    assert maha["house_placed"] == 1
    assert maha["dignity"] == "exalted"
    assert antar["houses_owned"] == [4, 7]
    assert antar["house_placed"] == 4
    assert antar["dignity"] == "moolatrikona"
    assert rel["house_distance_from_maha"] == 4
    assert rel["relation_type"] == "kendra"
    assert "dasha_maha_mercury_h1" in res["factors"]
    assert "dasha_antar_jupiter_h4" in res["factors"]
    assert "dasha_relation_kendra_4_10" in res["factors"]
