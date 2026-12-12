"""
Table-driven unit tests and boundary cases for North Indian Ashtakoota & Manglik Dosha.
"""
from __future__ import annotations

import pytest

from app.engine.ashtakoota import (
    NAKSHATRA_GANA,
    NAKSHATRA_NADI,
    NAKSHATRA_YONI,
    YONI_ANIMALS,
    YONI_MATRIX,
    compute_ashtakoota,
    compute_kundli_match,
    compute_manglik_dosha,
)
from app.engine.config import CalcSettings
from app.engine.dasha_vimshottari import compute_dasha
from app.engine.divisional import compute_divisional
from app.engine.houses import compute_houses
from app.engine.planets import compute_planets
from app.engine.timezone import local_to_utc


def _koota(res: dict, key: str) -> dict:
    return next(k for k in res["kootas"] if k["key"] == key)


def _dosha(res: dict, dtype: str) -> dict:
    return next(d for d in res["doshas"] if d["dosha_type"] == dtype)


# ---------------------------------------------------------------------------
# 1. Varna (Max 1)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "rashi_a, rashi_b, expected",
    [
        ("Cancer", "Aries", 1.0),      # Brahmin >= Kshatriya
        ("Scorpio", "Taurus", 1.0),    # Brahmin >= Vaishya
        ("Pisces", "Gemini", 1.0),     # Brahmin >= Shudra
        ("Aries", "Leo", 1.0),         # Kshatriya == Kshatriya
        ("Taurus", "Capricorn", 1.0),  # Vaishya == Vaishya
        ("Gemini", "Aquarius", 1.0),   # Shudra == Shudra
        ("Aries", "Cancer", 0.0),      # Kshatriya < Brahmin
        ("Taurus", "Leo", 0.0),        # Vaishya < Kshatriya
        ("Libra", "Virgo", 0.0),       # Shudra < Vaishya
        ("Aquarius", "Pisces", 0.0),   # Shudra < Brahmin
    ],
)
def test_varna_table(rashi_a: str, rashi_b: str, expected: float) -> None:
    res = compute_ashtakoota("Ashwini", rashi_a, "Ashwini", rashi_b)
    assert _koota(res, "varna")["obtained_points"] == expected


# ---------------------------------------------------------------------------
# 2. Vashya (Max 2, including Sagittarius & Capricorn half-sign boundary)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "rashi_a, deg_a, rashi_b, deg_b, expected",
    [
        ("Aries", 10.0, "Taurus", 5.0, 2.0),         # Chatushpada - Chatushpada
        ("Gemini", 5.0, "Libra", 20.0, 2.0),         # Manava - Manava
        ("Cancer", 12.0, "Pisces", 18.0, 2.0),       # Jalachara - Jalachara
        ("Leo", 15.0, "Leo", 22.0, 2.0),             # Vanachara - Vanachara
        ("Scorpio", 8.0, "Scorpio", 14.0, 2.0),      # Keeta - Keeta
        ("Gemini", 5.0, "Aries", 5.0, 1.0),          # Manava - Chatushpada
        ("Gemini", 5.0, "Cancer", 5.0, 0.5),         # Manava - Jalachara
        ("Gemini", 5.0, "Leo", 5.0, 0.0),            # Manava - Vanachara
        ("Leo", 5.0, "Cancer", 5.0, 1.0),            # Vanachara - Jalachara
        ("Leo", 5.0, "Aries", 5.0, 0.0),             # Vanachara - Chatushpada
        ("Leo", 5.0, "Scorpio", 5.0, 0.0),           # Vanachara - Keeta
        # Sagittarius boundary: <15 Manava, >=15 Chatushpada
        ("Sagittarius", 14.9, "Gemini", 10.0, 2.0),  # Manava - Manava
        ("Sagittarius", 15.0, "Gemini", 10.0, 1.0),  # Chatushpada - Manava
        ("Sagittarius", 20.0, "Aries", 10.0, 2.0),   # Chatushpada - Chatushpada
        # Capricorn boundary: <15 Chatushpada, >=15 Jalachara
        ("Capricorn", 14.9, "Aries", 10.0, 2.0),     # Chatushpada - Chatushpada
        ("Capricorn", 15.0, "Cancer", 10.0, 2.0),    # Jalachara - Jalachara
        ("Capricorn", 15.0, "Gemini", 10.0, 0.5),    # Jalachara - Manava
    ],
)
def test_vashya_table_and_boundaries(
    rashi_a: str, deg_a: float, rashi_b: str, deg_b: float, expected: float
) -> None:
    res = compute_ashtakoota(
        "Ashwini", rashi_a, "Ashwini", rashi_b,
        moon_deg_in_sign_a=deg_a, moon_deg_in_sign_b=deg_b,
    )
    assert _koota(res, "vashya")["obtained_points"] == expected


