"""Pydantic Schemas for Job Alerts and Saved Searches"""

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field


class SavedSearchBase(BaseModel):
    """Base schema for saved search"""
    name: str = Field(..., max_length=255)
    query: Optional[str] = Field(None, max_length=500)
    keywords: Optional[List[str]] = Field(default_factory=list)
    companies: Optional[List[str]] = Field(default_factory=list)
    locations: Optional[List[str]] = Field(default_factory=list)
    job_types: Optional[List[str]] = Field(default_factory=list)
    employment_types: Optional[List[str]] = Field(default_factory=list)
    remote_only: bool = False
    work_arrangement: Optional[str] = None
    salary_min: Optional[int] = None
    salary_currency: str = "USD"
    skills_required: Optional[List[str]] = Field(default_factory=list)
    skills_preferred: Optional[List[str]] = Field(default_factory=list)
    schedule: Optional[str] = None  # Cron expression
    alert_enabled: bool = True
    notification_channels: Optional[List[str]] = Field(default_factory=lambda: ['email'])


class SavedSearchCreate(SavedSearchBase):
    """Schema for creating a saved search"""
    pass


class SavedSearchUpdate(BaseModel):
    """Schema for updating a saved search"""
    model_config = ConfigDict(from_attributes=True)
    
    name: Optional[str] = None
    query: Optional[str] = None
    keywords: Optional[List[str]] = None
    companies: Optional[List[str]] = None
    locations: Optional[List[str]] = None
    job_types: Optional[List[str]] = None
    employment_types: Optional[List[str]] = None
    remote_only: Optional[bool] = None
    work_arrangement: Optional[str] = None
    salary_min: Optional[int] = None
    salary_currency: Optional[str] = None
    skills_required: Optional[List[str]] = None
    skills_preferred: Optional[List[str]] = None
    schedule: Optional[str] = None
    is_active: Optional[bool] = None
    alert_enabled: Optional[bool] = None
    notification_channels: Optional[List[str]] = None


class SavedSearchRead(SavedSearchBase):
    """Schema for reading a saved search"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    user_profile_id: str
    is_active: bool
    last_run_at: Optional[datetime] = None
    last_notification_sent_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class JobAlertBase(BaseModel):
    """Base schema for job alert"""
    job_listing_id: str
    match_score: Optional[int] = None
    alert_reasons: Optional[List[str]] = Field(default_factory=list)


class JobAlertRead(BaseModel):
    """Schema for reading a job alert"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    user_profile_id: str
    saved_search_id: Optional[str] = None
    job_listing_id: Optional[str] = None
    alert_type: str
    match_score: Optional[int] = None
    was_notified: bool
    notification_channel: Optional[str] = None
    notification_sent_at: Optional[datetime] = None
    alert_reasons: List[str]
    is_read: bool
    created_at: Optional[datetime] = None


class ProviderSyncLogCreate(BaseModel):
    """Schema for creating a sync log entry"""
    provider_name: str
    sync_type: str = Field(..., pattern="^scheduled$|^manual$|^incremental$")
    started_at: Optional[datetime] = None


class ProviderSyncLogRead(BaseModel):
    """Schema for reading a sync log"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    provider_name: str
    user_profile_id: Optional[str] = None
    sync_type: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    jobs_fetched: int = 0
    jobs_added: int = 0
    jobs_updated: int = 0
    jobs_skipped: int = 0
    errors_count: int = 0
    errors: Optional[List[str]] = Field(default_factory=list)
    status: str


class JobAlertResponse(BaseModel):
    """Schema for job alert response with job details"""
    model_config = ConfigDict(from_attributes=True)
    
    alert: JobAlertRead
    job: Optional[dict] = None  # Include job details if job_listing_id is set