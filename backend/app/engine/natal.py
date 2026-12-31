"""
Canonical Natal Snapshot & Birth-Time Sensitivity engine (pure math, zero LLM/DB).

Single source of truth for all natal calculations at the exact birth instant:
- Explicitly separates `AtBirthMoment` values (longitudes, Moon nakshatra & pada,
  tithi, yoga, karana at the birth instant) from `AtSunrise` values (vara_at_sunrise).
- Computes `BirthTimeSensitivity` (minutes of birth-time error that would change
  the Lagna sign, Moon nakshatra, Moon pada, or Vimshottari dasha lord).
- Computes `NatalSnapshot` (frozen dataclass) once per chart.
"""
from __future__ import annotations

import datetime
from dataclasses import dataclass
from typing import Any, Dict, List, Literal, Optional, Tuple
from zoneinfo import ZoneInfo

import swisseph as swe

from app.engine.config import DEFAULT_SETTINGS, CalcSettings
from app.engine.ephemeris import init_ephemeris, julian_day
from app.engine.houses import AscendantData, HouseResult, compute_houses
from app.engine.nakshatra import NAKSHATRAS, SIGNS, get_nakshatra_info, sign_from_longitude
from app.engine.planets import PlanetData, compute_planets

__all__ = [
    "VARA_INFO",
    "TITHI_NAMES",
    "YOGA_NAMES",
    "MOVABLE_KARANAS",
    "karana_name",
    "AtBirthMoment",
    "AtSunrise",
    "BoundarySensitivity",
    "BirthTimeSensitivity",
    "NatalSnapshot",
    "compute_panchang_at_instant",
    "compute_birth_time_sensitivity",
    "compute_natal_snapshot",
]

_NAK_SPAN: float = 360.0 / 27.0   # 13°20'
_PADA_SPAN: float = 360.0 / 108.0  # 3°20'
_SENSITIVITY_WARNING_MINUTES: float = 30.0

VARA_INFO: Tuple[Dict[str, str], ...] = (
    {"en": "Monday (Somavara)", "sa": "Somavara", "gu": "સોમવાર", "hi": "सोमवार"},
    {"en": "Tuesday (Mangalavara)", "sa": "Mangalavara", "gu": "મંગળવાર", "hi": "मंगलवार"},
    {"en": "Wednesday (Budhavara)", "sa": "Budhavara", "gu": "બુધવાર", "hi": "बुधवार"},
    {"en": "Thursday (Guruvara)", "sa": "Guruvara", "gu": "ગુરુવાર", "hi": "गुरुवार"},
    {"en": "Friday (Shukravara)", "sa": "Shukravara", "gu": "શુક્રવાર", "hi": "शुक्रवार"},
    {"en": "Saturday (Shanivara)", "sa": "Shanivara", "gu": "શનિવાર", "hi": "शनिवार"},
    {"en": "Sunday (Ravivara)", "sa": "Ravivara", "gu": "રવિવાર", "hi": "रविवार"},
)

