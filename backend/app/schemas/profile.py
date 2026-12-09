"""
Birth profile request and response Pydantic v2 schemas.
"""
import datetime
import uuid
from typing import Literal, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

TimeAccuracy = Literal["exact", "approximate_15m", "approximate_1h", "unknown"]
LanguageCode = Literal["en", "gu", "hi"]


def _validate_non_empty(v: str, field_name: str) -> str:
    stripped = v.strip()
    if not stripped:
        raise ValueError(f"{field_name} must not be empty.")
    return stripped


def _validate_date_range(v: datetime.date) -> datetime.date:
    if v < datetime.date(1900, 1, 1) or v > datetime.date(2100, 12, 31):
        raise ValueError("Birth date must be between 1900-01-01 and 2100-12-31.")
    return v


def _validate_timezone(v: str) -> str:
    cleaned = v.strip()
    try:
        ZoneInfo(cleaned)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown IANA timezone: {cleaned!r}") from exc
    return cleaned


class BirthProfileCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    date: datetime.date = Field(
        ..., validation_alias=AliasChoices("date", "birth_date")
    )
    time: datetime.time = Field(
        ..., validation_alias=AliasChoices("time", "birth_time")
    )
    lat: float = Field(
        ..., ge=-90.0, le=90.0, validation_alias=AliasChoices("lat", "latitude")
    )
    lon: float = Field(
        ..., ge=-180.0, le=180.0, validation_alias=AliasChoices("lon", "longitude")
    )
    timezone: str = Field(..., min_length=1, max_length=100)
    place_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        validation_alias=AliasChoices("place_name", "place"),
    )
    time_accuracy: TimeAccuracy = Field(
        "exact",
        validation_alias=AliasChoices("time_accuracy", "birth_time_accuracy"),
    )
    language: LanguageCode = "en"

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        return _validate_non_empty(v, "name")

    @field_validator("place_name")
    @classmethod
    def check_place_name(cls, v: str) -> str:
        return _validate_non_empty(v, "place_name")

    @field_validator("date")
    @classmethod
    def check_date(cls, v: datetime.date) -> datetime.date:
        return _validate_date_range(v)

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, v: str) -> str:
        return _validate_timezone(v)


class BirthProfileUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    date: Optional[datetime.date] = Field(
        None, validation_alias=AliasChoices("date", "birth_date")
    )
    time: Optional[datetime.time] = Field(
        None, validation_alias=AliasChoices("time", "birth_time")
    )
    lat: Optional[float] = Field(
        None, ge=-90.0, le=90.0, validation_alias=AliasChoices("lat", "latitude")
    )
    lon: Optional[float] = Field(
        None, ge=-180.0, le=180.0, validation_alias=AliasChoices("lon", "longitude")
    )
    timezone: Optional[str] = Field(None, min_length=1, max_length=100)
    place_name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=255,
        validation_alias=AliasChoices("place_name", "place"),
    )
    time_accuracy: Optional[TimeAccuracy] = Field(
        None, validation_alias=AliasChoices("time_accuracy", "birth_time_accuracy")
    )
    language: Optional[LanguageCode] = None

    @field_validator("name")
    @classmethod
    def check_name(cls, v: Optional[str]) -> Optional[str]:
        return _validate_non_empty(v, "name") if v is not None else None

    @field_validator("place_name")
    @classmethod
    def check_place_name(cls, v: Optional[str]) -> Optional[str]:
        return _validate_non_empty(v, "place_name") if v is not None else None

    @field_validator("date")
    @classmethod
    def check_date(cls, v: Optional[datetime.date]) -> Optional[datetime.date]:
        return _validate_date_range(v) if v is not None else None

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, v: Optional[str]) -> Optional[str]:
        return _validate_timezone(v) if v is not None else None


class BirthProfileRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    date: datetime.date
    time: datetime.time
    lat: float
    lon: float
    timezone: str
    place_name: str
    time_accuracy: str
    language: str
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
