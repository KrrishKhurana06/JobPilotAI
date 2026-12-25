"""Structured resume schemas for parsed resume data."""
from __future__ import annotations

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class ContactInfo(BaseModel):
    """Extracted contact information from a resume."""
    full_name: str = Field(..., description="Candidate's full name")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    location: Optional[str] = Field(None, description="City, State or Remote")
    linkedin_url: Optional[str] = Field(None, description="LinkedIn profile URL")
    github_url: Optional[str] = Field(None, description="GitHub profile URL")
    portfolio_url: Optional[str] = Field(None, description="Personal portfolio URL")


class Education(BaseModel):
    """Education section entry."""
    institution: str = Field(..., description="Educational institution name")
    degree: str = Field(..., description="Degree obtained")
    field_of_study: Optional[str] = Field(None, description="Major or field of study")
    graduation_year: Optional[int] = Field(None, description="Year of graduation")
    gpa: Optional[float] = Field(None, description="GPA if available", ge=0.0, le=4.0)
    honors: Optional[str] = Field(None, description="Honors or awards")


class Experience(BaseModel):
    """Work experience entry."""
    company: str = Field(..., description="Company name")
    position: str = Field(..., description="Job title")
    start_date: Optional[str] = Field(None, description="Start date (YYYY-MM)")
    end_date: Optional[str] = Field(None, description="End date (YYYY-MM) or 'Present'")
    current_role: bool = Field(False, description="Whether this is the current role")
    location: Optional[str] = Field(None, description="Job location")
    description: List[str] = Field(
        default_factory=list,
        description="Bullet points describing responsibilities and achievements"
    )
    achievements: Optional[List[str]] = Field(
        default=None,
        description="Separate list of notable achievements"
    )


class Internship(Experience):
    """Internship experience entry - extends Experience."""
    pass


class Certification(BaseModel):
    """Certification entry."""
    name: str = Field(..., description="Certification name")
    issuing_organization: str = Field(..., description="Organization that issued it")
    date_obtained: Optional[str] = Field(None, description="Date obtained (YYYY-MM)")
    expiration_date: Optional[str] = Field(
        None, description="Expiration date (YYYY-MM) if applicable"
    )
    credential_id: Optional[str] = Field(
        None, description="Credential or certificate ID"
    )


class Course(BaseModel):
    """Completed course entry."""
    name: str = Field(..., description="Course name")
    provider: Optional[str] = Field(None, description="Training provider")
    completion_date: Optional[str] = Field(
        None, description="Completion date (YYYY-MM)"
    )


class Language(BaseModel):
    """Language proficiency."""
    language: str = Field(..., description="Language name")
    proficiency: str = Field(
        ...,
        description="Proficiency level (Native, Fluent, Intermediate, Basic)",
    )


class Project(BaseModel):
    """Project entry."""
    name: str = Field(..., description="Project name")
    description: str = Field(
        ...,
        description="Project description",
    )
    start_date: Optional[str] = Field(None, description="Start date (YYYY-MM)")
    end_date: Optional[str] = Field(None, description="End date (YYYY-MM)")
    technologies: List[str] = Field(
        default_factory=list,
        description="Technologies and tools used",
    )
    link: Optional[str] = Field(None, description="Project URL or GitHub link")


class SkillCategory(BaseModel):
    """A categorized skill."""
    category: str = Field(..., description="Skill category (e.g. 'Technical', 'Soft')")
    skills: List[str] = Field(
        default_factory=list,
        description="List of skills in this category",
    )


class ParsedResume(BaseModel):
    """Complete structured representation of a parsed resume."""
    model_config = ConfigDict(
        use_attribute_docstrings=True,
        validate_assignment=True,
    )

    contact: ContactInfo = Field(..., description="Extracted contact information")
    professional_summary: Optional[str] = Field(
        None,
        description="Professional summary or objective",
    )
    education: List[Education] = Field(
        default_factory=list,
        description="Education entries",
    )
    experience: List[Experience] = Field(
        default_factory=list,
        description="Work experience entries",
    )
    internships: List[Internship] = Field(
        default_factory=list,
        description="Internship entries",
    )
    certifications: List[Certification] = Field(
        default_factory=list,
        description="Certifications",
    )
    courses: List[Course] = Field(
        default_factory=list,
        description="Completed courses",
    )
    languages: List[Language] = Field(
        default_factory=list,
        description="Languages and proficiency",
    )
    projects: List[Project] = Field(
        default_factory=list,
        description="Projects",
    )
    skills: List[SkillCategory] = Field(
        default_factory=list,
        description="Categorized skills",
    )
    raw_text: Optional[str] = Field(
        None,
        description="Full extracted text from the resume",
    )
    extraction_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Metadata about the extraction process",
    )


class ParsingResult(BaseModel):
    """Result of a resume parsing operation."""
    model_config = ConfigDict(use_attribute_docstrings=True)

    success: bool = Field(..., description="Whether parsing succeeded")
    resume: Optional[ParsedResume] = Field(
        None,
        description="Parsed resume data if successful",
    )
    error: Optional[str] = Field(
        None,
        description="Error message if parsing failed",
    )
    raw_text: Optional[str] = Field(
        None,
        description="Full extracted text",
    )
    extraction_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Extraction metadata",
    )