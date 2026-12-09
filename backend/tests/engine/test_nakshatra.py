"""
Tests for nakshatra and pada math.

4. Nakshatra math:
   - longitude 0 -> Ashwini pada 1
   - longitude 13.34 -> Bharani pada 1
   - longitude 359.99 -> Revati pada 4
"""
from __future__ import annotations

from app.engine.nakshatra import NAKSHATRAS, get_nakshatra_info

NAKSHATRA_SPAN = 360.0 / 27  # 13.3333...°
PADA_SPAN = NAKSHATRA_SPAN / 4  # 3.3333...°


def test_ashwini_pada1() -> None:
    """Longitude 0° should give Ashwini pada 1."""
    info = get_nakshatra_info(0.0)
    assert info["nakshatra"] == "Ashwini"
    assert info["pada"] == 1
    assert info["lord"] == "Ketu"


def test_bharani_pada1() -> None:
    """Longitude just past 13.3333° should give Bharani pada 1."""
    info = get_nakshatra_info(13.34)
    assert info["nakshatra"] == "Bharani"
    assert info["pada"] == 1
    assert info["lord"] == "Venus"


def test_revati_pada4() -> None:
    """Longitude 359.99° should give Revati pada 4."""
    info = get_nakshatra_info(359.99)
    assert info["nakshatra"] == "Revati"
    assert info["pada"] == 4
    assert info["lord"] == "Mercury"


def test_nakshatra_count() -> None:
    """There must be exactly 27 nakshatras loaded."""
    assert len(NAKSHATRAS) == 27


def test_nakshatra_coverage() -> None:
    """Nakshatras must cover exactly 360° with no gap or overlap."""
    total = sum(n["end_degree"] - n["start_degree"] for n in NAKSHATRAS)
    assert abs(total - 360.0) < 1e-6, f"Total nakshatra span = {total}"


def test_all_padas() -> None:
    """Every possible pada (1-4) should be reachable inside each nakshatra."""
    for idx in range(27):
        start = idx * NAKSHATRA_SPAN
        for pada_num in range(1, 5):
            lon = start + (pada_num - 1) * PADA_SPAN + PADA_SPAN / 2  # midpoint of pada
            info = get_nakshatra_info(lon)
            assert info["pada"] == pada_num, (
                f"Nakshatra {idx + 1} pada {pada_num}: got pada {info['pada']} for lon={lon:.4f}"
            )