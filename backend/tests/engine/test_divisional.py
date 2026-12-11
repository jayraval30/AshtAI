"""
Unit tests for Shodashvarga (16 divisional charts) in app.engine.divisional.
Covers hand-checked BPHS boundary cases for all 16 vargas, whole-sign houses
per varga, and full Ahmedabad 1995-08-15 10:30 D9 verification.
"""
from __future__ import annotations

import pytest

from app.engine.divisional import (
    VARGA_CODES,
    compute_shodashvarga,
    compute_varga_sign_index,
)
from app.engine.nakshatra import SIGNS
from app.engine.schemas.chart import ChartInput
from app.services.chart_service import compute_chart

# Hand-checked (varga_code, sidereal_lon, expected_sign_index) cases:
# 0=Aries, 1=Taurus, 2=Gemini, 3=Cancer, 4=Leo, 5=Virgo,
# 6=Libra, 7=Scorpio, 8=Sagittarius, 9=Capricorn, 10=Aquarius, 11=Pisces
HAND_CHECKED_CASES: list[tuple[str, float, int]] = [
    # D1 Rashi + 29.9999 / 30.0 / 359.9999 boundary checks
    ("D1", 0.0, 0),
    ("D1", 29.9999, 0),
    ("D1", 30.0, 1),
    ("D1", 359.9999, 11),
    ("D1", 360.0, 0),

    # D2 Hora: odd (Aries=0) -> 0..15 Leo(4), 15..30 Cancer(3); even (Taurus=1) -> 0..15 Cancer(3), 15..30 Leo(4)
    ("D2", 0.0, 4),
    ("D2", 14.9999, 4),
    ("D2", 15.0, 3),
    ("D2", 29.9999, 3),
    ("D2", 30.0, 3),      # Taurus 0° -> Cancer
    ("D2", 44.9999, 3),
    ("D2", 45.0, 4),      # Taurus 15° -> Leo
    ("D2", 59.9999, 4),

    # D3 Drekkana: 10° parts -> same, 5th (+4), 9th (+8)
    ("D3", 9.9999, 0),    # Aries 1st -> Aries
    ("D3", 10.0, 4),      # Aries 2nd -> Leo
    ("D3", 20.0, 8),      # Aries 3rd -> Sagittarius
    ("D3", 30.0, 1),      # Taurus 1st -> Taurus
    ("D3", 59.9999, 9),   # Taurus 3rd -> Capricorn

    # D4 Chaturthamsa: 7.5° parts -> same, 4th (+3), 7th (+6), 10th (+9)
    ("D4", 7.4999, 0),
    ("D4", 7.5, 3),
    ("D4", 15.0, 6),
    ("D4", 22.5, 9),
    ("D4", 29.9999, 9),
    ("D4", 30.0, 1),

    # D7 Saptamsa: odd starts same sign, even starts 7th; 30/7° parts
    ("D7", 0.0, 0),
    ("D7", 29.9999, 6),   # Aries part 6 -> (0+6)%12 = Libra(6)
    ("D7", 30.0, 7),      # Taurus(1, even) part 0 -> 7th from Taurus = Scorpio(7)
    ("D7", 59.9999, 1),   # Taurus part 6 -> (7+6)%12 = Taurus(1)

    # D9 Navamsa: movable same, fixed 9th, dual 5th
    ("D9", 0.0, 0),       # Aries(0, Movable) -> Aries(0)
    ("D9", 29.9999, 8),   # Aries part 8 -> Sagittarius(8)
    ("D9", 30.0, 9),      # Taurus(1, Fixed) -> 9th = Capricorn(9)
    ("D9", 60.0, 6),      # Gemini(2, Dual) -> 5th = Libra(6)
    ("D9", 90.0, 3),      # Cancer(3, Movable) -> Cancer(3)
    ("D9", 120.0, 0),     # Leo(4, Fixed) -> 9th = Aries(0)
    ("D9", 150.0, 9),     # Virgo(5, Dual) -> 5th = Capricorn(9)

    # D10 Dasamsa: 3° parts; odd same, even 9th
    ("D10", 0.0, 0),
    ("D10", 2.9999, 0),
    ("D10", 3.0, 1),
    ("D10", 29.9999, 9),  # Aries part 9 -> Capricorn(9)
    ("D10", 30.0, 9),     # Taurus(1, even) part 0 -> 9th = Capricorn(9)
    ("D10", 59.9999, 6),  # Taurus part 9 -> (9+9)%12 = Libra(6)

    # D12 Dwadasamsa: 2.5° parts from sign itself
    ("D12", 0.0, 0),
    ("D12", 2.4999, 0),
    ("D12", 2.5, 1),
    ("D12", 29.9999, 11),
    ("D12", 30.0, 1),

    # D16 Shodasamsa: movable Aries(0), fixed Leo(4), dual Sagittarius(8)
    ("D16", 0.0, 0),
    ("D16", 29.9999, 3),  # (0+15)%12 = Cancer(3)
    ("D16", 30.0, 4),     # Taurus(Fixed) -> Leo(4)
    ("D16", 60.0, 8),     # Gemini(Dual) -> Sagittarius(8)

    # D20 Vimsamsa: movable Aries(0), fixed Sagittarius(8), dual Leo(4)
    ("D20", 0.0, 0),
    ("D20", 29.9999, 7),  # (0+19)%12 = Scorpio(7)
    ("D20", 30.0, 8),     # Taurus(Fixed) -> Sagittarius(8)
    ("D20", 60.0, 4),     # Gemini(Dual) -> Leo(4)

    # D24 Chaturvimsamsa: odd Leo(4), even Cancer(3)
    ("D24", 0.0, 4),
    ("D24", 29.9999, 3),  # (4+23)%12 = Cancer(3)
    ("D24", 30.0, 3),     # Taurus(even) -> Cancer(3)
    ("D24", 59.9999, 2),  # (3+23)%12 = Gemini(2)

    # D27 Bhamsa: fire Aries(0), earth Cancer(3), air Libra(6), water Capricorn(9)
    ("D27", 0.0, 0),      # Aries (Fire)
    ("D27", 29.9999, 2),  # (0+26)%12 = Gemini(2)
    ("D27", 30.0, 3),     # Taurus (Earth) -> Cancer(3)
    ("D27", 60.0, 6),     # Gemini (Air) -> Libra(6)
    ("D27", 90.0, 9),     # Cancer (Water) -> Capricorn(9)

    # D30 Trimsamsa (unequal):
    # Odd (Aries=0): 0-5 Aries(0), 5-10 Aquarius(10), 10-18 Sagittarius(8), 18-25 Gemini(2), 25-30 Libra(6)
    ("D30", 4.9999, 0),
    ("D30", 5.0, 10),
    ("D30", 10.0, 8),
    ("D30", 18.0, 2),
    ("D30", 25.0, 6),
    ("D30", 29.9999, 6),
    # Even (Taurus=1): 0-5 Taurus(1), 5-12 Virgo(5), 12-20 Pisces(11), 20-25 Capricorn(9), 25-30 Scorpio(7)
    ("D30", 30.0, 1),
    ("D30", 35.0, 5),
    ("D30", 42.0, 11),
    ("D30", 50.0, 9),
    ("D30", 55.0, 7),
    ("D30", 59.9999, 7),

    # D40 Khavedamsa: odd Aries(0), even Libra(6)
    ("D40", 0.0, 0),
    ("D40", 29.9999, 3),  # (0+39)%12 = Cancer(3)
    ("D40", 30.0, 6),     # Taurus(even) -> Libra(6)

    # D45 Akshavedamsa: movable Aries(0), fixed Leo(4), dual Sagittarius(8)
    ("D45", 0.0, 0),
    ("D45", 29.9999, 8),  # (0+44)%12 = Sagittarius(8)
    ("D45", 30.0, 4),     # Taurus(Fixed) -> Leo(4)
    ("D45", 60.0, 8),     # Gemini(Dual) -> Sagittarius(8)

    # D60 Shashtiamsa: 0.5° parts from sign itself
    ("D60", 0.0, 0),
    ("D60", 0.4999, 0),
    ("D60", 0.5, 1),
    ("D60", 29.9999, 11), # (0+59)%12 = Pisces(11)
    ("D60", 30.0, 1),     # Taurus part 0 -> Taurus(1)
]


