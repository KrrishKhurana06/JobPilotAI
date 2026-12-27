"""User-specific job alerts and search preferences"""

import uuid
from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import (
    Boolean, Column, DateTime, Integer, String, Text, JSON, ForeignKey, Index
)
from sqlalchemy.orm import relationship

from ..database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SavedSearch(Base):
    """Saved search queries for job alerts"""
    __tablename__ = "saved_searches"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_profile_id = Column(String(36), ForeignKey("user_profiles.id"), nullable=False, index=True)
    
    # Search criteria
    name = Column(String(255), nullable=False)  # "Python Developer Jobs"
    query = Column(String(500), nullable=True)  # Search query string
    keywords = Column(JSON, default=list)  # List of keywords
    companies = Column(JSON, default=list)  # Company names to track
    locations = Column(JSON, default=list)  # Location preferences
    
    # Filtering options
    job_types = Column(JSON, default=list)  # full-time, internship, contract, freelance
    employment_types = Column(JSON, default=list)
    experience_levels = Column(JSON, default=list)  # entry, mid, senior
    remote_only = Column(Boolean, default=False)
    work_arrangement = Column(String(50), nullable=True)  # remote, hybrid, onsite
    salary_min = Column(Integer, nullable=True)
    salary_currency = Column(String(10), default="USD")
    skills_required = Column(JSON, default=list)  # Skills to match
    skills_preferred = Column(JSON, default=list)
    
    # Scheduling
    schedule = Column(String(100), nullable=True)  # Cron expression for when to check
    
    # Status
    is_active = Column(Boolean, default=True)
    alert_enabled = Column(Boolean, default=True)  # Whether to send notifications
    notification_channels = Column(JSON, default=['email'])  # email, push, slack
    
    # Metadata
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    last_notification_sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    
    # Relationships
    user_profile = relationship("UserProfile", backref="saved_searches")


class JobAlert(Base):
    """Job alert history - notifications about new matching jobs"""
    __tablename__ = "job_alerts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_profile_id = Column(String(36), ForeignKey("user_profiles.id"), nullable=False, index=True)
    saved_search_id = Column(String(36), ForeignKey("saved_searches.id"), nullable=True)
    job_listing_id = Column(String(36), ForeignKey("job_listings.id"), nullable=True)
    
    # Alert details
    alert_type = Column(String(50), nullable=False)  # new_match, duplicate_update, expiring_soon
    match_score = Column(Integer, nullable=True)  # 0-100 match percentage
    
    # Notification tracking
    was_notified = Column(Boolean, default=False)
    notification_channel = Column(String(50), nullable=True)  # email, push, slack
    notification_sent_at = Column(DateTime(timezone=True), nullable=True)
    
    # Reasons for alert
    alert_reasons = Column(JSON, default=list)  # List of strings explaining why matched
    
    # Status
    is_read = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), default=utc_now)
    
    # Relationships
    user_profile = relationship("UserProfile", backref="job_alerts")
    saved_search = relationship("SavedSearch", backref="alerts")
    job_listing = relationship("JobListing", backref="alerts")


class ProviderSyncLog(Base):
    """Log of provider synchronization activities"""
    __tablename__ = "provider_sync_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    provider_name = Column(String(100), nullable=False, index=True)
    user_profile_id = Column(String(36), ForeignKey("user_profiles.id"), nullable=True)
    
    # Sync details
    sync_type = Column(String(50), nullable=False)  # scheduled, manual, incremental
    started_at = Column(DateTime(timezone=True), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    
    # Results
    jobs_fetched = Column(Integer, default=0)
    jobs_added = Column(Integer, default=0)
    jobs_updated = Column(Integer, default=0)
    jobs_skipped = Column(Integer, default=0)
    errors_count = Column(Integer, default=0)
    
    # Error details
    errors = Column(JSON, default=list)  # List of error messages
    
    # Status
    status = Column(String(50), default="pending")  # pending, in_progress, completed, failed
    
    created_at = Column(DateTime(timezone=True), default=utc_now)
    
    # Relationships
    user_profile = relationship("UserProfile", backref="sync_logs")


# Indexes for performance
Index("ix_saved_searches_user_active", SavedSearch.user_profile_id, SavedSearch.is_active)
Index("ix_job_alerts_user_read", JobAlert.user_profile_id, JobAlert.is_read)
Index("ix_provider_sync_logs_provider_time", ProviderSyncLog.provider_name, ProviderSyncLog.started_at)