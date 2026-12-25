"""Job Recommendation API Endpoints for Mission 11."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import UserProfile
from ..services.job_recommendation_service import JobRecommendationService


router = APIRouter(prefix="/recommendations", tags=["recommendations"])


def get_recommendation_service(db: Session = Depends(get_db)) -> JobRecommendationService:
    return JobRecommendationService(db)


@router.get("/")
async def get_recommendations(
    limit: int = Query(20, le=50),
    min_score: float = Query(0.5, ge=0.0, le=1.0),
    include_explanation: bool = Query(True),
    user_id: Optional[str] = Query(None, description="User ID (defaults to current user)"),
    db: Session = Depends(get_db),
    service: JobRecommendationService = Depends(get_recommendation_service),
):
    """
    Get personalized job recommendations.
    
    Uses the user's profile, skills, preferences, and resume to recommend
    relevant jobs from the discovered job pool.
    """
    # In a real app, user_id would come from auth
    target_user_id = user_id or "current_user"
    
    user_profile = db.query(UserProfile).filter(UserProfile.id == target_user_id).first()
    if not user_profile:
        raise HTTPException(status_code=404, detail="User profile not found")
    
    recommendations = service.recommend_jobs(
        user_id=target_user_id,
        limit=limit,
        min_match_score=min_score,
        include_explanation=include_explanation
    )
    
    return {
        "recommendations": recommendations,
        "total_available": len(recommendations),
        "generated_at": "2024-01-01T00:00:00Z"  # Would use datetime.utcnow()
    }


@router.get("/job/{job_id}/analysis")
async def analyze_job(
    job_id: str,
    user_id: Optional[str] = Query(None, description="User ID (defaults to current user)"),
    db: Session = Depends(get_db),
    service: JobRecommendationService = Depends(get_recommendation_service),
):
    """
    Get detailed analysis of why a job is recommended (or not) for a user.
    
    Shows skill gap analysis, experience matching, and other factors
    that contribute to the recommendation score.
    """
    target_user_id = user_id or "current_user"
    analysis = service.get_job_analysis(job_id, target_user_id)
    
    if "error" in analysis:
        raise HTTPException(status_code=404, detail=analysis["error"])
    
    return analysis


@router.get("/profile-score")
async def get_profile_match_score(
    user_id: Optional[str] = Query(None, description="User ID"),
    db: Session = Depends(get_db)
):
    """
    Get the user's overall profile completeness and job readiness score.
    
    This calculates how well-prepared the user is for job applications
    based on their resume, skills, experience, and preferences.
    """
    from ..models.models import MasterResume
    
    target_user_id = user_id or "current_user"
    
    user_profile = db.query(UserProfile).filter(UserProfile.id == target_user_id).first()
    if not user_profile:
        return {"score": 0, "details": {"reason": "User profile not found"}}
    
    resume = db.query(MasterResume).filter(
        MasterResume.user_profile_id == target_user_id,
        MasterResume.is_active == True
    ).first()
    
    score_components = {
        "resume_complete": bool(resume and resume.is_active),
        "skills_listed": len(user_profile.skills or []) >= 3,
        "experience_recorded": user_profile.years_experience > 0,
        "preferences_set": bool(user_profile.preferences)
    }
    
    score = sum(1 for v in score_components.values() if v) / len(score_components) * 100
    
    return {
        "score": round(score, 1),
        "details": score_components
    }