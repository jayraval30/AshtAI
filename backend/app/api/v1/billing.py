"""
Subscription plans and checkout endpoints.
"""
from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_db, get_current_user
from app.schemas.user import UserRead
from app.schemas.billing import PlanDto, SubscriptionCreate
from app.services.subscription_service import SubscriptionService

router = APIRouter(tags=["Billing"])

# TODO: Connect with payment gateway session initialization

@router.get("/plans", response_model=List[PlanDto])
async def list_plans(db: AsyncSession = Depends(get_db)):
    """Lists available subscription tiers and feature entitlements."""
    service = SubscriptionService(db)
    return await service.get_plans()

@router.post("/subscriptions", response_model=Dict[str, Any])
async def create_subscription(
    data: SubscriptionCreate,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Initializes a new checkout or updates active subscription plan."""
    service = SubscriptionService(db)
    return await service.create_subscription(current_user.id, data)
