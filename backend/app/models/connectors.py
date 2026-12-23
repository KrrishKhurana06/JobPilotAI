"""Database model extensions for Job Discovery Engine"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text, JSON
from sqlalchemy.orm import relationship

from ..database import Base


def generate_uuid() -> str:
    """Generate string UUID4"""
    return str(uuid.uuid4())


def utc_now() -> datetime:
    """Current UTC datetime"""
    return datetime.now(timezone.utc)


# We extend the existing JobSource model with additional columns
# This migration will add columns to the existing table

# Extension table for job source configuration
class JobSourceConfig(Base):
    """Extended configuration for job sources"""
    __tablename__ = "job_source_configs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    job_source_id = Column(String(36), ForeignKey("job_sources.id"), nullable=False, unique=True)

    # API credentials (encrypted at rest)
    api_key_hash = Column(String(255), nullable=True)
    api_secret_hash = Column(String(255), nullable=True)
    app_id = Column(String(100), nullable=True)

    # Rate limiting
    rate_limit = Column(Integer, default=60)  # requests per minute
    last_request_at = Column(DateTime(timezone=True), nullable=True)

    # Scheduling
    schedule = Column(String(100), nullable=True)  # cron expression
    last_scraped_at = Column(DateTime(timezone=True), nullable=True)

    # Health tracking
    is_healthy = Column(Boolean, default=True)
    health_check_message = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    job_source = relationship("JobSource", backref="config")


# Content hash tracking for deduplication
class JobContentHash(Base):
    """Track content hashes for deduplication"""
    __tablename__ = "job_content_hashes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    content_hash = Column(String(32), nullable=False, unique=True, index=True)  # MD5 hash
    job_listing_id = Column(String(36), ForeignKey("job_listings.id"), nullable=False)
    source_name = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    __table_args__ = (
        Index("ix_job_content_hashes_hash", "content_hash"),
        Index("ix_job_content_hashes_created", "created_at"),
    )


# Source configuration for connectors
class ConnectorConfig(Base):
    """Connector-specific configuration"""
    __tablename__ = "connector_configs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    source_name = Column(String(100), nullable=False, unique=True)
    config = Column(JSON, nullable=False)  # JSON config for each connector
    is_enabled = Column(Boolean, default=True)
    last_sync_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

