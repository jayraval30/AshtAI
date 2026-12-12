"""
Engine Pydantic schemas for Ashtakoota Kundali Matching and Manglik Dosha.
"""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class KootaScore(BaseModel):
    key: str
    name: str
    max_points: float
    obtained_points: float
    partner_a_value: str
    partner_b_value: str
    has_dosha: bool = False
    description: Optional[str] = None


class DoshaDetail(BaseModel):
    dosha_type: Literal["nadi", "bhakoot", "gana"]
    name: str
    present: bool
    cancelled: bool
    status: Literal["none", "active", "cancelled"]
    cancellation_reasons: List[str] = Field(default_factory=list)
    details: str


class ManglikReferenceCheck(BaseModel):
    method: Literal["lagna", "moon", "venus"]
    reference_sign: str
    reference_sign_index: int
    mars_sign: str
    mars_sign_index: int
    house: int
    is_manglik: bool


class PartnerManglikStatus(BaseModel):
    is_manglik: bool
    effective_manglik: bool
    status: Literal["non_manglik", "anshik_manglik", "manglik", "cancelled"]
    method_used: str
    triggered_methods: List[Literal["lagna", "moon", "venus"]] = Field(default_factory=list)
    references: dict[str, ManglikReferenceCheck]
    cancelled: bool = False
    cancellation_notes: List[str] = Field(default_factory=list)
    other_malefics_in_manglik_houses: List[str] = Field(default_factory=list)


class MatchingManglikReport(BaseModel):
    partner_a: PartnerManglikStatus
    partner_b: PartnerManglikStatus
    mutual_cancellation: bool = False
    mutual_notes: List[str] = Field(default_factory=list)


class MoonSummary(BaseModel):
    nakshatra_index: int
    nakshatra: str
    pada: Optional[int] = None
    rashi_index: int
    rashi: str
    rashi_lord: str


class AshtakootaEngineResult(BaseModel):
    total_points: float = 36.0
    obtained_points: float
    percentage: float
    compatibility_band: Literal["low", "acceptable", "very_good", "excellent"]
    partner_a_moon: MoonSummary
    partner_b_moon: MoonSummary
    kootas: List[KootaScore]
    doshas: List[DoshaDetail]
    active_doshas: List[str] = Field(default_factory=list)
    manglik: MatchingManglikReport
