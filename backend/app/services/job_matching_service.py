"""Deterministic job matching service (Phase 4 foundation).

Transparent, rule-based scoring - no LLM calls, no random values. Every
component score is explainable and the reasoning is persisted to
``JobListing.match_reasons`` as a list of human-readable strings.

Design rules:
- A match score comes ONLY from the weighted component calculation below.
- Missing profile information (no skills listed, no salary preference...)
  is NEVER treated as a negative qualification: the component is marked
  unavailable and its weight is redistributed across available components.
- Excluded companies (from JobPreferences.excluded_companies) force the
  overall score to 0 with an explicit reason.
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from ..models.models import JobListing, JobPreferences, UserProfile

# Weight per component (sums to 1.0). Availability-based renormalization
# happens at aggregation time.
COMPONENT_WEIGHTS = {
    "role": 0.30,
    "skills": 0.30,
    "location": 0.15,
    "work_mode": 0.10,
    "employment_type": 0.10,
    "salary": 0.05,
}

# Common noise words removed from role tokens
_STOPWORDS = {
    "the", "and", "for", "with", "of", "a", "an", "in", "to", "senior",
    "junior", "lead", "principal", "staff", "mid", "entry", "level",
}


def _tokens(text: str) -> List[str]:
    """Lowercase word tokens minus stopwords."""
    if not text:
        return []
    return [t for t in re.findall(r"[a-z0-9+#.]+", text.lower()) if t not in _STOPWORDS]


def _token_overlap(set_a: set, set_b: set) -> float:
    """|intersection| / |smaller set| - 1.0 when the smaller set is contained."""
    if not set_a or not set_b:
        return 0.0
    intersection = set_a & set_b
    return len(intersection) / min(len(set_a), len(set_b))


class JobMatchingService:
    """Scores JobListings against a user's profile and preferences."""

    def __init__(self, profile: UserProfile, preferences: Optional[JobPreferences],
                 resume_skills: Optional[List[str]] = None):
        self.profile = profile
        self.preferences = preferences
        # Skills come from the profile plus (optionally) the master resume
        self.user_skills: List[str] = []
        seen = set()
        for source in ([profile.skills] if profile.skills else []) + ([resume_skills] if resume_skills else []):
            for skill in (source or []):
                s = str(skill).strip().lower()
                if s and s not in seen:
                    seen.add(s)
                    self.user_skills.append(s)

        self.target_roles: List[str] = (
            list(preferences.target_roles or []) if preferences else []
        )
        self.desired_locations: List[str] = (
            list(preferences.desired_locations or []) if preferences else []
        )
        self.job_types: List[str] = (
            [str(t).lower() for t in (preferences.job_types or [])] if preferences else []
        )
        self.remote_only: bool = bool(preferences.remote_only) if preferences else False
        self.min_salary: Optional[int] = (
            int(preferences.min_salary) if preferences and preferences.min_salary else None
        )
        self.excluded_companies: List[str] = (
            [str(c).lower() for c in (preferences.excluded_companies or [])] if preferences else []
        )

    # ------------------------------------------------------------------
    # Components - each returns (score 0..1, available bool, detail dict)
    # ------------------------------------------------------------------
    def score_role(self, job: JobListing) -> Tuple[float, bool, Dict[str, Any]]:
        if not self.target_roles or not job.title:
            return 0.0, False, {}

        role_tokens = set()
        for role in self.target_roles:
            role_tokens.update(_tokens(role))
        title_tokens = set(_tokens(job.title))
        desc_tokens = set(_tokens(job.description or ""))

        if not role_tokens:
            return 0.0, False, {}

        title_score = _token_overlap(role_tokens, title_tokens)
        # Description supports but never dominates the title signal
        desc_score = _token_overlap(role_tokens, desc_tokens) * 0.3
        score = min(1.0, title_score + desc_score)
        return (
            score,
            True,
            {
                "role_relevance": round(score, 3),
                "matched_role_tokens": sorted(role_tokens & (title_tokens | desc_tokens)),
            },
        )

    def score_skills(self, job: JobListing) -> Tuple[float, bool, Dict[str, Any]]:
        if not self.user_skills:
            # No user skills known -> cannot judge; neutral, not negative
            return 0.0, False, {}

        job_skills = [str(s).strip().lower() for s in (job.skills_required or []) if s]
        desc_tokens = set(_tokens(job.description or ""))

        matched, missing = [], []
        for skill in job_skills:
            skill_tokens = set(_tokens(skill))
            in_profile = skill in self.user_skills or (
                skill_tokens and skill_tokens.issubset(set(self.user_skills))
            )
            if in_profile:
                matched.append(skill)
            else:
                missing.append(skill)

        # Skills evidenced in the description also count as matched signals
        desc_matched = [s for s in self.user_skills if s in desc_tokens]

        if job_skills:
            score = len(matched) / len(job_skills)
        else:
            # Job lists no explicit skills: judge by description evidence only
            score = min(1.0, 0.2 * len(desc_matched)) if desc_matched else 0.0

        return (
            score,
            True,
            {
                "matched_skills": matched + [s for s in desc_matched if s not in matched],
                "missing_skills": missing,
                "description_skill_hits": desc_matched,
            },
        )

    def score_location(self, job: JobListing) -> Tuple[float, bool, Dict[str, Any]]:
        if not self.desired_locations:
            return 0.0, False, {}
        if job.is_remote:
            # Remote jobs satisfy any location preference
            return 1.0, True, {"location_compatible": True, "reason": "remote"}

        if not job.location:
            return 0.0, False, {}

        job_tokens = set(_tokens(job.location))
        best = 0.0
        for desired in self.desired_locations:
            want = set(_tokens(str(desired)))
            best = max(best, _token_overlap(want, job_tokens))
        return (
            best,
            True,
            {"location_compatible": best >= 0.5, "location_score": round(best, 3)},
        )

    def score_work_mode(self, job: JobListing) -> Tuple[float, bool, Dict[str, Any]]:
        if not self.remote_only:
            return 0.0, False, {}
        # Preference is remote-only: remote jobs pass, onsite/hybrid fail
        score = 1.0 if job.is_remote else 0.0
        return score, True, {"work_mode_compatible": bool(job.is_remote)}

    def score_employment_type(self, job: JobListing) -> Tuple[float, bool, Dict[str, Any]]:
        if not self.job_types or not job.employment_type:
            return 0.0, False, {}
        jt = str(job.employment_type).strip().lower()
        if not jt:
            return 0.0, False, {}
        compatible = jt in self.job_types
        return (1.0 if compatible else 0.0), True, {"employment_type_compatible": compatible}

    def score_salary(self, job: JobListing) -> Tuple[float, bool, Dict[str, Any]]:
        if self.min_salary is None or job.salary_max is None:
            return 0.0, False, {}
        # Compare in the job's currency is not possible reliably across
        # sources; only compare when the currencies match.
        job_currency = (job.salary_currency or "USD").upper()
        pref_currency = (self.preferences.currency or "USD").upper() if self.preferences else "USD"
        if job_currency != pref_currency:
            return 0.0, False, {"salary_currency_mismatch": job_currency}
        meets = job.salary_max >= self.min_salary
        return (
            1.0 if meets else 0.0,
            True,
            {"salary_compatible": meets,
             "job_salary_max": job.salary_max,
             "expected_min": self.min_salary},
        )

    # ------------------------------------------------------------------
    # Aggregation
    # ------------------------------------------------------------------
    def compute_match(self, job: JobListing) -> Dict[str, Any]:
        """Compute the full match breakdown for one job.

        Returns dict with:
            match_score: 0-100 (one decimal)
            role_relevance: 0-1
            matched_skills / missing_skills: lists
            location_compatible / work_mode_compatible: bool or None
            explanation: list of human-readable reason strings
        """
        components = {
            "role": self.score_role(job),
            "skills": self.score_skills(job),
            "location": self.score_location(job),
            "work_mode": self.score_work_mode(job),
            "employment_type": self.score_employment_type(job),
            "salary": self.score_salary(job),
        }

        explanation: List[str] = []
        total_weight = 0.0
        weighted_sum = 0.0

        for name, (score, available, detail) in components.items():
            if not available:
                continue
            weight = COMPONENT_WEIGHTS[name]
            total_weight += weight
            weighted_sum += weight * max(0.0, min(1.0, score))

            if name == "role" and detail.get("role_relevance") is not None:
                pct = round(detail["role_relevance"] * 100)
                if pct >= 50:
                    explanation.append(f"Title closely matches target roles ({pct}% role-token overlap)")
                elif pct > 0:
                    explanation.append(f"Title partially matches target roles ({pct}% overlap)")
            elif name == "skills":
                if detail.get("matched_skills"):
                    explanation.append(
                        f"Skills matched: {', '.join(detail['matched_skills'][:6])}"
                    )
                if detail.get("missing_skills"):
                    explanation.append(
                        f"Skills listed by the job that are not in your profile: "
                        f"{', '.join(detail['missing_skills'][:6])}"
                    )
            elif name == "location":
                if detail.get("reason") == "remote":
                    explanation.append("Remote job - compatible with any location preference")
                elif detail.get("location_compatible"):
                    explanation.append("Location matches your desired locations")
            elif name == "work_mode":
                if detail.get("work_mode_compatible"):
                    explanation.append("Remote-only preference satisfied")
                else:
                    explanation.append("Job is not remote; your preference is remote-only")
            elif name == "employment_type":
                if detail.get("employment_type_compatible"):
                    explanation.append("Employment type matches your preference")
                else:
                    explanation.append("Employment type differs from your preference")
            elif name == "salary":
                if detail.get("salary_compatible"):
                    explanation.append("Salary range meets your minimum expectation")
                else:
                    explanation.append("Salary maximum is below your stated minimum")

        # Excluded companies are a hard veto
        company = (job.company_name or "").strip().lower()
        if self.excluded_companies and company in self.excluded_companies:
            return {
                "match_score": 0.0,
                "role_relevance": components["role"][2].get("role_relevance", 0.0),
                "matched_skills": components["skills"][2].get("matched_skills", []),
                "missing_skills": components["skills"][2].get("missing_skills", []),
                "location_compatible": components["location"][2].get("location_compatible"),
                "work_mode_compatible": components["work_mode"][2].get("work_mode_compatible"),
                "explanation": ["Company is on your excluded list"],
                "excluded": True,
            }

        if total_weight == 0.0:
            # No preference data at all: score is neutral 50, never 0
            return {
                "match_score": 50.0,
                "role_relevance": None,
                "matched_skills": [],
                "missing_skills": [],
                "location_compatible": None,
                "work_mode_compatible": None,
                "explanation": [
                    "No profile or preference data available - neutral score"
                ],
                "excluded": False,
            }

        final = (weighted_sum / total_weight) * 100.0

        if not explanation:
            explanation.append(
                "Scored from the profile data available; some preferences were unset"
            )

        return {
            "match_score": round(final, 1),
            "role_relevance": components["role"][2].get("role_relevance"),
            "matched_skills": components["skills"][2].get("matched_skills", []),
            "missing_skills": components["skills"][2].get("missing_skills", []),
            "location_compatible": components["location"][2].get("location_compatible"),
            "work_mode_compatible": components["work_mode"][2].get("work_mode_compatible"),
            "explanation": explanation,
            "excluded": False,
        }

    def apply_to_job(self, job: JobListing) -> Dict[str, Any]:
        """Compute a match and persist it onto the JobListing row."""
        result = self.compute_match(job)
        job.match_score = float(result["match_score"]) / 100.0
        job.match_reasons = result["explanation"]
        return result

