"""Job Preferences API endpoints"""

from typing import List

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import JobPreferences, UserProfile
from ..schemas.schemas import JobPreferencesRead, JobPreferencesUpdate

router = APIRouter(prefix="/preferences", tags=["preferences"])


@router.post("/", response_model=JobPreferencesRead, status_code=201)
async def create_preferences(
    user_id: str = Query(..., description="User profile ID"),
    preferences: JobPreferencesUpdate = Body(..., description="Job preferences data"),
    db: Session = Depends(get_db)
):
    """Create job preferences for a user"""
    # Check if user profile exists
    user_profile = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not user_profile:
        raise HTTPException(
            status_code=404,
            detail="User profile not found"
        )

    # Check if preferences already exist for this user
    existing = db.query(JobPreferences).filter(JobPreferences.user_profile_id == user_id).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Job preferences already exist for this user. Use PUT to update."
        )

    # Create preferences record - use model_dump to get all values
    prefs_dict = preferences.model_dump(exclude_unset=True)  # Only include provided values

    db_preferences = JobPreferences(
        user_profile_id=user_id,
        target_roles=prefs_dict.get("target_roles", []),
        desired_locations=prefs_dict.get("desired_locations", []),
        job_types=prefs_dict.get("job_types", []),
        min_salary=prefs_dict.get("min_salary"),
        currency=prefs_dict.get("currency", "INR"),
        remote_only=prefs_dict.get("remote_only", False),
        auto_apply_threshold=prefs_dict.get("auto_apply_threshold", 0.75),
        excluded_companies=prefs_dict.get("excluded_companies", [])
    )

    db.add(db_preferences)
    db.commit()
    db.refresh(db_preferences)
    return db_preferences


@router.get("/{user_id}", response_model=JobPreferencesRead)
async def get_preferences(user_id: str, db: Session = Depends(get_db)):
    """Get job preferences for a user"""
    preferences = db.query(JobPreferences).filter(JobPreferences.user_profile_id == user_id).first()
    if not preferences:
        raise HTTPException(status_code=404, detail="Job preferences not found for this user")
    return preferences


@router.put("/{user_id}", response_model=JobPreferencesRead)
async def update_preferences(
    user_id: str,
    preferences_update: JobPreferencesUpdate,
    db: Session = Depends(get_db)
):
    """Update job preferences for a user"""
    preferences = db.query(JobPreferences).filter(JobPreferences.user_profile_id == user_id).first()
    if not preferences:
        raise HTTPException(status_code=404, detail="Job preferences not found for this user")

    # Update only provided fields
    update_data = preferences_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(preferences, field, value)

    db.commit()
    db.refresh(preferences)
    return preferences


@router.delete("/{user_id}", status_code=204)
async def delete_preferences(user_id: str, db: Session = Depends(get_db)):
    """Delete job preferences for a user"""
    preferences = db.query(JobPreferences).filter(JobPreferences.user_profile_id == user_id).first()
    if not preferences:
        raise HTTPException(status_code=404, detail="Job preferences not found for this user")

    db.delete(preferences)
    db.commit()
    return None

