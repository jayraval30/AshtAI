"""
Panchang (Hindu almanac) calculations — pure math using Swiss Ephemeris (Moshier) & Lahiri ayanamsa.

Computes for a calendar date + latitude + longitude + IANA timezone:
- Sunrise and sunset (swisseph.rise_trans, upper-limb with atmospheric refraction)
- Moonrise and moonset (swisseph.rise_trans, topocentric upper-limb with BIT_NO_REFRACTION)
- Vara (Vedic weekday starting at sunrise)
- Tithi prevailing at sunrise with start and end times (root-finding on Moon - Sun)
- Nakshatra prevailing at sunrise with pada and end time (root-finding on Moon)
- Yoga prevailing at sunrise with end time (root-finding on Sun + Moon)
- Karana prevailing at sunrise with end time (root-finding on Moon - Sun, 6° steps)
- Moon sign (Rashi) at sunrise
- Auspicious muhurtas: Brahma Muhurta, Abhijit Muhurta, Vijaya Muhurta, Godhuli Muhurta, Nishita Muhurta
- Inauspicious periods: Rahu Kalam, Gulika Kalam, Yamaganda, Dur Muhurtam, Bhadra (Vishti Karana)
- Special yogas: Ravi Yoga, Sarvartha Siddhi Yoga
- Daily Tara & Rashi guidance: Chandrabalam, Tarabalam
- Moon and Sun nakshatra pada change times through the Vedic day [sunrise, next_sunrise]
"""
from __future__ import annotations

import datetime
from typing import Any, Callable, Dict, List, Optional, TypedDict
from zoneinfo import ZoneInfo

import swisseph as swe

from app.engine.config import DEFAULT_SETTINGS, CalcSettings
from app.engine.ephemeris import init_ephemeris
from app.engine.nakshatra import NAKSHATRAS, SIGNS, get_nakshatra_info, sign_from_longitude

__all__ = [
    "PanchangPeriod",
    "PadaChangeEvent",
    "PanchangResult",
    "compute_panchang",
    "compute_panchang_limbs",
]

_POLAR_LATITUDE_LIMIT = 66.0
_NAK_SPAN = 360.0 / 27.0
_PADA_SPAN = 360.0 / 108.0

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

# 1-indexed daytime 1/15th muhurta slots from sunrise for Dur Muhurtam by weekday (0=Mon .. 6=Sun)
_DUR_MUHURTAM_SLOTS: Dict[int, tuple[int, ...]] = {
    0: (9, 12),   # Monday
    1: (4,),      # Tuesday
    2: (8,),      # Wednesday
    3: (6, 12),   # Thursday
    4: (4, 9),    # Friday
    5: (1, 2),    # Saturday
    6: (14,),     # Sunday
}

# Ravi Yoga: 1-based nakshatra counts from Sun's nakshatra to Moon's nakshatra
_RAVI_YOGA_DISTANCES = frozenset({4, 6, 9, 10, 13, 20})

# Sarvartha Siddhi Yoga: weekday (0=Mon..6=Sun) -> 0-based Moon nakshatra indices
_SARVARTHA_SIDDHI_NAKSHATRAS: Dict[int, frozenset[int]] = {
    0: frozenset({3, 4, 7, 16, 21}),               # Mon: Rohini, Mrigashira, Pushya, Anuradha, Shravana
    1: frozenset({0, 2, 8, 25}),                   # Tue: Ashwini, Krittika, Ashlesha, Uttara Bhadrapada
    2: frozenset({2, 3, 4, 12, 16}),               # Wed: Krittika, Rohini, Mrigashira, Hasta, Anuradha
    3: frozenset({0, 6, 7, 16, 26}),               # Thu: Ashwini, Punarvasu, Pushya, Anuradha, Revati
    4: frozenset({0, 6, 16, 21, 26}),              # Fri: Ashwini, Punarvasu, Anuradha, Shravana, Revati
    5: frozenset({3, 14, 21}),                     # Sat: Rohini, Swati, Shravana
    6: frozenset({0, 7, 11, 12, 18, 20, 25}),      # Sun: Ashwini, Pushya, U.Phalguni, Hasta, Mula, U.Ashadha, U.Bhadrapada
}

# Chandrabalam: houses from natal Janma Rashi where today's Moon is favorable
_CHANDRABALAM_HOUSES = frozenset({1, 3, 6, 7, 10, 11})

