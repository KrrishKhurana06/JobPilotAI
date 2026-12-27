"""Career Copilot AI API endpoints for Mission 07."""

from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import UserProfile, MasterResume
from ..services.career_copilot import CareerCopilotService


router = APIRouter(prefix="/career-copilot", tags=["career-copilot"])


def get_copilot_service(user_id: str = "current_user", db: Session = Depends(get_db)) -> CareerCopilotService:
    """Get CareerCopilot service with user profile data."""
    user_profile = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if user_profile:
        resume = db.query(MasterResume).filter(
            MasterResume.user_profile_id == user_id,
            MasterResume.is_active == True
        ).first()
        
        # Get skills from profile and resume
        skills = list(user_profile.skills or [])
        if resume and resume.parsed_structured_data:
            resume_skills = resume.parsed_structured_data.get('skills', [])
            for s in resume_skills:
                if s not in skills:
                    skills.append(s)
        
        # Get education
        education = []
        for edu in user_profile.education:
            education.append({
                "degree": edu.degree,
                "institution": edu.institution,
                "graduation_year": edu.graduation_year,
                "field_of_study": edu.field_of_study
            })
        
        return CareerCopilotService(
            profile={
                "full_name": user_profile.full_name,
                "headline": user_profile.headline or "",
                "bio": user_profile.bio or "",
                "years_experience": user_profile.years_experience or 0.0
            },
            skills=skills,
            education=education,
            experience_years=user_profile.years_experience or 0.0
        )
    
    # Return default service if no profile found
    return CareerCopilotService(profile={}, skills=[], education=[], experience_years=0)


@router.get("/career-direction")
async def get_career_direction(
    target_role: Optional[str] = Query(None, description="Target role to consider"),
    interests: Optional[str] = Query(None, description="Comma-separated list of interests"),
    user_id: str = Query("current_user"),
    service: CareerCopilotService = Depends(get_copilot_service)
):
    """Get career direction guidance."""
    interest_list = [i.strip() for i in interests.split(",")] if interests else None
    return service.answer_career_direction(target_role=target_role, interests=interest_list)


@router.post("/skill-gap")
async def analyze_skill_gap(
    target_skills: List[str],
    user_id: str = "current_user",
    service: CareerCopilotService = Depends(get_copilot_service)
):
    """Analyze skill gaps and generate learning recommendations."""
    return service.answer_skill_gap(target_skills=target_skills)


@router.get("/job-suitability")
async def get_job_suitability(
    job_title: str,
    job_skills: Optional[str] = Query(None, description="Comma-separated job skills"),
    job_experience: Optional[float] = Query(None, description="Required years of experience"),
    user_id: str = "current_user",
    service: CareerCopilotService = Depends(get_copilot_service)
):
    """Get job suitability analysis."""
    skills_list = [s.strip() for s in job_skills.split(",")] if job_skills else None
    return service.answer_job_suitability(
        job_title=job_title,
        job_skills=skills_list,
        job_experience=job_experience
    )


@router.get("/milestones")
async def get_career_milestones(
    timeframe: str = "30",
    user_id: str = "current_user",
    service: CareerCopilotService = Depends(get_copilot_service)
):
    """Get career milestone recommendations."""
    return service.answer_career_milestones(timeframe=timeframe)


@router.get("/profile-summary")
async def get_profile_summary(
    user_id: str = "current_user",
    db: Session = Depends(get_db)
):
    """Get profile summary for the user."""
    user_profile = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not user_profile:
        raise HTTPException(status_code=404, detail="User profile not found")
    
    return {
        "user_id": user_profile.id,
        "full_name": user_profile.full_name,
        "headline": user_profile.headline,
        "bio": user_profile.bio,
        "years_experience": user_profile.years_experience,
        "skills": list(user_profile.skills or []),
        "education_count": len(user_profile.education or []),
        "work_experience_count": len(user_profile.work_experiences or []),
        "certification_count": len(user_profile.certifications or [])
    }