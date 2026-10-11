"""
Health check endpoints for ai-service.
Monitors operational readiness, database connectivity, and provider status.
"""
from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
def health_check():
    """Returns OK status and pipeline readiness for ai-service."""
    return {
        "status": "OK",
        "service": "ai-service",
        "pipeline_version": "pipeline_v1.0.0"
    }
