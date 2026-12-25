"""Pydantic schemas for Resume Analysis & ATS Intelligence Engine."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Resume Analysis Schemas
# ---------------------------------------------------------------------------

class SectionScore(BaseModel):
    """Score breakdown for a single resume section."""
    score: float = Field(..., description="Score between 0 and 1")
    present: bool = Field(..., description="Whether the section is present in the resume")
    max_score: float = Field(default=1.0, description="Maximum possible score")
    checks: List[str] = Field(default_factory=list, description="Individual checks performed")


class ResumeAnalysisResponse(BaseModel):
    """Response for resume quality analysis."""
    model_config = ConfigDict(from_attributes=True)

    overall_score: float = Field(..., description="Overall resume quality score (0-100)")
    section_scores: Dict[str, SectionScore]
    achievements_score: float = Field(..., description="Achievements impact score (0-100)")
    missing_sections: List[str] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    readability: Dict[str, Any]
    total_sections: int
    sections_present: int
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# ATS Analysis Schemas
# ---------------------------------------------------------------------------

class ATSBreakdownItem(BaseModel):
    """A single check within a category of ATS analysis."""
    score: Optional[float] = Field(None, description="Score between 0 and 100")
    passed: List[str] = Field(default_factory=list)
    issues: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)


class ATSBreakdown(BaseModel):
    """Category-wise breakdown of ATS compatibility."""
    contact_info: ATSBreakdownItem
    section_headings: ATSBreakdownItem
    bullet_quality: ATSBreakdownItem
    skills_optimization: ATSBreakdownItem
    formatting_risks: ATSBreakdownItem


class ATSAnalysisResponse(BaseModel):
    """Response for ATS compatibility analysis."""
    model_config = ConfigDict(from_attributes=True)

    ats_score: float = Field(..., description="Overall ATS compatibility score (0-100)")
    rating: str = Field(..., description="Human-readable rating label")
    breakdown: ATSBreakdown
    passed_checks: int = Field(..., description="Number of checks passed")
    issues: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    disclaimer: str
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# Job-Resume Matching Schemas
# ---------------------------------------------------------------------------

class SkillMatchDetail(BaseModel):
    """Skill matching detail for one skill."""
    skill: str
    matched: bool
    source: str = Field(description="Where the skill was found: 'resume', 'job_description', or 'both'")


class JobMatchResponse(BaseModel):
    """Response for matching a resume against a job description."""
    model_config = ConfigDict(from_attributes=True)

    job_id: str
    job_title: str
    company_name: str
    match_score: float = Field(..., description="Overall match percentage (0-100)")
    match_breakdown: Dict[str, Any] = Field(
        ..., description="Per-category scoring details"
    )
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    matched_keywords: List[str] = Field(default_factory=list)
    missing_keywords: List[str] = Field(default_factory=list)
    explanation: List[str] = Field(default_factory=list)
    skill_gaps: List[str] = Field(default_factory=list)
    improvement_recommendations: List[str] = Field(default_factory=list)
    matched_at: datetime = Field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# Analysis Request Schemas
# ---------------------------------------------------------------------------

class AnalyzeResumeRequest(BaseModel):
    """Request to analyze a resume by ID."""
    resume_id: str


class AnalyzeATSRequest(BaseModel):
    """Request to analyze ATS compatibility of a resume."""
    resume_id: str


class MatchJobRequest(BaseModel):
    """Request to match a resume against a job."""
    resume_id: str
    job_id: str
