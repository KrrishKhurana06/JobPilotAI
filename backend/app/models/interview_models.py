"""Interview Intelligence - Mission 08 Backend Models.

SQLAlchemy models for interview session management, question generation,
answer evaluation, and analytics.
"""
from uuid import uuid4
from datetime import datetime, timezone
import sqlalchemy as sa
from sqlalchemy.orm import relationship

from ..models.base import Base


class InterviewSession(Base):
    """Interview preparation session."""
    __tablename__ = "interview_session"
    
    id = sa.Column(sa.String(36), primary_key=True, default=lambda: str(uuid4()))
    user_profile_id = sa.Column(
        sa.String(36), 
        sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), 
        nullable=False
    )
    title = sa.Column(sa.String(255), nullable=False)
    interview_type = sa.Column(
        sa.String(50), 
        nullable=False, 
        default="technical"
    )
    difficulty = sa.Column(
        sa.String(50), 
        nullable=False, 
        default="intermediate"
    )
    status = sa.Column(
        sa.String(50), 
        nullable=False, 
        default="pending"
    )
    question_count = sa.Column(
        sa.Integer, 
        nullable=False, 
        default=10
    )
    duration_minutes = sa.Column(
        sa.Integer, 
        nullable=False, 
        default=30
    )
    technical_focus = sa.Column(
        sa.Boolean, 
        nullable=False, 
        default=True
    )
    job_listing_id = sa.Column(
        sa.String(36), 
        sa.ForeignKey("job_listings.id", ondelete="SET NULL"),
        nullable=True
    )
    created_at = sa.Column(
        sa.DateTime(timezone=True), 
        default=datetime.now(timezone.utc)
    )
    updated_at = sa.Column(
        sa.DateTime(timezone=True), 
        default=datetime.now(timezone.utc),
        onupdate=datetime.now(timezone.utc)
    )
    started_at = sa.Column(sa.DateTime(timezone=True), nullable=True)
    completed_at = sa.Column(sa.DateTime(timezone=True), nullable=True)
    
    # Relationships
    user_profile = relationship("UserProfile", back_populates="interview_sessions")
    job_listing = relationship("JobListing", back_populates="interview_sessions")
    questions = relationship("InterviewQuestion", back_populates="session", cascade="all, delete-orphan")


class InterviewQuestion(Base):
    """Individual interview question."""
    __tablename__ = "interview_question"
    
    id = sa.Column(sa.String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id = sa.Column(
        sa.String(36), 
        sa.ForeignKey("interview_session.id", ondelete="CASCADE"), 
        nullable=False
    )
    question_text = sa.Column(sa.Text, nullable=False)
    category = sa.Column(
        sa.String(50), 
        nullable=False, 
        default="technical"
    )
    type = sa.Column(
        sa.String(50), 
        nullable=False, 
        default="technical"
    )
    difficulty = sa.Column(
        sa.String(50), 
        nullable=False, 
        default="intermediate"
    )
    order_index = sa.Column(sa.Integer, nullable=False)
    estimated_time_minutes = sa.Column(
        sa.Integer, 
        nullable=False, 
        default=5
    )
    is_duplicate = sa.Column(
        sa.Boolean, 
        nullable=False, 
        default=False
    )
    created_at = sa.Column(
        sa.DateTime(timezone=True), 
        default=datetime.now(timezone.utc)
    )
    
    # Relationships
    session = relationship("InterviewSession", back_populates="questions")
    answers = relationship("InterviewAnswer", back_populates="question", cascade="all, delete-orphan")


class InterviewAnswer(Base):
    """User's answer to an interview question."""
    __tablename__ = "interview_answer"
    
    id = sa.Column(sa.String(36), primary_key=True, default=lambda: str(uuid4()))
    question_id = sa.Column(
        sa.String(36), 
        sa.ForeignKey("interview_question.id", ondelete="CASCADE"), 
        nullable=False
    )
    user_profile_id = sa.Column(
        sa.String(36), 
        sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), 
        nullable=False
    )
    answer_text = sa.Column(sa.Text, nullable=False)
    answer_timestamp = sa.Column(
        sa.DateTime(timezone=True), 
        default=datetime.now(timezone.utc)
    )
    time_spent_seconds = sa.Column(
        sa.Integer, 
        nullable=False, 
        default=300
    )
    evaluation = relationship("InterviewEvaluation", back_populates="answer", uselist=False, cascade="all, delete-orphan")
    
    # Relationships
    question = relationship("InterviewQuestion", back_populates="answers")
    user_profile = relationship("UserProfile", back_populates="answers")


class InterviewEvaluation(Base):
    """Evaluation of an interview answer."""
    __tablename__ = "interview_evaluation"
    
    id = sa.Column(sa.String(36), primary_key=True, default=lambda: str(uuid4()))
    answer_id = sa.Column(
        sa.String(36), 
        sa.ForeignKey("interview_answer.id", ondelete="CASCADE"), 
        nullable=False
    )
    overall_score = sa.Column(sa.Float, nullable=False)
    technical_score = sa.Column(sa.Float, nullable=False)
    conceptual_score = sa.Column(sa.Float, nullable=False)
    relevance_score = sa.Column(sa.Float, nullable=False)
    completeness_score = sa.Column(sa.Float, nullable=False)
    clarity_score = sa.Column(sa.Float, nullable=False)
    problem_solving_score = sa.Column(sa.Float, nullable=False)
    communication_score = sa.Column(sa.Float, nullable=False)
    strengths = sa.Column(sa.Text, nullable=True)
    weaknesses = sa.Column(sa.Text, nullable=True)
    missing_concepts = sa.Column(sa.Text, nullable=True)
    suggested_improvement = sa.Column(sa.Text, nullable=True)
    example_improved_answer = sa.Column(sa.Text, nullable=True)
    evaluated_at = sa.Column(
        sa.DateTime(timezone=True), 
        default=datetime.now(timezone.utc)
    )
    
    # Relationships
    answer = relationship("InterviewAnswer", back_populates="evaluation")


class InterviewPreparationPlan(Base):
    """Personalized preparation plan based on interview performance."""
    __tablename__ = "interview_preparation_plan"
    
    id = sa.Column(sa.String(36), primary_key=True, default=lambda: str(uuid4()))
    user_profile_id = sa.Column(
        sa.String(36), 
        sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), 
        nullable=False
    )
    target_role = sa.Column(sa.String(255), nullable=True)
    weak_areas = sa.Column(sa.Text, nullable=True)
    priority_topics = sa.Column(sa.Text, nullable=True)
    practice_questions = sa.Column(sa.Text, nullable=True)
    suggested_projects = sa.Column(sa.Text, nullable=True)
    daily_goals = sa.Column(sa.Text, nullable=True)
    generated_at = sa.Column(
        sa.DateTime(timezone=True), 
        default=datetime.now(timezone.utc)
    )
    updated_at = sa.Column(
        sa.DateTime(timezone=True), 
        default=datetime.now(timezone.utc),
        onupdate=datetime.now(timezone.utc)
    )
    
    # Relationships
    user_profile = relationship("UserProfile", back_populates="preparation_plans")