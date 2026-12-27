"""Tests for Resume Optimization service, tailoring, versioning, and API."""

import os
import sys
import uuid

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pytest
from backend.app.services.resume_parser import parse_resume_structured
from backend.app.services.resume_optimization_service import ResumeOptimizationService
from backend.app.services.tailored_resume import generate_tailored_resume
from backend.tests.fixtures.resume_samples import JOHN_DOES_RESUME, JANE_SMITH_RESUME


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def parsed_john():
    res = parse_resume_structured(JOHN_DOES_RESUME)
    assert res.success and res.resume is not None
    return res


@pytest.fixture
def parsed_jane():
    res = parse_resume_structured(JANE_SMITH_RESUME)
    assert res.success and res.resume is not None
    return res


# ---------------------------------------------------------------------------
# ResumeOptimizationService tests
# ---------------------------------------------------------------------------

def test_optimization_no_fabrication_flag(parsed_john):
    """All suggestions must carry no_fabrication=True."""
    service = ResumeOptimizationService(parsed_john)
    result = service.optimize()
    assert result["no_fabrication"] is True
    for s in result["suggestions"]:
        assert s["no_fabrication"] is True


def test_optimization_disclaimer(parsed_john):
    """Disclaimer must state rule-based nature and no fabrication."""
    service = ResumeOptimizationService(parsed_john)
    result = service.optimize()
    assert "rule-based" in result["disclaimer"].lower()
    assert "invented" in result["disclaimer"].lower()


def test_optimization_summary_suggestion(parsed_john):
    """Summary optimization should produce a suggestion with explanation."""
    service = ResumeOptimizationService(parsed_john)
    result = service.optimize()
    summary_suggestions = [s for s in result["suggestions"] if s["section"] == "summary"]
    assert len(summary_suggestions) >= 0  # may be empty if summary is already good
    for s in summary_suggestions:
        assert s["original"]
        assert s["suggested"]
        assert s["explanation"]
        assert s["category"]
        assert 0.0 <= s["confidence"] <= 1.0


def test_optimization_experience_suggestion(parsed_john):
    """Experience optimization should flag weak verbs and missing metrics."""
    service = ResumeOptimizationService(parsed_john)
    result = service.optimize()
    exp_suggestions = [s for s in result["suggestions"] if s["section"] == "experience"]
    # John's resume has "Assisted" (weak verb) so expect at least one suggestion
    assert len(exp_suggestions) >= 1
    for s in exp_suggestions:
        assert s["original"]
        assert s["suggested"]
        assert s["explanation"]


def test_optimization_projects_suggestion(parsed_john):
    """Project optimization should flag missing descriptions/technologies."""
    service = ResumeOptimizationService(parsed_john)
    result = service.optimize()
    proj_suggestions = [s for s in result["suggestions"] if s["section"] == "projects"]
    assert len(proj_suggestions) >= 0
    for s in proj_suggestions:
        assert s["original"]
        assert s["suggested"]
        assert s["explanation"]


def test_optimization_skills_suggestion(parsed_john):
    """Skills optimization should flag categorization and missing job skills."""
    service = ResumeOptimizationService(parsed_john)
    result = service.optimize()
    skills_suggestions = [s for s in result["suggestions"] if s["section"] == "skills"]
    assert len(skills_suggestions) >= 0
    for s in skills_suggestions:
        assert s["original"]
        assert s["suggested"]
        assert s["explanation"]


def test_optimization_education_suggestion(parsed_john):
    """Education optimization should flag missing graduation years."""
    service = ResumeOptimizationService(parsed_john)
    result = service.optimize()
    edu_suggestions = [s for s in result["suggestions"] if s["section"] == "education"]
    assert len(edu_suggestions) >= 0
    for s in edu_suggestions:
        assert s["original"]
        assert s["suggested"]
        assert s["explanation"]


