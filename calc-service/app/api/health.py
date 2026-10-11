"""
Health check endpoints for calc-service.
Provides system liveness and engine readiness reporting.
"""
from fastapi import APIRouter
from app.version import ENGINE_VERSION

router = APIRouter()

@router.get("/health")
def health_check():
    """Returns OK status and engine version for calc-service."""
    return {
        "status": "OK",
        "service": "calc-service",
        "engine_version": ENGINE_VERSION
    }
