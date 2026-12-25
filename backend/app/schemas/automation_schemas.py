"""Pydantic schemas for the Autonomous Job Application Automation Engine (Mission 06)."""

from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field, validator
from enum import Enum


# --- Automation Action and Status Enums ---

class AutomationAction(str, Enum):
    """Types of automation actions."""
    DISCOVER_JOBS = "discover_jobs"
    SELECT_JOBS = "select_jobs"
    TAILOR_RESUME = "tailor_resume"
    GENERATE_COVER_LETTER = "generate_cover_letter"
    PREPARE_FORM = "prepare_form"
    SUBMIT_APPLICATION = "submit_application"
    FETCH_EMAILS = "fetch_emails"
    PROCESS_RESPONSES = "process_responses"


class AutomationStatus(str, Enum):
    """Task execution status."""
    PENDING = "pending"
    PREPARING = "preparing"
    READY_FOR_APPROVAL = "ready_for_approval"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class Priority(str, Enum):
    """Task priority levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# --- Task Creation Schemas ---

class TaskCreate(BaseModel):
    """Schema for creating an automation task."""
    action: AutomationAction
    job_id: str
    resume_id: Optional[str] = None
    batch_id: Optional[str] = None
    priority: Priority = Priority.MEDIUM
    requires_approval: bool = True
    scheduled_at: Optional[datetime] = None
    
    @validator("job_id")
    def validate_job_id(cls, v):
        if not v or len(v) < 1:
            raise ValueError("job_id must be a non-empty string")
        return v


# --- Task Update Schemas ---

class TaskStatusUpdate(BaseModel):
    """Schema for updating task status."""
    status: AutomationStatus
    error_message: Optional[str] = None
    output_data: Optional[Dict[str, Any]] = None


class TaskApprove(BaseModel):
    """Schema for task approval."""
    approved_by: str
    notes: Optional[str] = None


class TaskCancel(BaseModel):
    """Schema for task cancellation."""
    cancelled_by: str
    reason: Optional[str] = None


# --- Task Query Schemas ---

class TaskFilter(BaseModel):
    """Schema for filtering tasks."""
    status: Optional[AutomationStatus] = None
    action: Optional[AutomationAction] = None
    batch_id: Optional[str] = None
    skip: int = 0
    limit: int = 100


# --- API Response Schemas ---

class TaskResponse(BaseModel):
    """Schema for task response."""
    id: str
    action: AutomationAction
    status: AutomationStatus
    priority: Priority
    job_id: str
    resume_id: Optional[str]
    batch_id: Optional[str]
    requires_approval: bool
    input_data: Dict[str, Any]
    output_data: Optional[Dict[str, Any]]
    error_message: Optional[str]
    attempt_count: int
    max_attempts: int
    retry_delay_seconds: int
    scheduled_at: datetime
    created_at: datetime
    updated_at: datetime
    approved_by: Optional[str]
    approved_at: Optional[datetime]
    cancelled_by: Optional[str]
    cancelled_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    """Schema for task list response."""
    tasks: List[TaskResponse]
    total: int
    skip: int
    limit: int


class TaskStatsResponse(BaseModel):
    """Schema for task statistics."""
    total_tasks: int
    by_status: Dict[str, int]
    by_action: Dict[str, int]
    pending: int
    completed: int
    failed: int


class SubmissionRequest(BaseModel):
    """Schema for application submission request."""
    task_id: str
    approve: bool = True


# --- API Endpoint Schemas ---

class StartAutomation(BaseModel):
    """Schema for starting automation."""
    action: AutomationAction
    job_ids: List[str]
    resume_id: Optional[str] = None
    priority: Priority = Priority.MEDIUM


class PauseAutomation(BaseModel):
    """Schema for pausing automation."""
    task_id: str
    reason: Optional[str] = None


class ResumeAutomation(BaseModel):
    """Schema for resuming automation."""
    task_id: str


class CancelAutomation(BaseModel):
    """Schema for cancelling automation."""
    task_id: str
    reason: Optional[str] = None


class ExecutionHistory(BaseModel):
    """Schema for execution history entry."""
    id: str
    task_id: str
    action: AutomationAction
    status: AutomationStatus
    executed_at: datetime
    output_data: Optional[Dict[str, Any]]
    error_message: Optional[str]


class AutomationStats(BaseModel):
    """Schema for automation statistics."""
    total_tasks: int
    pending: int
    completed: int
    failed: int
    rate_limited: int
    by_status: Dict[str, int]
    by_action: Dict[str, int]


# --- Authentication Schemas (placeholder - uses existing auth) ---

class TokenData(BaseModel):
    """Schema for token data (placeholder - uses existing OAuth2)."""
    user_id: str
    scopes: List[str] = []


class UserRead(BaseModel):
    """Schema for user read (placeholder - references existing User model)."""
    id: str
    email: str
    full_name: Optional[str] = None
    is_active: bool = True


# --- Form Template Schemas ---

class FormTemplateCreate(BaseModel):
    """Schema for creating a form template."""
    name: str
    domain_pattern: str
    field_mappings: Dict[str, Any]
    is_public: bool = False


class FormTemplateResponse(BaseModel):
    """Schema for form template response."""
    id: str
    name: str
    domain_pattern: str
    field_mappings: Dict[str, Any]
    is_public: bool
    created_at: datetime
    updated_at: datetime


class FormFieldMapping(BaseModel):
    """Schema for form field mapping."""
    page_field: str
    target_field: str
    data_source: str  # "resume", "manual", "calculated"
    required: bool = True