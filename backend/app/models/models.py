"""SQLAlchemy Database Models for JobPilot AI"""

import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, String, Text, JSON, Table
)
from sqlalchemy.orm import relationship

from ..database import Base


def generate_uuid() -> str:
    """Generate string UUID4"""
    return str(uuid.uuid4())


def utc_now() -> datetime:
    """Current UTC datetime"""
    return datetime.now(timezone.utc)


class UserProfile(Base):
    """1. User Profile Entity"""
    __tablename__ = "user_profiles"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    phone = Column(String(50), nullable=True)
    location = Column(String(255), nullable=True)  # e.g., "Bangalore, India" or "Remote"
    headline = Column(String(255), nullable=True)  # e.g. "Full Stack Developer & AI Enthusiast"
    bio = Column(Text, nullable=True)
    linkedin_url = Column(String(500), nullable=True)
    github_url = Column(String(500), nullable=True)
    portfolio_url = Column(String(500), nullable=True)
    years_experience = Column(Float, default=0.0)
    skills = Column(JSON, default=list)  # List of string skills
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationships
    preferences = relationship("JobPreferences", back_populates="user_profile", uselist=False, cascade="all, delete-orphan")
    master_resumes = relationship("MasterResume", back_populates="user_profile", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="user_profile", cascade="all, delete-orphan")
    interview_sessions = relationship("InterviewSession", back_populates="user_profile", cascade="all, delete-orphan")
    answers = relationship("InterviewAnswer", back_populates="user_profile", cascade="all, delete-orphan")
    preparation_plans = relationship("InterviewPreparationPlan", back_populates="user_profile", cascade="all, delete-orphan")


class JobPreferences(Base):
    """2. Job Preferences Entity"""
    __tablename__ = "job_preferences"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_profile_id = Column(String(36), ForeignKey("user_profiles.id"), nullable=False, unique=True)
    target_roles = Column(JSON, default=list)  # e.g., ["Software Engineer", "Python Developer", "AI Engineer Intern"]
    desired_locations = Column(JSON, default=list)  # e.g., ["India", "Remote", "Bangalore"]
    job_types = Column(JSON, default=list)  # e.g., ["full-time", "internship", "freelance"]
    min_salary = Column(Integer, nullable=True)
    currency = Column(String(10), default="INR")
    remote_only = Column(Boolean, default=False)
    auto_apply_threshold = Column(Float, default=0.75)  # Match score threshold for auto recommendation
    excluded_companies = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationship
    user_profile = relationship("UserProfile", back_populates="preferences")


class MasterResume(Base):
    """3. Master Resumes Entity"""
    __tablename__ = "master_resumes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_profile_id = Column(String(36), ForeignKey("user_profiles.id"), nullable=False)
    title = Column(String(255), nullable=False)  # e.g. "Primary Software Developer Resume"
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(10), nullable=False)  # 'pdf' or 'docx'
    extracted_text = Column(Text, nullable=True)
    parsed_structured_data = Column(JSON, nullable=True)  # Parsed JSON breakdown (experience, education, projects)
    is_active = Column(Boolean, default=True)
    is_master = Column(Boolean, default=False)
    version = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationships
    user_profile = relationship("UserProfile", back_populates="master_resumes")
    generated_resumes = relationship("GeneratedResume", back_populates="master_resume")
    versions = relationship("ResumeVersion", back_populates="master_resume", cascade="all, delete-orphan")


class JobSource(Base):
    """5. Job Sources Entity"""
    __tablename__ = "job_sources"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False, unique=True)  # e.g. "LinkedIn", "Indeed", "Wellfound", "Custom RSS"
    source_type = Column(String(50), nullable=False)  # "api", "scraper", "rss"
    base_url = Column(String(500), nullable=True)
    is_enabled = Column(Boolean, default=True)
    last_scraped_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    # Relationship
    job_listings = relationship("JobListing", back_populates="job_source")


