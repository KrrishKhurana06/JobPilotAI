"""Pydantic Schemas for Job Discovery Connectors"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class JobSourceConfigBase(BaseModel):
    """Base schema for job source configuration"""
    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., description="Human-readable source name")
    source_type: str = Field(..., description="api, scraper, or rss")
    base_url: Optional[str] = Field(None, description="Base URL for the source")
    is_enabled: bool = True
    api_key: Optional[str] = Field(None, description="API key for authentication")
    api_secret: Optional[str] = Field(None, description="API secret if required")
    app_id: Optional[str] = Field(None, description="App ID for Adzuna-style APIs")
    rate_limit: int = Field(default=60, description="Requests per minute")
    schedule: Optional[str] = Field(None, description="Cron expression for sync schedule")


class JobSourceConfigCreate(JobSourceConfigBase):
    """Schema for creating a job source configuration"""
    pass


class JobSourceConfigRead(JobSourceConfigBase):
    """Schema for reading job source configuration"""
    id: str
    last_scraped_at: Optional[datetime] = None
    created_at: Optional[datetime] = None


class JobSourceConfigUpdate(BaseModel):
    """Schema for updating job source configuration"""
    model_config = ConfigDict(from_attributes=True)

    name: Optional[str] = None
    source_type: Optional[str] = None
    base_url: Optional[str] = None
    is_enabled: Optional[bool] = None
    api_key: Optional[str] = None
    rate_limit: Optional[int] = None
    schedule: Optional[str] = None


class JobSourceHealth(BaseModel):
    """Health status of a job source"""
    source_id: str
    source_name: str
    is_healthy: bool
    last_checked: Optional[datetime] = None
    last_scraped_at: Optional[datetime] = None
    error_message: Optional[str] = None
    jobs_discovered: int = 0


# Normalized job listing schema
class JobListingNormalized(BaseModel):
    """Normalized job listing from any source"""
    source_name: str
    external_id: Optional[str] = None
    title: str
    company_name: str
    location: Optional[str] = None
    country: Optional[str] = None
    is_remote: bool = False
    work_arrangement: Optional[str] = None  # remote, hybrid, onsite
    job_type: Optional[str] = None  # full-time, internship, contract, freelance
    employment_type: Optional[str] = None
    experience_level: Optional[str] = None
    description: str
    requirements: Optional[str] = None
    skills_required: List[str] = Field(default_factory=list)
    skills_preferred: List[str] = Field(default_factory=list)
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: str = "INR"
    url: str
    posted_at: Optional[datetime] = None
    application_url: Optional[str] = None
    source_metadata: Dict[str, Any] = Field(default_factory=dict)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion"""
        return self.model_dump(exclude_none=True)


class JobSearchRequest(BaseModel):
    """Request schema for job search"""
    query: Optional[str] = None
    location: Optional[str] = None
    country: Optional[str] = None
    remote_only: bool = False
    work_arrangement: Optional[str] = None
    job_type: Optional[str] = None
    employment_type: Optional[str] = None
    experience_level: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    skills: List[str] = Field(default_factory=list)
    company: Optional[str] = None
    title: Optional[str] = None
    limit: int = Field(default=20, le=100)
    offset: int = Field(default=0, ge=0)


class JobSyncRequest(BaseModel):
    """Request schema for triggering job sync"""
    source_id: Optional[str] = None  # If None, sync all enabled sources
    force: bool = False
    max_jobs: Optional[int] = None


class JobSourceStatus(BaseModel):
    """Response schema for job source status"""
    id: str
    name: str
    source_type: str
    is_enabled: bool
    is_healthy: bool
    last_scraped_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

