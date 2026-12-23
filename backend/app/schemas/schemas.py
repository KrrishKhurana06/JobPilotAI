"""Pydantic Schemas for request/response validation"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


# Shared schemas
class HealthCheck(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Health status")
    version: str = Field(..., description="API version")
    database: str = Field(..., description="Database connection status")


# Email field validator for email without email-validator dependency
def validate_email(email: str) -> str:
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        raise ValueError("Invalid email format")
    return email


# User Profile Schemas
class UserProfileBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    full_name: str
    email: str
    phone: Optional[str] = None
    location: Optional[str] = None
    headline: Optional[str] = None
    bio: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    years_experience: float = 0.0
    skills: List[str] = Field(default_factory=list)


class UserProfileRead(UserProfileBase):
    id: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class UserCreate(BaseModel):
    full_name: str
    email: str


# Job Preferences Schemas
class JobPreferencesBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    target_roles: List[str] = Field(default_factory=list)
    desired_locations: List[str] = Field(default_factory=list)
    job_types: List[str] = Field(default_factory=list)
    min_salary: Optional[int] = None
    currency: str = "INR"
    remote_only: bool = False
    auto_apply_threshold: float = 0.75
    excluded_companies: List[str] = Field(default_factory=list)


class JobPreferencesRead(JobPreferencesBase):
    id: str
    updated_at: Optional[datetime] = None


class JobPreferencesUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    target_roles: Optional[List[str]] = None
    desired_locations: Optional[List[str]] = None
    job_types: Optional[List[str]] = None
    min_salary: Optional[int] = None
    currency: Optional[str] = None
    remote_only: Optional[bool] = None
    auto_apply_threshold: Optional[float] = None
    excluded_companies: Optional[List[str]] = None


# Master Resume Schemas
class MasterResumeBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str
    file_type: str
    is_active: bool = True
    is_master: bool = True
    version: int = 1


class MasterResumeRead(MasterResumeBase):
    id: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class MasterResumeUpload(BaseModel):
    title: str
    is_master: bool = True


# Job Source Schemas
class JobSourceBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    source_type: str
    base_url: Optional[str] = None
    is_enabled: bool = True


class JobSourceRead(JobSourceBase):
    id: str
    last_scraped_at: Optional[datetime] = None


# Job Listing Schemas
class JobListingBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str
    company_name: str
    location: Optional[str] = None
    is_remote: bool = False
    job_type: str = "full-time"
    url: str
    salary_range: Optional[str] = None


class JobListingRead(JobListingBase):
    id: str
    external_id: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    match_score: Optional[float] = None
    match_reasons: Optional[List[str]] = None
    posted_at: Optional[datetime] = None
    status: str = "discovered"
    created_at: Optional[datetime] = None


# Application Batch Schemas
class ApplicationBatchBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    batch_name: str
    total_count: int = 0


class ApplicationBatchRead(ApplicationBatchBase):
    id: str
    status: str = "pending"
    successful_count: int = 0
    failed_count: int = 0
    created_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None


# Application Schemas
class ApplicationBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status: str = "draft"
    notes: Optional[str] = None
    submission_method: str = "manual"


class ApplicationRead(ApplicationBase):
    id: str
    job_listing_id: str
    match_score: Optional[float] = None
    applied_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    job_title: Optional[str] = None
    company_name: Optional[str] = None


class ApplicationCreate(BaseModel):
    job_listing_id: str
    notes: Optional[str] = None


# Generated Resume Schemas
class GeneratedResumeBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str
    tailored_text: str
    customizations: Optional[Dict[str, Any]] = None


class GeneratedResumeRead(GeneratedResumeBase):
    id: str
    application_id: str
    master_resume_id: str
    file_path: Optional[str] = None
    created_at: Optional[datetime] = None


# Cover Letter Schemas
class CoverLetterBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str
    content: str


class CoverLetterRead(CoverLetterBase):
    id: str
    application_id: str
    file_path: Optional[str] = None
    created_at: Optional[datetime] = None


# Email Message Schemas
class EmailMessageBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    direction: str = "outbound"
    subject: str
    body: str
    recipient_email: Optional[str] = None
    status: str = "draft"


class EmailMessageRead(EmailMessageBase):
    id: str
    application_id: Optional[str] = None
    hr_contact_id: Optional[str] = None
    sender_email: str
    sent_at: Optional[datetime] = None


# Follow-up Schemas
class FollowUpBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    scheduled_for: datetime
    reminder_notes: Optional[str] = None


class FollowUpRead(FollowUpBase):
    id: str
    application_id: str
    email_message_id: Optional[str] = None
    status: str = "pending"
    executed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None


# Activity Log Schemas
class ActivityLogBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    action: str
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class ActivityLogRead(ActivityLogBase):
    timestamp: datetime
