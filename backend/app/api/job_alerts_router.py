"""Job Alerts and Saved Searches API Endpoints"""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import UserProfile
from ..models.job_alert_models import SavedSearch, JobAlert, ProviderSyncLog
from ..schemas.job_alert_schemas import (
    SavedSearchCreate,
    SavedSearchRead,
    SavedSearchUpdate,
    JobAlertRead,
    ProviderSyncLogRead,
)


router = APIRouter(prefix="/job-alerts", tags=["job-alerts"])


def get_user_profile(user_profile_id: str, db: Session) -> UserProfile:
    """Get user profile or raise 404"""
    profile = db.query(UserProfile).filter(UserProfile.id == user_profile_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="User profile not found")
    return profile


@router.post("/saved-searches", response_model=SavedSearchRead)
def create_saved_search(
    user_profile_id: str = Query(..., description="User profile ID"),
    search_data: SavedSearchCreate = None,
    db: Session = Depends(get_db)
):
    """Create a new saved search/job alert"""
    profile = get_user_profile(user_profile_id, db)
    
    saved_search = SavedSearch(
        user_profile_id=user_profile_id,
        name=search_data.name,
        query=search_data.query,
        keywords=search_data.keywords or [],
        companies=search_data.companies or [],
        locations=search_data.locations or [],
        job_types=search_data.job_types or [],
        employment_types=search_data.employment_types or [],
        remote_only=search_data.remote_only or False,
        work_arrangement=search_data.work_arrangement,
        salary_min=search_data.salary_min,
        salary_currency=search_data.salary_currency or "USD",
        skills_required=search_data.skills_required or [],
        schedule=search_data.schedule,
        is_active=True,
        alert_enabled=search_data.alert_enabled if search_data.alert_enabled is not None else True,
        notification_channels=search_data.notification_channels or ['email'],
    )
    
    db.add(saved_search)
    db.commit()
    db.refresh(saved_search)
    return saved_search


@router.get("/saved-searches", response_model=List[SavedSearchRead])
def list_saved_searches(
    user_profile_id: str = Query(..., description="User profile ID"),
    active_only: bool = Query(True, description="Only return active searches"),
    db: Session = Depends(get_db)
):
    """List saved searches for a user"""
    query = db.query(SavedSearch).filter(SavedSearch.user_profile_id == user_profile_id)
    if active_only:
        query = query.filter(SavedSearch.is_active == True)
    return query.order_by(SavedSearch.created_at.desc()).all()


@router.get("/saved-searches/{search_id}", response_model=SavedSearchRead)
def get_saved_search(
    search_id: str,
    user_profile_id: str = Query(..., description="User profile ID"),
    db: Session = Depends(get_db)
):
    """Get a specific saved search"""
    search = db.query(SavedSearch).filter(
        SavedSearch.id == search_id,
        SavedSearch.user_profile_id == user_profile_id
    ).first()
    if not search:
        raise HTTPException(status_code=404, detail="Saved search not found")
    return search


@router.put("/saved-searches/{search_id}", response_model=SavedSearchRead)
def update_saved_search(
    search_id: str,
    search_data: SavedSearchUpdate,
    user_profile_id: str = Query(..., description="User profile ID"),
    db: Session = Depends(get_db)
):
    """Update a saved search"""
    search = db.query(SavedSearch).filter(
        SavedSearch.id == search_id,
        SavedSearch.user_profile_id == user_profile_id
    ).first()
    if not search:
        raise HTTPException(status_code=404, detail="Saved search not found")
    
    for field, value in search_data.model_dump(exclude_unset=True).items():
        setattr(search, field, value)
    
    db.commit()
    db.refresh(search)
    return search


@router.delete("/saved-searches/{search_id}")
def delete_saved_search(
    search_id: str,
    user_profile_id: str = Query(..., description="User profile ID"),
    db: Session = Depends(get_db)
):
    """Delete a saved search"""
    search = db.query(SavedSearch).filter(
        SavedSearch.id == search_id,
        SavedSearch.user_profile_id == user_profile_id
    ).first()
    if not search:
        raise HTTPException(status_code=404, detail="Saved search not found")
    
    db.delete(search)
    db.commit()
    return {"message": "Saved search deleted"}


@router.get("/alerts", response_model=List[JobAlertRead])
def list_job_alerts(
    user_profile_id: str = Query(..., description="User profile ID"),
    unread_only: bool = Query(False, description="Only unread alerts"),
    limit: int = Query(50, le=100),
    db: Session = Depends(get_db)
):
    """List job alerts for a user"""
    query = db.query(JobAlert).filter(JobAlert.user_profile_id == user_profile_id)
    if unread_only:
        query = query.filter(JobAlert.is_read == False)
    return query.order_by(JobAlert.created_at.desc()).limit(limit).all()


@router.get("/alerts/unread-count", response_model=dict)
def get_unread_alerts_count(
    user_profile_id: str = Query(..., description="User profile ID"),
    db: Session = Depends(get_db)
):
    """Get count of unread alerts"""
    count = db.query(JobAlert).filter(
        JobAlert.user_profile_id == user_profile_id,
        JobAlert.is_read == False
    ).count()
    return {"unread_count": count}


@router.post("/alerts/{alert_id}/mark-read")
def mark_alert_read(
    alert_id: str,
    user_profile_id: str = Query(..., description="User profile ID"),
    db: Session = Depends(get_db)
):
    """Mark an alert as read"""
    alert = db.query(JobAlert).filter(
        JobAlert.id == alert_id,
        JobAlert.user_profile_id == user_profile_id
    ).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    alert.is_read = True
    db.commit()
    return {"message": "Alert marked as read"}


@router.post("/alerts/mark-all-read")
def mark_all_alerts_read(
    user_profile_id: str = Query(..., description="User profile ID"),
    db: Session = Depends(get_db)
):
    """Mark all alerts as read"""
    db.query(JobAlert).filter(
        JobAlert.user_profile_id == user_profile_id,
        JobAlert.is_read == False
    ).update({"is_read": True})
    db.commit()
    return {"message": "All alerts marked as read"}


@router.get("/sync-logs", response_model=List[ProviderSyncLogRead])
def list_sync_logs(
    user_profile_id: str = Query(..., description="User profile ID"),
    provider_name: Optional[str] = Query(None, description="Filter by provider"),
    limit: int = Query(50, le=100),
    db: Session = Depends(get_db)
):
    """List provider sync logs"""
    query = db.query(ProviderSyncLog).filter(ProviderSyncLog.user_profile_id == user_profile_id)
    if provider_name:
        query = query.filter(ProviderSyncLog.provider_name == provider_name)
    return query.order_by(ProviderSyncLog.started_at.desc()).limit(limit).all()