@pytest.mark.parametrize("code,lon,expected_idx", HAND_CHECKED_CASES)
def test_varga_sign_boundaries(code: str, lon: float, expected_idx: int) -> None:
    got = compute_varga_sign_index(code, lon)
    assert got == expected_idx, (
        f"{code} at {lon}°: expected {SIGNS[expected_idx]['name']} ({expected_idx}), "
        f"got {SIGNS[got]['name']} ({got})"
    )


def test_compute_shodashvarga_returns_all_16_with_whole_sign_houses() -> None:
    vargas = compute_shodashvarga(
        planet_longitudes={"Sun": 118.1311, "Moon": 354.9203},
        ascendant_longitude=175.2039,
    )
    assert tuple(vargas.keys()) == VARGA_CODES
    assert len(vargas) == 16
    for code, vdata in vargas.items():
        assert len(vdata["houses"]) == 12
        assert vdata["houses"][0]["sign_index"] == vdata["ascendant_sign_index"]
        for body_name, bdata in vdata["bodies"].items():
            expected_house = ((bdata["sign_index"] - vdata["ascendant_sign_index"]) % 12) + 1
            assert bdata["house"] == expected_house, f"{code} {body_name} house mismatch"


def test_ahmedabad_1995_08_15_1030_full_chart_and_d9() -> None:
    """Full-chart Shodashvarga test for Ahmedabad 1995-08-15 10:30, printing all D9 signs."""
    inp = ChartInput(
        name="Ahmedabad 1995-08-15 10:30",
        date="1995-08-15",
        time="10:30",
        place="Ahmedabad, Gujarat, India",
        lat=23.0225,
        lon=72.5714,
        tz="Asia/Kolkata",
        birth_time_accuracy="exact",
    )
    chart = compute_chart(inp)
    assert len(chart.vargas) == 16
    assert tuple(chart.vargas.keys()) == VARGA_CODES

    expected_d9 = {
        "Ascendant": "Leo",
        "Sun": "Pisces",
        "Moon": "Aquarius",
        "Mars": "Cancer",
        "Mercury": "Leo",
        "Jupiter": "Libra",
        "Venus": "Aquarius",
        "Saturn": "Gemini",
        "Rahu": "Scorpio",
        "Ketu": "Taurus",
    }

    d9_chart = chart.vargas["D9"]
    print("\n--- Ahmedabad 1995-08-15 10:30 D9 (Navamsa) Signs ---")
    for body, expected_sign in expected_d9.items():
        actual = d9_chart.bodies[body]
        print(f"D9 {body:10s}: {actual.sign} (house {actual.house})")
        assert actual.sign == expected_sign
        assert chart.d9[body].d9_sign == expected_sign
