"""
Central API v1 router.
Aggregates all domain routers under /api/v1.
"""
from fastapi import APIRouter

from app.api.v1 import (
    admin,
    ask,
    auth,
    billing,
    charts,
    doshas,
    feedback,
    health,
    journal,
    matching,
    me,
    panchang,
    places,
    predictions,
    profiles,
    readings,
    rectification,
    timeline,
    webhooks,
)

api_router = APIRouter()

# Register all v1 endpoints
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(profiles.router)
api_router.include_router(charts.profile_chart_router)
api_router.include_router(doshas.router)
api_router.include_router(readings.router)
api_router.include_router(places.router)
api_router.include_router(charts.router)
api_router.include_router(timeline.router)
api_router.include_router(ask.router)
api_router.include_router(predictions.router)
api_router.include_router(journal.router)
api_router.include_router(feedback.router)
api_router.include_router(matching.router)
api_router.include_router(panchang.router)
api_router.include_router(rectification.router)
api_router.include_router(billing.router)
api_router.include_router(webhooks.router)
api_router.include_router(admin.router)
