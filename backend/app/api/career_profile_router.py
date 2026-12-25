"""Career Profile API endpoints for Mission 07."""

from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import UserProfile, MasterResume
# These models don't exist yet, use Optional imports
try:
    from ..models.models import Education, Certification, WorkExperience, Skill
except ImportError:
    Education = None
    Certification = None
    WorkExperience = None
    Skill = None
from ..schemas.career_intelligence import (
    ProfileCompletenessRequest,
    ProfileCompletenessResponse,
    ProfileStrengthsWeaknesses,
    ProfileSummary,
    CareerGoal,
    CareerGoalCreate,
)
# Import career intelligence functions from the backend directory
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from career_intelligence import (
    calculate_profile_completeness,
    get_profile_strengths,
    get_profile_weaknesses,
    generate_profile_summary,
)


router = APIRouter(prefix="/career", tags=["career"])


def get_user_profile(db: Session = Depends(get_db), user_id: str = "current_user") -> UserProfile:
    """Get user profile by ID."""
    profile = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="User profile not found")
    return profile


@router.get("/profile/completeness", response_model=ProfileCompletenessResponse)
async def get_profile_completeness(
    user_id: str = "current_user",
    db: Session = Depends(get_db),
):
    """Get profile completeness score and details."""
    from backend.app.models.models import MasterResume
    
    user_profile = get_user_profile(db, user_id)
    
    # Aggregate data from existing models
    resume = db.query(MasterResume).filter(MasterResume.user_profile_id == user_profile.id).first()
    
    profile_data = {
        'resume_id': user_profile.id,
        'parsed_resume': resume.parsed_structured_data if resume else None,
        'education': [],  # Would query Education model
        'work_experience': [],  # Would query WorkExperience model
        'skills': [],  # Would query Skill model
        'certifications': [],  # Would query Certification model
        'job_applications': [],  # Would query JobApplication model
        'preferences': user_profile.preferences if hasattr(user_profile, 'preferences') else {},
    }
    
    completeness = calculate_profile_completeness(profile_data)
    strengths = get_profile_strengths(profile_data)
    weaknesses = get_profile_weaknesses(profile_data)
    summary = generate_profile_summary(profile_data)
    
    return ProfileCompletenessResponse(
        user_id=user_profile.id,
        completeness_percentage=completeness,
        strengths=strengths,
        weaknesses=weaknesses,
        summary=summary,
    )


@router.get("/profile/summary", response_model=ProfileSummary)
async def get_profile_summary_endpoint(
    user_id: str = "current_user",
    db: Session = Depends(get_db),
):
    """Get profile summary with strengths and weaknesses."""
    from backend.app.models.models import MasterResume, Education, Certification
    
    user_profile = get_user_profile(db, user_id)
    
    # Aggregate data
    resume = db.query(MasterResume).filter(MasterResume.user_profile_id == user_profile.id).first()
    educations = db.query(Education).filter(Education.user_profile_id == user_profile.id).all() if hasattr(db.query(Education).filter, '__call__') else []
    certifications = db.query(Certification).filter(Certification.user_profile_id == user_profile.id).all() if hasattr(db.query(Certification).filter, '__call__') else []
    
    profile_data = {
        'resume_id': user_profile.id,
        'parsed_resume': resume.parsed_structured_data if resume else None,
        'education': [{"id": e.id, "degree": e.degree, "institution": e.institution, "graduation_year": e.graduation_year} for e in educations],
        'work_experience': [],  # Would query WorkExperience
        'skills': [],  # Would query Skill model
        'certifications': [{"id": c.id, "name": c.name, "issuing_organization": c.issuing_organization, "issue_date": str(c.issue_date)} for c in certifications],
        'job_applications': [],  # Would query JobApplication
        'preferences': user_profile.preferences if hasattr(user_profile, 'preferences') else {},
    }
    
    completeness = calculate_profile_completeness(profile_data)
    strengths = get_profile_strengths(profile_data)
    weaknesses = get_profile_weaknesses(profile_data)
    summary = generate_profile_summary(profile_data)
    
    return ProfileSummary(
        user_id=user_profile.id,
        completeness_percentage=completeness,
        strengths=strengths,
        weaknesses=weaknesses,
        next_actions=summary['next_actions'],
        is_complete=summary['is_complete'],
    )


@router.post("/profile/goals", response_model=CareerGoal)
async def create_career_goal(
    goal: CareerGoalCreate,
    user_id: str = "current_user",
    db: Session = Depends(get_db),
):
    """Create a career goal."""
    # In a full implementation, this would save to the database
    # For now, return the goal data
    return CareerGoal(
        id=f"goal-{datetime.utcnow().timestamp()}",
        user_id=user_id,
        title=goal.title,
        description=goal.description,
        priority=goal.priority,
        target_date=goal.target_date,
        status="pending",
        created_at=datetime.utcnow(),
    )


@router.get("/profile/goals", response_model=List[CareerGoal])
async def list_career_goals(
    user_id: str = "current_user",
    db: Session = Depends(get_db),
):
    """List career goals."""
    # Return empty list for now - would query database in full implementation
    return []