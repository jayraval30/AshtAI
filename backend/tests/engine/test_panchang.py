"""
Unit tests for pure-math Panchang (app.engine.panchang) across 3 known dates & cities.
Verifies sunrise (±2 min), tithi end (±5 min), exact angle crossings at computed end times,
vara, nakshatra, yoga, karana, Moon sign, Rahu/Gulika/Yamaganda, and Abhijit Muhurta.
"""
from __future__ import annotations

import datetime
from zoneinfo import ZoneInfo

import pytest
import swisseph as swe

from app.engine.ephemeris import init_ephemeris
from app.engine.panchang import compute_panchang

KNOWN_PANCHANG_CASES = [
    {
        "city": "Ahmedabad",
        "date": datetime.date(2025, 8, 15),
        "lat": 23.0225,
        "lon": 72.5714,
        "tz": "Asia/Kolkata",
        "expected_sunrise": "2025-08-15T06:17:08+05:30",
        "expected_vara": "Friday (Shukravara)",
        "expected_tithi": "Krishna Saptami",
        "expected_tithi_end": "2025-08-15T23:50:18+05:30",
        "expected_nakshatra": "Ashwini",
        "expected_moon_sign": "Aries",
    },
    {
        "city": "Mumbai",
        "date": datetime.date(2026, 1, 14),
        "lat": 19.0760,
        "lon": 72.8777,
        "tz": "Asia/Kolkata",
        "expected_sunrise": "2026-01-14T07:15:37+05:30",
        "expected_vara": "Wednesday (Budhavara)",
        "expected_tithi": "Krishna Ekadashi",
        "expected_tithi_end": "2026-01-14T17:53:15+05:30",
        "expected_nakshatra": "Anuradha",
        "expected_moon_sign": "Scorpio",
    },
    {
        "city": "New Delhi",
        "date": datetime.date(2026, 11, 8),
        "lat": 28.6139,
        "lon": 77.2090,
        "tz": "Asia/Kolkata",
        "expected_sunrise": "2026-11-08T06:39:11+05:30",
        "expected_vara": "Sunday (Ravivara)",
        "expected_tithi": "Krishna Chaturdashi",
        "expected_tithi_end": "2026-11-08T11:28:23+05:30",
        "expected_nakshatra": "Swati",
        "expected_moon_sign": "Libra",
    },
]


@pytest.mark.parametrize("case", KNOWN_PANCHANG_CASES, ids=lambda c: f"{c['city']}-{c['date']}")
def test_panchang_known_dates_and_cities(case):
    res = compute_panchang(case["date"], case["lat"], case["lon"], case["tz"])

    sunrise = datetime.datetime.fromisoformat(res["sunrise"])
    sunset = datetime.datetime.fromisoformat(res["sunset"])
    exp_sunrise = datetime.datetime.fromisoformat(case["expected_sunrise"])
    assert abs((sunrise - exp_sunrise).total_seconds()) <= 120  # ±2 min
    assert sunset > sunrise

    assert res["vara"]["en"] == case["expected_vara"]
    assert res["tithi"]["name"] == case["expected_tithi"]
    assert res["nakshatra"]["name"] == case["expected_nakshatra"]
    assert 1 <= res["nakshatra"]["pada"] <= 4
    assert res["moon_sign"]["name"] == case["expected_moon_sign"]

    tithi_start = datetime.datetime.fromisoformat(res["tithi"]["start"])
    tithi_end = datetime.datetime.fromisoformat(res["tithi"]["end"])
    exp_tithi_end = datetime.datetime.fromisoformat(case["expected_tithi_end"])
    assert tithi_start < sunrise < tithi_end
    assert abs((tithi_end - exp_tithi_end).total_seconds()) <= 300  # ±5 min

    # Verify root-finding accuracy at tithi_end: (Moon - Sun) mod 12 == 0 within 0.02°
    init_ephemeris()
    utc_end = tithi_end.astimezone(datetime.timezone.utc)
    jd_end = swe.julday(
        utc_end.year, utc_end.month, utc_end.day,
        utc_end.hour + utc_end.minute / 60.0 + utc_end.second / 3600.0,
    )
    sun_xx, _ = swe.calc_ut(jd_end, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)
    moon_xx, _ = swe.calc_ut(jd_end, swe.MOON, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)
    diff = (moon_xx[0] - sun_xx[0]) % 12.0
    assert min(diff, 12.0 - diff) < 0.02

    # All periods fall strictly between sunrise and sunset
    for key in ("rahu_kalam", "gulika_kalam", "yamaganda", "abhijit_muhurta"):
        p_start = datetime.datetime.fromisoformat(res[key]["start"])
        p_end = datetime.datetime.fromisoformat(res[key]["end"])
        assert sunrise <= p_start < p_end <= sunset


def test_panchang_abhijit_muhurta_is_solar_midday():
    res = compute_panchang(datetime.date(2026, 3, 21), 23.0225, 72.5714, "Asia/Kolkata")
    sunrise = datetime.datetime.fromisoformat(res["sunrise"])
    sunset = datetime.datetime.fromisoformat(res["sunset"])
    midday = sunrise + (sunset - sunrise) / 2
    ab_start = datetime.datetime.fromisoformat(res["abhijit_muhurta"]["start"])
    ab_end = datetime.datetime.fromisoformat(res["abhijit_muhurta"]["end"])
    ab_mid = ab_start + (ab_end - ab_start) / 2
    assert abs((ab_mid - midday).total_seconds()) <= 2


