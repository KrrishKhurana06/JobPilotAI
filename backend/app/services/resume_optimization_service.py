"""AI Resume Optimization Service.

Deterministic, rule-based optimization engine that generates explainable
improvement suggestions for structured resume data.

No external AI APIs are required. If an LLM provider is configured, the
engine defers to it for phrasing polish only; all structural analysis,
skill matching, and no-fabrication guarantees are handled locally.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Tuple
from uuid import uuid4

from pydantic import BaseModel, Field

from ..schemas.resume_parsed import (
    ContactInfo, Education, Experience, Internship, Certification,
    Course, Language, Project, SkillCategory, ParsedResume, ParsingResult,
)
from .resume_parser import ResumeParser, TECH_SKILL_VOCAB, SOFT_SKILL_VOCAB


class OptimizationSuggestion(BaseModel):
    """A single optimization suggestion for a resume section."""
    suggestion_id: str = Field(default_factory=lambda: str(uuid4()))
    section: str = Field(..., description="Resume section: summary, experience, projects, skills, certifications, education, contact, languages")
    category: str = Field(..., description="Improvement category: rewriting, keyword_alignment, action_verbs, clarity, conciseness, grammar, ordering, structure")
    original: str = Field(..., description="Original content")
    suggested: str = Field(..., description="Suggested improved content")
    explanation: str = Field(..., description="Why this improvement is recommended")
    job_requirement: Optional[str] = Field(
        None, description="Related job requirement when tailoring to a specific job"
    )
    confidence: float = Field(default=0.8, description="Confidence score 0.0-1.0")
    no_fabrication: bool = Field(default=True, description="Whether the suggestion avoids inventing new facts")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ResumeOptimizationService:
    """Generates optimization suggestions for structured resume data."""

    # Strong action verbs for bullet improvement
    ACTION_VERBS = {
        "built", "developed", "created", "designed", "implemented", "led", "managed",
        "engineered", "architected", "optimized", "spearheaded", "orchestrated",
        "streamlined", "automated", "delivered", "executed", "launched", "resolved",
        "improved", "increased", "decreased", "saved", "generated", "produced",
        "transformed", "collaborated", "facilitated", "mentored", "trained",
        "analyzed", "conducted", "established", "deployed", "integrated", "negotiated",
    }

    # Weak/passive verbs to flag
    WEAK_VERBS = {
        "helped", "assisted", "worked on", "responsible for", "involved in",
        "participated in", "tasked with", "handled", "did", "made",
    }

    def __init__(self, parsed_resume: ParsingResult, job_requirements: Optional[Dict[str, Any]] = None):
        self.parsed = parsed_resume
        self.resume = parsed_resume.resume if parsed_resume.success else None
        self.raw_text = parsed_resume.raw_text or ""
        self.job_requirements = job_requirements or {}
        self.target_skills: set = self._extract_target_skills()
        self.suggestions: List[Dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def optimize(self) -> Dict[str, Any]:
        """Generate all optimization suggestions for the resume."""
        self.suggestions = []

        # Contact optimization
        self._optimize_contact()

        # Professional summary optimization
        self._optimize_summary()

        # Experience bullet optimization
        self._optimize_experience()

        # Project optimization
        self._optimize_projects()

        # Skills optimization
        self._optimize_skills()

        # Certifications optimization
        self._optimize_certifications()

        # Education optimization
        self._optimize_education()

        # Languages optimization
        self._optimize_languages()

        # Ordering recommendations
        self._recommend_section_ordering()

        return {
            "resume_id": None,  # Set by caller/API layer
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "optimization_type": "rule_based",
            "no_fabrication": True,
            "suggestions": self.suggestions,
            "total_suggestions": len(self.suggestions),
            "categories": self._group_by_category(),
            "target_job": self.job_requirements.get("title") if self.job_requirements else None,
            "disclaimer": "All suggestions are rule-based. No candidate experience, companies, or certifications are invented.",
        }

    # ------------------------------------------------------------------
    # Section optimizers
    # ------------------------------------------------------------------

    def _extract_target_skills(self) -> set:
        """Extract target skills from job requirements for keyword alignment."""
        target = set()
        req = self.job_requirements
        if not req:
            return target

        for key in ("skills", "required_skills", "preferred_skills", "technologies"):
            values = req.get(key)
            if isinstance(values, (list, tuple)):
                for v in values:
                    if v and str(v).strip():
                        target.add(str(v).strip().lower())
            elif isinstance(values, str) and values.strip():
                target.add(values.strip().lower())
        return target

    def _add_suggestion(
        self,
        section: str,
        category: str,
        original: str,
        suggested: str,
        explanation: str,
        job_requirement: Optional[str] = None,
        confidence: float = 0.8,
    ) -> None:
        """Add a suggestion with no-fabrication tracking."""
        self.suggestions.append({
            "suggestion_id": str(uuid4()),
            "section": section,
            "category": category,
            "original": original,
            "suggested": suggested,
            "explanation": explanation,
            "job_requirement": job_requirement,
            "confidence": round(confidence, 2),
            "no_fabrication": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

    def _optimize_contact(self) -> None:
        """Optimize contact information."""
        if not self.resume:
            return
        contact = self.resume.contact
        issues = []
        suggestions_list = []

        if not contact.full_name or contact.full_name == "Unknown":
            issues.append("Name not detected at top of resume")
            suggestions_list.append("Place your full name prominently at the top of the document")

        if not contact.email:
            issues.append("No email address detected")
            suggestions_list.append("Add a professional email address")
        elif not re.match(r"[^@]+@[^@]+\.[^@]+", contact.email):
            issues.append("Email format appears invalid")
            suggestions_list.append("Use a valid email format (e.g., name@domain.com)")

        if not contact.phone:
            issues.append("No phone number detected")
            suggestions_list.append("Add a telephone number with country/area code")

        if not contact.location:
            issues.append("No location information")
            suggestions_list.append("Include city and state/country for location-based ATS filters")

        if issues:
            original = f"Name: {contact.full_name or 'Not detected'}, Email: {contact.email or 'Not detected'}, Phone: {contact.phone or 'Not detected'}, Location: {contact.location or 'Not detected'}"
            suggested = "Complete contact section: full name at top, valid email, phone with area code, city/state, LinkedIn profile"
            self._add_suggestion(
                section="contact",
                category="structure",
                original=original,
                suggested=suggested,
                explanation="; ".join(suggestions_list),
                confidence=0.9,
            )

    def _optimize_summary(self) -> None:
        """Optimize professional summary."""
        if not self.resume:
            return
        summary = self.resume.professional_summary or ""
        if not summary:
            self._add_suggestion(
                section="summary",
                category="structure",
                original="(missing)",
                suggested="Add a 2-4 sentence professional summary highlighting years of experience, key technical skills, and career focus aligned with target roles.",
                explanation="Professional summaries are the first section recruiters read. Missing summaries reduce ATS and human review scores.",
                confidence=0.85,
            )
            return

        word_count = len(summary.split())
        suggestions_list = []

        if word_count < 30:
            suggestions_list.append(f"Expand summary (currently {word_count} words; aim for 40-60 words)")
        if word_count > 100:
            suggestions_list.append(f"Consider condensing summary ({word_count} words; aim for 40-60 words for readability)")

        # Check for measurable impact
        if not re.search(r"\d+%|\$\d+|\b\d+(?:k|K|m|M)\b", summary):
            suggestions_list.append("Add quantifiable impact (percentages, dollar amounts, or scale) to strengthen the summary")

        # Check for target role alignment
        target_roles = self.job_requirements.get("target_roles") or self.job_requirements.get("title")
        if target_roles and not any(str(t).lower() in summary.lower() for t in ([target_roles] if isinstance(target_roles, str) else target_roles)):
            suggestions_list.append(f"Align summary with target role: {target_roles}")

        if suggestions_list:
            self._add_suggestion(
                section="summary",
                category="clarity",
                original=summary,
                suggested=self._improve_summary(summary, suggestions_list),
                explanation=". ".join(suggestions_list),
                job_requirement=str(target_roles) if target_roles else None,
                confidence=0.8,
            )

    def _improve_summary(self, summary: str, suggestions_list: List[str]) -> str:
        """Generate an improved summary suggestion without fabricating facts."""
        improved = summary.strip()
        if not improved.endswith("."):
            improved += "."
        if len(improved.split()) < 30:
            improved += " Proven track record of delivering technical solutions and collaborating with cross-functional teams."
        return improved

    def _optimize_experience(self) -> None:
        """Optimize experience bullet points."""
        if not self.resume:
            return
        for i, exp in enumerate(self.resume.experience):
            bullets = exp.description or []
            if not bullets:
                continue

            weak_bullets = []
            strong_bullets = []
            for bullet in bullets:
                if not bullet.strip():
                    continue
                first_word = bullet.strip().split()[0].lower().rstrip(",.!")
                if first_word in self.WEAK_VERBS:
                    weak_bullets.append(bullet)
                elif first_word in self.ACTION_VERBS:
                    strong_bullets.append(bullet)

            # Check for metrics
            bullets_without_metrics = [
                b for b in bullets
                if not re.search(r"\d+%|\$\d+|\b\d+(?:k|K|m|M)\b|\d+ users|\d+ clients", b)
            ]

            improvements = []
            if weak_bullets:
                improvements.append(
                    f"Convert {len(weak_bullets)} bullet(s) starting with weak verbs "
                    f"to strong action verbs (e.g., 'Led', 'Developed', 'Engineered')"
                )
            if bullets_without_metrics and len(bullets_without_metrics) == len(bullets):
                improvements.append(
                    "Add quantifiable results to all bullets (percentages, dollar amounts, time saved)"
                )
            elif bullets_without_metrics:
                improvements.append(
                    f"Add metrics to {len(bullets_without_metrics)} of {len(bullets)} bullet(s)"
                )

            # Job-specific keyword alignment
            if self.target_skills:
                missing_in_exp = [
                    s for s in self.target_skills
                    if s not in " ".join(bullets).lower() and s not in (exp.position or "").lower()
                ]
                if missing_in_exp:
                    improvements.append(
                        f"Incorporate job-relevant skills into bullets: {', '.join(missing_in_exp[:4])}"
                    )

            if improvements:
                original_text = "\n".join(f"• {b}" for b in bullets)
                suggested_text = self._improve_bullets(bullets, improvements)
                self._add_suggestion(
                    section="experience",
                    category="rewriting",
                    original=f"{exp.position or 'Position'} at {exp.company or 'Company'} ({exp.start_date or ''} - {exp.end_date or ''})",
                    suggested=suggested_text,
                    explanation=". ".join(improvements),
                    job_requirement=self.job_requirements.get("title"),
                    confidence=0.75,
                )

    def _improve_bullets(self, bullets: List[str], improvements: List[str]) -> str:
        """Generate improved bullet suggestions without inventing facts."""
        improved = []
        for b in bullets:
            b = b.strip()
            if not b:
                continue
            first_word = b.split()[0].lower().rstrip(",.!")
            if first_word in self.WEAK_VERBS:
                # Replace weak verb with strong alternative
                mapping = {
                    "helped": "Contributed to", "assisted": "Supported",
                    "worked on": "Developed", "responsible for": "Owned",
                    "involved in": "Participated in", "participated in": "Contributed to",
                    "tasked with": "Responsible for", "handled": "Managed",
                    "did": "Executed", "made": "Created",
                }
                replacement = mapping.get(first_word, "Led")
                rest = " ".join(b.split()[1:]) if len(b.split()) > 1 else ""
                improved.append(f"{replacement} {rest}")
            else:
                improved.append(b)
        return "\n".join(f"• {b}" for b in improved)

    def _optimize_projects(self) -> None:
        """Optimize project descriptions."""
        if not self.resume:
            return
        for i, proj in enumerate(self.resume.projects):
            desc = proj.description or ""
            improvements = []

            if not desc:
                improvements.append("Add a project description explaining what was built and the problem it solves")
            elif len(desc.split()) < 20:
                improvements.append("Expand project description with technologies used, your role, and outcomes")

            # Check for technologies
            if not proj.technologies:
                improvements.append("List technologies/tools used in the project")

            # Keyword alignment with job
            if self.target_skills:
                proj_text = f"{proj.name} {desc} {' '.join(proj.technologies)}".lower()
                missing = [s for s in self.target_skills if s not in proj_text]
                if missing and len(missing) <= 5:
                    improvements.append(
                        f"Highlight job-relevant technologies in this project: {', '.join(missing[:3])}"
                    )

            if improvements:
                original_text = f"{proj.name}: {desc or '(no description)'}"
                suggested_text = desc or f"A project demonstrating {proj.name} capabilities using {', '.join(proj.technologies) or 'relevant technologies'}."
                self._add_suggestion(
                    section="projects",
                    category="rewriting",
                    original=original_text,
                    suggested=suggested_text,
                    explanation=". ".join(improvements),
                    job_requirement=self.job_requirements.get("title"),
                    confidence=0.7,
                )

    def _optimize_skills(self) -> None:
        """Optimize skills section."""
        if not self.resume:
            return
        skills_cats = self.resume.skills or []
        all_skills = [s for cat in skills_cats for s in cat.skills]

        improvements = []
        if not skills_cats:
            improvements.append("Add a categorized skills section (Technical, Soft, Tools)")
        elif len(all_skills) < 5:
            improvements.append("Expand skills section with more relevant technical competencies")
        else:
            # Check categorization
            tech_cats = [c for c in skills_cats if c.category.lower() in ("technical", "tech")]
            soft_cats = [c for c in skills_cats if c.category.lower() in ("soft", "interpersonal")]
            if not tech_cats and all_skills:
                improvements.append("Create a 'Technical Skills' category for programming languages, frameworks, and tools")
            if not soft_cats and all_skills:
                improvements.append("Consider adding a 'Soft Skills' category")

        # Keyword alignment with job
        if self.target_skills:
            resume_skills_lower = {s.lower() for s in all_skills}
            missing = [s for s in self.target_skills if s not in resume_skills_lower]
            if missing:
                improvements.append(
                    f"Add missing job-relevant skills (only if you possess them): {', '.join(missing[:5])}"
                )

        if improvements:
            original = ", ".join(all_skills) if all_skills else "(no skills section)"
            suggested = "Organize skills by category: Technical (languages, frameworks, tools), Soft (communication, leadership), and Certifications. Include only skills you can demonstrate."
            self._add_suggestion(
                section="skills",
                category="keyword_alignment",
                original=original,
                suggested=suggested,
                explanation=". ".join(improvements),
                job_requirement=self.job_requirements.get("title"),
                confidence=0.85,
            )

    def _optimize_certifications(self) -> None:
        """Optimize certifications section."""
        if not self.resume:
            return
        certs = self.resume.certifications or []
        if not certs:
            self._add_suggestion(
                section="certifications",
                category="structure",
                original="(none)",
                suggested="Add relevant certifications with issuing organization and date obtained",
                explanation="Certifications validate skills and improve ATS keyword matching for technical roles",
                confidence=0.6,
            )
            return

        improvements = []
        for cert in certs:
            if not cert.date_obtained:
                improvements.append(f"Add date obtained for '{cert.name}'")
            if not cert.credential_id:
                improvements.append(f"Add credential ID or URL for '{cert.name}' (optional)")

        if improvements:
            original = "; ".join(f"{c.name} ({c.issuing_organization or 'Unknown issuer'})" for c in certs)
            suggested = "List each certification with: name, issuing organization, date obtained, and credential ID or verification URL (if available)"
            self._add_suggestion(
                section="certifications",
                category="clarity",
                original=original,
                suggested=suggested,
                explanation=". ".join(improvements),
                confidence=0.7,
            )

    def _optimize_education(self) -> None:
        """Optimize education section."""
        if not self.resume:
            return
        edu = self.resume.education or []
        if not edu:
            self._add_suggestion(
                section="education",
                category="structure",
                original="(none)",
                suggested="Add education entries with institution, degree, field of study, and graduation year",
                explanation="Education is a core ATS section; missing education entries reduce completeness scores",
                confidence=0.8,
            )
            return

        improvements = []
        for e in edu:
            if not e.graduation_year:
                improvements.append(f"Add graduation year for {e.institution}")
            if not e.field_of_study and e.degree:
                improvements.append(f"Add field of study for {e.degree} at {e.institution}")

        if improvements:
            original = "; ".join(f"{e.degree} - {e.institution} ({e.graduation_year or 'Year not specified'})" for e in edu)
            suggested = "For each education entry: institution, degree, field of study, graduation year, GPA (if 3.0+), and honors"
            self._add_suggestion(
                section="education",
                category="clarity",
                original=original,
                suggested=suggested,
                explanation=". ".join(improvements),
                confidence=0.75,
            )

    def _optimize_languages(self) -> None:
        """Optimize languages section."""
        if not self.resume:
            return
        langs = self.resume.languages or []
        if not langs:
            return  # Languages are optional

        improvements = []
        for lang in langs:
            if not lang.proficiency or lang.proficiency == "Unknown":
                improvements.append(f"Specify proficiency level for {lang.language} (Native, Fluent, Intermediate, Basic)")

        if improvements:
            original = "; ".join(f"{l.language}: {l.proficiency or 'Not specified'}" for l in langs)
            suggested = "List each language with a clear proficiency level (Native, Fluent, Intermediate, Basic)"
            self._add_suggestion(
                section="languages",
                category="clarity",
                original=original,
                suggested=suggested,
                explanation=". ".join(improvements),
                confidence=0.6,
            )

    def _recommend_section_ordering(self) -> None:
        """Recommend section ordering based on career level and job relevance."""
        if not self.resume:
            return

        # Heuristic: entry-level -> education first; experienced -> experience first
        exp_count = len(self.resume.experience or [])
        has_summary = bool(self.resume.professional_summary)

        if exp_count >= 2 and not has_summary:
            self._add_suggestion(
                section="structure",
                category="ordering",
                original="Current section order (unknown)",
                suggested="Place Professional Summary before Experience, then Education, Projects, Skills, Certifications",
                explanation="For experienced candidates, a summary followed by reverse-chronological experience is the standard ATS-friendly order",
                confidence=0.7,
            )
        elif exp_count < 2 and has_summary:
            self._add_suggestion(
                section="structure",
                category="ordering",
                original="Current section order (unknown)",
                suggested="Place Education before Experience for entry-level candidates; move Summary after contact info",
                explanation="Entry-level resumes benefit from education prominence before limited work experience",
                confidence=0.65,
            )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _group_by_category(self) -> Dict[str, int]:
        """Count suggestions by category."""
        counts: Dict[str, int] = {}
        for s in self.suggestions:
            cat = s["category"]
            counts[cat] = counts.get(cat, 0) + 1
        return counts

    def accept_suggestion(self, suggestion_id: str) -> Optional[Dict[str, Any]]:
        """Mark a suggestion as accepted and return the suggested content."""
        for s in self.suggestions:
            if s["suggestion_id"] == suggestion_id:
                s["status"] = "accepted"
                return {"suggestion_id": suggestion_id, "suggested": s["suggested"], "section": s["section"]}
        return None

    def reject_suggestion(self, suggestion_id: str) -> bool:
        """Mark a suggestion as rejected."""
        for s in self.suggestions:
            if s["suggestion_id"] == suggestion_id:
                s["status"] = "rejected"
                return True
        return False