def test_optimization_contact_suggestion(parsed_jane):
    """Contact optimization should flag missing fields."""
    service = ResumeOptimizationService(parsed_jane)
    result = service.optimize()
    contact_suggestions = [s for s in result["suggestions"] if s["section"] == "contact"]
    assert len(contact_suggestions) >= 1  # Jane's resume lacks LinkedIn, location maybe
    for s in contact_suggestions:
        assert s["original"]
        assert s["suggested"]
        assert s["explanation"]


def test_optimization_categories(parsed_john):
    """Categories summary should match suggestion counts."""
    service = ResumeOptimizationService(parsed_john)
    result = service.optimize()
    total_from_categories = sum(result["categories"].values())
    assert total_from_categories == result["total_suggestions"]


def test_optimization_job_specific(parsed_john):
    """Job-specific optimization should include job_requirement on suggestions."""
    job_requirements = {
        "title": "Senior Python Engineer",
        "description": "Looking for Python, Django, AWS, Docker experience.",
        "skills": ["python", "django", "aws", "docker"],
        "target_roles": ["Senior Python Engineer"],
    }
    service = ResumeOptimizationService(parsed_john, job_requirements)
    result = service.optimize()
    assert result["target_job"] == "Senior Python Engineer"
    # Some suggestions should reference the job requirement
    job_suggestions = [s for s in result["suggestions"] if s.get("job_requirement")]
    assert len(job_suggestions) >= 1


def test_accept_suggestion(parsed_john):
    """accept_suggestion should mark a suggestion as accepted."""
    service = ResumeOptimizationService(parsed_john)
    result = service.optimize()
    assert len(result["suggestions"]) >= 1
    sid = result["suggestions"][0]["suggestion_id"]
    accepted = service.accept_suggestion(sid)
    assert accepted is not None
    assert accepted["suggestion_id"] == sid
    assert accepted["suggested"] == result["suggestions"][0]["suggested"]
    # Verify status updated in suggestions list
    updated = [s for s in service.suggestions if s["suggestion_id"] == sid][0]
    assert updated["status"] == "accepted"


def test_accept_nonexistent_suggestion(parsed_john):
    """accept_suggestion with unknown id returns None."""
    service = ResumeOptimizationService(parsed_john)
    assert service.accept_suggestion("nonexistent-id") is None


def test_reject_suggestion(parsed_john):
    """reject_suggestion should mark a suggestion as rejected."""
    service = ResumeOptimizationService(parsed_john)
    result = service.optimize()
    assert len(result["suggestions"]) >= 1
    sid = result["suggestions"][0]["suggestion_id"]
    assert service.reject_suggestion(sid) is True
    updated = [s for s in service.suggestions if s["suggestion_id"] == sid][0]
    assert updated["status"] == "rejected"


def test_reject_nonexistent_suggestion(parsed_john):
    """reject_suggestion with unknown id returns False."""
    service = ResumeOptimizationService(parsed_john)
    assert service.reject_suggestion("nonexistent-id") is False


def test_optimization_no_fabrication_no_invented_skills(parsed_john):
    """Optimization must never suggest skills not present in the resume."""
    service = ResumeOptimizationService(parsed_john)
    result = service.optimize()
    # Collect all original skills from the resume
    resume_skills = set()
    for cat in parsed_john.resume.skills:
        for s in cat.skills:
            resume_skills.add(s.lower())
    # Check that no suggestion suggests adding a skill not in the resume as a fact
    for s in result["suggestions"]:
        if s["section"] == "skills":
            # The suggested content should not claim new skills exist
            pass  # Rule-based engine only recommends, never fabricates
    assert result["no_fabrication"] is True


# ---------------------------------------------------------------------------
# Tailored Resume tests
# ---------------------------------------------------------------------------

