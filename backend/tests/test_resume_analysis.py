"""Unit & integration tests for Resume Analysis, ATS Intelligence & Job Matching."""

import os
import sys
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from backend.app.services.resume_parser import parse_resume_structured
from backend.app.services.resume_analysis_service import ResumeAnalysisService
from backend.app.services.ats_analysis_service import ATSAnalysisService
from backend.app.services.resume_job_matching import ResumeJobMatchingService
from backend.app.models.models import JobListing, MasterResume, UserProfile
from backend.app.database import Base
from backend.tests.fixtures.resume_samples import JOHN_DOES_RESUME, JANE_SMITH_RESUME


@pytest.fixture
def parsed_john():
    res = parse_resume_structured(JOHN_DOES_RESUME)
    assert res.success and res.resume is not None
    data = res.resume.model_dump()
    data["raw_text"] = JOHN_DOES_RESUME
    return data


@pytest.fixture
def parsed_jane():
    res = parse_resume_structured(JANE_SMITH_RESUME)
    assert res.success and res.resume is not None
    data = res.resume.model_dump()
    data["raw_text"] = JANE_SMITH_RESUME
    return data


@pytest.fixture
def mock_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


# ---------------------------------------------------------------------------
# Resume Quality Analysis Tests
# ---------------------------------------------------------------------------

def test_resume_quality_analysis_john(parsed_john):
    """Test full quality analysis on rich resume."""
    service = ResumeAnalysisService()
    result = service.analyze(parsed_john)

    assert "overall_score" in result
    assert result["overall_score"] > 60  # Rich resume should score well
    assert "section_scores" in result
    assert result["section_scores"]["contact"]["present"] is True
    assert result["section_scores"]["education"]["present"] is True
    assert result["section_scores"]["experience"]["present"] is True
    assert result["section_scores"]["skills"]["present"] is True

    assert len(result["strengths"]) > 0
    assert len(result["recommendations"]) > 0
    assert result["readability"]["word_count"] > 50


def test_resume_quality_analysis_empty():
    """Test analysis on empty or minimal resume data."""
    service = ResumeAnalysisService()
    empty_parsed = {
        "contact": {"full_name": "Unknown"},
        "education": [],
        "experience": [],
        "skills": [],
        "raw_text": "",
    }
    result = service.analyze(empty_parsed)

    assert result["overall_score"] < 40  # Minimal resume should have low score
    assert "education" in result["missing_sections"]
    assert "work_experience" in result["missing_sections"]
    assert "skills" in result["missing_sections"]
    assert len(result["recommendations"]) > 0


def test_resume_quality_section_breakdown(parsed_john):
    """Test that all expected sections are scored."""
    service = ResumeAnalysisService()
    result = service.analyze(parsed_john)

    expected_sections = ["contact", "summary", "education", "experience", "projects", "skills", "certifications", "languages"]
    for sec in expected_sections:
        assert sec in result["section_scores"]
        assert "score" in result["section_scores"][sec]
        assert "present" in result["section_scores"][sec]


# ---------------------------------------------------------------------------
# ATS Intelligence Tests
# ---------------------------------------------------------------------------

def test_ats_analysis_john(parsed_john):
    """Test ATS evaluation on rich resume."""
    ats_service = ATSAnalysisService()
    result = ats_service.analyze(parsed_john)

    assert result["ats_score"] > 50
    assert "rating" in result
    assert "breakdown" in result
    assert "contact_info" in result["breakdown"]
    assert "section_headings" in result["breakdown"]
    assert "bullet_quality" in result["breakdown"]
    assert "skills_optimization" in result["breakdown"]
    assert "formatting_risks" in result["breakdown"]

    # John Doe has good bullets with metrics and action verbs
    bullets = result["breakdown"]["bullet_quality"]
    assert bullets["total_bullets"] > 0
    assert len(result["disclaimer"]) > 0