# Tarabalam: favorable 1..9 Taras counted from natal Janma Nakshatra to today's Moon Nakshatra
_TARA_INFO: Dict[int, Dict[str, str]] = {
    1: {"en": "Janma", "gu": "જન્મ", "hi": "जन्म"},
    2: {"en": "Sampat", "gu": "સંપત", "hi": "संपत"},
    4: {"en": "Kshema", "gu": "ક્ષેમ", "hi": "क्षेम"},
    6: {"en": "Sadhaka", "gu": "સાધક", "hi": "साधक"},
    8: {"en": "Mitra", "gu": "મિત્ર", "hi": "मित्र"},
    9: {"en": "Parama Mitra", "gu": "પરમ મિત્ર", "hi": "परम मित्र"},
}
_FAVORABLE_TARAS = frozenset(_TARA_INFO.keys())


class PanchangPeriod(TypedDict):
    start: str
    end: str


class PadaChangeEvent(TypedDict):
    body: str
    time: str
    from_nakshatra: str
    from_nakshatra_gu: str
    from_nakshatra_hi: str
    from_pada: int
    to_nakshatra: str
    to_nakshatra_gu: str
    to_nakshatra_hi: str
    to_pada: int


class PanchangResult(TypedDict):
    date: str
    timezone: str
    sunrise: str
    sunset: str
    moonrise: Optional[str]
    moonset: Optional[str]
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
    brahma_muhurta: PanchangPeriod
    vijaya_muhurta: PanchangPeriod
    godhuli_muhurta: PanchangPeriod
    nishita_muhurta: PanchangPeriod
    dur_muhurtam: List[PanchangPeriod]
    bhadra: List[PanchangPeriod]
    ravi_yoga: List[PanchangPeriod]
    sarvartha_siddhi_yoga: List[PanchangPeriod]
    chandrabalam: Dict[str, Any]
    tarabalam: Dict[str, Any]
    pada_changes: Dict[str, Any]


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
    start_dt: datetime.datetime,
    slot_td: datetime.timedelta,
    slot_1_based: int,
) -> PanchangPeriod:
    start = (start_dt + slot_td * (slot_1_based - 1)).replace(microsecond=0)
    end = (start_dt + slot_td * slot_1_based).replace(microsecond=0)
    return PanchangPeriod(start=start.isoformat(), end=end.isoformat())


