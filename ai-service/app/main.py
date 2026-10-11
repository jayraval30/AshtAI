"""
Main FastAPI application entrypoint for ai-service.
Mounts answer, ingest, and health routers with strict validation and middleware.
"""
from fastapi import FastAPI
from app.api import health, answer, ingest

app = FastAPI(
    title="Astro Platform - AI Service",
    version="1.0.0",
    description="Explainable AI Astrologer & Vedic Rules RAG Pipeline"
)

# Health router at root level
app.include_router(health.router, tags=["Health"])

# Core AI & Knowledge routers
app.include_router(answer.router, tags=["Answer"])
app.include_router(ingest.router, tags=["Ingest"])

@app.get("/")
def root():
    return {"message": "Astro AI Service is running. Access /health for service status."}
