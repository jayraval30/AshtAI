"""
Divisional chart (Shodashvarga / 16 Vargas) calculations — pure math per BPHS.

Supported Vargas
----------------
D1  Rashi         — Natal sign
D2  Hora          — 15° parts; odd: Leo/Cancer, even: Cancer/Leo
D3  Drekkana      — 10° parts; same, 5th, 9th
D4  Chaturthamsa  — 7.5° parts; same, 4th, 7th, 10th
D7  Saptamsa      — 30/7° parts; odd starts same sign, even starts 7th
D9  Navamsa       — 30/9° parts; movable starts same, fixed 9th, dual 5th
D10 Dasamsa       — 3° parts; odd starts same sign, even starts 9th
D12 Dwadasamsa    — 2.5° parts; starts from same sign
D16 Shodasamsa    — 1.875° parts; movable Aries, fixed Leo, dual Sagittarius
D20 Vimsamsa      — 1.5° parts; movable Aries, fixed Sagittarius, dual Leo
D24 Chaturvimsamsa— 1.25° parts; odd Leo, even Cancer
D27 Bhamsa        — 30/27° parts; fire Aries, earth Cancer, air Libra, water Capricorn
D30 Trimsamsa     — unequal parts per odd/even sign planetary rulerships
D40 Khavedamsa    — 0.75° parts; odd Aries, even Libra
D45 Akshavedamsa  — 30/45° parts; movable Aries, fixed Leo, dual Sagittarius
D60 Shashtiamsa   — 0.5° parts; starts from same sign
"""
from __future__ import annotations

from typing import TypedDict

from app.engine.nakshatra import SIGNS, get_nakshatra_info

__all__ = [
    "VARGA_CODES",
    "VARGA_METADATA",
    "BodyDivisional",
    "DivisionalData",
    "VargaBodyPlacement",
    "VargaHouse",
    "VargaChartData",
    "compute_varga_sign_index",
    "compute_shodashvarga",
    "compute_divisional",
]

VARGA_CODES: tuple[str, ...] = (
    "D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12",
    "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60",
)

VARGA_METADATA: dict[str, dict[str, str]] = {
    "D1": {"name": "Rashi", "purpose": "Overall physical life & general chart"},
    "D2": {"name": "Hora", "purpose": "Wealth, resources & sustenance"},
    "D3": {"name": "Drekkana", "purpose": "Siblings, courage & initiative"},
    "D4": {"name": "Chaturthamsa", "purpose": "Home, property & fortune"},
    "D7": {"name": "Saptamsa", "purpose": "Children, creativity & progeny"},
    "D9": {"name": "Navamsa", "purpose": "Marriage, dharma & inner strength"},
    "D10": {"name": "Dasamsa", "purpose": "Career, status & achievements"},
    "D12": {"name": "Dwadasamsa", "purpose": "Parents, ancestry & lineage"},
    "D16": {"name": "Shodasamsa", "purpose": "Vehicles, comforts & pleasures"},
    "D20": {"name": "Vimsamsa", "purpose": "Spiritual practice & devotion"},
    "D24": {"name": "Chaturvimsamsa", "purpose": "Education, learning & wisdom"},
    "D27": {"name": "Bhamsa", "purpose": "Strength, vitality & stamina"},
    "D30": {"name": "Trimsamsa", "purpose": "Adversities, resilience & temperament"},
    "D40": {"name": "Khavedamsa", "purpose": "Auspiciousness & maternal heritage"},
    "D45": {"name": "Akshavedamsa", "purpose": "Character, conduct & paternal heritage"},
    "D60": {"name": "Shashtiamsa", "purpose": "Subtle karma & overall synthesis"},
}

# Sign indices: 0=Aries, 1=Taurus, 2=Gemini, 3=Cancer, 4=Leo, 5=Virgo,
#               6=Libra, 7=Scorpio, 8=Sagittarius, 9=Capricorn, 10=Aquarius, 11=Pisces

# D30 Trimsamsa unequal degree limits & target signs
_D30_ODD: tuple[tuple[float, int], ...] = (
    (5.0, 0),    # Mars -> Aries
    (10.0, 10),  # Saturn -> Aquarius
    (18.0, 8),   # Jupiter -> Sagittarius
    (25.0, 2),   # Mercury -> Gemini
    (30.0, 6),   # Venus -> Libra
)
_D30_EVEN: tuple[tuple[float, int], ...] = (
    (5.0, 1),    # Venus -> Taurus
    (12.0, 5),   # Mercury -> Virgo
    (20.0, 11),  # Jupiter -> Pisces
    (25.0, 9),   # Saturn -> Capricorn
    (30.0, 7),   # Mars -> Scorpio
)