# ---------------------------------------------------------------------------
# 3. Tara (Max 3)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "nak_a, nak_b, expected",
    [
        (0, 0, 3.0),     # Same nakshatra -> Janma(1), Janma(1) -> both good
        (0, 1, 3.0),     # B->A = 27%9+1=1(good)? Wait: ((0-1)%27)%9+1 = 26%9+1 = 9(Parama Mitra); A->B = 2(Sampat) -> 3.0
        (0, 2, 1.5),     # A->B = 3(Vipat, bad); B->A = 25%9+1 = 8(Mitra, good) -> 1.5
        (0, 4, 1.5),     # A->B = 5(Pratyari, bad); B->A = 23%9+1 = 6(Sadhaka, good) -> 1.5
        (0, 6, 1.5),     # A->B = 7(Vadha, bad); B->A = 21%9+1 = 4(Kshema, good) -> 1.5
        (0, 26, 3.0),    # Wraparound Ashwini(0) & Revati(26): A->B=27%9+1=9, B->A=2 -> 3.0
        # Both inauspicious: distance = 3 => A->B=3 (Vipat), B->A = 25%9+1=8; what gives both in {3,5,7}?
        # Wait: (a-b)%27 and (b-a)%27 sum to 27 (mod 27).
        # Let d = (b-a)%27. We need d%9+1 in {3,5,7} AND (27-d)%9+1 in {3,5,7}.
        # d%9 in {2,4,6} and (27-d)%9 = (9 - d%9)%9 in {2,4,6}?
        # Wait: if d=3 (1-based 4? No, 0-based diff=2 -> 1-based=3): (27-2)%9+1 = 25%9+1 = 8.
        # If diff=13 (1-based 14%9=5? Wait: 13%9+1=5 Pratyari): (27-13)%9+1 = 14%9+1 = 6.
        # Wait: What if diff=4 (tara 5), reverse=23 (23%9+1=6)?
        # Notice (x % 9) + ((27 - x) % 9) == 9 (for x%9 != 0)!
        # So in 1-based tara: (t_ab - 1) + (t_ba - 1) == 9 => t_ab + t_ba == 11!
        # Pairs summing to 11 from {3,5,7}: (4,7)? 4 is good. (5,6)? 6 is good. (3,8)? 8 is good.
        # Wait: (t_ab - 1) + (t_ba - 1) = 9 when diff != 0!Wait: 3+7=10, 5+5=10, 5+7=12, 3+5=8!
        # That's a mathematical property of mod 9 on 27: for 27 nakshatras, 27 = 0 mod 9!
        # So (k % 9 + 1) + ((-k) % 9 + 1) = 9 + 2 = 11 for k%9 != 0!
        # Check: 3+8=11, 5+6=11, 7+4=11! So with strict 27-count, at most one of {3,5,7} is ever bad!
        # Wait: let's verify! diff=2 -> tara 3 & 8 (1.5); diff=4 -> 5 & 6 (1.5); diff=6 -> 7 & 4 (1.5).
        (0, 11, 1.5),    # diff=11 -> 11%9+1=3 (Vipat), 16%9+1=8 (Mitra) -> 1.5
        (0, 13, 1.5),    # diff=13 -> 13%9+1=5 (Pratyari), 14%9+1=6 (Sadhaka) -> 1.5
        (0, 15, 1.5),    # diff=15 -> 15%9+1=7 (Vadha), 12%9+1=4 (Kshema) -> 1.5
    ],
)
def test_tara_table(nak_a: int, nak_b: int, expected: float) -> None:
    res = compute_ashtakoota(nak_a, 0, nak_b, 0)
    assert _koota(res, "tara")["obtained_points"] == expected


# ---------------------------------------------------------------------------
# 4. Yoni (Max 4, including all 7 sworn-enemy pairs = 0)
# ---------------------------------------------------------------------------

