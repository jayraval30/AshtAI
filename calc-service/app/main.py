"""
Main FastAPI application entrypoint for calc-service.
Mounts routes, sets up internal security middleware, and initializes ephemeris data paths.
"""
from fastapi import FastAPI
from app.api import health, chart, dasha, transits, panchang, matching

app = FastAPI(
    title="Astro Platform - Calc Service",
    version="1.0.0",
    description="Deterministic Vedic Astrology Calculation Engine"
)

# Health router at root level
app.include_router(health.router, tags=["Health"])

# Core calculation routers
app.include_router(chart.router, tags=["Chart"])
app.include_router(dasha.router, tags=["Dasha"])
app.include_router(transits.router, tags=["Transits"])
app.include_router(panchang.router, tags=["Panchang"])
app.include_router(matching.router, tags=["Matching"])

@app.get("/")
def root():
    return {"message": "Astro Calc Service is running. Access /health for service status."}
