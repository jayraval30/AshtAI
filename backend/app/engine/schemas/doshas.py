"""
Engine Pydantic schemas for Vedic Dosha analysis:
- Mangal (Kuja) Dosha
- Kaal Sarp Dosha (Full/Partial + 12 types)
- Sade Sati & Shani Dhaiya (current status + birth-to-age-90 timeline)
"""
from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from app.engine.schemas.matching import ManglikReferenceCheck

DoshaBadgeStatus = Literal["present", "partial", "cancelled", "not_present"]


class DoshaEvidenceRow(BaseModel):
    planet: str
    sign: str
    sign_index: int
    house: int
    role: str = ""
    note: str = ""


class MangalDoshaResult(BaseModel):
    status: DoshaBadgeStatus
    manglik_status: Literal["non_manglik", "anshik_manglik", "manglik", "cancelled"]
    is_manglik: bool
    effective_manglik: bool
    cancelled: bool
    method_used: str
    triggered_methods: List[Literal["lagna", "moon", "venus"]] = Field(default_factory=list)
    references: Dict[str, ManglikReferenceCheck]
    cancellation_notes: List[str] = Field(default_factory=list)
    other_malefics_in_manglik_houses: List[str] = Field(default_factory=list)
    evidence: List[DoshaEvidenceRow] = Field(default_factory=list)


class KaalSarpDoshaResult(BaseModel):
    status: Literal["present", "partial", "not_present"]
    is_full: bool
    is_partial: bool
    kaal_sarp_type: Optional[str] = None
    rahu_house: int
    ketu_house: int
    rahu_sign: str
    rahu_sign_index: int
    ketu_sign: str
    ketu_sign_index: int
    arc_direction: Literal["rahu_to_ketu", "ketu_to_rahu"]
    planets_inside_arc: List[str] = Field(default_factory=list)
    planets_outside_arc: List[str] = Field(default_factory=list)
    evidence: List[DoshaEvidenceRow] = Field(default_factory=list)


class SadeSatiPhaseInterval(BaseModel):
    phase: Literal["rising", "peak", "setting"]
    house_from_moon: Literal[12, 1, 2]
    saturn_sign: str
    saturn_sign_index: int
    start_date: str
    end_date: str
    is_retrograde_reentry: bool = False


class SadeSatiCycle(BaseModel):
    cycle_number: int
    start_date: str
    end_date: str
    includes_retrograde_reentry: bool = False
    phases: List[SadeSatiPhaseInterval] = Field(default_factory=list)


class SadeSatiDhaiyaResult(BaseModel):
    status: Literal["present", "not_present"]
    active_type: Literal["sade_sati", "dhaiya", "none"]
    evaluation_date: str
    natal_moon_sign: str
    natal_moon_sign_index: int
    natal_moon_house: int
    saturn_sign: str
    saturn_sign_index: int
    saturn_deg_in_sign: float
    saturn_retrograde: bool
    saturn_house_from_moon: int
    sade_sati_active: bool
    sade_sati_phase: Optional[Literal["rising", "peak", "setting"]] = None
    dhaiya_active: bool
    dhaiya_house: Optional[Literal[4, 8]] = None
    timeline_start_date: str
    timeline_end_date: str
    cycles: List[SadeSatiCycle] = Field(default_factory=list)
    evidence: List[DoshaEvidenceRow] = Field(default_factory=list)


class DoshasEngineResult(BaseModel):
    engine_version: str
    chart_hash: str
    evaluation_date: str
    method: str = "Parashari, Lahiri, whole-sign, mean node"
    mangal: MangalDoshaResult
    kaal_sarp: KaalSarpDoshaResult
    sade_sati: SadeSatiDhaiyaResult