class BodyDivisional(TypedDict):
    """Legacy D1/D9 divisional position for one body."""

    d1_longitude: float
    d1_sign: str
    d1_sign_sa: str
    d1_deg_in_sign: float
    d1_nakshatra: str
    d1_pada: int
    d9_sign_index: int
    d9_sign: str
    d9_sign_sa: str


class DivisionalData(TypedDict):
    """Output of :func:`compute_divisional`."""

    D1: dict[str, BodyDivisional]
    D9: dict[str, BodyDivisional]


class VargaBodyPlacement(TypedDict):
    """Placement of one body inside a divisional chart."""

    name: str
    sign_index: int
    sign: str
    sign_sa: str
    house: int


class VargaHouse(TypedDict):
    """Whole-sign house entry in a divisional chart."""

    house: int
    sign_index: int
    sign: str


class VargaChartData(TypedDict):
    """Full divisional chart (sign placements + whole-sign houses)."""

    code: str
    name: str
    ascendant_sign_index: int
    ascendant_sign: str
    houses: list[VargaHouse]
    bodies: dict[str, VargaBodyPlacement]


def _part_index(deg_in_sign: float, divisions: int) -> int:
    """Computes 0-based part index [0, divisions - 1] safely without off-by-one errors."""
    clamped = max(0.0, min(deg_in_sign, 29.999999999999))
    idx = int((clamped * divisions) / 30.0)
    return min(idx, divisions - 1)


