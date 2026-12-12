"""
Panchang (Hindu almanac) calculations — pure math using Swiss Ephemeris (Moshier) & Lahiri ayanamsa.

Computes for a calendar date + latitude + longitude + IANA timezone:
- Sunrise and sunset (swisseph.rise_trans, upper-limb with atmospheric refraction)
- Vara (Vedic weekday starting at sunrise)
- Tithi prevailing at sunrise with start and end times (root-finding on Moon - Sun)
- Nakshatra prevailing at sunrise with pada and end time (root-finding on Moon)
- Yoga prevailing at sunrise with end time (root-finding on Sun + Moon)
- Karana prevailing at sunrise with end time (root-finding on Moon - Sun, 6° steps)
- Moon sign (Rashi) at sunrise
- Inauspicious periods: Rahu Kalam, Gulika Kalam, Yamaganda (8-part daytime division)
- Auspicious period: Abhijit Muhurta (8th of 15 daytime muhurtas around solar noon)
"""
from __future__ import annotations

import datetime
from typing import Any, Callable, Dict, TypedDict
from zoneinfo import ZoneInfo

import swisseph as swe

from app.engine.config import DEFAULT_SETTINGS, CalcSettings
from app.engine.ephemeris import init_ephemeris
from app.engine.nakshatra import NAKSHATRAS, SIGNS, get_nakshatra_info, sign_from_longitude

__all__ = [
    "PanchangPeriod",
    "PanchangResult",
    "compute_panchang",
    "compute_panchang_limbs",
]

_POLAR_LATITUDE_LIMIT = 66.0

VARA_INFO: tuple[dict[str, str], ...] = (
    {"en": "Monday (Somavara)", "sa": "Somavara", "gu": "સોમવાર", "hi": "सोमवार"},
    {"en": "Tuesday (Mangalavara)", "sa": "Mangalavara", "gu": "મંગળવાર", "hi": "मंगलवार"},
    {"en": "Wednesday (Budhavara)", "sa": "Budhavara", "gu": "બુધવાર", "hi": "बुधवार"},
    {"en": "Thursday (Guruvara)", "sa": "Guruvara", "gu": "ગુરુવાર", "hi": "गुरुवार"},
    {"en": "Friday (Shukravara)", "sa": "Shukravara", "gu": "શુક્રવાર", "hi": "शुक्रवार"},
    {"en": "Saturday (Shanivara)", "sa": "Shanivara", "gu": "શનિવાર", "hi": "शनिवार"},
    {"en": "Sunday (Ravivara)", "sa": "Ravivara", "gu": "રવિવાર", "hi": "रविवार"},
)

TITHI_NAMES: tuple[str, ...] = (
    "Pratipada",
    "Dwitiya",
    "Tritiya",
    "Chaturthi",
    "Panchami",
    "Shashthi",
    "Saptami",
    "Ashtami",
    "Navami",
    "Dashami",
    "Ekadashi",
    "Dwadashi",
    "Trayodashi",
    "Chaturdashi",
    "Purnima",
    "Pratipada",
    "Dwitiya",
    "Tritiya",
    "Chaturthi",
    "Panchami",
    "Shashthi",
    "Saptami",
    "Ashtami",
    "Navami",
    "Dashami",
    "Ekadashi",
    "Dwadashi",
    "Trayodashi",
    "Chaturdashi",
    "Amavasya",
)

YOGA_NAMES: tuple[str, ...] = (
    "Vishkambha",
    "Priti",
    "Ayushman",
    "Saubhagya",
    "Shobhana",
    "Atiganda",
    "Sukarma",
    "Dhriti",
    "Shula",
    "Ganda",
    "Vriddhi",
    "Dhruva",
    "Vyaghata",
    "Harshana",
    "Vajra",
    "Siddhi",
    "Vyatipata",
    "Variyana",
    "Parigha",
    "Shiva",
    "Siddha",
    "Sadhya",
    "Shubha",
    "Shukla",
    "Brahma",
    "Indra",
    "Vaidhriti",
)

MOVABLE_KARANAS: tuple[str, ...] = (
    "Bava",
    "Balava",
    "Kaulava",
    "Taitila",
    "Garaja",
    "Vanija",
    "Vishti",
)