def test_yoni_matrix_symmetry_and_tables() -> None:
    assert len(NAKSHATRA_YONI) == 27
    for a in YONI_ANIMALS:
        assert YONI_MATRIX[(a, a)] == 4.0
        for b in YONI_ANIMALS:
            assert YONI_MATRIX[(a, b)] == YONI_MATRIX[(b, a)]


@pytest.mark.parametrize(
    "nak_a, nak_b, expected",
    [
        ("Ashwini", "Shatabhisha", 4.0),       # Ashwa - Ashwa
        ("Ashwini", "Hasta", 0.0),             # Ashwa - Mahisha (enemy)
        ("Bharani", "Dhanishta", 0.0),         # Gaja - Simha (enemy)
        ("Krittika", "Shravana", 0.0),         # Mesha - Vanara (enemy)
        ("Rohini", "Uttara Ashadha", 0.0),     # Sarpa - Nakula (enemy)
        ("Ardra", "Anuradha", 0.0),            # Shwana - Mriga (enemy)
        ("Punarvasu", "Magha", 0.0),           # Marjara - Mushaka (enemy)
        ("Uttara Phalguni", "Chitra", 0.0),    # Gau - Vyaghra (enemy)
        ("Uttara Phalguni", "Hasta", 3.0),     # Gau - Mahisha (friendly)
    ],
)
def test_yoni_enemy_and_friendly_pairs(nak_a: str, nak_b: str, expected: float) -> None:
    res = compute_ashtakoota(nak_a, 0, nak_b, 0)
    assert _koota(res, "yoni")["obtained_points"] == expected


# ---------------------------------------------------------------------------
# 5. Graha Maitri (Max 5)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "rashi_a, rashi_b, expected",
    [
        ("Aries", "Scorpio", 5.0),       # Mars - Mars (same lord)
        ("Aries", "Leo", 5.0),           # Mars - Sun (friend - friend)
        ("Taurus", "Aquarius", 5.0),     # Venus - Saturn (friend - friend)
        ("Aries", "Cancer", 4.0),        # Mars - Moon (friend - neutral)
        ("Cancer", "Sagittarius", 4.0),  # Moon - Jupiter (neutral - friend)
        ("Aries", "Taurus", 3.0),        # Mars - Venus (neutral - neutral)
        ("Cancer", "Virgo", 1.0),        # Moon - Mercury (friend - enemy)
        ("Aries", "Capricorn", 0.5),     # Mars - Saturn (neutral - enemy)
        ("Leo", "Capricorn", 0.0),       # Sun - Saturn (enemy - enemy)
    ],
)
def test_graha_maitri_table(rashi_a: str, rashi_b: str, expected: float) -> None:
    res = compute_ashtakoota("Ashwini", rashi_a, "Ashwini", rashi_b)
    assert _koota(res, "graha_maitri")["obtained_points"] == expected


# ---------------------------------------------------------------------------
# 6. Gana (Max 6) + Cancellations
# ---------------------------------------------------------------------------

def test_gana_distribution_and_scoring() -> None:
    assert len(NAKSHATRA_GANA) == 27
    assert NAKSHATRA_GANA.count("Deva") == 9
    assert NAKSHATRA_GANA.count("Manushya") == 9
    assert NAKSHATRA_GANA.count("Rakshasa") == 9


@pytest.mark.parametrize(
    "nak_a, nak_b, expected",
    [
        ("Ashwini", "Pushya", 6.0),        # Deva - Deva
        ("Ashwini", "Bharani", 6.0),       # Deva - Manushya
        ("Bharani", "Ashwini", 5.0),       # Manushya - Deva
        ("Bharani", "Rohini", 6.0),        # Manushya - Manushya
        ("Ashwini", "Krittika", 1.0),      # Deva - Rakshasa (Dosha)
        ("Krittika", "Ashwini", 0.0),      # Rakshasa - Deva (Dosha)
        ("Bharani", "Krittika", 0.0),      # Manushya - Rakshasa (Dosha)
        ("Krittika", "Bharani", 0.0),      # Rakshasa - Manushya (Dosha)
        ("Krittika", "Magha", 6.0),        # Rakshasa - Rakshasa
    ],
)
def test_gana_table(nak_a: str, nak_b: str, expected: float) -> None:
    res = compute_ashtakoota(nak_a, "Aries", nak_b, "Aries")
    assert _koota(res, "gana")["obtained_points"] == expected