def compute_varga_sign_index(varga_code: str, sidereal_lon: float) -> int:
    """
    Computes the 0-based zodiac sign index (0=Aries..11=Pisces) for a sidereal
    longitude in the specified varga (D1..D60) per BPHS rules.
    """
    code = varga_code.upper()
    if code not in VARGA_METADATA:
        raise ValueError(f"Unsupported varga code: {varga_code!r}")

    lon = sidereal_lon % 360.0
    sign_idx = int(lon // 30.0) % 12
    deg = lon - sign_idx * 30.0
    # Guard float subtraction edge near exact 30° boundary
    if deg >= 30.0:
        sign_idx = (sign_idx + 1) % 12
        deg = 0.0
    elif deg < 0.0:
        deg = 0.0

    is_odd = (sign_idx % 2) == 0     # Aries(0)=1st(odd), Taurus(1)=2nd(even)...
    quality = sign_idx % 3           # 0=Movable, 1=Fixed, 2=Dual
    element = sign_idx % 4           # 0=Fire, 1=Earth, 2=Air, 3=Water

    if code == "D1":
        return sign_idx

    if code == "D2":
        part = _part_index(deg, 2)
        if is_odd:
            return 4 if part == 0 else 3  # Leo, then Cancer
        return 3 if part == 0 else 4      # Cancer, then Leo

    if code == "D3":
        part = _part_index(deg, 3)
        return (sign_idx + part * 4) % 12  # same, 5th, 9th

    if code == "D4":
        part = _part_index(deg, 4)
        return (sign_idx + part * 3) % 12  # same, 4th, 7th, 10th

    if code == "D7":
        part = _part_index(deg, 7)
        start = sign_idx if is_odd else (sign_idx + 6) % 12
        return (start + part) % 12

    if code == "D9":
        part = _part_index(deg, 9)
        if quality == 0:    # Movable -> same sign
            start = sign_idx
        elif quality == 1:  # Fixed -> 9th from it
            start = (sign_idx + 8) % 12
        else:               # Dual -> 5th from it
            start = (sign_idx + 4) % 12
        return (start + part) % 12

    if code == "D10":
        part = _part_index(deg, 10)
        start = sign_idx if is_odd else (sign_idx + 8) % 12
        return (start + part) % 12

    if code == "D12":
        part = _part_index(deg, 12)
        return (sign_idx + part) % 12

    if code == "D16":
        part = _part_index(deg, 16)
        start = (0, 4, 8)[quality]  # Movable=Aries, Fixed=Leo, Dual=Sagittarius
        return (start + part) % 12

    if code == "D20":
        part = _part_index(deg, 20)
        start = (0, 8, 4)[quality]  # Movable=Aries, Fixed=Sagittarius, Dual=Leo
        return (start + part) % 12

    if code == "D24":
        part = _part_index(deg, 24)
        start = 4 if is_odd else 3  # Odd=Leo, Even=Cancer
        return (start + part) % 12

    if code == "D27":
        part = _part_index(deg, 27)
        start = (0, 3, 6, 9)[element]  # Fire=Aries, Earth=Cancer, Air=Libra, Water=Capricorn
        return (start + part) % 12

    if code == "D30":
        table = _D30_ODD if is_odd else _D30_EVEN
        for limit, target_sign in table:
            if deg < limit:
                return target_sign
        return table[-1][1]

    if code == "D40":
        part = _part_index(deg, 40)
        start = 0 if is_odd else 6  # Odd=Aries, Even=Libra
        return (start + part) % 12

    if code == "D45":
        part = _part_index(deg, 45)
        start = (0, 4, 8)[quality]  # Movable=Aries, Fixed=Leo, Dual=Sagittarius
        return (start + part) % 12

    # D60
    part = _part_index(deg, 60)
    return (sign_idx + part) % 12


def compute_shodashvarga(
    planet_longitudes: dict[str, float],
    ascendant_longitude: float,
    codes: tuple[str, ...] | list[str] | None = None,
) -> dict[str, VargaChartData]:
    """
    Computes Shodashvarga (16 divisional charts) with whole-sign houses per varga
    from each varga's ascendant sign.
    """
    selected_codes = [c.upper() for c in (codes or VARGA_CODES)]
    for c in selected_codes:
        if c not in VARGA_METADATA:
            raise ValueError(f"Unsupported varga code: {c!r}")

    all_bodies = dict(planet_longitudes)
    all_bodies["Ascendant"] = ascendant_longitude

    result: dict[str, VargaChartData] = {}
    for code in selected_codes:
        asc_sign_idx = compute_varga_sign_index(code, ascendant_longitude)
        asc_sign_info = SIGNS[asc_sign_idx]

        houses: list[VargaHouse] = []
        for h in range(1, 13):
            h_sign_idx = (asc_sign_idx + h - 1) % 12
            houses.append(
                VargaHouse(
                    house=h,
                    sign_index=h_sign_idx,
                    sign=SIGNS[h_sign_idx]["name"],
                )
            )

        bodies: dict[str, VargaBodyPlacement] = {}
        for name, lon in all_bodies.items():
            s_idx = compute_varga_sign_index(code, lon)
            s_info = SIGNS[s_idx]
            house_num = ((s_idx - asc_sign_idx) % 12) + 1
            bodies[name] = VargaBodyPlacement(
                name=name,
                sign_index=s_idx,
                sign=s_info["name"],
                sign_sa=s_info["name_sa"],
                house=house_num,
            )

        result[code] = VargaChartData(
            code=code,
            name=VARGA_METADATA[code]["name"],
            ascendant_sign_index=asc_sign_idx,
            ascendant_sign=asc_sign_info["name"],
            houses=houses,
            bodies=bodies,
        )

    return result


def compute_divisional(
    planet_longitudes: dict[str, float],
    ascendant_longitude: float,
) -> DivisionalData:
    """Compute D1 and D9 for all planets and the ascendant (backward-compatible helper)."""
    all_bodies = dict(planet_longitudes)
    all_bodies["Ascendant"] = ascendant_longitude

    d1_out: dict[str, BodyDivisional] = {}
    d9_out: dict[str, BodyDivisional] = {}

    for name, lon in all_bodies.items():
        lon = lon % 360.0
        sign_idx = int(lon // 30.0) % 12
        sign_info = SIGNS[sign_idx]
        deg_in_sign = lon - sign_idx * 30.0
        nak_info = get_nakshatra_info(lon)

        d9_sign_idx = compute_varga_sign_index("D9", lon)
        d9_sign_info = SIGNS[d9_sign_idx]

        entry: BodyDivisional = BodyDivisional(
            d1_longitude=lon,
            d1_sign=sign_info["name"],
            d1_sign_sa=sign_info["name_sa"],
            d1_deg_in_sign=deg_in_sign,
            d1_nakshatra=nak_info["nakshatra"],
            d1_pada=nak_info["pada"],
            d9_sign_index=d9_sign_idx,
            d9_sign=d9_sign_info["name"],
            d9_sign_sa=d9_sign_info["name_sa"],
        )
        d1_out[name] = entry
        d9_out[name] = dict(entry)  # type: ignore[assignment]

    return DivisionalData(D1=d1_out, D9=d9_out)