# 1-indexed daytime 1/8th slot by weekday (0=Mon .. 6=Sun)
_RAHU_SLOT = {0: 2, 1: 7, 2: 5, 3: 6, 4: 4, 5: 3, 6: 8}
_YAMAGANDA_SLOT = {0: 4, 1: 3, 2: 2, 3: 1, 4: 7, 5: 6, 6: 5}
_GULIKA_SLOT = {0: 6, 1: 5, 2: 4, 3: 3, 4: 2, 5: 1, 6: 7}


class PanchangPeriod(TypedDict):
    start: str
    end: str


class PanchangResult(TypedDict):
    date: str
    timezone: str
    sunrise: str
    sunset: str
    vara: Dict[str, Any]
    tithi: Dict[str, Any]
    nakshatra: Dict[str, Any]
    yoga: Dict[str, Any]
    karana: Dict[str, Any]
    moon_sign: Dict[str, Any]
    rahu_kalam: PanchangPeriod
    gulika_kalam: PanchangPeriod
    yamaganda: PanchangPeriod
    abhijit_muhurta: PanchangPeriod


def _utc_to_jd(dt_utc: datetime.datetime) -> float:
    return swe.julday(
        dt_utc.year,
        dt_utc.month,
        dt_utc.day,
        dt_utc.hour + dt_utc.minute / 60.0 + (dt_utc.second + dt_utc.microsecond / 1e6) / 3600.0,
    )


def _jd_to_local(jd: float, tz: ZoneInfo) -> datetime.datetime:
    year, month, day, hour_float = swe.revjul(jd, 1)
    hour = int(hour_float)
    rem_min = (hour_float - hour) * 60.0
    minute = int(rem_min)
    sec_float = (rem_min - minute) * 60.0
    second = int(round(sec_float))
    if second >= 60:
        second -= 60
        minute += 1
    if minute >= 60:
        minute -= 60
        hour += 1
    dt_utc = datetime.datetime(year, month, day, 0, 0, 0, tzinfo=datetime.timezone.utc) + datetime.timedelta(
        hours=hour, minutes=minute, seconds=second
    )
    return dt_utc.astimezone(tz)


def _signed_angle_diff(current: float, target: float) -> float:
    """Returns signed angular difference (current - target) wrapped to [-180, 180)."""
    return ((current - target + 180.0) % 360.0) - 180.0


def _sun_moon_lons(jd: float) -> tuple[float, float]:
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
    sun_xx, _ = swe.calc_ut(jd, swe.SUN, flags)
    moon_xx, _ = swe.calc_ut(jd, swe.MOON, flags)
    return sun_xx[0] % 360.0, moon_xx[0] % 360.0


def _find_crossing(
    jd_ref: float,
    angle_fn: Callable[[float], float],
    target_deg: float,
    direction: int = 1,
    max_hours: float = 40.0,
) -> float:
    """
    Finds the Julian Day when ``angle_fn(jd)`` crosses ``target_deg`` using step scan + bisection.
    direction=+1 searches forward from jd_ref; direction=-1 searches backward.
    """
    step = (1.0 / 24.0) * direction  # 1 hour step
    prev_jd = jd_ref
    prev_val = _signed_angle_diff(angle_fn(prev_jd), target_deg)
    max_steps = int(max_hours) + 2

    for _ in range(max_steps):
        next_jd = prev_jd + step
        next_val = _signed_angle_diff(angle_fn(next_jd), target_deg)
        # Detect crossing avoiding the ±180° discontinuity wrap
        if abs(next_val - prev_val) < 90.0 and (
            (prev_val <= 0.0 <= next_val) or (prev_val >= 0.0 >= next_val)
        ):
            lo, hi = (prev_jd, next_jd) if prev_jd < next_jd else (next_jd, prev_jd)
            lo_val = _signed_angle_diff(angle_fn(lo), target_deg)
            for _ in range(36):
                mid = 0.5 * (lo + hi)
                mid_val = _signed_angle_diff(angle_fn(mid), target_deg)
                if (lo_val <= 0.0 and mid_val <= 0.0) or (lo_val >= 0.0 and mid_val >= 0.0):
                    lo = mid
                    lo_val = mid_val
                else:
                    hi = mid
            return 0.5 * (lo + hi)
        prev_jd = next_jd
        prev_val = next_val

    return jd_ref + (24.0 / 24.0) * direction


