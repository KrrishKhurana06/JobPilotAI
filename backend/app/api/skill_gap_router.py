"""Skill Gap API endpoints for Mission 07."""

from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import UserProfile, MasterResume
# Import skill gap functions from backend directory
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from skill_gap import (
    analyze_skill_gap,
    generate_learning_recommendations,
    generate_skill_heatmap,
)


router = APIRouter(prefix="/skill-gap", tags=["skill-gap"])


def get_user_profile(db: Session = Depends(get_db), user_id: str = "current_user") -> UserProfile:
    """Get user profile by ID."""
    profile = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="User profile not found")
    return profile


@router.post("/analyze", response_model=Dict[str, Any])
async def analyze_skill_gap(
    target_skills: List[Dict[str, Any]],
    current_skills: Optional[List[Dict[str, Any]]] = None,
    user_id: str = "current_user",
    db: Session = Depends(get_db),
):
    """Analyze skill gap between current and target skills."""
    user_profile = get_user_profile(db, user_id)
    
    # In a full implementation, we'd extract current skills from the user's resume, education, etc.
    # For now, use empty list if not provided, which will show all target skills as missing
    current = current_skills or []
    
    # Get proficiency map from user's resume if available
    skill_proficiency_map = {}
    resume = db.query(MasterResume).filter(MasterResume.user_profile_id == user_profile.id).first()
    if resume and resume.parsed_structured_data and resume.parsed_structured_data.get('skills'):
        skill_proficiency_map = {
            skill.lower(): 'intermediate' 
            for skill in resume.parsed_structured_data['skills']
        }
    
    gap_analysis = analyze_skill_gap(
        current_skills=current,
        target_skills=target_skills,
        skill_proficiency_map=skill_proficiency_map,
    )
    
    # Generate learning recommendations
    resources = db.query(...).all() if False else None  # Would query learning resources
    recommendations = generate_learning_recommendations(gap_analysis, available_resources=resources)
    
    heatmap = generate_skill_heatmap(gap_analysis)
    
    return {
        'gap_analysis': gap_analysis,
        'learning_recommendations': recommendations,
        'skill_heatmap': heatmap,
        'analysis_timestamp': datetime.utcnow().isoformat(),
    }


@router.get("/heatmap", response_model=Dict[str, Any])
async def get_skill_heatmap(
    user_id: str = "current_user",
    db: Session = Depends(get_db),
):
    """Get skill gap heatmap data."""
    user_profile = get_user_profile(db, user_id)
    
    # In full implementation, would extract current skills from user's profile
    current_skills = []
    target_skills = []  # Would come from target role analysis
    
    # For now, return empty heatmap structure
    gap_analysis = {
        'matched_skills': [],
        'missing_skills': [],
        'partial_skills': [],
        'priority_ranking': [],
        'gap_percentage': 0,
        'total_target': 0,
        'matched_count': 0,
        'analysis_timestamp': datetime.utcnow().isoformat(),
    }
    
    return generate_skill_heatmap(gap_analysis)