def _collect_crossings_in_window(
    jd_start: float,
    jd_end: float,
    angle_fn: Callable[[float], float],
    span_deg: float,
    num_divisions: int,
) -> List[tuple[float, int, int]]:
    """
    Collect all forward crossings of ``span_deg`` divisions within ``(jd_start, jd_end]``.
    Returns list of ``(jd_crossing, from_idx, to_idx)``.
    """
    events: List[tuple[float, int, int]] = []
    cur_jd = jd_start
    cur_idx = int(angle_fn(cur_jd) // span_deg) % num_divisions
    while cur_jd < jd_end:
        next_idx = (cur_idx + 1) % num_divisions
        target_deg = (next_idx * span_deg) % 360.0
        cross_jd = _find_crossing(cur_jd, angle_fn, target_deg, direction=1, max_hours=30.0)
        if cross_jd > jd_end or cross_jd <= cur_jd:
            break
        events.append((cross_jd, cur_idx, next_idx))
        cur_jd = cross_jd + 1e-4
        cur_idx = next_idx
    return events


def _merge_jd_intervals(
    intervals: List[tuple[float, float]],
    tz: ZoneInfo,
) -> List[PanchangPeriod]:
    """Merge contiguous JD intervals and convert to local ISO PanchangPeriod list."""
    if not intervals:
        return []
    merged: List[tuple[float, float]] = [intervals[0]]
    for start_jd, end_jd in intervals[1:]:
        prev_start, prev_end = merged[-1]
        if abs(start_jd - prev_end) < 1e-3:
            merged[-1] = (prev_start, end_jd)
        else:
            merged.append((start_jd, end_jd))
    return [
        PanchangPeriod(
            start=_jd_to_local(s, tz).replace(microsecond=0).isoformat(),
            end=_jd_to_local(e, tz).replace(microsecond=0).isoformat(),
        )
        for s, e in merged
        if e - s > 1e-4
    ]


def _compute_bhadra_windows(
    jd_sunrise: float,
    jd_next_sunrise: float,
    diff_fn: Callable[[float], float],
    tz: ZoneInfo,
) -> List[PanchangPeriod]:
    """Compute Vishti (Bhadra) karana intervals overlapping [jd_sunrise, jd_next_sunrise]."""
    intervals: List[tuple[float, float]] = []
    cur_jd = jd_sunrise
    cur_karana = int(diff_fn(cur_jd) // 6.0) + 1  # 1..60
    while cur_jd < jd_next_sunrise:
        next_karana = (cur_karana % 60) + 1
        target_deg = (cur_karana * 6.0) % 360.0
        cross_jd = _find_crossing(cur_jd, diff_fn, target_deg, direction=1, max_hours=30.0)
        seg_end = min(cross_jd, jd_next_sunrise)
        if _karana_name(cur_karana) == "Vishti":
            intervals.append((cur_jd, seg_end))
        if cross_jd >= jd_next_sunrise or cross_jd <= cur_jd:
            break
        cur_jd = cross_jd + 1e-4
        cur_karana = next_karana
    return _merge_jd_intervals(intervals, tz)


def _compute_yoga_windows(
    jd_sunrise: float,
    jd_next_sunrise: float,
    wd: int,
    sun_fn: Callable[[float], float],
    moon_fn: Callable[[float], float],
    tz: ZoneInfo,
) -> tuple[List[PanchangPeriod], List[PanchangPeriod]]:
    """Compute Ravi Yoga and Sarvartha Siddhi Yoga intervals within [jd_sunrise, jd_next_sunrise]."""
    sun_events = _collect_crossings_in_window(jd_sunrise, jd_next_sunrise, sun_fn, _NAK_SPAN, 27)
    moon_events = _collect_crossings_in_window(jd_sunrise, jd_next_sunrise, moon_fn, _NAK_SPAN, 27)

    boundaries = sorted({jd_sunrise, jd_next_sunrise, *(e[0] for e in sun_events), *(e[0] for e in moon_events)})
    ravi_intervals: List[tuple[float, float]] = []
    sarvartha_intervals: List[tuple[float, float]] = []
    good_sarvartha = _SARVARTHA_SIDDHI_NAKSHATRAS[wd]

    for a_jd, b_jd in zip(boundaries, boundaries[1:]):
        if b_jd - a_jd <= 1e-5:
            continue
        mid_jd = 0.5 * (a_jd + b_jd)
        s_lon, m_lon = _sun_moon_lons(mid_jd)
        s_nak = int(s_lon // _NAK_SPAN) % 27
        m_nak = int(m_lon // _NAK_SPAN) % 27
        dist = ((m_nak - s_nak) % 27) + 1
        if dist in _RAVI_YOGA_DISTANCES:
            ravi_intervals.append((a_jd, b_jd))
        if m_nak in good_sarvartha:
            sarvartha_intervals.append((a_jd, b_jd))

    return _merge_jd_intervals(ravi_intervals, tz), _merge_jd_intervals(sarvartha_intervals, tz)


def _compute_chandrabalam(moon_sign_idx: int) -> List[Dict[str, Any]]:
    """Return favorable natal Janma Rashis for today's transit Moon sign (houses 1,3,6,7,10,11)."""
    good_indices = sorted(
        (moon_sign_idx - (h - 1)) % 12
        for h in _CHANDRABALAM_HOUSES
    )
    return [
        {
            "sign_index": idx,
            "name": SIGNS[idx]["name"],
            "name_sa": SIGNS[idx]["name_sa"],
            "name_gu": SIGNS[idx]["name_gu"],
            "name_hi": SIGNS[idx]["name_hi"],
            "house_from_natal": ((moon_sign_idx - idx) % 12) + 1,
        }
        for idx in good_indices
    ]


def _compute_tarabalam(moon_nak_idx: int) -> List[Dict[str, Any]]:
    """Return favorable natal Janma Nakshatras for today's transit Moon nakshatra."""
    good: List[Dict[str, Any]] = []
    for natal_idx in range(27):
        tara = ((moon_nak_idx - natal_idx) % 27) % 9 + 1
        if tara in _FAVORABLE_TARAS:
            meta = _TARA_INFO[tara]
            nak = NAKSHATRAS[natal_idx]
            good.append(
                {
                    "index": natal_idx + 1,
                    "name": nak["name"],
                    "name_gu": nak["name_gu"],
                    "name_hi": nak["name_hi"],
                    "tara_number": tara,
                    "tara_name": meta["en"],
                    "tara_name_gu": meta["gu"],
                    "tara_name_hi": meta["hi"],
                }
            )
    return good


def _compute_pada_changes(
    jd_sunrise: float,
    jd_next_sunrise: float,
    sun_fn: Callable[[float], float],
    moon_fn: Callable[[float], float],
    tz: ZoneInfo,
) -> Dict[str, Any]:
    """Compute Moon and Sun nakshatra pada change events in [jd_sunrise, jd_next_sunrise]."""

    def _events_for_body(body: str, fn: Callable[[float], float]) -> List[PadaChangeEvent]:
        raw = _collect_crossings_in_window(jd_sunrise, jd_next_sunrise, fn, _PADA_SPAN, 108)
        out: List[PadaChangeEvent] = []
        for cross_jd, from_p, to_p in raw:
            before_info = get_nakshatra_info((from_p * _PADA_SPAN + 0.01) % 360.0)
            after_info = get_nakshatra_info((to_p * _PADA_SPAN + 0.01) % 360.0)
            out.append(
                PadaChangeEvent(
                    body=body,
                    time=_jd_to_local(cross_jd, tz).replace(microsecond=0).isoformat(),
                    from_nakshatra=before_info["nakshatra"],
                    from_nakshatra_gu=before_info["nakshatra_gu"],
                    from_nakshatra_hi=before_info["nakshatra_hi"],
                    from_pada=before_info["pada"],
                    to_nakshatra=after_info["nakshatra"],
                    to_nakshatra_gu=after_info["nakshatra_gu"],
                    to_nakshatra_hi=after_info["nakshatra_hi"],
                    to_pada=after_info["pada"],
                )
            )
        return out

    moon_events = _events_for_body("Moon", moon_fn)
    sun_events = _events_for_body("Sun", sun_fn)
    return {"moon": moon_events, "sun": sun_events}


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
    next_local_midnight = local_midnight + datetime.timedelta(days=1)
    jd_midnight = _utc_to_jd(local_midnight.astimezone(datetime.timezone.utc))
    jd_next_midnight = _utc_to_jd(next_local_midnight.astimezone(datetime.timezone.utc))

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

    res_next_rise, tret_next_rise = swe.rise_trans(jd_sunset, swe.SUN, rs_flags_rise, (lon, lat, 0.0))
    if res_next_rise != 0:
        raise ValueError("Could not compute next sunrise for the given date and coordinates.")
    jd_next_sunrise = float(tret_next_rise[0])

    sunrise_dt = _jd_to_local(jd_sunrise, tz)
    sunset_dt = _jd_to_local(jd_sunset, tz)
    next_sunrise_dt = _jd_to_local(jd_next_sunrise, tz)

    # Set observer location for topocentric Moonrise/Moonset (upper limb, no refraction)
    swe.set_topo(lon, lat, 0.0)
    topo_flags = swe.FLG_SWIEPH | swe.FLG_TOPOCTR
    moon_rise_rsmi = rs_flags_rise | swe.BIT_NO_REFRACTION
    moon_set_rsmi = rs_flags_set | swe.BIT_NO_REFRACTION

    # Moonrise & Moonset on this calendar day [local_midnight, next_local_midnight)
    moonrise_iso: Optional[str] = None
    res_mrise, tret_mrise = swe.rise_trans(
        jd_midnight, swe.MOON, moon_rise_rsmi, (lon, lat, 0.0), 0.0, 0.0, topo_flags
    )
    if res_mrise == 0:
        jd_mrise = float(tret_mrise[0])
        if jd_midnight <= jd_mrise < jd_next_midnight:
            moonrise_iso = _jd_to_local(jd_mrise, tz).replace(microsecond=0).isoformat()

    moonset_iso: Optional[str] = None
    res_mset, tret_mset = swe.rise_trans(
        jd_midnight, swe.MOON, moon_set_rsmi, (lon, lat, 0.0), 0.0, 0.0, topo_flags
    )
    if res_mset == 0:
        jd_mset = float(tret_mset[0])
        if jd_midnight <= jd_mset < jd_next_midnight:
            moonset_iso = _jd_to_local(jd_mset, tz).replace(microsecond=0).isoformat()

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

    def _sun_fn(jd: float) -> float:
        s, _ = _sun_moon_lons(jd)
        return s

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
    nak_info = get_nakshatra_info(moon_lon)
    nak_idx = int(moon_lon // _NAK_SPAN) % 27
    jd_nak_end = _find_crossing(jd_sunrise, _moon_fn, ((nak_idx + 1) * _NAK_SPAN) % 360.0, direction=1)

    # 3. Yoga prevailing at sunrise (360/27° each)
    yoga_idx = int(yoga_deg // _NAK_SPAN) % 27
    jd_yoga_end = _find_crossing(jd_sunrise, _yoga_fn, ((yoga_idx + 1) * _NAK_SPAN) % 360.0, direction=1)

    # 4. Karana prevailing at sunrise (6° each)
    karana_num = int(diff_deg // 6.0) + 1  # 1..60
    jd_karana_end = _find_crossing(jd_sunrise, _diff_fn, (karana_num * 6.0) % 360.0, direction=1)

    # 5. Moon Sign (Rashi) at sunrise
    moon_sign_info = sign_from_longitude(moon_lon)
    moon_sign_idx = int(moon_lon // 30.0) % 12

    # 6. Daytime & Nighttime Muhurtas / Inauspicious periods
    day_dur = sunset_dt - sunrise_dt
    eighth_td = day_dur / 8
    day_muhurta_td = day_dur / 15
    night_dur = next_sunrise_dt - sunset_dt
    night_muhurta_td = night_dur / 15

    rahu_kalam = _slot_period(sunrise_dt, eighth_td, _RAHU_SLOT[wd])
    gulika_kalam = _slot_period(sunrise_dt, eighth_td, _GULIKA_SLOT[wd])
    yamaganda = _slot_period(sunrise_dt, eighth_td, _YAMAGANDA_SLOT[wd])

    # Abhijit Muhurta: 8th of 15 daytime muhurtas
    abhijit_muhurta = _slot_period(sunrise_dt, day_muhurta_td, 8)
    # Vijaya Muhurta: 11th of 15 daytime muhurtas
    vijaya_muhurta = _slot_period(sunrise_dt, day_muhurta_td, 11)
    # Brahma Muhurta: sunrise - 2 night muhurtas to sunrise - 1 night muhurta
    brahma_muhurta = PanchangPeriod(
        start=(sunrise_dt - night_muhurta_td * 2).replace(microsecond=0).isoformat(),
        end=(sunrise_dt - night_muhurta_td).replace(microsecond=0).isoformat(),
    )
    # Godhuli Muhurta: sunset to +24 min
    godhuli_muhurta = PanchangPeriod(
        start=sunset_dt.replace(microsecond=0).isoformat(),
        end=(sunset_dt + datetime.timedelta(minutes=24)).replace(microsecond=0).isoformat(),
    )
    # Nishita Muhurta: 8th of 15 night muhurtas
    nishita_muhurta = _slot_period(sunset_dt, night_muhurta_td, 8)
    # Dur Muhurtam: weekday-based 1/15 daytime slots
    dur_muhurtam = [
        _slot_period(sunrise_dt, day_muhurta_td, slot)
        for slot in _DUR_MUHURTAM_SLOTS[wd]
    ]

    # 7. Special yogas & Bhadra across [sunrise, next_sunrise]
    bhadra = _compute_bhadra_windows(jd_sunrise, jd_next_sunrise, _diff_fn, tz)
    ravi_yoga, sarvartha_siddhi_yoga = _compute_yoga_windows(
        jd_sunrise, jd_next_sunrise, wd, _sun_fn, _moon_fn, tz
    )

    # 8. Chandrabalam & Tarabalam (prevailing at sunrise, plus transition note if sign/nak changes)
    chandrabalam = {
        "moon_sign_index": moon_sign_idx,
        "moon_sign_name": moon_sign_info["name"],
        "good_signs": _compute_chandrabalam(moon_sign_idx),
    }
    tarabalam = {
        "moon_nakshatra_index": nak_idx + 1,
        "moon_nakshatra_name": nak_info["nakshatra"],
        "good_nakshatras": _compute_tarabalam(nak_idx),
    }

    # 9. Moon and Sun nakshatra pada change times through the Vedic day
    pada_changes = _compute_pada_changes(jd_sunrise, jd_next_sunrise, _sun_fn, _moon_fn, tz)

    return PanchangResult(
        date=target_date.isoformat(),
        timezone=tz_name,
        sunrise=sunrise_dt.isoformat(),
        sunset=sunset_dt.isoformat(),
        moonrise=moonrise_iso,
        moonset=moonset_iso,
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
        brahma_muhurta=brahma_muhurta,
        vijaya_muhurta=vijaya_muhurta,
        godhuli_muhurta=godhuli_muhurta,
        nishita_muhurta=nishita_muhurta,
        dur_muhurtam=dur_muhurtam,
        bhadra=bhadra,
        ravi_yoga=ravi_yoga,
        sarvartha_siddhi_yoga=sarvartha_siddhi_yoga,
        chandrabalam=chandrabalam,
        tarabalam=tarabalam,
        pada_changes=pada_changes,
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
