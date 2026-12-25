"""Database models for the Autonomous Job Application Automation Engine (Mission 06)."""

import uuid
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from enum import Enum
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, JSON,
    ForeignKey, Enum as SQLEnum, Index, Table
)
from sqlalchemy.orm import relationship

from ..database import Base


class ApplicationStatus(Enum):
    """Extended application status workflow."""
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    READY_FOR_APPROVAL = "ready_for_approval"
    APPROVED = "approved"
    PREPARING = "preparing"
    SUBMITTING = "submitting"
    SUBMITTED = "submitted"
    SUBMISSION_CONFIRMED = "submission_confirmed"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    TECHNICAL_INTERVIEW = "technical_interview"
    HR_INTERVIEW = "hr_interview"
    OFFER = "offer"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class AutomationStatus(Enum):
    """Automation task status."""
    PENDING = "pending"
    PREPARING = "preparing"
    READY_FOR_APPROVAL = "ready_for_approval"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class AutomationAction(Enum):
    """Types of automation actions."""
    DISCOVER_JOBS = "discover_jobs"
    SELECT_JOBS = "select_jobs"
    TAILOR_RESUME = "tailor_resume"
    GENERATE_COVER_LETTER = "generate_cover_letter"
    PREPARE_FORM = "prepare_form"
    SUBMIT_APPLICATION = "submit_application"
    FETCH_EMAILS = "fetch_emails"
    PROCESS_RESPONSES = "process_responses"


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# Association table for batch job selection
batch_job_selection = Table(
    "batch_job_selection",
    Base.metadata,
    Column("batch_id", String(36), ForeignKey("automation_batches.id"), primary_key=True),
    Column("job_id", String(36), ForeignKey("job_listings.id"), primary_key=True),
    Column("is_eligible", Boolean, default=True),
    Column("created_at", DateTime(timezone=True), default=utc_now),
)