def test_gana_dosha_active_vs_cancelled() -> None:
    # Active Gana Dosha: Bharani (Manushya, Aries/Mars) vs Krittika (Rakshasa, Taurus/Venus) -> Maitri=3.0 (not 5)
    active = compute_ashtakoota("Bharani", "Aries", "Krittika", "Taurus")
    gd_active = _dosha(active, "gana")
    assert gd_active["present"] is True
    assert gd_active["cancelled"] is False
    assert gd_active["status"] == "active"
    assert "Gana Dosha" in active["active_doshas"]

    # Cancelled Gana Dosha: Ashwini (Deva, Aries/Mars) vs Magha (Rakshasa, Leo/Sun) -> Maitri=5.0 (mutual friends)
    cancelled = compute_ashtakoota("Ashwini", "Aries", "Magha", "Leo")
    gd_cancelled = _dosha(cancelled, "gana")
    assert gd_cancelled["present"] is True
    assert gd_cancelled["cancelled"] is True
    assert gd_cancelled["status"] == "cancelled"
    assert "Gana Dosha" not in cancelled["active_doshas"]


# ---------------------------------------------------------------------------
# 7. Bhakoot (Max 7) + Cancellations
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "rashi_a, rashi_b, expected, dosha_present, cancelled",
    [
        ("Aries", "Aries", 7.0, False, False),        # 1/1
        ("Aries", "Taurus", 0.0, True, False),        # 2/12 (Mars/Venus neutral)
        ("Capricorn", "Aquarius", 0.0, True, True),   # 2/12 same lord Saturn -> cancelled
        ("Cancer", "Leo", 0.0, True, True),           # 2/12 Moon-Sun mutual friends -> cancelled
        ("Aries", "Gemini", 7.0, False, False),       # 3/11
        ("Aries", "Cancer", 7.0, False, False),       # 4/10
        ("Aries", "Leo", 0.0, True, True),            # 5/9 Mars-Sun mutual friends -> cancelled
        ("Taurus", "Virgo", 0.0, True, True),         # 5/9 Venus-Mercury mutual friends -> cancelled
        ("Taurus", "Capricorn", 0.0, True, True),     # 5/9 Venus-Saturn mutual friends -> cancelled
        ("Gemini", "Libra", 0.0, True, True),         # 5/9 Mercury-Venus mutual friends -> cancelled
        ("Cancer", "Scorpio", 0.0, True, False),      # 5/9 Moon->Mars friend, Mars->Moon friend? Wait: Moon->Mars is neutral! So 4.0, not 5.0
        ("Aries", "Virgo", 0.0, True, False),         # 6/8 Mars-Mercury enemy
        ("Aries", "Scorpio", 0.0, True, True),        # 6/8 same lord Mars -> cancelled
        ("Taurus", "Libra", 0.0, True, True),         # 6/8 same lord Venus -> cancelled
        ("Aries", "Libra", 7.0, False, False),        # 1/7
        ("Aries", "Capricorn", 7.0, False, False),    # 4/10 (10th)
        ("Aries", "Aquarius", 7.0, False, False),     # 3/11 (11th)
        ("Aries", "Pisces", 0.0, True, True),         # 2/12 Mars-Jupiter mutual friends -> cancelled
    ],
)
def test_bhakoot_all_distances_and_cancellations(
    rashi_a: str, rashi_b: str, expected: float, dosha_present: bool, cancelled: bool
) -> None:
    res = compute_ashtakoota("Ashwini", rashi_a, "Bharani", rashi_b)
    assert _koota(res, "bhakoot")["obtained_points"] == expected
    bd = _dosha(res, "bhakoot")
    assert bd["present"] is dosha_present
    assert bd["cancelled"] is cancelled


# ---------------------------------------------------------------------------
# 8. Nadi (Max 8) + Cancellations
# ---------------------------------------------------------------------------

def test_nadi_distribution() -> None:
    assert len(NAKSHATRA_NADI) == 27
    assert NAKSHATRA_NADI.count("Aadi") == 9
    assert NAKSHATRA_NADI.count("Madhya") == 9
    assert NAKSHATRA_NADI.count("Antya") == 9


