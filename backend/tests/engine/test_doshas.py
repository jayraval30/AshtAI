"""
Unit tests for pure deterministic Doshas engine (app.engine.doshas).

Covers:
- Mangal Dosha: present, partial (Moon/Venus), cancelled, not_present, evidence rows
- Kaal Sarp Dosha: full (Rahu->Ketu & Ketu->Rahu), partial (both arcs), none, all 12 types,
  planets inside/outside arc
- Sade Sati & Shani Dhaiya: 2026-12-14 Saturn in Pisces checks, rising/peak/setting phases,
  4th/8th Dhaiya, full birth-to-age-90 timeline with ingress boundaries and retrograde re-entries
"""
from __future__ import annotations

import datetime

import pytest

from app.engine.doshas import (
    KAAL_SARP_PLANETS,
    KAAL_SARP_TYPES,
    compute_chart_hash,
    compute_doshas,
    evaluate_kaal_sarp_dosha,
    evaluate_mangal_dosha,
    evaluate_sade_sati_and_dhaiya,
)
from app.engine.transits import positions_on
from app.engine.version import ENGINE_VERSION


def _synthetic_chart(
    *,
    asc_lon: float = 15.0,
    planets_lon: dict[str, float] | None = None,
    birth_date: str = "1995-08-15",
) -> dict:
    """Build a minimal synthetic chart dict with sidereal longitudes and whole-sign houses."""
    defaults = {
        "Sun": 45.0,
        "Moon": 75.0,
        "Mars": 75.0,      # 3rd from Aries (non-Manglik)
        "Mercury": 50.0,
        "Jupiter": 195.0,  # 7th from Aries (does not aspect 3rd)
        "Venus": 75.0,     # 3rd from Aries
        "Saturn": 105.0,   # 4th from Aries
        "Rahu": 0.0,
        "Ketu": 180.0,
    }
    if planets_lon:
        defaults.update(planets_lon)

    asc_sign = int(asc_lon // 30) % 12
    planets = {}
    for pname, lon in defaults.items():
        norm = lon % 360.0
        s_idx = int(norm // 30) % 12
        planets[pname] = {
            "name": pname,
            "longitude": norm,
            "sign_index": s_idx,
            "deg_in_sign": norm - s_idx * 30.0,
            "house": ((s_idx - asc_sign) % 12) + 1,
        }
    return {
        "utc_time": f"{birth_date}T05:00:00+00:00",
        "settings_id": "lahiri|whole_sign|mean|vimshottari|365.25|moshier",
        "input": {"date": birth_date},
        "ascendant": {
            "longitude": asc_lon % 360.0,
            "sign_index": asc_sign,
        },
        "planets": planets,
    }


# ---------------------------------------------------------------------------
# 1. Mangal Dosha
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("house", [1, 2, 4, 7, 8, 12])
def test_mangal_dosha_present_from_lagna(house: int) -> None:
    # Lagna = Leo (4, 135°); Jupiter in Virgo (5) doesn't aspect Leo/Scorpio/etc. cleanly unless checked
    # Put Lagna=Taurus (1), Moon=Gemini (2), Venus=Virgo (5), Jupiter=Capricorn (9)
    # Wait: pick Lagna=1 (Taurus), Mars in house `house` from Taurus, not own/exalted and no Jupiter aspect/kendra
    # Use Lagna=Gemini (2, 75°), Jupiter=Scorpio (7, 6th from Gemini -> not Kendra), Venus=Leo (4, 3rd -> not Kendra)
    # Note: Mars in house 1 (Gemini) is exception for 2nd, not 1st; house 2 (Cancer) not exception; etc.
    # Let's avoid classical sign-house exceptions by checking houses on Sagittarius (8) Lagna:
    # Sagittarius (8): H1=Sag, H2=Cap(exalted), H4=Pisces, H7=Gemini, H8=Cancer, H12=Scorpio(own)
    # Instead test Aquarius (10) Lagna: H1=Aq(10), H2=Pi(11), H4=Ta(1), H7=Le(4), H8=Vi(5), H12=Cp(9-exalted)
    # Or test Cancer (3) Lagna: H1=Cn(3), H2=Le(4), H4=Li(6), H7=Cp(9-exalted), H8=Aq(10), H12=Ge(2)
    lagna_sign = 2  # Gemini: H1=Ge(2), H2=Cn(3), H4=Vi(5), H7=Sg(8), H8=Cp(9-exalted), H12=Ta(1 - 12th exception)
    # Even simpler: check raw triggered_methods for all 6 houses on Gemini Lagna
    mars_sign = (lagna_sign + house - 1) % 12
    chart = _synthetic_chart(
        asc_lon=lagna_sign * 30.0 + 10.0,
        planets_lon={
            "Mars": mars_sign * 30.0 + 10.0,
            "Moon": ((mars_sign - 2) % 12) * 30.0 + 10.0,   # Mars is 3rd from Moon
            "Venus": ((mars_sign - 4) % 12) * 30.0 + 10.0,  # Mars is 5th from Venus
            "Jupiter": ((mars_sign + 1) % 12) * 30.0 + 10.0,  # Avoid aspect/conjunction
        },
    )
    res = evaluate_mangal_dosha(chart)
    assert res["is_manglik"] is True
    assert "lagna" in res["triggered_methods"]
    assert res["references"]["lagna"]["house"] == house
    assert len(res["evidence"]) == 4


def test_mangal_dosha_all_status_branches() -> None:
    # 1. Present (Lagna trigger, no cancellations)
    # Lagna=Leo(4), Mars=Scorpio? Wait Scorpio is own sign! Use Mars=Virgo(5, H2 from Leo)
    # Moon=Libra(6, Mars in 12th), Venus=Scorpio(7, 4th from Leo=Kendra! Put Venus in Libra(6, 3rd from Leo))
    # Jupiter=Capricorn(9, 6th from Leo, aspects 5th=Taurus, 7th=Cancer, 9th=Virgo -> wait 9th from Cp is Vi!)
    # Put Jupiter=Aquarius(10, 7th from Leo -> Kendra!). Put Jupiter=Pisces(11, 8th from Leo; aspects Cn, Vi, Sc -> hits Vi!)
    # Put Jupiter=Capricorn(9) and Mars=Cancer(3, 12th from Leo)! Wait 7th from Cp is Cn!
    # Put Lagna=Taurus(1), Mars=Leo(4, H4 from Ta), Jupiter=Libra(6, H6 from Ta; aspects Aq, Ar, Ge -> none hits Leo!),
    # Venus=Gemini(2, H2 from Ta -> not Kendra), Moon=Libra(6, Mars is H11 from Moon).
    present_chart = _synthetic_chart(
        asc_lon=40.0,  # Taurus (1)
        planets_lon={
            "Mars": 130.0,     # Leo (4) -> H4 from Taurus
            "Moon": 190.0,     # Libra (6) -> Mars is H11
            "Venus": 70.0,     # Gemini (2) -> H2 from Taurus (not Kendra)
            "Jupiter": 190.0,  # Libra (6) -> H6 from Taurus (not Kendra, aspects Aq/Ar/Ge)
        },
    )
    res_present = evaluate_mangal_dosha(present_chart)
    assert res_present["status"] == "present"
    assert res_present["manglik_status"] == "manglik"
    assert res_present["effective_manglik"] is True
    assert res_present["cancelled"] is False

    # 2. Partial (Anshik: triggered from Moon only, not Lagna, no cancellations)
    # Lagna=Taurus(1), Mars=Libra(6, H6 from Ta -> clear; H2 from Virgo Moon -> hit, Libra not an exception),
    # Venus=Gemini(2, H2 from Ta -> not Kendra; Mars H5 from Ve -> clear),
    # Jupiter=Sagittarius(8, H8 from Ta -> not Kendra, aspects Ar/Ge/Le -> does not aspect Libra)
    partial_chart = _synthetic_chart(
        asc_lon=40.0,  # Taurus (1)
        planets_lon={
            "Mars": 190.0,     # Libra (6) -> H6 from Lagna (clear)
            "Moon": 160.0,     # Virgo (5) -> Mars H2 from Moon (hit)
            "Venus": 70.0,     # Gemini (2) -> H2 from Lagna (not Kendra), Mars H5 from Venus (clear)
            "Jupiter": 250.0,  # Sagittarius (8) -> H8 from Lagna, aspects Ar/Ge/Le
        },
    )
    res_partial = evaluate_mangal_dosha(partial_chart)
    assert res_partial["status"] == "partial"
    assert res_partial["manglik_status"] == "anshik_manglik"
    assert res_partial["triggered_methods"] == ["moon"]
    assert res_partial["effective_manglik"] is True

    # 3. Cancelled (Mars in own sign Aries in 1st from Aries Lagna)
    cancelled_chart = _synthetic_chart(
        asc_lon=10.0,  # Aries (0)
        planets_lon={"Mars": 15.0, "Moon": 75.0, "Venus": 75.0, "Jupiter": 195.0},
    )
    res_cancelled = evaluate_mangal_dosha(cancelled_chart)
    assert res_cancelled["status"] == "cancelled"
    assert res_cancelled["manglik_status"] == "cancelled"
    assert res_cancelled["cancelled"] is True
    assert res_cancelled["effective_manglik"] is False
    assert len(res_cancelled["cancellation_notes"]) >= 1

    # 4. Not present (Mars in 3rd from Lagna, Moon, Venus)
    none_chart = _synthetic_chart(
        asc_lon=10.0,  # Aries (0)
        planets_lon={"Mars": 75.0, "Moon": 15.0, "Venus": 15.0},
    )
    res_none = evaluate_mangal_dosha(none_chart)
    assert res_none["status"] == "not_present"
    assert res_none["manglik_status"] == "non_manglik"
    assert res_none["is_manglik"] is False
    assert res_none["effective_manglik"] is False


# ---------------------------------------------------------------------------
# 2. Kaal Sarp Dosha (Full, Partial, None, and all 12 types)
# ---------------------------------------------------------------------------

def test_kaal_sarp_full_both_arcs() -> None:
    # Rahu at 30° (Taurus), Ketu at 210° (Scorpio)
    # All 7 planets between 30° and 210° -> Full (rahu_to_ketu)
    rk_lons = {
        "Rahu": 30.0,
        "Ketu": 210.0,
        "Sun": 45.0,
        "Moon": 60.0,
        "Mars": 90.0,
        "Mercury": 110.0,
        "Jupiter": 140.0,
        "Venus": 170.0,
        "Saturn": 200.0,
    }
    res_rk = evaluate_kaal_sarp_dosha(_synthetic_chart(asc_lon=10.0, planets_lon=rk_lons))
    assert res_rk["status"] == "present"
    assert res_rk["is_full"] is True
    assert res_rk["is_partial"] is False
    assert res_rk["arc_direction"] == "rahu_to_ketu"
    assert res_rk["planets_inside_arc"] == list(KAAL_SARP_PLANETS)
    assert res_rk["planets_outside_arc"] == []
    assert res_rk["kaal_sarp_type"] == "Kulik"  # Rahu in Taurus = H2 from Aries

    # All 7 planets between 210° (Ketu) and 30° (Rahu) wrapping through 360->0 -> Full (ketu_to_rahu)
    kr_lons = {
        "Rahu": 30.0,
        "Ketu": 210.0,
        "Sun": 225.0,
        "Moon": 250.0,
        "Mars": 280.0,
        "Mercury": 310.0,
        "Jupiter": 350.0,
        "Venus": 5.0,
        "Saturn": 25.0,
    }
    res_kr = evaluate_kaal_sarp_dosha(_synthetic_chart(asc_lon=10.0, planets_lon=kr_lons))
    assert res_kr["status"] == "present"
    assert res_kr["is_full"] is True
    assert res_kr["is_partial"] is False
    assert res_kr["arc_direction"] == "ketu_to_rahu"
    assert res_kr["planets_inside_arc"] == list(KAAL_SARP_PLANETS)
    assert res_kr["planets_outside_arc"] == []
    assert res_kr["kaal_sarp_type"] == "Kulik"


def test_kaal_sarp_partial_both_arcs() -> None:
    # 6 in Rahu->Ketu (30..210), Saturn outside at 250°
    partial_rk = {
        "Rahu": 30.0,
        "Ketu": 210.0,
        "Sun": 45.0,
        "Moon": 60.0,
        "Mars": 90.0,
        "Mercury": 110.0,
        "Jupiter": 140.0,
        "Venus": 170.0,
        "Saturn": 250.0,
    }
    res_rk = evaluate_kaal_sarp_dosha(_synthetic_chart(asc_lon=10.0, planets_lon=partial_rk))
    assert res_rk["status"] == "partial"
    assert res_rk["is_full"] is False
    assert res_rk["is_partial"] is True
    assert res_rk["arc_direction"] == "rahu_to_ketu"
    assert res_rk["planets_outside_arc"] == ["Saturn"]
    assert len(res_rk["planets_inside_arc"]) == 6
    assert res_rk["kaal_sarp_type"] == "Kulik"

    # 6 in Ketu->Rahu (210..30), Mars outside at 120°
    partial_kr = {
        "Rahu": 30.0,
        "Ketu": 210.0,
        "Sun": 230.0,
        "Moon": 260.0,
        "Mars": 120.0,
        "Mercury": 300.0,
        "Jupiter": 340.0,
        "Venus": 10.0,
        "Saturn": 25.0,
    }
    res_kr = evaluate_kaal_sarp_dosha(_synthetic_chart(asc_lon=10.0, planets_lon=partial_kr))
    assert res_kr["status"] == "partial"
    assert res_kr["arc_direction"] == "ketu_to_rahu"
    assert res_kr["planets_outside_arc"] == ["Mars"]
    assert len(res_kr["planets_inside_arc"]) == 6


def test_kaal_sarp_not_present() -> None:
    # 5 in Rahu->Ketu, 2 outside (Jupiter & Saturn) -> Not present
    none_lons = {
        "Rahu": 0.0,
        "Ketu": 180.0,
        "Sun": 20.0,
        "Moon": 40.0,
        "Mars": 70.0,
        "Mercury": 100.0,
        "Venus": 140.0,
        "Jupiter": 220.0,
        "Saturn": 300.0,
    }
    res = evaluate_kaal_sarp_dosha(_synthetic_chart(asc_lon=10.0, planets_lon=none_lons))
    assert res["status"] == "not_present"
    assert res["is_full"] is False
    assert res["is_partial"] is False
    assert res["kaal_sarp_type"] is None
    assert res["planets_inside_arc"] == ["Sun", "Moon", "Mars", "Mercury", "Venus"]
    assert res["planets_outside_arc"] == ["Jupiter", "Saturn"]
    assert len(res["evidence"]) == 9


@pytest.mark.parametrize("house, expected_name", list(KAAL_SARP_TYPES.items()))
def test_kaal_sarp_all_12_types(house: int, expected_name: str) -> None:
    # Ascendant = Aries (0), place Rahu in `house` (1..12), Ketu opposite, all 7 planets 10..150 deg ahead of Rahu
    rahu_lon = ((house - 1) * 30.0 + 5.0) % 360.0
    ketu_lon = (rahu_lon + 180.0) % 360.0
    lons = {
        "Rahu": rahu_lon,
        "Ketu": ketu_lon,
        "Sun": (rahu_lon + 15.0) % 360.0,
        "Moon": (rahu_lon + 35.0) % 360.0,
        "Mars": (rahu_lon + 55.0) % 360.0,
        "Mercury": (rahu_lon + 75.0) % 360.0,
        "Jupiter": (rahu_lon + 95.0) % 360.0,
        "Venus": (rahu_lon + 115.0) % 360.0,
        "Saturn": (rahu_lon + 135.0) % 360.0,
    }
    res = evaluate_kaal_sarp_dosha(_synthetic_chart(asc_lon=10.0, planets_lon=lons))
    assert res["status"] == "present"
    assert res["rahu_house"] == house
    assert res["kaal_sarp_type"] == expected_name


# ---------------------------------------------------------------------------
# 3. Sade Sati & Shani Dhaiya
# ---------------------------------------------------------------------------

def test_sade_sati_2026_12_14_pisces_phases_and_dhaiya() -> None:
    target = datetime.date(2026, 12, 14)
    pos = positions_on(target)
    assert pos["planets"]["Saturn"]["sign"] == "Pisces"
    assert pos["planets"]["Saturn"]["sign_index"] == 11

    birth = datetime.date(1995, 8, 15)

    # Saturn in Pisces (sign 11):
    # - 12th from Moon -> Moon in Aries (0): rising phase
    rising = evaluate_sade_sati_and_dhaiya(
        natal_moon_sign_index=0, birth_date=birth, target_date=target
    )
    assert rising["saturn_sign"] == "Pisces"
    assert rising["saturn_house_from_moon"] == 12
    assert rising["sade_sati_active"] is True
    assert rising["sade_sati_phase"] == "rising"
    assert rising["dhaiya_active"] is False
    assert rising["status"] == "present"

    # - 1st from Moon -> Moon in Pisces (11): peak phase
    peak = evaluate_sade_sati_and_dhaiya(
        natal_moon_sign_index=11, birth_date=birth, target_date=target
    )
    assert peak["saturn_sign"] == "Pisces"
    assert peak["saturn_house_from_moon"] == 1
    assert peak["sade_sati_active"] is True
    assert peak["sade_sati_phase"] == "peak"
    assert peak["dhaiya_active"] is False
    assert peak["status"] == "present"

    # - 2nd from Moon -> Moon in Aquarius (10): setting phase
    setting = evaluate_sade_sati_and_dhaiya(
        natal_moon_sign_index=10, birth_date=birth, target_date=target
    )
    assert setting["saturn_sign"] == "Pisces"
    assert setting["saturn_house_from_moon"] == 2
    assert setting["sade_sati_active"] is True
    assert setting["sade_sati_phase"] == "setting"
    assert setting["dhaiya_active"] is False
    assert setting["status"] == "present"

    # Dhaiya 4th from Moon -> Moon in Sagittarius (8)
    dhaiya_4 = evaluate_sade_sati_and_dhaiya(
        natal_moon_sign_index=8, birth_date=birth, target_date=target
    )
    assert dhaiya_4["sade_sati_active"] is False
    assert dhaiya_4["dhaiya_active"] is True
    assert dhaiya_4["dhaiya_house"] == 4
    assert dhaiya_4["active_type"] == "dhaiya"
    assert dhaiya_4["status"] == "present"

    # Dhaiya 8th from Moon -> Moon in Leo (4)
    dhaiya_8 = evaluate_sade_sati_and_dhaiya(
        natal_moon_sign_index=4, birth_date=birth, target_date=target
    )
    assert dhaiya_8["sade_sati_active"] is False
    assert dhaiya_8["dhaiya_active"] is True
    assert dhaiya_8["dhaiya_house"] == 8
    assert dhaiya_8["status"] == "present"

    # Not present -> Moon in Virgo (5), Saturn in Pisces is 7th
    clear = evaluate_sade_sati_and_dhaiya(
        natal_moon_sign_index=5, birth_date=birth, target_date=target
    )
    assert clear["sade_sati_active"] is False
    assert clear["dhaiya_active"] is False
    assert clear["active_type"] == "none"
    assert clear["status"] == "not_present"


def test_sade_sati_timeline_ingresses_and_retrograde_reentries() -> None:
    birth = datetime.date(1995, 8, 15)
    target = datetime.date(2026, 12, 14)
    # Moon in Aries (0) experiences Saturn retrograde cross-backs at Pisces/Aries (2027-2028) & Aries/Taurus (2029-2030)
    res = evaluate_sade_sati_and_dhaiya(
        natal_moon_sign_index=0, birth_date=birth, target_date=target
    )
    assert res["timeline_start_date"] == "1995-08-15"
    assert res["timeline_end_date"] == "2085-08-15"
    cycles = res["cycles"]
    assert len(cycles) >= 3

    # Find the cycle covering 2026-12-14
    active_cycle = next(
        c for c in cycles if c["start_date"] <= "2026-12-14" <= c["end_date"]
    )
    assert active_cycle["includes_retrograde_reentry"] is True
    assert any(p["is_retrograde_reentry"] for p in active_cycle["phases"])
    # Because of retrograde re-entries, there are > 3 phase intervals in this cycle
    assert len(active_cycle["phases"]) > 3

    # Verify boundary consistency with positions_on() for every phase interval in the active cycle
    for p in active_cycle["phases"]:
        s_d = datetime.date.fromisoformat(p["start_date"])
        e_d = datetime.date.fromisoformat(p["end_date"])
        assert s_d <= e_d
        assert positions_on(s_d)["planets"]["Saturn"]["sign_index"] == p["saturn_sign_index"]
        assert positions_on(e_d)["planets"]["Saturn"]["sign_index"] == p["saturn_sign_index"]
        # Day before start_date (if after birth) must be a different sign
        if s_d > birth:
            assert (
                positions_on(s_d - datetime.timedelta(days=1))["planets"]["Saturn"]["sign_index"]
                != p["saturn_sign_index"]
            )


def test_compute_doshas_determinism_and_hash() -> None:
    chart1 = _synthetic_chart(asc_lon=15.0)
    chart2 = _synthetic_chart(asc_lon=15.0)
    chart3 = _synthetic_chart(asc_lon=45.0)
    d = datetime.date(2026, 12, 14)

    assert compute_chart_hash(chart1) == compute_chart_hash(chart2)
    assert compute_chart_hash(chart1) != compute_chart_hash(chart3)

    out1 = compute_doshas(chart1, target_date=d)
    out2 = compute_doshas(chart2, target_date=d)
    assert out1 == out2
    assert out1["engine_version"] == ENGINE_VERSION
    assert out1["evaluation_date"] == "2026-12-14"
