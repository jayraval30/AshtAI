"""
Chart snapshots and calculation request Pydantic schemas.
"""
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict

from app.engine.schemas.chart import VargaChartOut


class ChartCalculateRequest(BaseModel):
    profile_id: uuid.UUID
    ayanamsa: Optional[str] = "Lahiri"
    house_system: Optional[str] = "WholeSign"

class ChartSnapshotRead(BaseModel):
    id: uuid.UUID
    profile_id: uuid.UUID
    settings_id: Optional[uuid.UUID] = None
    engine_version: str
    chart_data: Dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VargasResponse(BaseModel):
    profile_id: uuid.UUID
    chart_snapshot_id: uuid.UUID
    engine_version: str
    vargas: Dict[str, VargaChartOut]
