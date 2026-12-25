"""Resume Quality Analysis Service.

Deterministic, explainable scoring of parsed resume data.
Scores each section and generates an overall quality score.
No LLM calls - all scoring is rule-based and transparent.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Any
import re


class ResumeAnalysisService:
    """Analyzes parsed resume data for quality and completeness."""

    # Weights for overall score (must sum to 1.0)
    SECTION_WEIGHTS = {
        "contact": 0.10,
        "summary": 0.10,
        "education": 0.15,
        "experience": 0.20,
        "projects": 0.10,
        "skills": 0.15,
        "certifications": 0.10,
        "languages": 0.05,
        "achievements": 0.05,
    }

    # Required sections for a complete resume
    REQUIRED_SECTIONS = ["contact", "summary", "education", "experience", "skills"]
    OPTIONAL_SECTIONS = ["projects", "certifications", "languages", "achievements"]

    # High-value keywords that add to readability and impact
    IMPACT_VERBS = {
        "developed", "built", "created", "designed", "implemented", "led",
        "managed", "delivered", "improved", "increased", "reduced", "launched",
        "optimized", "automated", "deployed", "architected", "engineered",
        "resolved", "streamlined", "increased", "decreased", "saved", "generated",
    }

    def analyze(
        self,
        parsed_resume: dict,
    ) -> dict:
        """Analyze a parsed resume and return quality scores.

        Args:
            parsed_resume: dict from ParsedResume.model_dump()

        Returns:
            dict with overall score, section scores, strengths,
            weaknesses, missing sections, and recommendations
        """
        contact = parsed_resume.get("contact") or {}
        education = parsed_resume.get("education") or []
        experience = parsed_resume.get("experience") or []
        projects = parsed_resume.get("projects") or []
        skills = parsed_resume.get("skills") or []
        certifications = parsed_resume.get("certifications") or []
        languages = parsed_resume.get("languages") or []
        summary = parsed_resume.get("professional_summary")
        raw_text = parsed_resume.get("raw_text") or ""

        # Section-wise scores
        contact_score = self._score_contact(contact)
        summary_score = self._score_summary(summary)
        education_score = self._score_education(education)
        experience_score = self._score_experience(experience)
        projects_score = self._score_projects(projects)
        skills_score = self._score_skills(skills)
        certifications_score = self._score_certifications(certifications)
        languages_score = self._score_languages(languages)

        section_scores = {
            "contact": contact_score,
            "summary": summary_score,
            "education": education_score,
            "experience": experience_score,
            "projects": projects_score,
            "skills": skills_score,
            "certifications": certifications_score,
            "languages": languages_score,
        }

        # Achievements score (inferred from experience bullets)
        achievements_score = self._score_achievements(experience)

        # Compute overall score (weighted average)
        weighted_sum = 0.0
        total_weight = 0.0
        for section, weight in self.SECTION_WEIGHTS.items():
            if section == "achievements":
                continue
            weighted_sum += section_scores[section]["score"] * weight
            total_weight += weight

        # Include achievements as bonus weight
        achievements_weight = 0.05
        weighted_sum += achievements_score * achievements_weight
        total_weight += achievements_weight

        overall_score = round((weighted_sum / total_weight) * 100, 1) if total_weight > 0 else 0.0

        # Determine missing sections
        missing_sections = self._identify_missing_sections(
            contact, summary, education, experience, projects,
            skills, certifications, languages, achievements_score
        )

        # Identify strengths and weaknesses
        strengths = self._identify_strengths(section_scores, contact, education, experience, projects, skills)
        weaknesses = self._identify_weaknesses(section_scores, missing_sections, education, experience, skills)
        recommendations = self._generate_recommendations(
            section_scores, missing_sections, education, experience, projects, skills
        )

        # Readability assessment
        readability = self._assess_readability(raw_text)

        return {
            "overall_score": round(overall_score, 1),
            "section_scores": section_scores,
            "achievements_score": round(achievements_score * 100, 1),
            "missing_sections": missing_sections,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "recommendations": recommendations,
            "readability": readability,
            "total_sections": len(self.REQUIRED_SECTIONS) + len(self.OPTIONAL_SECTIONS),
            "sections_present": len([
                s for s, data in section_scores.items()
                if data.get("present", False)
            ]),
        }

    # ------------------------------------------------------------------
    # Individual section scorers
    # ------------------------------------------------------------------

    def _score_contact(self, contact: dict) -> dict:
        """Score contact information completeness."""
        score = 0.0
        checks = []

        name = contact.get("full_name")
        email = contact.get("email")
        phone = contact.get("phone")
        location = contact.get("location")
        linkedin = contact.get("linkedin_url")

        present = bool(name and email)

        if name:
            score += 0.4
            checks.append("Name present")
        if email:
            score += 0.3
            checks.append("Email present")
        if phone:
            score += 0.15
            checks.append("Phone present")
        if location:
            score += 0.1
            checks.append("Location present")
        if linkedin:
            score += 0.05
            checks.append("LinkedIn profile present")

        return {
            "score": min(1.0, score),
            "present": present,
            "max_score": 1.0,
            "checks": checks,
        }

    def _score_summary(self, summary: Optional[str]) -> dict:
        """Score professional summary."""
        score = 0.0
        checks = []
        present = bool(summary and summary.strip())

        if present:
            text = summary.strip()
            word_count = len(text.split())
            if word_count >= 30:
                score = 1.0
                checks.append("Summary is substantive (30+ words)")
            elif word_count >= 15:
                score = 0.7
                checks.append("Summary is present but could be more detailed")
            else:
                score = 0.4
                checks.append("Summary is too brief")

        return {
            "score": score,
            "present": present,
            "max_score": 1.0,
            "checks": checks,
        }

    def _score_education(self, education: list) -> dict:
        """Score education section."""
        score = 0.0
        checks = []
        present = bool(education)

        if education:
            base_score = 0.6
            degree_check = 0.2
            year_check = 0.1
            gpa_check = 0.1

            for edu in education:
                if edu.get("degree"):
                    score += degree_check / len(education)
                if edu.get("graduation_year"):
                    score += year_check / len(education)
                if edu.get("gpa") is not None:
                    score += gpa_check / len(education)

            score = base_score + min(score, 0.4)

            checks.append(f"{len(education)} education entry(ies)")
        else:
            score = 0.0
            checks.append("No education entries")

        return {
            "score": min(1.0, score),
            "present": present,
            "max_score": 1.0,
            "checks": checks,
        }

    def _score_experience(self, experience: list) -> dict:
        """Score work experience section."""
        score = 0.0
        checks = []
        present = bool(experience)

        if experience:
            base = 0.5
            bullets_score = 0.3
            dates_score = 0.2

            total_bullets = sum(len(exp.get("description") or []) for exp in experience)
            bullets_per_exp = total_bullets / len(experience) if experience else 0

            score = base
            if bullets_per_exp >= 3:
                score += bullets_score
                checks.append(f"Strong bullet points ({int(bullets_per_exp)} avg per role)")
            elif bullets_per_exp >= 1:
                score += bullets_score * 0.5
                checks.append(f"Moderate bullet points ({int(bullets_per_exp)} avg per role)")

            # Date presence
            dated_count = sum(1 for exp in experience if exp.get("start_date") or exp.get("end_date"))
            if dated_count >= len(experience) * 0.8:
                score += dates_score
                checks.append("Most roles have date ranges")
            elif dated_count > 0:
                score += dates_score * 0.5
                checks.append("Some roles have date ranges")

            checks.append(f"{len(experience)} experience entry(ies)")
        else:
            score = 0.0
            checks.append("No experience entries")

        return {
            "score": min(1.0, score),
            "present": present,
            "max_score": 1.0,
            "checks": checks,
        }

    def _score_projects(self, projects: list) -> dict:
        """Score projects section."""
        score = 0.0
        checks = []
        present = bool(projects)

        if projects:
            score = 0.5
            if len(projects) >= 3:
                score += 0.3
                checks.append(f"{len(projects)} projects listed")
            else:
                score += 0.2
                checks.append(f"{len(projects)} project(s) listed")

            # Check for technologies
            tech_count = sum(len(p.get("technologies") or []) for p in projects)
            if tech_count > 0:
                score += min(0.2, tech_count * 0.05)
                checks.append(f"{tech_count} technology mentions")
        else:
            score = 0.0
            checks.append("No projects listed")

        return {
            "score": min(1.0, score),
            "present": present,
            "max_score": 1.0,
            "checks": checks,
        }

    def _score_skills(self, skills: list) -> dict:
        """Score skills section."""
        score = 0.0
        checks = []
        present = bool(skills)

        if skills:
            all_skills = [s for cat in skills for s in (cat.get("skills") or [])]
            tech_cats = [c for c in skills if c.get("category") in ("Technical", "technical")]

            score = 0.4  # Base for having a skills section
            if len(all_skills) >= 10:
                score += 0.3
                checks.append(f"{len(all_skills)} skills listed")
            elif len(all_skills) >= 5:
                score += 0.2
                checks.append(f"{len(all_skills)} skills listed")

            if tech_cats:
                score += min(0.3, len(tech_cats) * 0.15)
                checks.append(f"{len(tech_cats)} skill category(ies)")
        else:
            score = 0.0
            checks.append("No skills section")

        return {
            "score": min(1.0, score),
            "present": present,
            "max_score": 1.0,
            "checks": checks,
        }

    def _score_certifications(self, certifications: list) -> dict:
        """Score certifications section."""
        score = 0.0
        checks = []
        present = bool(certifications)

        if certifications:
            score = min(1.0, 0.4 + len(certifications) * 0.2)
            checks.append(f"{len(certifications)} certification(s)")
        else:
            checks.append("No certifications listed")

        return {
            "score": score,
            "present": present,
            "max_score": 1.0,
            "checks": checks,
        }

    def _score_languages(self, languages: list) -> dict:
        """Score languages section."""
        score = 0.0
        checks = []
        present = bool(languages)

        if languages:
            score = min(1.0, 0.4 + len(languages) * 0.3)
            checks.append(f"{len(languages)} language(s)")
        else:
            checks.append("No languages listed")

        return {
            "score": score,
            "present": present,
            "max_score": 1.0,
            "checks": checks,
        }

    def _score_achievements(self, experience: list) -> float:
        """Score achievements based on quantified impact in experience bullets."""
        score = 0.0
        achievement_patterns = [
            r"\d+%",           # percentages
            r"\$\d+",          # dollar amounts
            r"\b\d+(?:k|K|m|M)\b",  # thousands/millions
            r"increased|decreased|reduced|improved|optimized|saved|generated|launched|delivered",
        ]
        compiled = [re.compile(p, re.I) for p in achievement_patterns]

        total_bullets = 0
        bullets_with_achievements = 0

        for exp in experience:
            bullets = exp.get("description") or []
            for bullet in bullets:
                total_bullets += 1
                if any(p.search(bullet) for p in compiled):
                    bullets_with_achievements += 1

        if total_bullets > 0:
            score = bullets_with_achievements / total_bullets
        return score

    # ------------------------------------------------------------------
    # Diagnostics
    # ------------------------------------------------------------------

    def _identify_missing_sections(
        self,
        contact: dict,
        summary: Optional[str],
        education: list,
        experience: list,
        projects: list,
        skills: list,
        certifications: list,
        languages: list,
        achievements_score: float,
    ) -> List[str]:
        missing: List[str] = []

        if not contact.get("full_name"):
            missing.append("contact_information")
        if not summary:
            missing.append("professional_summary")
        if not education:
            missing.append("education")
        if not experience:
            missing.append("work_experience")
        if not skills:
            missing.append("skills")
        if not projects:
            missing.append("projects")
        if not certifications:
            missing.append("certifications")
        if not languages:
            missing.append("languages")

        return missing

    def _identify_strengths(
        self,
        section_scores: dict,
        contact: dict,
        education: list,
        experience: list,
        projects: list,
        skills: list,
    ) -> List[str]:
        strengths: List[str] = []

        if section_scores.get("contact", {}).get("score", 0) >= 0.8:
            strengths.append("Complete contact information")
        if section_scores.get("education", {}).get("score", 0) >= 0.8:
            strengths.append("Well-documented education background")
        if section_scores.get("experience", {}).get("score", 0) >= 0.8:
            strengths.append("Strong work experience with detailed descriptions")
        if section_scores.get("skills", {}).get("score", 0) >= 0.8:
            strengths.append("Comprehensive skills section")
        if section_scores.get("projects", {}).get("score", 0) >= 0.7:
            strengths.append("Notable project portfolio")
        if section_scores.get("certifications", {}).get("score", 0) >= 0.6:
            strengths.append("Professional certifications present")

        if experience:
            avg_bullets = sum(len(e.get("description") or []) for e in experience) / len(experience)
            if avg_bullets >= 3:
                strengths.append(f"Rich experience details ({int(avg_bullets)} bullets per role)")

        return strengths

    def _identify_weaknesses(
        self,
        section_scores: dict,
        missing_sections: List[str],
        education: list,
        experience: list,
        skills: list,
    ) -> List[str]:
        weaknesses: List[str] = []

        for section, score_data in section_scores.items():
            score = score_data.get("score", 0)
            if 0 < score < 0.5:
                weaknesses.append(f"Section needs improvement: {section}")

        if "professional_summary" in missing_sections:
            weaknesses.append("Missing professional summary - employers value this section")
        if "skills" in missing_sections:
            weaknesses.append("Missing skills section - critical for ATS filtering")
        if not experience:
            weaknesses.append("No work experience listed")
        if education and not any(e.get("graduation_year") for e in education):
            weaknesses.append("Education entries lack graduation years")

        return weaknesses

    def _generate_recommendations(
        self,
        section_scores: dict,
        missing_sections: List[str],
        education: list,
        experience: list,
        projects: list,
        skills: list,
    ) -> List[str]:
        recommendations: List[str] = []

        if "contact_information" in missing_sections:
            recommendations.append("Add complete contact information (name, email, phone, location)")
        if "professional_summary" in missing_sections:
            recommendations.append("Add a professional summary (30+ words) highlighting your expertise")
        if "skills" in missing_sections:
            recommendations.append("Add a skills section with technical and soft skills categorized")
        if "work_experience" in missing_sections:
            recommendations.append("Add work experience with company names, roles, and bullet points")
        if "education" in missing_sections:
            recommendations.append("Add education details with degrees and graduation years")

        summary_present = section_scores.get("summary", {}).get("present", False)
        summary_score = section_scores.get("summary", {}).get("score", 0)

        if section_scores.get("summary", {}).get("score", 0) < 0.7 and summary_present:
            recommendations.append("Expand your professional summary to be more descriptive")

        if experience:
            low_bullet_roles = [
                e for e in experience
                if len(e.get("description") or []) < 3
            ]
            if low_bullet_roles:
                recommendations.append(
                    f"Add more bullet points to {len(low_bullet_roles)} role(s) with less than 3 descriptions"
                )

        if skills:
            tech_cats = [c for c in skills if c.get("category") in ("Technical", "technical")]
            if not tech_cats:
                recommendations.append("Categorize skills (e.g., Technical, Soft, Tools)")

        if not projects:
            recommendations.append("Consider adding personal or academic projects to showcase practical skills")

        if not recommendations:
            recommendations.append("Resume looks well-structured. Consider adding quantifiable achievements to strengthen it further.")

        return recommendations

    def _assess_readability(self, raw_text: str) -> dict:
        """Basic readability assessment."""
        if not raw_text.strip():
            return {
                "word_count": 0,
                "sentence_count": 0,
                "avg_words_per_sentence": 0,
                "readability_level": "unknown",
            }

        words = raw_text.split()
        sentences = [s for s in re.split(r"[.!?]+", raw_text) if s.strip()]
        word_count = len(words)
        sentence_count = len(sentences)
        avg_words = word_count / sentence_count if sentence_count > 0 else 0

        if avg_words <= 15:
            level = "easy"
        elif avg_words <= 25:
            level = "moderate"
        else:
            level = "complex"

        return {
            "word_count": word_count,
            "sentence_count": sentence_count,
            "avg_words_per_sentence": round(avg_words, 1),
            "readability_level": level,
        }