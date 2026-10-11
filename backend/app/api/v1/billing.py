"""
Subscription plans and checkout endpoints.
# DEFERRED: paid
"""
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_db, get_current_user
from app.schemas.user import UserRead
from app.schemas.billing import PlanDto, SubscriptionCreate
from app.services.subscription_service import SubscriptionService

router = APIRouter(tags=["Billing"])

# DEFERRED: paid - All paid billing endpoints return 501 Not Implemented

@router.get("/plans", response_model=List[PlanDto])
async def list_plans(db: AsyncSession = Depends(get_db)):
    """Lists available subscription tiers. In free-tier mode, returns free tier information."""
    service = SubscriptionService(db)
    return await service.get_plans()

@router.post("/subscriptions", response_model=Dict[str, Any])
async def create_subscription(
    data: SubscriptionCreate,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Initializes a new checkout or updates active subscription plan.
    # DEFERRED: paid
    """
    service = SubscriptionService(db)
    return await service.create_subscription(current_user.id, data)