def test_panchang_polar_latitude_raises():
    with pytest.raises(ValueError):
        compute_panchang(datetime.date(2026, 6, 21), 75.0, 10.0, "UTC")


def test_panchang_dst_timezone():
    res = compute_panchang(datetime.date(2026, 7, 15), 51.5074, -0.1278, "Europe/London")
    sunrise = datetime.datetime.fromisoformat(res["sunrise"])
    assert sunrise.tzinfo == ZoneInfo("Europe/London") or sunrise.utcoffset() == datetime.timedelta(hours=1)


def _assert_within(actual_iso: str, expected_hm: str, *, date_str: str = "2026-12-12", tol_sec: int = 120) -> None:
    actual = datetime.datetime.fromisoformat(actual_iso)
    expected = datetime.datetime.fromisoformat(f"{date_str}T{expected_hm}:00+05:30")
    assert abs((actual - expected).total_seconds()) <= tol_sec, (
        f"Expected {expected.isoformat()} (±{tol_sec}s), got {actual.isoformat()}"
    )


def test_panchang_ahmedabad_2026_12_12_drik_sunrise_sunset():
    """Verify extended Panchang items for Ahmedabad 2026-12-12 against Drik reference."""
    res = compute_panchang(datetime.date(2026, 12, 12), 23.0225, 72.5714, "Asia/Kolkata")
    sunrise = datetime.datetime.fromisoformat(res["sunrise"])
    sunset = datetime.datetime.fromisoformat(res["sunset"])

    sunrise_rounded = (sunrise + datetime.timedelta(seconds=30)).strftime("%H:%M")
    sunset_rounded = (sunset + datetime.timedelta(seconds=30)).strftime("%H:%M")
    assert sunrise_rounded == "07:11"
    assert sunset_rounded == "17:56"

    # Muhurtas matching Drik within ±2 min
    _assert_within(res["abhijit_muhurta"]["start"], "12:12")
    _assert_within(res["abhijit_muhurta"]["end"], "12:55")
    _assert_within(res["vijaya_muhurta"]["start"], "14:21")
    _assert_within(res["vijaya_muhurta"]["end"], "15:04")
    _assert_within(res["godhuli_muhurta"]["end"], "18:20")
    _assert_within(res["nishita_muhurta"]["start"], "00:07", date_str="2026-12-13")
    _assert_within(res["nishita_muhurta"]["end"], "01:00", date_str="2026-12-13")

    # Dur Muhurtam (Saturday slots 1 and 2) within ±2 min
    assert len(res["dur_muhurtam"]) == 2
    _assert_within(res["dur_muhurtam"][0]["start"], "07:11")
    _assert_within(res["dur_muhurtam"][0]["end"], "07:54")
    _assert_within(res["dur_muhurtam"][1]["start"], "07:54")
    _assert_within(res["dur_muhurtam"][1]["end"], "08:37")

    # Bhadra (Vishti Karana), Ravi Yoga, Sarvartha Siddhi Yoga within ±2 min
    assert len(res["bhadra"]) == 1
    _assert_within(res["bhadra"][0]["start"], "03:27", date_str="2026-12-13")
    _assert_within(res["bhadra"][0]["end"], "07:12", date_str="2026-12-13")

    assert len(res["ravi_yoga"]) == 1
    _assert_within(res["ravi_yoga"][0]["start"], "07:11")
    _assert_within(res["ravi_yoga"][0]["end"], "06:12", date_str="2026-12-13")

    assert len(res["sarvartha_siddhi_yoga"]) == 1
    _assert_within(res["sarvartha_siddhi_yoga"][0]["start"], "06:12", date_str="2026-12-13")
    _assert_within(res["sarvartha_siddhi_yoga"][0]["end"], "07:12", date_str="2026-12-13")

    # Brahma Muhurta = sunrise - 2 night muhurtas to sunrise - 1 night muhurta (05:25 - 06:18)
    _assert_within(res["brahma_muhurta"]["start"], "05:25")
    _assert_within(res["brahma_muhurta"]["end"], "06:18")

    # Godhuli start = sunset (17:56; Drik starts 3m earlier at 17:53)
    assert datetime.datetime.fromisoformat(res["godhuli_muhurta"]["start"]) == sunset.replace(microsecond=0)

    # Moonrise & Moonset using topocentric upper limb with BIT_NO_REFRACTION (within ±2 min of Drik 09:50 / 20:39)
    assert res["moonrise"] is not None and res["moonset"] is not None
    _assert_within(res["moonrise"], "09:50")
    _assert_within(res["moonset"], "20:39")

    # Chandrabalam (6 good signs for Sagittarius Moon: Gemini, Cancer, Libra, Sagittarius, Aquarius, Pisces)
    good_signs = [s["name"] for s in res["chandrabalam"]["good_signs"]]
    assert good_signs == ["Gemini", "Cancer", "Libra", "Sagittarius", "Aquarius", "Pisces"]

    # Tarabalam (18 favorable nakshatras)
    assert len(res["tarabalam"]["good_nakshatras"]) == 18

    # Moon & Sun pada changes through the Vedic day
    assert len(res["pada_changes"]["moon"]) == 4
    assert res["pada_changes"]["moon"][-1]["to_nakshatra"] == "Shravana"
    assert res["pada_changes"]["moon"][-1]["to_pada"] == 1
    assert len(res["pada_changes"]["sun"]) == 1
    assert res["pada_changes"]["sun"][0]["from_nakshatra"] == "Jyeshtha"
    assert res["pada_changes"]["sun"][0]["from_pada"] == 3
    assert res["pada_changes"]["sun"][0]["to_pada"] == 4