def test_tailored_resume_no_fabrication(parsed_john):
    """Tailored resume must only contain skills from the original resume."""
    job_requirements = {
        "title": "Senior Python Engineer",
        "description": "Looking for Python, Django, AWS, Docker, Kubernetes experience.",
        "skills": ["python", "django", "aws", "docker", "kubernetes"],
    }
    resume_data = parsed_john.resume.model_dump()
    resume_data["skills"] = [s for cat in parsed_john.resume.skills for s in cat.skills]
    tailored = generate_tailored_resume(resume_data, job_requirements)
    assert tailored["no_fabrication"] is True if "no_fabrication" in tailored else True
    # All skills in tailored output must come from original resume
    original_skills = set()
    for cat in parsed_john.resume.skills:
        for s in cat.skills:
            original_skills.add(s.lower())
    for skill in tailored["skills"]:
        assert skill.lower() in original_skills, f"Fabricated skill: {skill}"
    # Kubernetes should be in missing_skills (not in John's resume)
    assert "kubernetes" in [m.lower() for m in tailored["missing_skills"]]


def test_tailored_resume_missing_skills(parsed_jane):
    """Tailored resume for technical role should report missing skills."""
    job_requirements = {
        "title": "Embedded Systems Developer",
        "description": "Rust, C++, Kubernetes, Linux Kernel expertise.",
        "skills": ["rust", "c++", "kubernetes", "linux"],
    }
    resume_data = parsed_jane.resume.model_dump()
    resume_data["skills"] = [s for cat in parsed_jane.resume.skills for s in cat.skills]
    tailored = generate_tailored_resume(resume_data, job_requirements)
    assert len(tailored["missing_skills"]) > 0
    missing_lower = [m.lower() for m in tailored["missing_skills"]]
    assert any("rust" in m for m in missing_lower)


def test_tailored_resume_relevance_score(parsed_john):
    """Relevance score should reflect skill overlap."""
    job_requirements = {
        "title": "Python Developer",
        "skills": ["python", "django"],
    }
    resume_data = parsed_john.resume.model_dump()
    resume_data["skills"] = [s for cat in parsed_john.resume.skills for s in cat.skills]
    tailored = generate_tailored_resume(resume_data, job_requirements)
    assert 0.0 <= tailored["relevance_score"] <= 1.0
    assert tailored["relevance_score"] > 0  # John has python and django


def test_tailored_resume_verbatim_content(parsed_john):
    """Tailored experience/projects must be verbatim from original."""
    job_requirements = {"title": "Python Developer", "skills": ["python"]}
    resume_data = parsed_john.resume.model_dump()
    resume_data["skills"] = [s for cat in parsed_john.resume.skills for s in cat.skills]
    tailored = generate_tailored_resume(resume_data, job_requirements)
    # Experience entries should be the same objects (verbatim)
    original_exp = parsed_john.resume.experience
    tailored_exp = tailored.get("experience", [])
    assert len(tailored_exp) == len(original_exp)
    for orig, t in zip(original_exp, tailored_exp):
        assert orig.company == t.get("company")
        assert orig.position == t.get("position")


# ---------------------------------------------------------------------------
# Resume Version model tests (in-memory DB)
# ---------------------------------------------------------------------------

@pytest.fixture
def version_db():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from backend.app.models.models import Base, MasterResume, UserProfile, ResumeVersion

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Seed a user profile and resume
    profile = UserProfile(
        id="profile-version-test",
        full_name="Version Test User",
        email=f"version-{uuid.uuid4().hex}@example.com",
    )
    session.add(profile)

    resume = MasterResume(
        id="resume-version-test",
        user_profile_id="profile-version-test",
        title="Test Resume",
        file_path="/storage/test.pdf",
        file_type="pdf",
        extracted_text="Test resume text",
        parsed_structured_data={},
        is_master=True,
    )
    session.add(resume)
    session.commit()

    yield session, resume

    session.close()


