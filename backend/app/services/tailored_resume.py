"""Tailored Resume Generator

Generates job-specific resume versions by:
- Prioritizing relevant experience
- Matching skills to job requirements
- Maintaining the original resume structure
- Highlighting relevant projects and achievements

Factual-integrity guarantees:
- Only skills present in the master resume are emitted (never invented).
- Missing job skills are reported, never silently added.
- Experience/project content is copied verbatim from the master resume;
  tailoring only reorders entries by relevance.
"""

import re
from datetime import datetime
from typing import Dict, List, Optional, Any


def _clean_skills(values: Any) -> set:
    """Normalize a list of skill strings into a stripped set."""
    if not isinstance(values, (list, tuple, set)):
        return set()
    return {str(s).strip() for s in values if s and str(s).strip()}


class TailoredResumeGenerator:
    """Generates tailored resumes from master resume data"""

    def __init__(self, master_resume_data: Dict[str, Any],
                 job_requirements: Dict[str, Any]):
        self.original = master_resume_data or {}
        self.requirements = job_requirements or {}

        self.original_skills = _clean_skills(self.original.get("skills", []))

        # Accept either a flat 'skills' key or the analyzer's structured
        # output (required_skills / preferred_skills / technologies).
        # Used only for prioritization/reporting, never to fabricate content.
        target: set = set()
        target |= _clean_skills(self.requirements.get("skills"))
        target |= _clean_skills(self.requirements.get("required_skills"))
        target |= _clean_skills(self.requirements.get("preferred_skills"))
        target |= _clean_skills(self.requirements.get("technologies"))
        self.target_skills = target

        self.relevance_score = 0.0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(self) -> Dict[str, Any]:
        """Generate a tailored resume"""
        tailored = {
            "skills": self._tailor_skills(),
            "missing_skills": self.missing_skills(),
            "experience": self._tailor_experience(),
            "projects": self._tailor_projects(),
            "education": self.original.get("education", []),
            "certifications": self.original.get("certifications", []),
            "generated_at": datetime.now().isoformat(),
            "relevance_score": round(self.relevance_score, 4),
            "skill_match_percentage": round(self._calculate_skill_match(), 4),
        }
        return tailored

    def missing_skills(self) -> List[str]:
        """Job skills NOT present in the master resume.

        Reported so the user can address gaps themselves — these are never
        added to the tailored resume content.
        """
        if not self.target_skills:
            return []
        original_lower = {s.lower() for s in self.original_skills}
        return sorted(t for t in self.target_skills if t.lower() not in original_lower)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _tailor_skills(self) -> List[str]:
        """Prioritize skills relevant to the job (case-insensitive).

        Output contains only skills from the master resume: matched skills
        first, then the remaining master skills. Never invents skills.
        """
        original_lower = {s.lower(): s for s in self.original_skills}
        target_lower = {t.lower() for t in self.target_skills}

        if not target_lower:
            return sorted(self.original_skills)

        matched = [original_lower[l] for l in sorted(original_lower) if l in target_lower]
        others = [original_lower[l] for l in sorted(original_lower) if l not in target_lower]

        self.relevance_score = len(matched) / max(len(target_lower), 1) * 0.4

        return matched + others

    def _tailor_experience(self) -> List[Dict]:
        """Reorder experience to highlight most relevant items (verbatim content)."""
        experiences = self.original.get("experience", []) or []

        scored = []
        for exp in experiences:
            score = 0
            desc = exp.get("description") or ""
            if isinstance(desc, list):
                desc = " ".join(desc)
            desc = desc.lower()
            exp_title = (exp.get("title") or "").lower()
            company = (exp.get("company") or "").lower()

            for tech in self.target_skills:
                tech_lower = tech.lower()
                if tech_lower in desc or tech_lower in exp_title or tech_lower in company:
                    score += 1

            scored.append((score, exp))

        # Stable sort keeps original order for equal scores (deterministic).
        scored.sort(key=lambda x: x[0], reverse=True)

        return [exp for _, exp in scored]

    def _tailor_projects(self) -> List[Dict]:
        """Prioritize projects that demonstrate relevant skills (verbatim content)."""
        projects = self.original.get("projects", []) or []

        if not projects:
            return []

        target_lower = {t.lower() for t in self.target_skills}

        scored = []
        for proj in projects:
            score = 0
            techs = _clean_skills(proj.get("technologies", []))
            for tech in techs:
                if tech.lower() in target_lower:
                    score += 1
            scored.append((score, proj))

        scored.sort(key=lambda x: x[0], reverse=True)

        return [proj for _, proj in scored]

    def _calculate_skill_match(self) -> float:
        """Fraction of target skills present in the master resume."""
        if not self.target_skills:
            return 0.0
        original_lower = {s.lower() for s in self.original_skills}
        matched = sum(1 for t in self.target_skills if t.lower() in original_lower)
        return matched / len(self.target_skills)


def generate_tailored_resume(master_resume_data: Dict[str, Any],
                             job_requirements: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a tailored resume from master resume data"""
    generator = TailoredResumeGenerator(master_resume_data, job_requirements)
    return generator.generate()


def calculate_match_score(resume_skills: List[str],
                          job_required_skills: List[str],
                          job_preferred_skills: Optional[List[str]] = None) -> Dict[str, Any]:
    """Calculate match score between a resume and a job's skill requirements.

    Args:
        resume_skills: Skills extracted from the candidate's resume.
        job_required_skills: Skills the job requires.
        job_preferred_skills: Optional nice-to-have skills.

    Scoring:
        - Required-skill coverage contributes up to 80%.
        - Preferred-skill coverage contributes up to 20%.
        - No phantom base score: zero matches scores 0.0.
    """
    resume_set = _clean_skills(resume_skills)
    required_set = _clean_skills(job_required_skills)
    preferred_set = _clean_skills(job_preferred_skills)

    resume_lower = {s.lower() for s in resume_set}
    required_lower = {s.lower() for s in required_set}
    preferred_lower = {s.lower() for s in preferred_set}

    required_matched_lower = resume_lower & required_lower
    preferred_matched_lower = resume_lower & preferred_lower

    required_total = len(required_lower)

    if required_total:
        required_score = (len(required_matched_lower) / required_total) * 0.8
    else:
        required_score = 0.0
    preferred_score = (
        (len(preferred_matched_lower) / len(preferred_lower)) * 0.2
        if preferred_lower else 0.0
    )

    total_score = min(1.0, required_score + preferred_score)

    # Preserve original casing from the master resume for display.
    lower_to_display: Dict[str, str] = {}
    for s in sorted(resume_set):
        lower_to_display.setdefault(s.lower(), s)
    matched_display = [lower_to_display[l] for l in lower_to_display
                       if l in required_matched_lower | preferred_matched_lower]

    # Generate match reasons
    reasons = []
    for skill in sorted(required_matched_lower):
        reasons.append(f"Match on required skill: {skill}")
    for skill in sorted(preferred_matched_lower):
        reasons.append(f"Match on preferred skill: {skill}")

    return {
        "match_score": round(total_score, 4),
        "required_matched": len(required_matched_lower),
        "required_total": required_total,
        "preferred_matched": len(preferred_matched_lower),
        "preferred_total": len(preferred_lower),
        "matched_skills": matched_display,
        "missing_skills": sorted((required_lower - resume_lower)
                                 | (preferred_lower - resume_lower)),
        "missing_required_skills": sorted(required_lower - resume_lower),
        "missing_preferred_skills": sorted(preferred_lower - resume_lower),
        "match_reasons": reasons[:10],  # Top 10 reasons
    }