class JobListing(Base):
    """4. Job Listings Entity"""
    __tablename__ = "job_listings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    job_source_id = Column(String(36), ForeignKey("job_sources.id"), nullable=True)
    external_id = Column(String(255), nullable=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    company_name = Column(String(255), nullable=False, index=True)
    location = Column(String(255), nullable=True)
    country = Column(String(10), nullable=True)  # Country code (e.g., "US", "IN", "DE")
    is_remote = Column(Boolean, default=False)
    job_type = Column(String(50), default="full-time")  # full-time, internship, freelance, contract
    description = Column(Text, nullable=False)
    requirements = Column(Text, nullable=True)
    url = Column(String(1000), nullable=False)
    salary_range = Column(String(100), nullable=True)
    posted_at = Column(DateTime(timezone=True), nullable=True)
    match_score = Column(Float, nullable=True)  # Calculated similarity score vs master profile (0.0 to 1.0)
    match_reasons = Column(JSON, nullable=True)
    status = Column(String(50), default="discovered")  # discovered, saved, blacklisted, active
    created_at = Column(DateTime(timezone=True), default=utc_now)
    source_name = Column(String(100), nullable=True)  # Source that discovered this job
    source_metadata = Column(JSON, nullable=True)  # Raw source metadata
    content_hash = Column(String(255), nullable=True, index=True)  # MD5 hash for dedup
    skills_required = Column(JSON, nullable=True)  # Required skills list
    skills_preferred = Column(JSON, nullable=True)  # Preferred skills list
    salary_min = Column(Integer, nullable=True)  # Minimum salary
    salary_max = Column(Integer, nullable=True)  # Maximum salary
    salary_currency = Column(String(10), nullable=True)  # Salary currency code
    employment_type = Column(String(50), nullable=True)  # full-time, internship, contract, freelance
    experience_level = Column(String(50), nullable=True)  # entry, mid, senior, etc.
    work_arrangement = Column(String(50), nullable=True)  # remote, hybrid, onsite
    discovered_date = Column(DateTime(timezone=True), default=utc_now)  # When discovered

    # Relationships
    job_source = relationship("JobSource", back_populates="job_listings")
    applications = relationship("Application", back_populates="job_listing", cascade="all, delete-orphan")
    hr_contacts = relationship("HRContact", back_populates="job_listing", cascade="all, delete-orphan")
    interview_sessions = relationship("InterviewSession", back_populates="job_listing", cascade="all, delete-orphan")
    resume_versions = relationship("ResumeVersion", back_populates="job", cascade="all, delete-orphan")


class HRContact(Base):
    """6. HR Contacts Entity"""
    __tablename__ = "hr_contacts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    job_listing_id = Column(String(36), ForeignKey("job_listings.id"), nullable=True)
    name = Column(String(255), nullable=False)
    role_title = Column(String(255), nullable=True)  # e.g. "Talent Acquisition Specialist"
    company_name = Column(String(255), nullable=False, index=True)
    email = Column(String(255), nullable=True, index=True)
    linkedin_url = Column(String(500), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationships
    job_listing = relationship("JobListing", back_populates="hr_contacts")
    email_messages = relationship("EmailMessage", back_populates="hr_contact")


class ApplicationBatch(Base):
    """8. Application Batches Entity"""
    __tablename__ = "application_batches"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    batch_name = Column(String(255), nullable=False)
    status = Column(String(50), default="pending")  # pending, approved, processing, completed, cancelled
    total_count = Column(Integer, default=0)
    successful_count = Column(Integer, default=0)
    failed_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    approved_at = Column(DateTime(timezone=True), nullable=True)

    # Relationship
    applications = relationship("Application", back_populates="batch")


class Application(Base):
    """7. Applications Entity"""
    __tablename__ = "applications"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_profile_id = Column(String(36), ForeignKey("user_profiles.id"), nullable=False)
    job_listing_id = Column(String(36), ForeignKey("job_listings.id"), nullable=False)
    batch_id = Column(String(36), ForeignKey("application_batches.id"), nullable=True)

    # Status tracking: draft, pending_review, approved, submitting, submitted, interview, offer, rejected, withdrawn
    status = Column(String(50), default="draft", index=True)
    match_score = Column(Float, nullable=True)

    applied_at = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)
    submission_method = Column(String(50), default="manual")  # manual, integration, email
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationships
    user_profile = relationship("UserProfile", back_populates="applications")
    job_listing = relationship("JobListing", back_populates="applications")
    batch = relationship("ApplicationBatch", back_populates="applications")
    generated_resume = relationship("GeneratedResume", back_populates="application", uselist=False, cascade="all, delete-orphan")
    cover_letter = relationship("CoverLetter", back_populates="application", uselist=False, cascade="all, delete-orphan")
    email_messages = relationship("EmailMessage", back_populates="application", cascade="all, delete-orphan")
    follow_ups = relationship("FollowUp", back_populates="application", cascade="all, delete-orphan")


class GeneratedResume(Base):
    """9. Generated Resumes Entity"""
    __tablename__ = "generated_resumes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    master_resume_id = Column(String(36), ForeignKey("master_resumes.id"), nullable=False)
    application_id = Column(String(36), ForeignKey("applications.id"), nullable=False, unique=True)
    title = Column(String(255), nullable=False)
    tailored_text = Column(Text, nullable=False)
    file_path = Column(String(500), nullable=True)
    customizations = Column(JSON, nullable=True)  # Specific skill emphasis, tailored bullet points
    created_at = Column(DateTime(timezone=True), default=utc_now)

    # Relationships
    master_resume = relationship("MasterResume", back_populates="generated_resumes")
    application = relationship("Application", back_populates="generated_resume")


class CoverLetter(Base):
    """10. Cover Letters Entity"""
    __tablename__ = "cover_letters"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    application_id = Column(String(36), ForeignKey("applications.id"), nullable=False, unique=True)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    file_path = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationship
    application = relationship("Application", back_populates="cover_letter")


class EmailMessage(Base):
    """11. Email Messages Entity"""
    __tablename__ = "email_messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    application_id = Column(String(36), ForeignKey("applications.id"), nullable=True)
    hr_contact_id = Column(String(36), ForeignKey("hr_contacts.id"), nullable=True)
    direction = Column(String(20), default="outbound")  # inbound or outbound
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)
    sender_email = Column(String(255), nullable=False)
    recipient_email = Column(String(255), nullable=False)
    status = Column(String(50), default="draft")  # draft, queued, sent, failed, received
    sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    # Relationships
    application = relationship("Application", back_populates="email_messages")
    hr_contact = relationship("HRContact", back_populates="email_messages")
    follow_ups = relationship("FollowUp", back_populates="email_message")


