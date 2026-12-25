"""Pydantic schemas for Career Intelligence (Mission 07)."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# --- Profile Completeness Schemas ---

class ProfileCompletenessRequest(BaseModel):
    """Request schema for profile completeness calculation."""
    user_id: Optional[str] = None
    include_recommendations: bool = True


class ProfileStrengthsWeaknesses(BaseModel):
    """Schema for profile strengths and weaknesses."""
    strengths: List[str]
    weaknesses: List[str]


class ProfileSummary(BaseModel):
    """Schema for profile summary response."""
    user_id: str
    completeness_percentage: int
    strengths: List[str]
    weaknesses: List[str]
    next_actions: List[str]
    is_complete: bool


class ProfileCompletenessResponse(BaseModel):
    """Schema for profile completeness response."""
    user_id: str
    completeness_percentage: int
    strengths: List[str]
    weaknesses: List[str]
    summary: ProfileSummary


# --- Career Goal Schemas ---

class CareerGoal(BaseModel):
    """Schema for a career goal."""
    id: str
    user_id: str
    title: str
    description: Optional[str] = None
    priority: str = "medium"
    target_date: Optional[datetime] = None
    status: str = "pending"
    created_at: Optional[datetime] = None


class CareerGoalCreate(BaseModel):
    """Schema for creating a career goal."""
    title: str
    description: Optional[str] = None
    priority: str = "medium"
    target_date: Optional[datetime] = None


# --- Skill Gap Schemas ---

class SkillGapItem(BaseModel):
    """Schema for a skill in the gap analysis."""
    skill_name: str
    current_proficiency: Optional[str] = None
    target_proficiency: str
    gap: str
    priority: str = "medium"
    learning_resources: List[str] = []


class SkillGapAnalysis(BaseModel):
    """Schema for skill gap analysis response."""
    matched_skills: List[str]
    missing_skills: List[str]
    partial_skills: List[Dict[str, Any]]
    priority_ranking: List[Dict[str, Any]]
    gap_percentage: float
    total_target: int
    matched_count: int
    analysis_timestamp: str


class LearningRecommendation(BaseModel):
    """Schema for a learning recommendation."""
    skill_name: str
    resources: List[Dict[str, Any]]
    estimated_time: str
    difficulty: str


class SkillHeatmapItem(BaseModel):
    """Schema for a single item in the skill heatmap."""
    skill: str
    proficiency: float  # 0.0 to 1.0
    gap: float  # 0.0 to 1.0


class SkillHeatmapResponse(BaseModel):
    """Schema for skill heatmap response."""
    items: List[Dict[str, Any]]
    heatmap: List[List[float]]
    labels: List[str]