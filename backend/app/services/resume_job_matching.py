"""Job-Resume Matching Service.

Matches structured parsed resume data against job descriptions using
deterministic, rule-based scoring. No external AI APIs required.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

from sqlalchemy.orm import Session

from ..models.models import JobListing, MasterResume
from ..schemas.resume_analysis import JobMatchResponse


def _tokens(text: str) -> set:
    """Lowercase word tokens minus common stopwords."""
    if not text:
        return set()
    stopwords = {
        "the", "and", "for", "with", "of", "a", "an", "in", "to", "senior",
        "junior", "lead", "principal", "staff", "mid", "entry", "level",
        "is", "are", "was", "were", "be", "been", "being", "have", "has",
        "had", "do", "does", "did", "will", "would", "could", "should",
        "may", "might", "must", "shall", "can", "at", "by", "or", "from",
        "as", "it", "its", "this", "that", "these", "those", "on", "of",
    }
    return {t for t in re.findall(r"[a-z0-9+#.]+", text.lower()) if t not in stopwords}


def _token_overlap(set_a: set, set_b: set) -> float:
    """|intersection| / |smaller set| - 1.0 when smaller set is contained."""
    if not set_a or not set_b:
        return 0.0
    intersection = set_a & set_b
    return len(intersection) / min(len(set_a), len(set_b))


class ResumeJobMatchingService:
    """Deterministic matching between parsed resumes and job descriptions."""

    # Weight per component (sums to 1.0)
    COMPONENT_WEIGHTS = {
        "skills": 0.40,
        "experience": 0.25,
        "education": 0.15,
        "projects": 0.10,
        "keywords": 0.10,
    }

    def __init__(self, db: Session):
        self.db = db

    def match_resume_to_job(
        self,
        resume_id: str,
        job_id: str,
    ) -> JobMatchResponse:
        """Match a parsed resume against a job description.

        Returns a JobMatchResponse with score, matched skills, missing skills,
        and improvement recommendations.
        """
        resume = self.db.query(MasterResume).filter(MasterResume.id == resume_id).first()
        if not resume:
            raise ValueError(f"Resume {resume_id} not found")

        job = self.db.query(JobListing).filter(JobListing.id == job_id).first()
        if not job:
            raise ValueError(f"Job {job_id} not found")

        parsed_data = resume.parsed_structured_data or {}
        raw_text = resume.extracted_text or ""

        # Extract candidate data
        skills_cats = parsed_data.get("skills") or []
        candidate_skills = [s.lower() for cat in skills_cats for s in (cat.get("skills") or [])]
        experience = parsed_data.get("experience") or []
        education = parsed_data.get("education") or []
        projects = parsed_data.get("projects") or []
        certifications = parsed_data.get("certifications") or []

        # Job-side data
        job_desc = job.description or ""
        job_requirements = job.requirements or ""
        job_skills = getattr(job, "skills_required", None) or []
        if isinstance(job_skills, str):
            job_skills = [job_skills]

        # If job has no explicit skills list, extract skills from job text
        if not job_skills:
            from .resume_parser import TECH_SKILL_VOCAB, SOFT_SKILL_VOCAB
            combined_job_text = f"{job_desc} {job_requirements}".lower()
            extracted_job_skills = []
            for skill in TECH_SKILL_VOCAB:
                if re.search(r"(?<![\w+#])" + re.escape(skill) + r"(?![\w+#])", combined_job_text):
                    if skill not in extracted_job_skills:
                        extracted_job_skills.append(skill)
            for skill in SOFT_SKILL_VOCAB:
                if re.search(r"(?<![\w])" + re.escape(skill) + r"(?![\w])", combined_job_text):
                    if skill not in extracted_job_skills:
                        extracted_job_skills.append(skill)
            job_skills = extracted_job_skills

        # Component scoring
        skills_score, matched_skills, missing_skills = self._score_skills(
            candidate_skills, job_skills, raw_text
        )
        experience_score, experience_detail = self._score_experience(experience, job_desc)
        education_score, education_detail = self._score_education(education, job_desc)
        projects_score, projects_detail = self._score_projects(projects, job_desc)
        keyword_score, matched_kw, missing_kw = self._score_keywords(
            raw_text, job_desc, job_requirements
        )

        components = {
            "skills": (skills_score, True),
            "experience": (experience_score, True),
            "education": (education_score, True),
            "projects": (projects_score, True),
            "keywords": (keyword_score, True),
        }

        total_weight = 0.0
        weighted_sum = 0.0
        for name, weight in self.COMPONENT_WEIGHTS.items():
            score, _ = components[name]
            total_weight += weight
            weighted_sum += weight * score

        overall_score = round((weighted_sum / total_weight) * 100.0, 1) if total_weight > 0 else 0.0

        # Build explanation
        explanation = self._build_explanation(
            matched_skills, missing_skills, skills_score,
            experience_score, education_score, projects_score, keyword_score
        )

        # Build recommendations
        recommendations = self._build_recommendations(
            missing_skills, skills_score, experience_score, education_score, projects_score
        )

        # Skill gaps
        skill_gaps = missing_skills[:8]

        return JobMatchResponse(
            job_id=job_id,
            job_title=job.title,
            company_name=job.company_name,
            match_score=overall_score,
            match_breakdown={
                "skills": round(skills_score * 100, 1),
                "experience": round(experience_score * 100, 1),
                "education": round(education_score * 100, 1),
                "projects": round(projects_score * 100, 1),
                "keywords": round(keyword_score * 100, 1),
            },
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            matched_keywords=matched_kw,
            missing_keywords=missing_kw,
            explanation=explanation,
            skill_gaps=skill_gaps,
            improvement_recommendations=recommendations,
        )

    # ------------------------------------------------------------------
    # Component scorers
    # ------------------------------------------------------------------

    def _score_skills(
        self,
        candidate_skills: List[str],
        job_skills: List[str],
        resume_text: str,
    ) -> Tuple[float, List[str], List[str]]:
        """Score skill matching between candidate and job requirements."""
        resume_tokens = _tokens(resume_text)

        matched: List[str] = []
        missing: List[str] = []

        # Check explicit job skills against candidate skills
        for js in job_skills:
            js_lower = js.strip().lower()
            if not js_lower:
                continue
            # Direct match with candidate's parsed skills
            direct = js_lower in candidate_skills
            # Or the skill appears in the raw resume text
            in_resume_text = js_lower in resume_text.lower()
            if direct or in_resume_text:
                matched.append(js_lower)
            else:
                missing.append(js_lower)

        if job_skills:
            score = len(matched) / len(job_skills)
        else:
            # No explicit skills listed - judge by description overlap
            desc_matched = [s for s in candidate_skills if s in resume_tokens]
            score = min(1.0, 0.3 * len(desc_matched))

        return score, matched, missing

    def _score_experience(
        self,
        experience: List[dict],
        job_desc: str,
    ) -> Tuple[float, Dict[str, Any]]:
        """Score experience relevance."""
        if not experience:
            return 0.0, {"entries": 0, "total_years": 0}

        total_entries = len(experience)
        years = 0.0
        for exp in experience:
            start = exp.get("start_date")
            end = exp.get("end_date")
            if start:
                try:
                    y = int(re.search(r"\d{4}", str(start)).group(0))
                    ey = int(re.search(r"\d{4}", str(end or "present")).group(0)) if end else 2026
                    years += max(0, ey - y)
                except (ValueError, AttributeError):
                    pass

        job_desc_lower = job_desc.lower()
        # Check for experience level keywords in job description
        senior_keywords = {"senior", "lead", "principal", "staff", "5+", "years"}
        exp_level = "entry"
        for kw in senior_keywords:
            if kw in job_desc_lower:
                exp_level = "senior"
                break

        # Score based on years vs job expectation
        if exp_level == "senior":
            if years >= 5:
                score = 1.0
            elif years >= 3:
                score = 0.7
            elif years >= 1:
                score = 0.4
            else:
                score = 0.2
        else:
            if years >= 1:
                score = 1.0
            elif years > 0:
                score = 0.7
            else:
                score = 0.4  # Still some credit for having experience entries

        return score, {
            "entries": total_entries,
            "total_years": round(years, 1),
            "experience_level": exp_level,
        }

    def _score_education(
        self,
        education: List[dict],
        job_desc: str,
    ) -> Tuple[float, Dict[str, Any]]:
        """Score education compatibility."""
        if not education:
            return 0.0, {"entries": 0}

        job_desc_lower = job_desc.lower()
        has_degree_req = any(kw in job_desc_lower for kw in ["bachelor", "master", "degree", "phd", "b.s", "m.s"])

        score = 0.5  # Base for having education
        highest_level = 0

        for edu in education:
            degree = (edu.get("degree") or "").lower()
            if any(kw in degree for kw in ["phd", "doctorate"]):
                highest_level = max(highest_level, 4)
            elif any(kw in degree for kw in ["master", "m.s", "m.s.", "mba"]):
                highest_level = max(highest_level, 3)
            elif any(kw in degree for kw in ["bachelor", "b.s", "b.s.", "b.tech"]):
                highest_level = max(highest_level, 2)

        if has_degree_req:
            if highest_level >= 2:
                score += 0.5
            elif highest_level >= 1:
                score += 0.25
        else:
            score += 0.3

        return min(1.0, score), {
            "entries": len(education),
            "highest_level": highest_level,
        }

    def _score_projects(
        self,
        projects: List[dict],
        job_desc: str,
    ) -> Tuple[float, Dict[str, Any]]:
        """Score project relevance."""
        if not projects:
            return 0.0, {"count": 0}

        job_tokens = _tokens(job_desc)
        relevant_count = 0

        for proj in projects:
            proj_text = " ".join([
                proj.get("name", ""),
                proj.get("description", ""),
                " ".join(proj.get("technologies") or []),
            ])
            proj_tokens = _tokens(proj_text)
            if proj_tokens and _token_overlap(proj_tokens, job_tokens) >= 0.3:
                relevant_count += 1

        total = len(projects)
        score = min(1.0, (relevant_count / total) if total > 0 else 0.0)
        score = max(score, 0.4 if total > 0 else 0.0)  # Base credit for having projects

        return score, {
            "count": total,
            "relevant": relevant_count,
        }

    def _score_keywords(
        self,
        raw_text: str,
        job_desc: str,
        job_requirements: str,
    ) -> Tuple[float, List[str], List[str]]:
        """Score keyword coverage between resume and job."""
        combined = f"{job_desc}\n{job_requirements}".lower()
        job_tokens = _tokens(combined)

        # Extract significant nouns/terms from job
        job_keywords = set()
        for token in job_tokens:
            if len(token) >= 4:
                job_keywords.add(token)

        # Filter out common words
        common = {"experience", "skills", "work", "team", "company", "job", "role"}
        job_keywords -= common

        resume_text = raw_text.lower()
        matched = [kw for kw in job_keywords if kw in resume_text]
        missing = [kw for kw in job_keywords if kw not in resume_text]

        if job_keywords:
            score = len(matched) / len(job_keywords)
        else:
            score = 0.5
            matched = []
            missing = []

        return score, sorted(matched)[:15], sorted(missing)[:15]

    # ------------------------------------------------------------------
    # Explanations & recommendations
    # ------------------------------------------------------------------

    def _build_explanation(
        self,
        matched_skills: List[str],
        missing_skills: List[str],
        skills_score: float,
        experience_score: float,
        education_score: float,
        projects_score: float,
        keyword_score: float,
    ) -> List[str]:
        explanation: List[str] = []

        if matched_skills:
            explanation.append(
                f"Skills matched ({len(matched_skills)}): "
                f"{', '.join(matched_skills[:6])}"
            )
        if missing_skills:
            explanation.append(
                f"Missing skills ({len(missing_skills)}): "
                f"{', '.join(missing_skills[:6])}"
            )
        if skills_score >= 0.7:
            explanation.append("Strong skills alignment with job requirements")
        elif skills_score < 0.4:
            explanation.append("Significant skill gaps vs job requirements")

        if experience_score >= 0.7:
            explanation.append("Relevant work experience level")
        elif experience_score < 0.4:
            explanation.append("Limited relevant experience")

        if education_score >= 0.8:
            explanation.append("Education meets or exceeds job requirements")
        elif education_score < 0.5:
            explanation.append("Education gaps relative to job requirements")

        if projects_score >= 0.7:
            explanation.append("Projects demonstrate relevant technical work")

        if keyword_score >= 0.6:
            explanation.append("Good keyword coverage throughout resume text")

        return explanation

    def _build_recommendations(
        self,
        missing_skills: List[str],
        skills_score: float,
        experience_score: float,
        education_score: float,
        projects_score: float,
    ) -> List[str]:
        recommendations: List[str] = []

        if missing_skills:
            recommendations.append(
                f"Develop or highlight these missing skills: "
                f"{', '.join(missing_skills[:5])}"
            )

        if skills_score < 0.6:
            recommendations.append(
                "Expand your skills section with technologies mentioned in the job posting"
            )

        if experience_score < 0.6:
            recommendations.append(
                "Add more detailed descriptions of relevant work experience"
            )

        if education_score < 0.6:
            recommendations.append(
                "Ensure your education section clearly states degrees and institutions"
            )

        if projects_score < 0.6:
            recommendations.append(
                "Add projects that demonstrate skills required for this role"
            )

        if not recommendations:
            recommendations.append(
                "Your resume is well-aligned with this job. Continue highlighting your strongest qualifications."
            )

        return recommendations
