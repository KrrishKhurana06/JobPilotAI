"""Pydantic schemas for Resume Optimization APIs."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Optimization Suggestion Schemas
# ---------------------------------------------------------------------------

class OptimizationSuggestionBase(BaseModel):
    """Base schema for an optimization suggestion."""
    section: str = Field(..., description="Resume section being optimized")
    category: str = Field(..., description="Improvement category")
    original: str = Field(..., description="Original content")
    suggested: str = Field(..., description="Suggested improved content")
    explanation: str = Field(..., description="Why this improvement is recommended")
    job_requirement: Optional[str] = Field(
        None, description="Related job requirement when tailoring"
    )
    confidence: float = Field(default=0.8, ge=0.0, le=1.0, description="Confidence score")
    no_fabrication: bool = Field(default=True, description="Whether the suggestion avoids inventing facts")


class OptimizationSuggestionRead(OptimizationSuggestionBase):
    """Suggestion with server-generated fields."""
    model_config = ConfigDict(from_attributes=True)

    suggestion_id: str
    status: str = Field(default="pending", description="pending, accepted, rejected, or applied")
    created_at: datetime


# ---------------------------------------------------------------------------
# Optimization Request/Response
# ---------------------------------------------------------------------------

class OptimizeResumeRequest(BaseModel):
    """Request to generate optimization suggestions for a resume."""
    resume_id: str
    job_id: Optional[str] = Field(
        None, description="Optional job ID for job-specific tailoring"
    )


class OptimizationResponse(BaseModel):
    """Response containing all optimization suggestions."""
    model_config = ConfigDict(from_attributes=True)

    resume_id: str
    job_id: Optional[str] = None
    generated_at: datetime
    optimization_type: str = Field(default="rule_based")
    no_fabrication: bool = Field(default=True)
    suggestions: List[OptimizationSuggestionRead] = Field(default_factory=list)
    total_suggestions: int = Field(default=0)
    categories: Dict[str, int] = Field(default_factory=dict)
    target_job: Optional[str] = None
    disclaimer: str


# ---------------------------------------------------------------------------
# Suggestion Action Schemas
# ---------------------------------------------------------------------------

class SuggestionActionRequest(BaseModel):
    """Request to accept or reject a suggestion."""
    suggestion_id: str
    action: str = Field(
        ..., description="accept or reject", pattern="^(accept|reject)$"
    )


class SuggestionActionResponse(BaseModel):
    """Response for suggestion acceptance/rejection."""
    suggestion_id: str
    action: str
    status: str
    suggested_content: Optional[str] = None


# ---------------------------------------------------------------------------
# Resume Version Schemas
# ---------------------------------------------------------------------------

class ResumeVersionBase(BaseModel):
    """Base schema for a resume version."""
    name: str = Field(..., description="User-facing version name")
    version_type: str = Field(
        default="manual",
        description="original, optimized, job_tailored, or manual"
    )
    content: Dict[str, Any] = Field(..., description="Serialized resume content")
    is_active: bool = Field(default=False)


class ResumeVersionRead(ResumeVersionBase):
    """Version with server-generated fields."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    master_resume_id: str
    job_id: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


class ResumeVersionCreate(BaseModel):
    """Request to create a new resume version."""
    name: str
    version_type: str = Field(default="manual")
    content: Dict[str, Any]
    job_id: Optional[str] = None
    is_active: bool = Field(default=False)


# ---------------------------------------------------------------------------
# Job-Specific Tailoring Schemas
# ---------------------------------------------------------------------------

class TailorResumeRequest(BaseModel):
    """Request to tailor a resume for a specific job."""
    resume_id: str
    job_id: str


class TailorResumeResponse(BaseModel):
    """Response containing tailored resume content."""
    model_config = ConfigDict(from_attributes=True)

    resume_id: str
    job_id: str
    job_title: str
    company_name: str
    tailored_content: Dict[str, Any]
    missing_skills: List[str] = Field(default_factory=list)
    skill_match_percentage: float = Field(default=0.0)
    relevance_score: float = Field(default=0.0)
    no_fabrication: bool = Field(default=True)
    generated_at: datetime


# ---------------------------------------------------------------------------
# Cover Letter Schemas
# ---------------------------------------------------------------------------

class CoverLetterStyle(str):
    formal = "formal"
    professional = "professional"
    conversational = "conversational"
    concise = "concise"


class CoverLetterGenerateRequest(BaseModel):
    """Request to generate a cover letter."""
    resume_id: str
    job_id: str
    style: str = Field(default="professional", description="formal, professional, conversational, or concise")


class CoverLetterRead(BaseModel):
    """Cover letter response."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    application_id: Optional[str] = None
    resume_id: str
    job_id: str
    title: str
    content: str
    style: str
    file_path: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
