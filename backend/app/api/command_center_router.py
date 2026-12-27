"""Command Center Router for JobPilot AI.

Exposes unified dashboard data, application pipeline insights,
calendar events, notification management, activity feed, and AI recommendations.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..services.command_center_service import (
    get_dashboard_summary,
    get_application_pipeline_overview,
    get_upcoming_calendar_events,
    get_notification_center,
    get_activity_feed,
    get_ai_recommendations,
)

router = APIRouter(prefix="/v1/command-center", tags=["command-center"])


@router.get("/dashboard/{user_profile_id}", summary="Get unified dashboard summary")
def dashboard_summary(user_profile_id: str, db: Session = Depends(get_db)):
    """Get unified dashboard summary with real user data."""
    try:
        result = get_dashboard_summary(db, user_profile_id)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/pipeline/{user_profile_id}", summary="Get application pipeline overview")
def pipeline_overview(user_profile_id: str, db: Session = Depends(get_db)):
    """Get application pipeline stage overview."""
    try:
        result = get_application_pipeline_overview(db, user_profile_id)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/calendar/{user_profile_id}", summary="Get upcoming calendar events")
def calendar_events(user_profile_id: str, db: Session = Depends(get_db)):
    """Get upcoming calendar events from interviews and follow-ups."""
    try:
        result = get_upcoming_calendar_events(db, user_profile_id)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/notifications/{user_profile_id}", summary="Get notification center entries")
def notification_center(user_profile_id: str, db: Session = Depends(get_db), limit: int = 20):
    """Get notification center entries with read/unread functionality."""
    try:
        result = get_notification_center(db, user_profile_id, limit)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/activity/{user_profile_id}", summary="Get activity feed")
def activity_feed(user_profile_id: str, db: Session = Depends(get_db), limit: int = 20):
    """Get activity feed of user actions."""
    try:
        result = get_activity_feed(db, user_profile_id, limit)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/recommendations/{user_profile_id}", summary="Get AI recommendations")
def ai_recommendations(user_profile_id: str, db: Session = Depends(get_db)):
    """Generate AI-powered recommendations grounded in actual user data."""
    try:
        result = get_ai_recommendations(db, user_profile_id)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