def test_nadi_scoring_and_cancellations() -> None:
    # Different Nadi -> 8.0
    good = compute_ashtakoota("Ashwini", "Aries", "Bharani", "Aries")
    assert _koota(good, "nadi")["obtained_points"] == 8.0
    assert _dosha(good, "nadi")["present"] is False

    # Same Nadi, different Rashi, different Nakshatra -> active Nadi Dosha
    active = compute_ashtakoota("Ashwini", "Aries", "Ardra", "Gemini")
    assert _koota(active, "nadi")["obtained_points"] == 0.0
    nd_active = _dosha(active, "nadi")
    assert nd_active["present"] is True
    assert nd_active["cancelled"] is False
    assert "Nadi Dosha" in active["active_doshas"]

    # Same Rashi, different Nakshatras (both Antya: Krittika pada 2 + Rohini in Taurus) -> cancelled
    same_rashi = compute_ashtakoota("Krittika", "Taurus", "Rohini", "Taurus")
    assert _koota(same_rashi, "nadi")["obtained_points"] == 0.0
    nd_sr = _dosha(same_rashi, "nadi")
    assert nd_sr["present"] is True
    assert nd_sr["cancelled"] is True
    assert "Same Moon Rashi" in nd_sr["cancellation_reasons"][0]

    # Same Nakshatra, different Rashis (Krittika pada 1 Aries vs Krittika pada 2 Taurus) -> cancelled
    same_nak = compute_ashtakoota("Krittika", "Aries", "Krittika", "Taurus")
    nd_sn = _dosha(same_nak, "nadi")
    assert nd_sn["present"] is True
    assert nd_sn["cancelled"] is True
    assert "Same Moon Nakshatra" in nd_sn["cancellation_reasons"][0]

    # Same Nakshatra, same Rashi, different Pada -> cancelled
    diff_pada = compute_ashtakoota(
        "Ashwini", "Aries", "Ashwini", "Aries",
        moon_pada_a=1, moon_pada_b=3,
    )
    nd_dp = _dosha(diff_pada, "nadi")
    assert nd_dp["present"] is True
    assert nd_dp["cancelled"] is True
    assert "Pada" in nd_dp["cancellation_reasons"][0]


# ---------------------------------------------------------------------------
# 9. Manglik (Kuja) Dosha from Lagna, Moon, Venus + Cancellations
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("house_offset", [0, 1, 3, 6, 7, 11])  # houses 1, 2, 4, 7, 8, 12
def test_manglik_houses_lagna_moon_venus(house_offset: int) -> None:
    # Lagna = Aries (0), Moon = Gemini (2), Venus = Virgo (5)
    # Place Mars at Aries + house_offset -> Manglik from Lagna
    m_lagna = compute_manglik_dosha(
        lagna_sign_index=0,
        moon_sign_index=2,
        venus_sign_index=5,
        mars_sign_index=house_offset,
    )
    assert m_lagna["references"]["lagna"]["is_manglik"] is True
    assert "lagna" in m_lagna["triggered_methods"]
    assert "Lagna" in m_lagna["method_used"]

    # Place Mars at Moon + house_offset (with Lagna chosen so Lagna doesn't trigger)
    # e.g., Moon = 0 (Aries), Mars = house_offset, Lagna = (house_offset + 9) % 12 (Mars is in 4th? Wait: Lagna=(mars - 2)%12 => Mars is in 3rd from Lagna)
    non_manglik_lagna = (house_offset - 2) % 12  # Mars is in 3rd from Lagna
    non_manglik_venus = (house_offset - 4) % 12  # Mars is in 5th from Venus
    m_moon = compute_manglik_dosha(
        lagna_sign_index=non_manglik_lagna,
        moon_sign_index=0,
        venus_sign_index=non_manglik_venus,
        mars_sign_index=house_offset,
    )
    assert m_moon["references"]["lagna"]["is_manglik"] is False
    assert m_moon["references"]["moon"]["is_manglik"] is True
    assert m_moon["references"]["venus"]["is_manglik"] is False
    assert m_moon["triggered_methods"] == ["moon"]
    assert m_moon["method_used"] == "Moon"

    # Venus only
    m_venus = compute_manglik_dosha(
        lagna_sign_index=non_manglik_lagna,
        moon_sign_index=non_manglik_venus,
        venus_sign_index=0,
        mars_sign_index=house_offset,
    )
    assert m_venus["triggered_methods"] == ["venus"]
    assert m_venus["method_used"] == "Venus"


