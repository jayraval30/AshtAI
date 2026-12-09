"""
Main FastAPI application entrypoint for Astro Platform.
Configures lifespan events, CORS middleware, global error handling, and API routers.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.config import settings
from app.core.errors import http_exception_handler, validation_exception_handler
from app.core.logging import setup_logging
from app.core.redis import close_redis, init_redis
from app.version import APP_VERSION


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager."""
    setup_logging()
    # Initialize async services if available
    try:
        await init_redis()
    except Exception:
        pass  # Non-blocking in dev if Redis is not yet started

    yield

    # Teardown
    try:
        await close_redis()
    except Exception:
        pass

app = FastAPI(
    title=settings.app_name,
    version=APP_VERSION,
    description="Vedic Astrology API & Explainable AI Astrologer",
    lifespan=lifespan
)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins if isinstance(settings.cors_origins, list) else [settings.cors_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register exception handlers
app.add_exception_handler(Exception, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)

# Top-level health check endpoint
@app.get("/health", tags=["Health"])
def root_health():
    """Top-level health check endpoint."""
    return {
        "status": "ok",
        "version": APP_VERSION,
        "service": "backend"
    }

# Mount versioned API routes under /api/v1
app.include_router(api_router, prefix="/api/v1")
