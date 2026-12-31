"""
Chart computation service.

``compute_chart(input)`` orchestrates the engine modules and returns a full
``ChartResult``.  Persistence methods (``calculate_and_snapshot``,
``get_snapshot_by_id``) remain as TODO stubs behind a database interface and
must NOT be called by the stateless preview endpoint.
"""
from __future__ import annotations

import datetime
import uuid
from dataclasses import asdict
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.config import DEFAULT_SETTINGS, CalcSettings
from app.engine.dasha_vimshottari import compute_dasha, current_periods
from app.engine.divisional import VARGA_CODES, compute_divisional, compute_shodashvarga
from app.engine.factors import compute_planet_dignity, is_planet_combust
from app.engine.natal import compute_natal_snapshot
from app.engine.schemas.chart import (
    AscendantOut,
    AtBirthMomentOut,
    AtSunriseOut,
    BirthTimeSensitivityOut,
    BoundarySensitivityOut,
    ChartInput,
    ChartResult,
    DashaPeriodOut,
    DashaSummaryOut,
    DivisionalBodyOut,
    HouseOut,
    NatalPanchangOut,
    PlanetOut,
    ReliabilityLevel,
    VargaBodyOut,
    VargaChartOut,
)
from app.engine.timezone import local_to_utc
from app.engine.version import ENGINE_VERSION
from app.models.birth_profile import BirthProfile
from app.models.chart import CalcSettings as CalcSettingsModel
from app.models.chart import ChartSnapshot, DashaPeriod
from app.schemas.chart import ChartCalculateRequest, ChartSnapshotRead, VargasResponse