def _karana_name(karana_num: int) -> str:
    if karana_num == 1:
        return "Kimstughna"
    if karana_num == 58:
        return "Shakuni"
    if karana_num == 59:
        return "Chatushpada"
    if karana_num == 60:
        return "Nagava"
    return MOVABLE_KARANAS[(karana_num - 2) % 7]


def _slot_period(
    sunrise_dt: datetime.datetime,
    eighth_td: datetime.timedelta,
    slot_1_to_8: int,
) -> PanchangPeriod:
    start = (sunrise_dt + eighth_td * (slot_1_to_8 - 1)).replace(microsecond=0)
    end = (sunrise_dt + eighth_td * slot_1_to_8).replace(microsecond=0)
    return PanchangPeriod(start=start.isoformat(), end=end.isoformat())


def compute_panchang(
    target_date: datetime.date,
    lat: float,
    lon: float,
    tz_name: str,
    settings: CalcSettings = DEFAULT_SETTINGS,
) -> PanchangResult:
    """
    Computes full Vedic Panchang for *target_date* at (*lat*, *lon*, *tz_name*).
    All calculations are pure math via Swiss Ephemeris (Moshier, Lahiri ayanamsa).
    """
    if abs(lat) > _POLAR_LATITUDE_LIMIT:
        raise ValueError(
            f"Latitude {lat:.2f}° exceeds ±{_POLAR_LATITUDE_LIMIT}° where sunrise/sunset are undefined."
        )

    tz = ZoneInfo(tz_name)
    init_ephemeris(settings)

    local_midnight = datetime.datetime(
        target_date.year, target_date.month, target_date.day, 0, 0, 0, tzinfo=tz
    )
    jd_midnight = _utc_to_jd(local_midnight.astimezone(datetime.timezone.utc))

    # Default Swiss Ephemeris rise_trans flags: upper-limb rule + atmospheric refraction (no BIT_DISC_CENTER)
    rs_flags_rise = swe.CALC_RISE
    rs_flags_set = swe.CALC_SET
    res_rise, tret_rise = swe.rise_trans(jd_midnight, swe.SUN, rs_flags_rise, (lon, lat, 0.0))
    if res_rise != 0:
        raise ValueError("Could not compute sunrise for the given date and coordinates.")
    jd_sunrise = float(tret_rise[0])

    res_set, tret_set = swe.rise_trans(jd_sunrise, swe.SUN, rs_flags_set, (lon, lat, 0.0))
    if res_set != 0:
        raise ValueError("Could not compute sunset for the given date and coordinates.")
    jd_sunset = float(tret_set[0])

    sunrise_dt = _jd_to_local(jd_sunrise, tz)
    sunset_dt = _jd_to_local(jd_sunset, tz)

    # Vara (weekday starting at sunrise)
    wd = sunrise_dt.date().weekday()  # 0=Mon .. 6=Sun
    vara_meta = VARA_INFO[wd]

    # Sidereal longitudes at sunrise
    sun_lon, moon_lon = _sun_moon_lons(jd_sunrise)
    diff_deg = (moon_lon - sun_lon) % 360.0
    yoga_deg = (sun_lon + moon_lon) % 360.0

    def _diff_fn(jd: float) -> float:
        s, m = _sun_moon_lons(jd)
        return (m - s) % 360.0

    def _moon_fn(jd: float) -> float:
        _, m = _sun_moon_lons(jd)
        return m

    def _yoga_fn(jd: float) -> float:
        s, m = _sun_moon_lons(jd)
        return (s + m) % 360.0

    # 1. Tithi prevailing at sunrise (12° each)
    tithi_num = int(diff_deg // 12.0) + 1  # 1..30
    paksha = "Shukla" if tithi_num <= 15 else "Krishna"
    tithi_base_name = TITHI_NAMES[tithi_num - 1]
    tithi_full_name = f"{paksha} {tithi_base_name}"
    jd_tithi_start = _find_crossing(jd_sunrise, _diff_fn, ((tithi_num - 1) * 12.0) % 360.0, direction=-1)
    jd_tithi_end = _find_crossing(jd_sunrise, _diff_fn, (tithi_num * 12.0) % 360.0, direction=1)

    # 2. Nakshatra prevailing at sunrise (360/27° each)
    nak_span = 360.0 / 27.0
    nak_info = get_nakshatra_info(moon_lon)
    nak_idx = int(moon_lon // nak_span) % 27
    jd_nak_end = _find_crossing(jd_sunrise, _moon_fn, ((nak_idx + 1) * nak_span) % 360.0, direction=1)

    # 3. Yoga prevailing at sunrise (360/27° each)
    yoga_idx = int(yoga_deg // nak_span) % 27
    jd_yoga_end = _find_crossing(jd_sunrise, _yoga_fn, ((yoga_idx + 1) * nak_span) % 360.0, direction=1)

    # 4. Karana prevailing at sunrise (6° each)
    karana_num = int(diff_deg // 6.0) + 1  # 1..60
    jd_karana_end = _find_crossing(jd_sunrise, _diff_fn, (karana_num * 6.0) % 360.0, direction=1)

    # 5. Moon Sign (Rashi) at sunrise
    moon_sign_info = sign_from_longitude(moon_lon)
    moon_sign_idx = int(moon_lon // 30.0) % 12

    # 6. Daytime muhurtas / inauspicious periods
    day_dur = sunset_dt - sunrise_dt
    eighth_td = day_dur / 8
    rahu_kalam = _slot_period(sunrise_dt, eighth_td, _RAHU_SLOT[wd])
    gulika_kalam = _slot_period(sunrise_dt, eighth_td, _GULIKA_SLOT[wd])
    yamaganda = _slot_period(sunrise_dt, eighth_td, _YAMAGANDA_SLOT[wd])

    # Abhijit Muhurta: 8th of 15 muhurtas of daytime (7/15 to 8/15 of daylight)
    muhurta_td = day_dur / 15
    abhijit_muhurta = PanchangPeriod(
        start=(sunrise_dt + muhurta_td * 7).replace(microsecond=0).isoformat(),
        end=(sunrise_dt + muhurta_td * 8).replace(microsecond=0).isoformat(),
    )

    return PanchangResult(
        date=target_date.isoformat(),
        timezone=tz_name,
        sunrise=sunrise_dt.isoformat(),
        sunset=sunset_dt.isoformat(),
        vara={"weekday_index": wd, **vara_meta},
        tithi={
            "number": tithi_num,
            "paksha": paksha,
            "name": tithi_full_name,
            "short_name": tithi_base_name,
            "start": _jd_to_local(jd_tithi_start, tz).isoformat(),
            "end": _jd_to_local(jd_tithi_end, tz).isoformat(),
        },
        nakshatra={
            "index": nak_idx + 1,
            "name": nak_info["nakshatra"],
            "name_gu": nak_info["nakshatra_gu"],
            "name_hi": nak_info["nakshatra_hi"],
            "pada": nak_info["pada"],
            "lord": nak_info["lord"],
            "end": _jd_to_local(jd_nak_end, tz).isoformat(),
        },
        yoga={
            "index": yoga_idx + 1,
            "name": YOGA_NAMES[yoga_idx],
            "end": _jd_to_local(jd_yoga_end, tz).isoformat(),
        },
        karana={
            "index": karana_num,
            "name": _karana_name(karana_num),
            "end": _jd_to_local(jd_karana_end, tz).isoformat(),
        },
        moon_sign={
            "sign_index": moon_sign_idx,
            "name": moon_sign_info["name"],
            "name_sa": moon_sign_info["name_sa"],
            "name_gu": SIGNS[moon_sign_idx]["name_gu"],
            "name_hi": SIGNS[moon_sign_idx]["name_hi"],
        },
        rahu_kalam=rahu_kalam,
        gulika_kalam=gulika_kalam,
        yamaganda=yamaganda,
        abhijit_muhurta=abhijit_muhurta,
    )


def compute_panchang_limbs(
    target_date: datetime.date,
    lat: float,
    lon: float,
    tz_name: str,
    settings: CalcSettings = DEFAULT_SETTINGS,
) -> PanchangResult:
    """Alias for :func:`compute_panchang`."""
    return compute_panchang(target_date, lat, lon, tz_name, settings=settings)


def _unused_nak_ref() -> int:
    return len(NAKSHATRAS)