@pytest.mark.parametrize("house_offset", [2, 4, 5, 8, 9, 10])  # houses 3, 5, 6, 9, 10, 11
def test_non_manglik_houses(house_offset: int) -> None:
    m = compute_manglik_dosha(
        lagna_sign_index=0,
        moon_sign_index=0,
        venus_sign_index=0,
        mars_sign_index=house_offset,
    )
    assert m["is_manglik"] is False
    assert m["effective_manglik"] is False
    assert m["status"] == "non_manglik"
    assert m["triggered_methods"] == []
    assert "Lagna, Moon, Venus" in m["method_used"]


def test_manglik_cancellations() -> None:
    # 1. Mars in Capricorn (exalted) in 7th from Cancer Lagna -> cancelled
    exalted = compute_manglik_dosha(
        lagna_sign_index=3,   # Cancer
        moon_sign_index=2,    # Gemini
        venus_sign_index=2,   # Gemini
        mars_sign_index=9,    # Capricorn (7th from Cancer, 8th from Gemini)
    )
    assert exalted["is_manglik"] is True
    assert exalted["cancelled"] is True
    assert exalted["effective_manglik"] is False
    assert exalted["status"] == "cancelled"
    assert any("exalted" in n.lower() for n in exalted["cancellation_notes"])

    # 2. Jupiter aspecting Mars (Jupiter in Aries, Mars in Leo -> 5th aspect)
    jup_aspect = compute_manglik_dosha(
        lagna_sign_index=1,   # Taurus (Mars in Leo = 4th from Taurus)
        moon_sign_index=5,    # Virgo (Mars in Leo = 12th)
        venus_sign_index=10,  # Aquarius (Mars in Leo = 7th)
        mars_sign_index=4,    # Leo (not own/exalted)
        jupiter_sign_index=0, # Aries (5th aspect on Leo)
    )
    assert jup_aspect["is_manglik"] is True
    assert jup_aspect["cancelled"] is True
    assert any("Jupiter aspects Mars" in n for n in jup_aspect["cancellation_notes"])


# ---------------------------------------------------------------------------
# 10. Boundary longitudes & Full Chart-to-Chart Integration
# ---------------------------------------------------------------------------

def _make_chart(date_str: str, time_str: str) -> dict:
    settings = CalcSettings()
    tz = local_to_utc(date_str, time_str, "Asia/Kolkata")
    planets, _, _ = compute_planets(tz.utc, settings)
    lons = {k: p["longitude"] for k, p in planets.items()}
    houses = compute_houses(tz.utc, 23.0225, 72.5714, settings, lons)
    div = compute_divisional(lons, houses["ascendant"]["longitude"])
    dasha = compute_dasha(tz.utc.date(), planets["Moon"]["longitude"], settings)
    return {
        "ascendant": houses["ascendant"],
        "planets": {
            k: {**v, "house": houses["planet_houses"][k]}
            for k, v in planets.items()
        },
        "d9": div["D9"],
        "dasha": {"moon_nakshatra": dasha.moon_nakshatra},
    }


def test_full_chart_to_chart_match_and_mutual_manglik() -> None:
    chart_a = _make_chart("1995-08-15", "10:30")
    chart_b = _make_chart("1995-08-15", "22:30")
    res = compute_kundli_match(chart_a, chart_b)

    assert res["total_points"] == 36.0
    assert 0.0 <= res["obtained_points"] <= 36.0
    assert len(res["kootas"]) == 8
    assert sum(k["max_points"] for k in res["kootas"]) == 36.0
    assert sum(k["obtained_points"] for k in res["kootas"]) == res["obtained_points"]
    assert len(res["doshas"]) == 3
    assert "partner_a" in res["manglik"] and "partner_b" in res["manglik"]
    assert res["factors"]
    assert "ashtakoota_total" in res["factors"]

    # Boundary: same chart matched with itself should be deterministic
    self_match = compute_kundli_match(chart_a, chart_a)
    assert len(self_match["kootas"]) == 8
    assert _koota(self_match, "nadi")["obtained_points"] == 0.0
    assert _koota(self_match, "bhakoot")["obtained_points"] == 7.0
