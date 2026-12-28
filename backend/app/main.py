"""Main FastAPI application entry point"""

import logging
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import (
    health_router,
    resume_router,
    profiles_router,
    jobs_router,
    applications_router,
    preferences_router,
    stats_router,
    automation_router,
    career_profile_router,
    skill_gap_router,
    recommendations_router,
    command_center_router,
    interview_router,
    job_alerts_router,
    auth_router,
    # NEW: Mission 12 Personal Agent
    personal_agent_router,
)
# Import models to ensure all tables are registered
from .models import connectors  # noqa: F401
from .models import automation_models  # noqa: F401 - Mission 06 automation models
from .core.config import settings
from .database import Base, engine

logger = logging.getLogger(__name__)

# Create tables if they don't exist
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Powered Job Application Assistant",
    version="1.0.0",
    debug=settings.DEBUG,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS - use specific origins from settings, not wildcard
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.BACKEND_CORS_ORIGINS),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    # Fallback for development - restrict in production
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Include routers
app.include_router(health_router, prefix=f"{settings.API_V1_STR}")
app.include_router(profiles_router)
app.include_router(resume_router, prefix=f"{settings.API_V1_STR}")
app.include_router(jobs_router, prefix=f"{settings.API_V1_STR}")
app.include_router(applications_router, prefix=f"{settings.API_V1_STR}")
app.include_router(preferences_router)
app.include_router(stats_router, prefix=f"{settings.API_V1_STR}")
app.include_router(automation_router, prefix=f"{settings.API_V1_STR}")
app.include_router(career_profile_router, prefix=f"{settings.API_V1_STR}")
app.include_router(skill_gap_router, prefix=f"{settings.API_V1_STR}")
app.include_router(recommendations_router, prefix=f"{settings.API_V1_STR}")
app.include_router(command_center_router, prefix=f"{settings.API_V1_STR}")
app.include_router(interview_router, prefix=f"{settings.API_V1_STR}")
app.include_router(job_alerts_router, prefix=f"{settings.API_V1_STR}")
app.include_router(auth_router, prefix=f"{settings.API_V1_STR}")
app.include_router(personal_agent_router, prefix=f"{settings.API_V1_STR}")

@app.get("/", tags=["Root"])
async def read_root():
    """Root endpoint"""
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": "1.0.0",
        "documentation": "/docs",
        "api_endpoint": settings.API_V1_STR
    }


logger.info(f"Application initialized: {settings.APP_NAME} v1.0.0")