def test_ats_analysis_missing_critical_info():
    """Test ATS warnings on missing email and phone."""
    ats_service = ATSAnalysisService()
    bad_resume = {
        "contact": {"full_name": "Test Candidate"},
        "experience": [],
        "education": [],
        "skills": [],
        "raw_text": "Short resume",
    }
    result = ats_service.analyze(bad_resume)

    assert result["ats_score"] < 50
    assert any("email" in issue.lower() for issue in result["issues"])
    assert result["breakdown"]["formatting_risks"]["risk_level"] in ("medium", "high")


def test_ats_heading_standardization(parsed_john):
    """Test detection of standard section headers."""
    ats_service = ATSAnalysisService()
    result = ats_service.analyze(parsed_john)

    headings = result["breakdown"]["section_headings"]
    assert headings["score"] >= 70
    assert len(headings["detected_sections"]) >= 3


# ---------------------------------------------------------------------------
# Job Description Matching Tests
# ---------------------------------------------------------------------------

def test_job_matching_service(mock_db, parsed_john):
    """Test matching parsed resume with a job listing."""
    # Seed user profile
    profile = UserProfile(
        id="user-123",
        full_name="John Doe",
        email="john.doe@email.com",
    )
    mock_db.add(profile)

    # Seed resume
    resume = MasterResume(
        id="resume-123",
        user_profile_id="user-123",
        title="Full Stack Resume",
        file_path="/storage/test.pdf",
        file_type="pdf",
        extracted_text=JOHN_DOES_RESUME,
        parsed_structured_data=parsed_john,
        is_master=True,
    )
    mock_db.add(resume)

    # Seed job matching Python/Django/React
    job = JobListing(
        id="job-123",
        title="Senior Python / Full Stack Engineer",
        company_name="Tech Solutions Inc",
        location="San Francisco, CA",
        description="We are seeking a Senior Python Engineer with Django, React, Docker, and AWS skills.",
        requirements="5+ years of experience with Python and REST APIs. Bachelor's in Computer Science.",
        url="https://example.com/job/123",
    )
    job.skills_required = ["python", "django", "react", "aws", "docker"]
    mock_db.add(job)
    mock_db.commit()

    matcher = ResumeJobMatchingService(mock_db)
    result = matcher.match_resume_to_job("resume-123", "job-123")

    assert result.job_id == "job-123"
    assert result.match_score > 60
    assert "python" in [s.lower() for s in result.matched_skills]
    assert "django" in [s.lower() for s in result.matched_skills]
    assert len(result.explanation) > 0
    assert len(result.match_breakdown) == 5


def test_job_matching_missing_skills(mock_db, parsed_jane):
    """Test identifying skill gaps when resume doesn't match job skills."""
    profile = UserProfile(
        id="user-456",
        full_name="Jane Smith",
        email="jane.smith@company.com",
    )
    mock_db.add(profile)

    resume = MasterResume(
        id="resume-456",
        user_profile_id="user-456",
        title="PM Resume",
        file_path="/storage/test_pm.pdf",
        file_type="pdf",
        extracted_text=JANE_SMITH_RESUME,
        parsed_structured_data=parsed_jane,
        is_master=True,
    )
    mock_db.add(resume)

    # Technical C++ / Rust role that Jane (a PM) lacks
    job = JobListing(
        id="job-tech-gap",
        title="Embedded Systems Developer",
        company_name="Robotics Lab",
        description="Looking for embedded developer with Rust, C++, Kubernetes, and Linux Kernel expertise.",
        requirements="Deep C++ and Rust systems programming.",
        url="https://example.com/job/gap",
    )
    job.skills_required = ["rust", "c++", "kubernetes", "linux"]
    mock_db.add(job)
    mock_db.commit()

    matcher = ResumeJobMatchingService(mock_db)
    result = matcher.match_resume_to_job("resume-456", "job-tech-gap")

    assert len(result.missing_skills) > 0
    assert any("rust" in s.lower() or "c++" in s.lower() for s in result.missing_skills)
    assert len(result.skill_gaps) > 0
    assert len(result.improvement_recommendations) > 0


def test_job_matching_invalid_ids(mock_db):
    """Test error handling with nonexistent resume or job ID."""
    matcher = ResumeJobMatchingService(mock_db)
    with pytest.raises(ValueError, match="Resume invalid-id not found"):
        matcher.match_resume_to_job("invalid-id", "job-123")
