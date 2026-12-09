"""
Chart snapshots, engine versions, and dasha periods SQLAlchemy models.
"""
import uuid
from datetime import date, datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class CalcSettings(Base):
    __tablename__ = "calc_settings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    ayanamsa: Mapped[str] = mapped_column(String(50), nullable=False)
    house_system: Mapped[str] = mapped_column(String(50), nullable=False)
    dasha_system: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=False)

class EngineVersion(Base):
    __tablename__ = "engine_versions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version_tag: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    git_commit: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    deployed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class ChartSnapshot(Base):
    __tablename__ = "chart_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("birth_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    settings_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("calc_settings.id"), nullable=True)
    engine_version: Mapped[str] = mapped_column(String(50), nullable=False)
    chart_data: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    profile = relationship("BirthProfile", back_populates="snapshots")
    dasha_periods: Mapped[list["DashaPeriod"]] = relationship("DashaPeriod", back_populates="snapshot", cascade="all, delete-orphan")

class DashaPeriod(Base):
    __tablename__ = "dasha_periods"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chart_snapshot_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("chart_snapshots.id", ondelete="CASCADE"), nullable=False, index=True)
    level: Mapped[int] = mapped_column(Integer, nullable=False)
    planet: Mapped[str] = mapped_column(String(50), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)

    snapshot: Mapped["ChartSnapshot"] = relationship("ChartSnapshot", back_populates="dasha_periods")
