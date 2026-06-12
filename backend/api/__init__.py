"""
Autopilot Sales API - FastAPI Application

REST API for the customer dashboard and agent orchestration.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from backend.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle handler."""
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

# CORS - allow frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "https://app.autopilotsales.ai",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health & Version
@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": settings.app_name}

@app.get("/api/version")
async def version():
    from backend import __version__
    return {"version": __version__, "environment": settings.environment}

# Dashboard API Routes
from backend.api.routes import campaigns, leads, analytics, billing, webhooks

app.include_router(campaigns.router)
app.include_router(leads.router)
app.include_router(analytics.router)
app.include_router(billing.router)
app.include_router(webhooks.router)
