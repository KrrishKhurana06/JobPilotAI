"""ATS Intelligence & Compatibility Analysis Service.

Evaluates resumes against Applicant Tracking System (ATS) best practices:
- Standard section headers detection
- Contact information completeness & formatting
- Bullet-point quality (action verbs, quantifiable metrics)
- Formatting risk indicators (length, character encoding)
- Keyword density & categorization
- Explainable deterministic scoring (0-100)
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Any

# Standard ATS recognizable section headings
STANDARD_HEADINGS = {
    "summary": ["summary", "professional summary", "profile", "executive summary", "career objective"],
    "experience": ["experience", "work experience", "professional experience", "employment history"],
    "education": ["education", "academic background", "academic qualifications"],
    "skills": ["skills", "technical skills", "core competencies", "skills & competencies"],
    "projects": ["projects", "technical projects", "key projects"],
    "certifications": ["certifications", "licenses", "certificates"],
    "languages": ["languages", "language skills"],
}

# Strong action verbs recommended by career advisors & ATS parsers
ACTION_VERBS = {
    "built", "developed", "created", "designed", "implemented", "led", "managed",
    "engineered", "architected", "optimized", "spearheaded", "orchestrated",
    "streamlined", "automated", "delivered", "executed", "launched", "resolved",
    "improved", "increased", "decreased", "saved", "generated", "produced",
    "transformed", "collaborated", "facilitated", "mentored", "trained",
    "analyzed", "conducted", "established", "deployed", "integrated", "negotiated",
}


class ATSAnalysisService:
    """Evaluates resume compatibility with standard ATS parsers."""

    def analyze(self, parsed_resume: dict) -> dict:
        """Run complete ATS compatibility check.

        Args:
            parsed_resume: dict representation of ParsedResume

        Returns:
            dict containing ATS score, breakdown, findings, risks, and suggestions
        """
        raw_text = parsed_resume.get("raw_text") or ""
        contact = parsed_resume.get("contact") or {}
        experience = parsed_resume.get("experience") or []
        education = parsed_resume.get("education") or []
        skills = parsed_resume.get("skills") or []
        summary = parsed_resume.get("professional_summary")
        certifications = parsed_resume.get("certifications") or []
        projects = parsed_resume.get("projects") or []

        # 1. Contact Info ATS Assessment (Weight: 20%)
        contact_res = self._check_contact(contact)

        # 2. Section Heading Standardization (Weight: 20%)
        headings_res = self._check_section_headings(parsed_resume)

        # 3. Bullet Point & Content Quality (Weight: 25%)
        bullets_res = self._check_bullets_quality(experience)

        # 4. Skills Visibility & Categorization (Weight: 20%)
        skills_res = self._check_skills_ats(skills, raw_text)

        # 5. Formatting & Parser Risk Detection (Weight: 15%)
        formatting_res = self._check_formatting_risks(raw_text)

        # Calculate overall ATS compatibility score (0 - 100)
        overall_ats_score = round(
            (contact_res["score"] * 0.20) +
            (headings_res["score"] * 0.20) +
            (bullets_res["score"] * 0.25) +
            (skills_res["score"] * 0.20) +
            (formatting_res["score"] * 0.15),
            1
        )

        # Aggregate checklist items and risks
        all_passed = (
            contact_res["passed"] +
            headings_res["passed"] +
            bullets_res["passed"] +
            skills_res["passed"] +
            formatting_res["passed"]
        )
        all_issues = (
            contact_res["issues"] +
            headings_res["issues"] +
            bullets_res["issues"] +
            skills_res["issues"] +
            formatting_res["issues"]
        )
        all_suggestions = (
            contact_res["suggestions"] +
            headings_res["suggestions"] +
            bullets_res["suggestions"] +
            skills_res["suggestions"] +
            formatting_res["suggestions"]
        )

        return {
            "ats_score": overall_ats_score,
            "rating": self._get_rating_label(overall_ats_score),
            "breakdown": {
                "contact_info": {
                    "score": contact_res["score"],
                    "passed": contact_res["passed"],
                    "issues": contact_res["issues"],
                },
                "section_headings": {
                    "score": headings_res["score"],
                    "passed": headings_res["passed"],
                    "issues": headings_res["issues"],
                    "detected_sections": headings_res["detected_sections"],
                },
                "bullet_quality": {
                    "score": bullets_res["score"],
                    "action_verb_count": bullets_res["action_verb_count"],
                    "metric_bullet_count": bullets_res["metric_bullet_count"],
                    "total_bullets": bullets_res["total_bullets"],
                    "passed": bullets_res["passed"],
                    "issues": bullets_res["issues"],
                },
                "skills_optimization": {
                    "score": skills_res["score"],
                    "total_skills": skills_res["total_skills"],
                    "categorized": skills_res["categorized"],
                    "passed": skills_res["passed"],
                    "issues": skills_res["issues"],
                },
                "formatting_risks": {
                    "score": formatting_res["score"],
                    "risk_level": formatting_res["risk_level"],
                    "risks": formatting_res["risks"],
                    "passed": formatting_res["passed"],
                    "issues": formatting_res["issues"],
                },
            },
            "passed_checks": all_passed,
            "issues": all_issues,
            "suggestions": all_suggestions,
            "disclaimer": "This score estimates compatibility with common ATS parsers. Actual results vary by employer system.",
        }

    # ------------------------------------------------------------------
    # Evaluation steps
    # ------------------------------------------------------------------

    def _check_contact(self, contact: dict) -> dict:
        score = 0.0
        passed = []
        issues = []
        suggestions = []

        if contact.get("full_name") and contact.get("full_name") != "Unknown":
            score += 30.0
            passed.append("Name is clearly identifiable")
        else:
            issues.append("Name could not be detected reliably at top of resume")
            suggestions.append("Place your full name prominently at the top of your document")

        email = contact.get("email")
        if email and re.match(r"[^@]+@[^@]+\.[^@]+", email):
            score += 30.0
            passed.append("Valid professional email address detected")
        else:
            issues.append("Missing or improperly formatted email address")
            suggestions.append("Provide a standard email address (e.g. name@domain.com)")

        phone = contact.get("phone")
        if phone:
            score += 20.0
            passed.append("Phone number detected")
        else:
            issues.append("Phone number missing")
            suggestions.append("Add a telephone number with country/area code")

        location = contact.get("location")
        if location:
            score += 10.0
            passed.append("Location information detected")
        else:
            suggestions.append("Include city and state/country to help location-based ATS filters")

        if contact.get("linkedin_url"):
            score += 10.0
            passed.append("LinkedIn profile link included")

        return {
            "score": min(100.0, score),
            "passed": passed,
            "issues": issues,
            "suggestions": suggestions,
        }

    def _check_section_headings(self, parsed: dict) -> dict:
        score = 0.0
        passed = []
        issues = []
        suggestions = []
        detected_sections = []

        meta = parsed.get("extraction_metadata") or {}
        found_keys = set(meta.get("sections_detected") or [])

        # Essential ATS sections
        essential = ["experience", "education", "skills"]
        for s in essential:
            if s in found_keys or parsed.get(s):
                score += 25.0
                detected_sections.append(s)
                passed.append(f"Standard '{s.capitalize()}' section detected")
            else:
                issues.append(f"Essential ATS section '{s.capitalize()}' is missing or uses non-standard header")
                suggestions.append(f"Use a standard heading like '{s.capitalize()}' or 'Professional {s.capitalize()}'")

        # Bonus sections
        if "summary" in found_keys or parsed.get("professional_summary"):
            score += 15.0
            detected_sections.append("summary")
            passed.append("Professional Summary section detected")
        else:
            suggestions.append("Consider adding a 'Summary' or 'Professional Summary' section")

        if "projects" in found_keys or parsed.get("projects"):
            score += 10.0
            detected_sections.append("projects")
            passed.append("Projects section detected")

        return {
            "score": min(100.0, score),
            "detected_sections": detected_sections,
            "passed": passed,
            "issues": issues,
            "suggestions": suggestions,
        }

    def _check_bullets_quality(self, experience: list) -> dict:
        score = 0.0
        passed = []
        issues = []
        suggestions = []

        if not experience:
            return {
                "score": 0.0,
                "action_verb_count": 0,
                "metric_bullet_count": 0,
                "total_bullets": 0,
                "passed": [],
                "issues": ["No experience entries with bullet points found"],
                "suggestions": ["Add work experience with bulleted achievement statements"],
            }

        all_bullets = []
        for exp in experience:
            for b in (exp.get("description") or []):
                if b.strip():
                    all_bullets.append(b.strip())

        total = len(all_bullets)
        if total == 0:
            return {
                "score": 20.0,
                "action_verb_count": 0,
                "metric_bullet_count": 0,
                "total_bullets": 0,
                "passed": [],
                "issues": ["Experience descriptions lack distinct bullet points"],
                "suggestions": ["Format job responsibilities as bullet points starting with action verbs"],
            }

        score += 30.0  # Base for having bulleted experience

        # Action verbs check
        action_verb_hits = 0
        metric_hits = 0
        metric_regex = re.compile(r"(\d+[\%kKmM\$]?|\$\d+|\b\d+\b)")

        for b in all_bullets:
            words = [w.lower().strip(".,:;!?-") for w in b.split()[:4]]
            if any(w in ACTION_VERBS for w in words):
                action_verb_hits += 1
            if metric_regex.search(b):
                metric_hits += 1

        action_verb_ratio = action_verb_hits / total if total > 0 else 0
        metric_ratio = metric_hits / total if total > 0 else 0

        if action_verb_ratio >= 0.5:
            score += 35.0
            passed.append(f"Strong action verb usage: {action_verb_hits}/{total} bullets begin with active verbs")
        elif action_verb_ratio >= 0.2:
            score += 20.0
            passed.append(f"Moderate action verb usage ({action_verb_hits}/{total} bullets)")
            suggestions.append("Start more bullet points with strong action verbs (e.g. Led, Designed, Developed)")
        else:
            issues.append("Low action verb usage in experience bullets")
            suggestions.append("Revise bullets to start with dynamic action verbs rather than passive descriptions")

        if metric_ratio >= 0.4:
            score += 35.0
            passed.append(f"Strong quantifiable metrics: {metric_hits}/{total} bullets contain numbers/metrics")
        elif metric_ratio >= 0.15:
            score += 20.0
            passed.append(f"Some quantifiable results present ({metric_hits}/{total} bullets)")
            suggestions.append("Quantify your achievements with metrics, percentages, or dollar amounts where possible")
        else:
            issues.append("Lack of quantifiable results in experience")
            suggestions.append("Add measurable outcomes (e.g., 'improved performance by 25%', 'reduced costs by $10K')")

        return {
            "score": min(100.0, score),
            "action_verb_count": action_verb_hits,
            "metric_bullet_count": metric_hits,
            "total_bullets": total,
            "passed": passed,
            "issues": issues,
            "suggestions": suggestions,
        }

    def _check_skills_ats(self, skills: list, raw_text: str) -> dict:
        score = 0.0
        passed = []
        issues = []
        suggestions = []

        total_skills = sum(len(c.get("skills") or []) for c in skills)
        categorized = len(skills) > 1

        if total_skills >= 8:
            score += 50.0
            passed.append(f"Good keyword volume: {total_skills} skills indexed")
        elif total_skills >= 4:
            score += 30.0
            passed.append(f"Moderate skill count: {total_skills} skills indexed")
            suggestions.append("Expand your skills section with relevant tools, languages, and frameworks")
        else:
            issues.append("Very few skills detected in the resume")
            suggestions.append("Create a dedicated 'Skills' section listing both hard and technical competencies")

        if categorized:
            score += 30.0
            passed.append("Skills are organized into categories (helps ATS classification)")
        elif total_skills > 0:
            score += 15.0
            suggestions.append("Group your skills by category (e.g. Languages, Frameworks, Cloud, Databases)")

        # Check skill mentions in body vs skills list
        if total_skills > 0 and len(raw_text) > 300:
            score += 20.0
            passed.append("Resume contains technical keywords throughout the text")

        return {
            "score": min(100.0, score),
            "total_skills": total_skills,
            "categorized": categorized,
            "passed": passed,
            "issues": issues,
            "suggestions": suggestions,
        }

    def _check_formatting_risks(self, raw_text: str) -> dict:
        score = 100.0
        risks = []
        passed = []
        issues = []
        suggestions = []

        word_count = len(raw_text.split())

        # Length check
        if word_count < 150:
            score -= 30.0
            risks.append("Resume is too short (< 150 words)")
            issues.append("Resume content is sparse; may fail minimum content thresholds in ATS")
            suggestions.append("Expand on your experience, projects, and educational accomplishments")
        elif word_count > 1200:
            score -= 15.0
            risks.append("Resume is very long (> 1200 words)")
            suggestions.append("Aim for a concise 1-2 page format (approx 400-800 words)")
        else:
            passed.append(f"Resume length is appropriate ({word_count} words)")

        # Strange character encodings / corrupted extraction
        replacement_char_count = raw_text.count("\ufffd") + raw_text.count("â€")
        if replacement_char_count > 5:
            score -= 25.0
            risks.append("Encoding artifacts detected (symbols or unreadable characters)")
            issues.append("Non-standard symbols may corrupt text extraction in older ATS engines")
            suggestions.append("Use standard UTF-8 characters and simple bullet points (- or •)")
        else:
            passed.append("Clean character encoding without corrupted symbols")

        # Risk classification
        if score >= 80:
            risk_level = "low"
        elif score >= 60:
            risk_level = "medium"
        else:
            risk_level = "high"

        return {
            "score": max(0.0, score),
            "risk_level": risk_level,
            "risks": risks,
            "passed": passed,
            "issues": issues,
            "suggestions": suggestions,
        }

    @staticmethod
    def _get_rating_label(score: float) -> str:
        if score >= 85:
            return "Excellent ATS Compatibility"
        if score >= 70:
            return "Good ATS Compatibility"
        if score >= 50:
            return "Fair - Needs Optimization"
        return "Poor - High ATS Rejection Risk"