TITHI_NAMES: Tuple[str, ...] = (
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

YOGA_NAMES: Tuple[str, ...] = (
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

MOVABLE_KARANAS: Tuple[str, ...] = (
    "Bava",
    "Balava",
    "Kaulava",
    "Taitila",
    "Garaja",
    "Vanija",
    "Vishti",
)


def karana_name(karana_num: int) -> str:
    """Return classical Karana name for 1-based Karana index (1..60)."""
    if karana_num == 1:
        return "Kimstughna"
    if karana_num == 58:
        return "Shakuni"
    if karana_num == 59:
        return "Chatushpada"
    if karana_num == 60:
        return "Nagava"
    return MOVABLE_KARANAS[(karana_num - 2) % 7]


@dataclass(frozen=True)
class AtBirthMoment:
    """Astrological values computed strictly at the exact birth instant."""

    sun_longitude: float
    moon_longitude: float
    moon_sign_index: int
    moon_sign: str
    moon_sign_sa: str
    moon_sign_gu: str
    moon_sign_hi: str
    moon_nakshatra_index: int    # 0-based (0..26)
    moon_nakshatra_number: int   # 1-based (1..27)
    moon_nakshatra: str
    moon_nakshatra_sa: str
    moon_nakshatra_gu: str
    moon_nakshatra_hi: str
    moon_pada: int               # 1..4
    moon_nakshatra_lord: str
    tithi_number: int            # 1..30
    tithi_paksha: Literal["Shukla", "Krishna"]
    tithi_name: str
    tithi_short_name: str
    yoga_index: int              # 1..27
    yoga_name: str
    karana_index: int            # 1..60
    karana_name: str


@dataclass(frozen=True)
class AtSunrise:
    """Sunrise-anchored Vedic day values (strictly separated from birth-instant values)."""

    vara_at_sunrise: Dict[str, Any]
    sunrise: Optional[str] = None
    sunset: Optional[str] = None


@dataclass(frozen=True)
class BoundarySensitivity:
    """Nearest boundary distance and birth-time error sensitivity for one factor."""

    current_value: str
    adjacent_value: str
    distance_deg: float
    minutes_to_change: float
    direction: Literal["earlier", "later"]
    within_30m: bool


@dataclass(frozen=True)
class BirthTimeSensitivity:
    """Birth-time sensitivity across Lagna, Moon nakshatra, Moon pada, and dasha lord."""

    lagna: BoundarySensitivity
    moon_nakshatra: BoundarySensitivity
    moon_pada: BoundarySensitivity
    dasha_lord: BoundarySensitivity
    any_within_30m: bool
    warnings: Tuple[str, ...]


@dataclass(frozen=True)
class NatalSnapshot:
    """Canonical immutable snapshot computed once per birth chart."""

    julian_day: float
    utc_time: str
    sidereal_time_hours: float
    sidereal_time: str
    ayanamsa_value: float
    ephemeris_mode: str
    ascendant: AscendantData
    planets: Dict[str, PlanetData]
    houses: HouseResult
    at_birth: AtBirthMoment
    at_sunrise: AtSunrise
    sensitivity: BirthTimeSensitivity


def compute_panchang_at_instant(sun_lon: float, moon_lon: float) -> AtBirthMoment:
    """Compute Moon sign, nakshatra/pada, tithi, yoga, and karana at an exact instant."""
    s_lon = sun_lon % 360.0
    m_lon = moon_lon % 360.0

    moon_sign_idx = int(m_lon // 30.0) % 12
    moon_sign_info = sign_from_longitude(m_lon)
    nak = get_nakshatra_info(m_lon)

    diff_deg = (m_lon - s_lon) % 360.0
    yoga_deg = (s_lon + m_lon) % 360.0

    tithi_num = int(diff_deg // 12.0) + 1
    paksha: Literal["Shukla", "Krishna"] = "Shukla" if tithi_num <= 15 else "Krishna"
    tithi_short = TITHI_NAMES[tithi_num - 1]
    tithi_full = f"{paksha} {tithi_short}"

    yoga_idx_0 = int(yoga_deg // _NAK_SPAN) % 27
    karana_num = int(diff_deg // 6.0) + 1

    return AtBirthMoment(
        sun_longitude=s_lon,
        moon_longitude=m_lon,
        moon_sign_index=moon_sign_idx,
        moon_sign=moon_sign_info["name"],
        moon_sign_sa=moon_sign_info["name_sa"],
        moon_sign_gu=SIGNS[moon_sign_idx]["name_gu"],
        moon_sign_hi=SIGNS[moon_sign_idx]["name_hi"],
        moon_nakshatra_index=nak["nakshatra_index"],
        moon_nakshatra_number=nak["nakshatra_number"],
        moon_nakshatra=nak["nakshatra"],
        moon_nakshatra_sa=nak["nakshatra_sa"],
        moon_nakshatra_gu=nak["nakshatra_gu"],
        moon_nakshatra_hi=nak["nakshatra_hi"],
        moon_pada=nak["pada"],
        moon_nakshatra_lord=nak["lord"],
        tithi_number=tithi_num,
        tithi_paksha=paksha,
        tithi_name=tithi_full,
        tithi_short_name=tithi_short,
        yoga_index=yoga_idx_0 + 1,
        yoga_name=YOGA_NAMES[yoga_idx_0],
        karana_index=karana_num,
        karana_name=karana_name(karana_num),
    )


def _format_hms(hours: float) -> str:
    h_norm = hours % 24.0
    total_sec = round(h_norm * 3600.0) % 86400
    hh = total_sec // 3600
    mm = (total_sec % 3600) // 60
    ss = total_sec % 60
    return f"{hh:02d}:{mm:02d}:{ss:02d}"


def _format_deg_min(deg: float) -> str:
    d = int(deg)
    m = round((deg - d) * 60.0)
    if m == 60:
        d += 1
        m = 0
    return f"{d}°{m:02d}'"


def _jd_to_local(jd: float, tz: ZoneInfo) -> datetime.datetime:
    epoch = datetime.datetime(1970, 1, 1, 0, 0, 0, tzinfo=datetime.timezone.utc)
    return (epoch + datetime.timedelta(days=(jd - 2440587.5))).astimezone(tz)


def _compute_at_sunrise(
    utc: datetime.datetime,
    jd_birth: float,
    lat: float,
    lon: float,
    tz_name: str,
) -> AtSunrise:
    tz = ZoneInfo(tz_name)
    local_dt = utc.astimezone(tz)
    civil_date = local_dt.date()

    def _sunrise_for_date(d: datetime.date) -> Optional[float]:
        midnight = datetime.datetime(d.year, d.month, d.day, 0, 0, 0, tzinfo=tz)
        jd_mid = julian_day(midnight.astimezone(datetime.timezone.utc))
        res, tret = swe.rise_trans(jd_mid, swe.SUN, swe.CALC_RISE, (lon, lat, 0.0))
        if res == 0:
            return float(tret[0])
        return None

    def _sunset_after(jd_rise: float) -> Optional[float]:
        res, tret = swe.rise_trans(jd_rise, swe.SUN, swe.CALC_SET, (lon, lat, 0.0))
        if res == 0:
            return float(tret[0])
        return None

    jd_rise_today = _sunrise_for_date(civil_date)
    if jd_rise_today is not None:
        if jd_birth < jd_rise_today:
            # Before today's sunrise -> Vedic day belongs to previous day's sunrise
            vedic_date = civil_date - datetime.timedelta(days=1)
            jd_vedic_rise = _sunrise_for_date(vedic_date)
        else:
            vedic_date = civil_date
            jd_vedic_rise = jd_rise_today

        wd = vedic_date.weekday()
        jd_vedic_set = _sunset_after(jd_vedic_rise) if jd_vedic_rise is not None else None
        return AtSunrise(
            vara_at_sunrise={"weekday_index": wd, **VARA_INFO[wd]},
            sunrise=_jd_to_local(jd_vedic_rise, tz).replace(microsecond=0).isoformat()
            if jd_vedic_rise is not None
            else None,
            sunset=_jd_to_local(jd_vedic_set, tz).replace(microsecond=0).isoformat()
            if jd_vedic_set is not None
            else None,
        )

    # Fallback when sunrise is undefined (e.g., extreme latitude near 65° in solstice)
    wd = civil_date.weekday()
    return AtSunrise(
        vara_at_sunrise={"weekday_index": wd, **VARA_INFO[wd]},
        sunrise=None,
        sunset=None,
    )


def _asc_sign_at_jd(jd: float, lat: float, lon: float) -> int:
    _cusps, ascmc = swe.houses_ex(jd, lat, lon, b"W", swe.FLG_SIDEREAL)
    return int((ascmc[0] % 360.0) / 30.0) % 12


def _find_lagna_boundary_minutes(
    jd_birth: float,
    lat: float,
    lon: float,
    cur_sign: int,
) -> Tuple[float, Literal["earlier", "later"], int]:
    """Find exact minutes to nearest Lagna sign boundary (earlier or later)."""
    step_min = 5.0
    max_min = 240.0

    def _search_dir(sign_dir: int) -> Tuple[float, int]:
        prev_m = 0.0
        m = step_min
        while m <= max_min:
            jd_test = jd_birth + (sign_dir * m) / 1440.0
            s_test = _asc_sign_at_jd(jd_test, lat, lon)
            if s_test != cur_sign:
                lo, hi = prev_m, m
                for _ in range(12):
                    mid = 0.5 * (lo + hi)
                    if _asc_sign_at_jd(jd_birth + (sign_dir * mid) / 1440.0, lat, lon) == cur_sign:
                        lo = mid
                    else:
                        hi = mid
                return hi, s_test
            prev_m = m
            m += step_min
        return max_min, (cur_sign + sign_dir) % 12

    min_earlier, sign_earlier = _search_dir(-1)
    min_later, sign_later = _search_dir(1)
    if min_earlier <= min_later:
        return round(min_earlier, 1), "earlier", sign_earlier
    return round(min_later, 1), "later", sign_later


def compute_birth_time_sensitivity(
    *,
    jd_birth: float,
    lat: float,
    lon: float,
    ascendant: AscendantData,
    moon_data: PlanetData,
) -> BirthTimeSensitivity:
    """Compute how many minutes of birth-time error would shift Lagna, Nakshatra, Pada, or Dasha lord."""
    cur_asc_sign = int(ascendant["sign_index"]) % 12
    asc_deg = float(ascendant["deg_in_sign"])
    lagna_mins, lagna_dir, adj_asc_sign = _find_lagna_boundary_minutes(
        jd_birth, lat, lon, cur_asc_sign
    )
    lagna_dist = asc_deg if lagna_dir == "earlier" else (30.0 - asc_deg)
    lagna_sens = BoundarySensitivity(
        current_value=SIGNS[cur_asc_sign]["name"],
        adjacent_value=SIGNS[adj_asc_sign]["name"],
        distance_deg=round(lagna_dist, 4),
        minutes_to_change=lagna_mins,
        direction=lagna_dir,
        within_30m=lagna_mins <= _SENSITIVITY_WARNING_MINUTES,
    )

    moon_lon = float(moon_data["longitude"]) % 360.0
    moon_speed = abs(float(moon_data["speed"]))
    if moon_speed < 1e-4:
        moon_speed = 13.1764  # mean lunar motion fallback

    # Moon Nakshatra & Dasha Lord boundary
    nak_info = get_nakshatra_info(moon_lon)
    nak_idx = nak_info["nakshatra_index"]
    deg_in_nak = nak_info["deg_in_nakshatra"]
    deg_to_next_nak = _NAK_SPAN - deg_in_nak
    if deg_in_nak <= deg_to_next_nak:
        nak_dist = deg_in_nak
        nak_dir: Literal["earlier", "later"] = "earlier"
        adj_nak_idx = (nak_idx - 1) % 27
    else:
        nak_dist = deg_to_next_nak
        nak_dir = "later"
        adj_nak_idx = (nak_idx + 1) % 27

    nak_mins = round((nak_dist / moon_speed) * 1440.0, 1)
    nak_sens = BoundarySensitivity(
        current_value=NAKSHATRAS[nak_idx]["name"],
        adjacent_value=NAKSHATRAS[adj_nak_idx]["name"],
        distance_deg=round(nak_dist, 4),
        minutes_to_change=nak_mins,
        direction=nak_dir,
        within_30m=nak_mins <= _SENSITIVITY_WARNING_MINUTES,
    )
    dasha_sens = BoundarySensitivity(
        current_value=NAKSHATRAS[nak_idx]["lord"],
        adjacent_value=NAKSHATRAS[adj_nak_idx]["lord"],
        distance_deg=round(nak_dist, 4),
        minutes_to_change=nak_mins,
        direction=nak_dir,
        within_30m=nak_mins <= _SENSITIVITY_WARNING_MINUTES,
    )

    # Moon Pada boundary
    deg_in_pada = deg_in_nak % _PADA_SPAN
    deg_to_next_pada = _PADA_SPAN - deg_in_pada
    cur_pada = nak_info["pada"]
    if deg_in_pada <= deg_to_next_pada:
        pada_dist = deg_in_pada
        pada_dir: Literal["earlier", "later"] = "earlier"
        adj_pada = 4 if cur_pada == 1 else cur_pada - 1
    else:
        pada_dist = deg_to_next_pada
        pada_dir = "later"
        adj_pada = 1 if cur_pada == 4 else cur_pada + 1

    pada_mins = round((pada_dist / moon_speed) * 1440.0, 1)
    pada_sens = BoundarySensitivity(
        current_value=f"{NAKSHATRAS[nak_idx]['name']} Pada {cur_pada}",
        adjacent_value=f"Pada {adj_pada}",
        distance_deg=round(pada_dist, 4),
        minutes_to_change=pada_mins,
        direction=pada_dir,
        within_30m=pada_mins <= _SENSITIVITY_WARNING_MINUTES,
    )

    warnings: List[str] = []
    if lagna_sens.within_30m:
        warnings.append(
            f"Your Ascendant (Lagna) is {_format_deg_min(lagna_dist)} from the "
            f"{lagna_sens.current_value}/{lagna_sens.adjacent_value} boundary. "
            f"A birth-time difference of about {round(lagna_mins)} minutes would change your Lagna."
        )
    if nak_sens.within_30m:
        warnings.append(
            f"Your Moon is {_format_deg_min(nak_dist)} from the "
            f"{nak_sens.current_value}/{nak_sens.adjacent_value} boundary. "
            f"A birth-time difference of about {round(nak_mins)} minutes would change your nakshatra and dasha lord."
        )
    elif pada_sens.within_30m:
        warnings.append(
            f"Your Moon is {_format_deg_min(pada_dist)} from the "
            f"{nak_sens.current_value}/{pada_sens.adjacent_value} boundary. "
            f"A birth-time difference of about {round(pada_mins)} minutes would change your pada."
        )

    any_30m = lagna_sens.within_30m or nak_sens.within_30m or pada_sens.within_30m
    return BirthTimeSensitivity(
        lagna=lagna_sens,
        moon_nakshatra=nak_sens,
        moon_pada=pada_sens,
        dasha_lord=dasha_sens,
        any_within_30m=any_30m,
        warnings=tuple(warnings),
    )


def compute_natal_snapshot(
    utc: datetime.datetime,
    lat: float,
    lon: float,
    tz_name: str = "UTC",
    settings: CalcSettings = DEFAULT_SETTINGS,
) -> NatalSnapshot:
    """
    Compute the canonical frozen NatalSnapshot for a birth moment.
    This is the single source of truth for planetary longitudes, houses,
    birth-instant panchang, sunrise-anchored vara, and birth-time sensitivity.
    """
    utc_aware = (
        utc.replace(tzinfo=datetime.timezone.utc)
        if utc.tzinfo is None
        else utc.astimezone(datetime.timezone.utc)
    )
    jd = julian_day(utc_aware)
    planets, ephe_mode, ayanamsa_val = compute_planets(utc_aware, settings)

    actual_settings = settings
    if ephe_mode != settings.ephemeris_mode:
        actual_settings = CalcSettings(
            ayanamsa=settings.ayanamsa,
            house_system=settings.house_system,
            node_type=settings.node_type,
            dasha_system=settings.dasha_system,
            dasha_year_days=settings.dasha_year_days,
            ephemeris_mode=ephe_mode,
        )

    planet_lons = {name: pd["longitude"] for name, pd in planets.items()}
    house_result = compute_houses(utc_aware, lat, lon, actual_settings, planet_lons)
    asc_data = house_result["ascendant"]

    # Local Sidereal Time (LST) in hours [0, 24)
    init_ephemeris(actual_settings)
    gmst_hours = float(swe.sidtime(jd))
    lst_hours = (gmst_hours + lon / 15.0) % 24.0

    at_birth = compute_panchang_at_instant(
        planets["Sun"]["longitude"],
        planets["Moon"]["longitude"],
    )
    at_sunrise = _compute_at_sunrise(utc_aware, jd, lat, lon, tz_name)
    sensitivity = compute_birth_time_sensitivity(
        jd_birth=jd,
        lat=lat,
        lon=lon,
        ascendant=asc_data,
        moon_data=planets["Moon"],
    )

    return NatalSnapshot(
        julian_day=round(jd, 6),
        utc_time=utc_aware.isoformat(),
        sidereal_time_hours=round(lst_hours, 6),
        sidereal_time=_format_hms(lst_hours),
        ayanamsa_value=round(ayanamsa_val, 6),
        ephemeris_mode=ephe_mode,
        ascendant=asc_data,
        planets=planets,
        houses=house_result,
        at_birth=at_birth,
        at_sunrise=at_sunrise,
        sensitivity=sensitivity,
    )
