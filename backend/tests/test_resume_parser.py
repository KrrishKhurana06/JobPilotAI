"""Tests for the structured resume parser."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from backend.app.services.resume_parser import (
    ResumeParser,
    parse_resume,
    parse_resume_structured,
    extract_skills_from_text,
)
from backend.tests.fixtures.resume_samples import JOHN_DOES_RESUME, JANE_SMITH_RESUME, EXPECTED_JOHN


def test_parse_john_doe():
    """Test parsing a full-featured resume."""
    result = parse_resume_structured(JOHN_DOES_RESUME)

    assert result.success is True
    assert result.error is None

    r = result.resume
    assert r is not None

    # Contact info
    assert r.contact.full_name == "John Doe"
    assert r.contact.email == "john.doe@email.com"
    assert r.contact.phone is not None  # phone regex may vary
    assert r.contact.linkedin_url is not None
    assert r.contact.github_url is not None

    # Summary
    assert r.professional_summary is not None
    assert "Software Engineer" in r.professional_summary

    # Skills
    all_skills = [s.lower() for cat in r.skills for s in cat.skills]
    for skill in EXPECTED_JOHN["skills"]:
        assert skill in all_skills, f"Missing skill: {skill}"

    # Education
    assert len(r.education) >= 1
    edu = r.education[0]
    assert "University of California" in edu.institution
    assert edu.graduation_year == 2018

    # Experience
    assert len(r.experience) >= 1
    first_exp = r.experience[0]
    assert first_exp.company is not None
    assert first_exp.description, "Experience should have bullet points"

    # Projects
    assert len(r.projects) >= 1

    # Certifications
    assert len(r.certifications) >= 1
    assert "AWS" in r.certifications[0].name

    # Languages
    assert len(r.languages) >= 1

    # Metadata
    assert "parsed_at" in r.extraction_metadata
    print("test_parse_john_doe PASSED")


def test_parse_jane_smith():
    """Test parsing a minimal resume."""
    result = parse_resume_structured(JANE_SMITH_RESUME)
    assert result.success is True

    r = result.resume
    assert r.contact.full_name == "Jane Smith"
    assert r.contact.email == "jane.smith@company.com"

    all_skills = [s.lower() for cat in r.skills for s in cat.skills]
    assert "product management" in all_skills

    assert len(r.experience) >= 1
    assert len(r.education) >= 1
    print("test_parse_jane_smith PASSED")


def test_empty_text():
    """Test parser handles empty text gracefully."""
    result = parse_resume_structured("")
    assert result.success is False
    assert result.error is not None
    print("test_empty_text PASSED")


def test_no_fabrication():
    """Parser must not fabricate data that isn't present."""
    minimal = "Just a random text file without any resume structure."
    result = parse_resume_structured(minimal)
    # Should either fail or return an empty structured resume
    if result.success:
        r = result.resume
        # Must NOT invent an education
        assert r.education == []
        # Must NOT invent certifications
        assert r.certifications == []
        # Contact should be Unknown or empty
        assert r.contact.full_name == "Unknown"
    print("test_no_fabrication PASSED")


def test_backward_compatible_dict():
    """Old parse_resume() returns dict."""
    result = parse_resume(JOHN_DOES_RESUME)
    assert isinstance(result, dict)
    assert result.get("success") is True
    assert "contact" in result
    print("test_backward_compatible_dict PASSED")


def test_extract_skills_helper():
    """extract_skills_from_text returns sorted skill list."""
    result = extract_skills_from_text(JOHN_DOES_RESUME)
    assert "python" in result["skills"]
    assert "django" in result["skills"]
    print("test_extract_skills_helper PASSED")


if __name__ == "__main__":
    test_parse_john_doe()
    test_parse_jane_smith()
    test_empty_text()
    test_no_fabrication()
    test_backward_compatible_dict()
    test_extract_skills_helper()
    print("\nAll parser tests passed!")
