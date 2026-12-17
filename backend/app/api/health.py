"""Health check and status endpoints"""

from datetime import datetime
from typing import Dict, Any

from fastapi import APIRouter

router = APIRouter()


def _get_health_status():
    """Internal function to get health status"""
    # Check database connection
    db_status = "ok"
    try:
        from ..database import engine
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    from ..core.config import settings

    return {
        "status": "healthy" if db_status == "ok" else "degraded",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "database": {
            "status": db_status,
            "engine": "sqlite" if "sqlite" in settings.DATABASE_URL else "postgresql"
        },
        "ai_providers": {
            "ollama": "unavailable",  # Check via separate endpoint
            "sentence_transformers": "unavailable"  # Models download on demand
        }
    }


@router.get("", response_model=Dict[str, Any])
async def health_check():
    """Health check endpoint at /api/v1"""
    return _get_health_status()


@router.get("/health", response_model=Dict[str, Any])
async def health_check_with_health():
    """Health check endpoint at /api/v1/health"""
    return _get_health_status()