class AutomationBatch(Base):
    """Batch job selection for automated applications."""
    __tablename__ = "automation_batches"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(50), default=ApplicationStatus.DRAFT.value, index=True)
    created_by = Column(String(36), ForeignKey("user_profiles.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Batch configuration
    job_ids = Column(JSON, default=list)  # Selected job IDs
    resume_id = Column(String(36), ForeignKey("master_resumes.id"), nullable=True)
    cover_letter_template = Column(String(100), nullable=True)

    # Relationships
    created_by_user = relationship("UserProfile", backref="created_batches")
    jobs = relationship("JobListing", secondary=batch_job_selection, backref="batches")


class AutomationTask(Base):
    """Individual automation task in the queue."""
    __tablename__ = "automation_tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    batch_id = Column(String(36), ForeignKey("automation_batches.id"), nullable=True)
    application_id = Column(String(36), ForeignKey("applications.id"), nullable=True)

    action = Column(String(50), nullable=False)  # discover_jobs, tailor_resume, etc.
    status = Column(String(50), default=AutomationStatus.PENDING.value, index=True)
    priority = Column(Integer, default=0)

    # Input data
    input_data = Column(JSON, nullable=True)

    # Job/resume references
    job_id = Column(String(36), ForeignKey("job_listings.id"), nullable=True)
    resume_id = Column(String(36), ForeignKey("master_resumes.id"), nullable=True)

    # Form automation data
    form_data = Column(JSON, nullable=True)
    form_url = Column(String(1000), nullable=True)
    form_fields = Column(JSON, nullable=True)

    # Output data
    output_data = Column(JSON, nullable=True)
    result_message = Column(Text, nullable=True)

    # Error tracking
    error_message = Column(Text, nullable=True)
    error_details = Column(JSON, nullable=True)

    # Timing
    attempt_count = Column(Integer, default=0)
    max_attempts = Column(Integer, default=3)
    retry_delay_seconds = Column(Integer, default=60)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    scheduled_at = Column(DateTime(timezone=True), default=utc_now)

    # User approval
    requires_approval = Column(Boolean, default=True)
    approved_by = Column(String(36), ForeignKey("user_profiles.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationships
    batch = relationship("AutomationBatch", backref="tasks")
    job = relationship("JobListing", backref="automation_tasks_job", foreign_keys=[job_id])
    resume = relationship("MasterResume", backref="automation_tasks_resume", foreign_keys=[resume_id])
    application = relationship("Application", backref="automation_tasks")
    approved_by_user = relationship("UserProfile", backref="approved_tasks", foreign_keys=[approved_by])


class AutomationQueue(Base):
    """Queue for managing automation tasks."""
    __tablename__ = "automation_queue"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    task_id = Column(String(36), ForeignKey("automation_tasks.id"), nullable=False, unique=True, index=True)
    queue_position = Column(Integer, nullable=False)
    queued_at = Column(DateTime(timezone=True), default=utc_now)
    run_after = Column(DateTime(timezone=True), nullable=True)

    # Task reference (denormalized for fast querying)
    task = relationship("AutomationTask", backref="queue_entry")


class ApplicationAutomation(Base):
    """Application automation session tracking."""
    __tablename__ = "application_automations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    application_id = Column(String(36), ForeignKey("applications.id"), nullable=False)
    task_id = Column(String(36), ForeignKey("automation_tasks.id"), nullable=True)

    # Automation state
    current_step = Column(String(100), nullable=True)
    step_data = Column(JSON, nullable=True)
    automation_log = Column(JSON, nullable=True)

    # Form state
    form_filled = Column(Boolean, default=False)
    form_validation_errors = Column(JSON, nullable=True)
    file_upload_status = Column(JSON, nullable=True)

    # Submission status
    submission_attempted = Column(Boolean, default=False)
    submission_confirmed = Column(Boolean, default=False)
    submission_error = Column(Text, nullable=True)

    # Browser automation
    browser_session_id = Column(String(255), nullable=True)
    page_url = Column(String(1000), nullable=True)
    page_title = Column(String(500), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    application = relationship("Application", backref="automations")
    task = relationship("AutomationTask", backref="automation")


class OAuthProvider(Enum):
    """Supported OAuth providers for email integration."""
    GMAIL = "gmail"
    OUTLOOK = "outlook"


class EmailIntegration(Base):
    """Email integration configuration and tokens."""
    __tablename__ = "email_integrations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_profile_id = Column(String(36), ForeignKey("user_profiles.id"), nullable=False)
    provider = Column(String(50), nullable=False)  # gmail, outlook
    is_active = Column(Boolean, default=False)

    # OAuth tokens (encrypted in production)
    access_token = Column(Text, nullable=True)
    refresh_token = Column(Text, nullable=True)
    token_expires_at = Column(DateTime(timezone=True), nullable=True)

    # Email settings
    email_address = Column(String(255), nullable=True)
    folder_labels = Column(JSON, nullable=True)  # Map to apply labels

    # Integration state
    last_sync_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Unique constraint
    __table_args__ = (
        Index("idx_email_unique", "user_profile_id", "provider", unique=True),
    )

    # Relationships
    user_profile = relationship("UserProfile", backref="email_integrations")


class EmailMessageCache(Base):
    """Cached email messages for quick access."""
    __tablename__ = "email_message_cache"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_profile_id = Column(String(36), ForeignKey("user_profiles.id"), nullable=False)
    message_id = Column(String(255), nullable=False, index=True)
    thread_id = Column(String(255), nullable=True)
    provider = Column(String(50), nullable=False)

    # Message data
    from_address = Column(String(255), nullable=True)
    to_addresses = Column(JSON, nullable=True)
    subject = Column(String(500), nullable=True)
    body_plain = Column(Text, nullable=True)
    body_html = Column(Text, nullable=True)

    # Classification
    classification = Column(String(50), nullable=True)  # interview_invite, rejection, offer, etc.
    is_read = Column(Boolean, default=False)
    received_at = Column(DateTime(timezone=True), nullable=True)

    # Processing state
    processed = Column(Boolean, default=False)
    processing_result = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)

    __table_args__ = (
        Index("idx_email_user_time", "user_profile_id", "received_at"),
    )

    # Relationships
    user_profile = relationship("UserProfile", backref="email_cache")


class AutomationLog(Base):
    """Detailed log of automation activities."""
    __tablename__ = "automation_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    task_id = Column(String(36), ForeignKey("automation_tasks.id"), nullable=True)
    batch_id = Column(String(36), ForeignKey("automation_batches.id"), nullable=True)

    action = Column(String(100), nullable=False)
    level = Column(String(20), default="info")  # debug, info, warning, error
    message = Column(Text, nullable=False)

    # Context data
    context = Column(JSON, nullable=True)
    actor = Column(String(36), nullable=True)  # user_id or system

    occurred_at = Column(DateTime(timezone=True), default=utc_now)

    # Relationships
    task = relationship("AutomationTask", backref="logs")
    batch = relationship("AutomationBatch", backref="logs")


class FormTemplate(Base):
    """Template for form field mapping."""
    __tablename__ = "form_templates"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    domain_pattern = Column(String(500), nullable=False)  # Regex pattern for domain matching

    # Field mappings
    field_mappings = Column(JSON, nullable=False)  # {page_field: {target_field, data_source}}

    # Metadata
    is_public = Column(Boolean, default=False)
    created_by = Column(String(36), ForeignKey("user_profiles.id"), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationships
    created_by_user = relationship("UserProfile")