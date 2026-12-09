"""
Plans, subscriptions, and payment webhook Pydantic schemas.
"""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class PlanDto(BaseModel):
    id: str
    name: str
    price_cents: int
    currency: str
    features: List[str]

class SubscriptionCreate(BaseModel):
    plan_tier: str
    payment_method_id: Optional[str] = None

class WebhookPayload(BaseModel):
    provider: str
    event_type: str
    data: Dict[str, Any]
