"""
Health check endpoints for Astro Platform backend.
"""
from fastapi import APIRouter

from app.version import APP_VERSION

router = APIRouter()

@router.get("/health")
def health_check():
    """Returns OK status and version info."""
    return {
        "status": "ok",
        "version": APP_VERSION,
        "service": "backend"
    }