class FollowUp(Base):
    """12. Follow-ups Entity"""
    __tablename__ = "follow_ups"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    application_id = Column(String(36), ForeignKey("applications.id"), nullable=False)
    email_message_id = Column(String(36), ForeignKey("email_messages.id"), nullable=True)
    scheduled_for = Column(DateTime(timezone=True), nullable=False)
    status = Column(String(50), default="pending")  # pending, executed, cancelled, skipped
    reminder_notes = Column(Text, nullable=True)
    read = Column(Boolean, default=False)
    executed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    # Relationships
    application = relationship("Application", back_populates="follow_ups")
    email_message = relationship("EmailMessage", back_populates="follow_ups")


class ActivityLog(Base):
    """13. Activity Logs Entity"""
    __tablename__ = "activity_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    action = Column(String(100), nullable=False, index=True)  # e.g., "resume_uploaded", "job_matched", "batch_approved"
    entity_type = Column(String(50), nullable=True)  # e.g., "application", "resume", "job"
    entity_id = Column(String(36), nullable=True)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime(timezone=True), default=utc_now, index=True)


class ResumeVersion(Base):
    """14. Resume Versions Entity - versioned resume management for optimization"""
    __tablename__ = "resume_versions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    master_resume_id = Column(String(36), ForeignKey("master_resumes.id"), nullable=False)
    job_id = Column(String(36), ForeignKey("job_listings.id"), nullable=True)  # Associated job for tailored versions
    name = Column(String(255), nullable=False)  # User-facing version name
    version_type = Column(String(50), nullable=False, default="manual")  # original, optimized, job_tailored, manual
    content = Column(JSON, nullable=False)  # Serialized resume content
    is_active = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationships
    master_resume = relationship("MasterResume", back_populates="versions")
    job = relationship("JobListing", back_populates="resume_versions")