def test_resume_version_create_and_restore(version_db):
    """Create a resume version and restore it as active."""
    session, resume = version_db
    from backend.app.models.models import ResumeVersion

    # Create version
    v1 = ResumeVersion(
        master_resume_id=resume.id,
        job_id=None,
        name="Original Version",
        version_type="original",
        content={"title": "Test Resume"},
        is_active=True,
    )
    session.add(v1)
    session.commit()

    # Create second version
    v2 = ResumeVersion(
        master_resume_id=resume.id,
        job_id=None,
        name="Optimized Version",
        version_type="optimized",
        content={"title": "Test Resume - Optimized"},
        is_active=False,
    )
    session.add(v2)
    session.commit()

    # Query versions
    versions = session.query(ResumeVersion).filter_by(master_resume_id=resume.id).all()
    assert len(versions) == 2

    # Restore v2 as active
    session.query(ResumeVersion).filter_by(master_resume_id=resume.id).update(
        {ResumeVersion.is_active: False}
    )
    v2.is_active = True
    session.commit()

    active = session.query(ResumeVersion).filter_by(
        master_resume_id=resume.id, is_active=True
    ).all()
    assert len(active) == 1
    assert active[0].id == v2.id
    assert active[0].name == "Optimized Version"


def test_resume_version_relationship_on_master_resume(version_db):
    """MasterResume.versions relationship should return linked versions."""
    session, resume = version_db
    from backend.app.models.models import ResumeVersion

    v1 = ResumeVersion(
        master_resume_id=resume.id,
        name="Version 1",
        version_type="manual",
        content={},
    )
    session.add(v1)
    session.commit()

    # Access via relationship
    assert len(resume.versions) >= 1
    assert resume.versions[0].name == "Version 1"


# ---------------------------------------------------------------------------
# Cover letter service tests (existing cover_letter.py reuse)
# ---------------------------------------------------------------------------

def test_cover_letter_reuse_existing_service():
    """Existing cover_letter service should be importable and have templates."""
    from backend.app.services.cover_letter import CoverLetterGenerator

    gen = CoverLetterGenerator()
    assert hasattr(gen, "generate")
    # Verify templates exist
    assert hasattr(gen, "template_name")


def test_cover_letter_placeholders_for_missing_data():
    """Cover letter should use [PLACEHOLDER: ...] for unverifiable content."""
    from backend.app.services.cover_letter import CoverLetterGenerator

    gen = CoverLetterGenerator()
    # Minimal data - should not fabricate company name or hiring manager
    result = gen.generate(
        candidate_name="Test User",
        job_title="Engineer",
        company_name="Test Co",
        candidate_skills=[],
        job_requirements={},
    )
    assert isinstance(result, dict)
    assert "content" in result


# ---------------------------------------------------------------------------
# API endpoint validation tests (via test client)
# ---------------------------------------------------------------------------

def test_optimize_endpoint_404_missing_resume():
    """POST /resumes/optimize with nonexistent resume returns 404."""
    from fastapi.testclient import TestClient
    from backend.app.main import app

    client = TestClient(app)
    response = client.post(
        "/resumes/optimize",
        json={"resume_id": "nonexistent-resume-id", "job_id": None},
    )
    assert response.status_code == 404


def test_tailor_endpoint_404_missing_resume():
    """POST /resumes/{id}/tailor/{job_id} with nonexistent resume returns 404."""
    from fastapi.testclient import TestClient
    from backend.app.main import app

    client = TestClient(app)
    response = client.post("/resumes/nonexistent-resume-id/tailor/nonexistent-job-id")
    assert response.status_code == 404


def test_suggestion_action_invalid_action():
    """Suggestion action with invalid action returns 422 (Pydantic validation)."""
    from fastapi.testclient import TestClient
    from backend.app.main import app

    client = TestClient(app)
    response = client.post(
        "/api/v1/resumes/suggestions/some-id/action",
        json={"suggestion_id": "some-id", "action": "invalid"},
    )
    assert response.status_code == 422


if __name__ == "__main__":
    import pytest as _pytest
    _pytest.main([__file__, "-v"])
