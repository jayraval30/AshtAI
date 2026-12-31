"""
API response Pydantic schemas for profile Doshas endpoint.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from app.engine.schemas.doshas import DoshasEngineResult


class DoshasResponse(DoshasEngineResult):
    profile_id: uuid.UUID
    chart_snapshot_id: uuid.UUID
    cached: bool = False
    computed_at: datetime