def compute_chart(
    inp: ChartInput,
    settings: CalcSettings = DEFAULT_SETTINGS,
) -> ChartResult:
    """Run the full Vedic calculation pipeline and return a ``ChartResult``.

    This function is pure and stateless: it calls only engine modules.
    No database access, no network calls.

    Parameters
    ----------
    inp:
        Validated ``ChartInput`` from the request.
    settings:
        Calculation settings (defaults to Lahiri, whole-sign, mean node, Moshier).

    Returns
    -------
    ChartResult
        Fully computed chart with planets, houses, D1, D9, and dasha summary.

    Raises
    ------
    ValueError
        For polar latitudes (|lat| > 66°) — propagated from houses module.
    """
    # ------------------------------------------------------------------ #
    # Step 1: Timezone → UTC                                              #
    # ------------------------------------------------------------------ #
    tz_result = local_to_utc(inp.date, inp.time, inp.tz)
    utc = tz_result.utc
    utc_offset = tz_result.utc_offset
    warnings = list(tz_result.warnings)

    # Format UTC offset string e.g. "+05:30"
    total_minutes = int(utc_offset.total_seconds() / 60)
    sign = "+" if total_minutes >= 0 else "-"
    abs_min = abs(total_minutes)
    utc_offset_str = f"{sign}{abs_min // 60:02d}:{abs_min % 60:02d}"

    # ------------------------------------------------------------------ #
    # Step 2 & 3: Canonical NatalSnapshot (planets, houses, panchang,    #
    #             sensitivity, JD, sidereal time)                        #
    # ------------------------------------------------------------------ #
    natal = compute_natal_snapshot(utc, inp.lat, inp.lon, inp.tz, settings)
    planets_raw = natal.planets
    ephe_mode = natal.ephemeris_mode
    house_result = natal.houses
    asc_data = natal.ascendant

    # Actual ephemeris mode may have changed (fallback to Moshier)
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
        warnings.append(
            f"Requested ephemeris mode '{settings.ephemeris_mode}' was unavailable; "
            f"fell back to '{ephe_mode}'."
        )

    planet_lons = {name: pd["longitude"] for name, pd in planets_raw.items()}

    # ------------------------------------------------------------------ #
    # Step 4: Divisional charts (D1/D9 + Shodashvarga 16 vargas)          #
    # ------------------------------------------------------------------ #
    div = compute_divisional(planet_lons, asc_data["longitude"])
    raw_vargas = compute_shodashvarga(planet_lons, asc_data["longitude"])

    # ------------------------------------------------------------------ #
    # Step 5: Dasha (from NatalSnapshot.at_birth.moon_longitude)         #
    # ------------------------------------------------------------------ #
    moon_lon = natal.at_birth.moon_longitude
    birth_date = utc.date()
    dasha_summary = compute_dasha(birth_date, moon_lon, actual_settings)
    today = datetime.date.today()
    maha_now, antar_now = current_periods(dasha_summary, today)

    # ------------------------------------------------------------------ #
    # Step 6: Birth-time reliability flags                                #
    # ------------------------------------------------------------------ #
    if inp.birth_time_accuracy == "unknown":
        asc_reliability: ReliabilityLevel = "low"
        houses_reliability: ReliabilityLevel = "low"
        d9_reliability: ReliabilityLevel = "low"
        moon_nak_reliability: ReliabilityLevel = "low"
        warnings.append(
            "Birth time is unknown.  Ascendant, houses, D9, and Moon nakshatra "
            "are unreliable.  Only time-independent factors (Sun sign, rough "
            "Moon position, dasha balance) carry confidence."
        )
    elif inp.birth_time_accuracy in ("approximate_15m", "approximate_1h"):
        asc_reliability = "medium"
        houses_reliability = "medium"
        d9_reliability = "medium"
        moon_nak_reliability = "medium"
        warnings.append(
            f"Birth time accuracy is '{inp.birth_time_accuracy}'.  "
            "Ascendant, houses, D9, and Moon nakshatra may shift by one sign or pada."
        )
    else:
        asc_reliability = "high"
        houses_reliability = "high"
        d9_reliability = "high"
        moon_nak_reliability = "high"

    # ------------------------------------------------------------------ #
    # Step 7: Assemble output models                                      #
    # ------------------------------------------------------------------ #
    asc_out = AscendantOut(
        longitude=asc_data["longitude"],
        sign_index=asc_data["sign_index"],
        sign=asc_data["sign"],
        sign_sa=asc_data["sign_sa"],
        deg_in_sign=asc_data["deg_in_sign"],
        nakshatra=asc_data["nakshatra"],
        nakshatra_sa=asc_data["nakshatra_sa"],
        nakshatra_gu=asc_data["nakshatra_gu"],
        nakshatra_hi=asc_data["nakshatra_hi"],
        pada=asc_data["pada"],
        nakshatra_lord=asc_data["nakshatra_lord"],
        reliability=asc_reliability,
    )

    sun_lon = planets_raw["Sun"]["longitude"]
    planet_out: dict[str, PlanetOut] = {}
    for pname, pd in planets_raw.items():
        real_retro = pd["retrograde"] if pname not in ("Rahu", "Ketu") else False
        planet_out[pname] = PlanetOut(
            name=pd["name"],
            longitude=pd["longitude"],
            sign_index=pd["sign_index"],
            sign=pd["sign"],
            sign_sa=pd["sign_sa"],
            deg_in_sign=pd["deg_in_sign"],
            nakshatra=pd["nakshatra"],
            nakshatra_sa=pd["nakshatra_sa"],
            nakshatra_gu=pd["nakshatra_gu"],
            nakshatra_hi=pd["nakshatra_hi"],
            pada=pd["pada"],
            nakshatra_lord=pd["nakshatra_lord"],
            retrograde=pd["retrograde"],
            speed=pd["speed"],
            house=house_result["planet_houses"].get(pname, 0),
            dignity=compute_planet_dignity(pname, pd["sign"], pd["deg_in_sign"]),
            combust=is_planet_combust(pname, pd["longitude"], sun_lon, retrograde=real_retro),
        )

    houses_out = [
        HouseOut(
            house=h,
            sign=house_result["house_to_sign"][h],
            sign_index=house_result["house_to_sign_index"][h],
        )
        for h in range(1, 13)
    ]

    def _div_out(d: dict) -> DivisionalBodyOut:
        return DivisionalBodyOut(
            d1_longitude=d["d1_longitude"],
            d1_sign=d["d1_sign"],
            d1_sign_sa=d["d1_sign_sa"],
            d1_deg_in_sign=d["d1_deg_in_sign"],
            d1_nakshatra=d["d1_nakshatra"],
            d1_pada=d["d1_pada"],
            d9_sign_index=d["d9_sign_index"],
            d9_sign=d["d9_sign"],
            d9_sign_sa=d["d9_sign_sa"],
        )

    d1_out = {k: _div_out(v) for k, v in div["D1"].items()}
    d9_out = {k: _div_out(v) for k, v in div["D9"].items()}
    vargas_out = {
        code: VargaChartOut(
            code=vdata["code"],
            name=vdata["name"],
            ascendant_sign_index=vdata["ascendant_sign_index"],
            ascendant_sign=vdata["ascendant_sign"],
            houses=[HouseOut(**h) for h in vdata["houses"]],
            bodies={bname: VargaBodyOut(**bdata) for bname, bdata in vdata["bodies"].items()},
        )
        for code, vdata in raw_vargas.items()
    }

    def _dasha_period_out(p) -> DashaPeriodOut:
        return DashaPeriodOut(
            lord=p.lord,
            level=p.level,
            start=p.start.isoformat(),
            end=p.end.isoformat(),
            years=round(p.years, 4),
        )

    dasha_out = DashaSummaryOut(
        moon_nakshatra=dasha_summary.moon_nakshatra,
        moon_nakshatra_lord=dasha_summary.moon_nakshatra_lord,
        balance_days=round(dasha_summary.balance_days, 2),
        first_mahadasha_lord=dasha_summary.moon_nakshatra_lord,
        mahadashas=[_dasha_period_out(p) for p in dasha_summary.mahadashas],
        antardashas=[_dasha_period_out(p) for p in dasha_summary.antardashas],
        current_mahadasha=_dasha_period_out(maha_now) if maha_now else None,
        current_antardasha=_dasha_period_out(antar_now) if antar_now else None,
    )

    natal_panchang_out = NatalPanchangOut(
        at_birth=AtBirthMomentOut(**asdict(natal.at_birth)),
        at_sunrise=AtSunriseOut(**asdict(natal.at_sunrise)),
    )
    sensitivity_out = BirthTimeSensitivityOut(
        lagna=BoundarySensitivityOut(**asdict(natal.sensitivity.lagna)),
        moon_nakshatra=BoundarySensitivityOut(**asdict(natal.sensitivity.moon_nakshatra)),
        moon_pada=BoundarySensitivityOut(**asdict(natal.sensitivity.moon_pada)),
        dasha_lord=BoundarySensitivityOut(**asdict(natal.sensitivity.dasha_lord)),
        any_within_30m=natal.sensitivity.any_within_30m,
        warnings=list(natal.sensitivity.warnings),
    )

    return ChartResult(
        engine_version=ENGINE_VERSION,
        settings=actual_settings.as_dict(),
        settings_id=actual_settings.settings_id(),
        ephemeris_mode=ephe_mode,
        ayanamsa_value=natal.ayanamsa_value,
        julian_day=natal.julian_day,
        sidereal_time=natal.sidereal_time,
        input=inp,
        utc_time=natal.utc_time,
        utc_offset_used=utc_offset_str,
        warnings=warnings,
        ascendant=asc_out,
        planets=planet_out,
        houses=houses_out,
        d1=d1_out,
        d9=d9_out,
        vargas=vargas_out,
        dasha=dasha_out,
        natal_panchang=natal_panchang_out,
        sensitivity=sensitivity_out,
        houses_reliability=houses_reliability,
        d9_reliability=d9_reliability,
        moon_nakshatra_reliability=moon_nak_reliability,
    )


def _inputs_match(stored_inp: dict, chart_input: ChartInput) -> bool:
    """Checks whether stored ChartInput JSON matches the current profile inputs."""
    if not isinstance(stored_inp, dict):
        return False
    try:
        stored_lat = round(float(stored_inp.get("lat")), 6)
        stored_lon = round(float(stored_inp.get("lon")), 6)
    except (TypeError, ValueError):
        return False
    return (
        stored_inp.get("date") == chart_input.date
        and stored_inp.get("time") == chart_input.time
        and stored_lat == round(chart_input.lat, 6)
        and stored_lon == round(chart_input.lon, 6)
        and stored_inp.get("tz") == chart_input.tz
        and stored_inp.get("birth_time_accuracy") == chart_input.birth_time_accuracy
        and stored_inp.get("name") == chart_input.name
        and stored_inp.get("place") == chart_input.place
    )


class ChartService:
    """DB-backed chart calculation and snapshot caching service."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def _get_owned_profile(
        self,
        profile_id: uuid.UUID,
        user_id: uuid.UUID,
        *,
        for_update: bool = False,
    ) -> BirthProfile:
        stmt = select(BirthProfile).where(
            BirthProfile.id == profile_id,
            BirthProfile.user_id == user_id,
        )
        if for_update:
            stmt = stmt.with_for_update()
        profile = (await self.db.execute(stmt)).scalar_one_or_none()
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not found",
            )
        return profile

    async def _get_or_create_calc_settings(
        self, settings_id_str: str, settings_dict: dict
    ) -> CalcSettingsModel:
        insert_stmt = (
            pg_insert(CalcSettingsModel)
            .values(
                name=settings_id_str,
                ayanamsa=settings_dict["ayanamsa"],
                house_system=settings_dict["house_system"],
                dasha_system=settings_dict["dasha_system"],
                version=ENGINE_VERSION,
            )
            .on_conflict_do_nothing(index_elements=["name"])
        )
        await self.db.execute(insert_stmt)
        stmt = select(CalcSettingsModel).where(
            CalcSettingsModel.name == settings_id_str
        )
        return (await self.db.execute(stmt)).scalar_one()

    async def get_or_compute_for_profile(
        self,
        profile_id: uuid.UUID,
        user_id: uuid.UUID,
        calc_settings: CalcSettings = DEFAULT_SETTINGS,
    ) -> ChartSnapshotRead:
        """Computes chart via engine and stores a ChartSnapshot, or returns cached snapshot."""
        profile = await self._get_owned_profile(
            profile_id, user_id, for_update=True
        )
        chart_input = ChartInput(
            name=profile.name,
            date=profile.birth_date.isoformat(),
            time=profile.birth_time.strftime("%H:%M:%S"),
            place=profile.place,
            lat=float(profile.latitude),
            lon=float(profile.longitude),
            tz=profile.timezone,
            birth_time_accuracy=profile.birth_time_accuracy,  # type: ignore[arg-type]
        )

        latest_stmt = (
            select(ChartSnapshot)
            .where(ChartSnapshot.profile_id == profile.id)
            .order_by(ChartSnapshot.created_at.desc())
            .limit(1)
        )
        latest = (await self.db.execute(latest_stmt)).scalar_one_or_none()
        if (
            latest is not None
            and latest.engine_version == ENGINE_VERSION
            and latest.chart_data.get("settings_id") == calc_settings.settings_id()
            and _inputs_match(latest.chart_data.get("input", {}), chart_input)
        ):
            return ChartSnapshotRead.model_validate(latest)

        try:
            result = compute_chart(chart_input, calc_settings)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        settings_row = await self._get_or_create_calc_settings(
            result.settings_id, result.settings
        )
        snapshot = ChartSnapshot(
            profile_id=profile.id,
            settings_id=settings_row.id,
            engine_version=ENGINE_VERSION,
            chart_data=result.model_dump(mode="json"),
        )
        self.db.add(snapshot)
        await self.db.flush()

        for period in [*result.dasha.mahadashas, *result.dasha.antardashas]:
            self.db.add(
                DashaPeriod(
                    chart_snapshot_id=snapshot.id,
                    level=period.level,
                    planet=period.lord,
                    start_date=datetime.date.fromisoformat(period.start),
                    end_date=datetime.date.fromisoformat(period.end),
                )
            )

        await self.db.commit()
        await self.db.refresh(snapshot)
        return ChartSnapshotRead.model_validate(snapshot)

    async def get_latest_for_profile(
        self, profile_id: uuid.UUID, user_id: uuid.UUID
    ) -> ChartSnapshotRead:
        """Retrieves the latest ChartSnapshot for an owned profile."""
        await self._get_owned_profile(profile_id, user_id)
        stmt = (
            select(ChartSnapshot)
            .where(ChartSnapshot.profile_id == profile_id)
            .order_by(ChartSnapshot.created_at.desc())
            .limit(1)
        )
        snapshot = (await self.db.execute(stmt)).scalar_one_or_none()
        if not snapshot:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chart snapshot not found for this profile",
            )
        return ChartSnapshotRead.model_validate(snapshot)

    async def calculate_and_snapshot(
        self, request: ChartCalculateRequest, user_id: uuid.UUID
    ) -> ChartSnapshotRead:
        """Computes chart using engine and persists or returns cached snapshot."""
        ayanamsa = (request.ayanamsa or "lahiri").lower()
        house_sys = (
            "whole_sign"
            if (request.house_system or "WholeSign").lower() in ("wholesign", "whole_sign")
            else (request.house_system or "whole_sign").lower()
        )
        custom_settings = CalcSettings(
            ayanamsa=ayanamsa,  # type: ignore[arg-type]
            house_system=house_sys,  # type: ignore[arg-type]
        )
        return await self.get_or_compute_for_profile(
            request.profile_id, user_id, custom_settings
        )

    async def get_snapshot_by_id(
        self, snapshot_id: uuid.UUID, user_id: uuid.UUID
    ) -> Optional[ChartSnapshotRead]:
        """Retrieves an immutable chart snapshot by ID scoped to owner."""
        stmt = (
            select(ChartSnapshot)
            .join(BirthProfile, ChartSnapshot.profile_id == BirthProfile.id)
            .where(
                ChartSnapshot.id == snapshot_id,
                BirthProfile.user_id == user_id,
            )
        )
        snapshot = (await self.db.execute(stmt)).scalar_one_or_none()
        return ChartSnapshotRead.model_validate(snapshot) if snapshot else None

    async def get_vargas_for_profile(
        self,
        profile_id: uuid.UUID,
        user_id: uuid.UUID,
        codes: Optional[list[str]] = None,
    ) -> VargasResponse:
        """Returns Shodashvarga divisional charts for an owned profile (default: all 16)."""
        selected_codes = [c.strip().upper() for c in codes if c.strip()] if codes else list(VARGA_CODES)
        invalid = [c for c in selected_codes if c not in VARGA_CODES]
        if invalid:
            raise HTTPException(
                status_code=getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422),
                detail=f"Unsupported varga code(s): {', '.join(invalid)}. Allowed: {', '.join(VARGA_CODES)}.",
            )

        snapshot = await self.get_or_compute_for_profile(profile_id, user_id)
        raw_vargas = snapshot.chart_data.get("vargas") or {}
        if not raw_vargas:
            planet_lons = {
                pname: float(pdata["longitude"])
                for pname, pdata in (snapshot.chart_data.get("planets") or {}).items()
            }
            asc_lon = float((snapshot.chart_data.get("ascendant") or {}).get("longitude", 0.0))
            raw_vargas = compute_shodashvarga(planet_lons, asc_lon, codes=selected_codes)

        vargas_map = {
            code: VargaChartOut.model_validate(raw_vargas[code])
            for code in selected_codes
            if code in raw_vargas
        }
        return VargasResponse(
            profile_id=profile_id,
            chart_snapshot_id=snapshot.id,
            engine_version=snapshot.engine_version,
            vargas=vargas_map,
        )
