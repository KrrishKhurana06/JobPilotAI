from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any

from sqlalchemy.orm import Session

from ..models.models import JobListing, UserProfile, MasterResume


@dataclass
class JobRecommendation:
    """A recommended job with relevance score and reasoning."""
    job_id: str
    relevance_score: float
    title: str
    company_name: str
    location: Optional[str]
    match_reasons: List[str]
    missing_skills: List[str]
    suitability_score: float  # 0-1 scale combining relevance and fit
    freshnes_score: float  # 0-1 scale, newer jobs scored higher
    overall_score: float  # Combined score


class JobRecommendationService:
    """Service for intelligent job recommendation.

    Uses:
    - User's career profile (skills, experience)
    - Career goals and preferences
    - Resume parsed skills
    - Location preferences
    - Salary preferences
    """

    def __init__(self, db: Session):
        self.db = db

    def recommend_jobs(
        self,
        user_id: str,
        limit: int = 20,
        min_match_score: float = 0.3,
        include_freshness: bool = True,
        include_explanation: bool = True,
    ) -> List[Dict[str, Any]]:
        """Generate personalized job recommendations for a user.

        Returns list of recommended jobs with explanations.
        Uses existing job_listings with match_score and user preferences.
        """
        # Get user profile and preferences
        user_profile = self.db.query(UserProfile).filter(UserProfile.id == user_id).first()
        if not user_profile:
            return []

        preferences = user_profile.preferences or {}

        # Get saved resume skills
        resume = (
            self.db.query(MasterResume)
            .filter(MasterResume.user_profile_id == user_id, MasterResume.is_active == True)
            .first()
        )

        # Build query for jobs
        query = (
            self.db.query(JobListing)
            .filter(JobListing.status == "discovered", JobListing.match_score.isnot(None))
        )

        # Apply filters from preferences
        if preferences.get("desired_locations"):
            from sqlalchemy import or_

            location_conditions = []
            for loc in preferences["desired_locations"]:
                location_conditions.append(
                    JobListing.location.ilike(f"%{loc}%")
                )
            if location_conditions:
                query = query.filter(or_(*location_conditions))

        if preferences.get("target_roles"):
            from sqlalchemy import or_

            title_conditions = []
            for role in preferences["target_roles"]:
                title_conditions.append(JobListing.title.ilike(f"%{role}%"))
            if title_conditions:
                query = query.filter(or_(*title_conditions))

        # Get matched jobs
        jobs = (
            query.order_by(JobListing.match_score.desc()).limit(limit * 3).all()
        )

        recommendations = []
        for job in jobs:
            # Calculate relevance and fit scores
            relevance = self._calculate_relevance(job, user_profile, resume)
            freshness = self._calculate_freshness(job)
            suitability = self._calculate_suitability(job, user_profile, resume)

            # Combined score
            overall = relevance * 0.4 + suitability * 0.4 + freshness * 0.2

            if overall >= min_match_score:
                rec = {
                    "job_id": job.id,
                    "title": job.title,
                    "company_name": job.company_name,
                    "location": job.location,
                    "is_remote": job.is_remote,
                    "salary_range": job.salary_range,
                    "match_score": job.match_score,
                    "relevance_score": relevance,
                    "suitability_score": suitability,
                    "freshness_score": freshness,
                    "overall_score": overall,
                    "application_url": job.url,
                    "posted_at": job.posted_at.isoformat() if job.posted_at else None,
                }

                if include_explanation:
                    rec["explanations"] = self._generate_explanations(
                        job, user_profile, resume, relevance, suitability, freshness
                    )

                recommendations.append(rec)

        return recommendations[:limit]

    def _calculate_relevance(
        self,
        job: JobListing,
        user_profile: UserProfile,
        resume: Optional[MasterResume],
    ) -> float:
        """Calculate job relevance based on match score and preferences."""
        # Use existing match_score if available
        if job.match_score is not None:
            return job.match_score

        # Fallback calculation
        base_score = 0.5
        skills_count = len(user_profile.skills or [])
        if skills_count > 0 and job.skills_required:
            matched = len(set(user_profile.skills or []) & set(job.skills_required or []))
            base_score = matched / max(len(job.skills_required), 1)

        return min(base_score, 1.0)

    def _calculate_freshness(self, job: JobListing) -> float:
        """Calculate job freshness score (newer = higher score)."""
        if not job.posted_at:
            return 0.5  # Neutral score if no date

        from datetime import timedelta

        days_old = (datetime.now(timezone.utc) - job.posted_at).days

        if days_old <= 3:
            return 1.0
        elif days_old <= 7:
            return 0.8
        elif days_old <= 30:
            return 0.6
        elif days_old <= 90:
            return 0.3
        else:
            return 0.1

    def _calculate_suitability(
        self,
        job: JobListing,
        user_profile: UserProfile,
        resume: Optional[MasterResume],
    ) -> float:
        """Calculate job suitability based on experience level and skills."""
        score = 0.5  # Base score

        # Experience level matching
        if job.experience_level and user_profile.years_experience:
            exp_map = {"entry": 0, "mid": 1, "senior": 2, "lead": 3}
            job_exp = exp_map.get(job.experience_level.lower(), 1)
            user_exp_level = (
                0
                if user_profile.years_experience < 1
                else (1 if user_profile.years_experience < 3 else (2 if user_profile.years_experience < 7 else 3))
            )

            # Higher score if experience roughly matches
            if job_exp == user_exp_level:
                score += 0.3
            elif abs(job_exp - user_exp_level) == 1:
                score += 0.1

        # Resume completeness
        if resume:
            if resume.is_active:
                score += 0.2
            if resume.parsed_structured_data:
                score += 0.1

        return min(score, 1.0)

    def _generate_explanations(
        self,
        job: JobListing,
        user_profile: UserProfile,
        resume: Optional[MasterResume],
        relevance: float,
        suitability: float,
        freshness: float,
    ) -> List[str]:
        """Generate human-readable explanation for the recommendation."""
        explanations: List[str] = []

        # Skill match explanation
        if job.match_score is not None:
            if job.match_score >= 0.8:
                explanations.append(
                    f"Strong skill match ({job.match_score:.0%} match)"
                )
            elif job.match_score >= 0.6:
                explanations.append(
                    f"Good skill match ({job.match_score:.0%} match)"
                )
            else:
                explanations.append(
                    f"Moderate skill match ({job.match_score:.0%} match)"
                )

        # Freshness explanation
        if freshness >= 0.8:
            explanations.append("Recently posted job")
        elif freshness >= 0.5:
            explanations.append("Posted within last month")
        else:
            explanations.append("Job posted some time ago")

        # Remote work
        if job.is_remote:
            explanations.append("Remote position")

        # Location
        if job.location:
            explanations.append(f"Location: {job.location}")

        return explanations

    def get_job_analysis(
        self,
        job_id: str,
        user_id: str,
    ) -> Dict[str, Any]:
        """Analyze why a specific job is (or isn't) recommended for a user.

        Useful for job detail pages.
        """
        from ..models.models import JobListing, UserProfile, MasterResume

        user_profile = self.db.query(UserProfile).filter(UserProfile.id == user_id).first()
        if not user_profile:
            return {"error": "User not found"}

        job = self.db.query(JobListing).filter(JobListing.id == job_id).first()
        if not job:
            return {"error": "Job not found"}

        resume = (
            self.db.query(MasterResume)
            .filter(MasterResume.user_profile_id == user_id)
            .first()
        )

        user_skills = set(user_profile.skills or [])
        required_skills = set(job.skills_required or [])
        preferred_skills = set(job.skills_preferred or [])

        missing_skills = list(required_skills - user_skills)
        extra_skills = list(user_skills - required_skills - preferred_skills)

        return {
            "job_id": job.id,
            "match_score": job.match_score,
            "user_skills_count": len(user_skills),
            "required_skills_count": len(required_skills),
            "skills_match": (
                len(user_skills & required_skills) / max(len(required_skills), 1)
                if required_skills
                else 0
            ),
            "missing_skills": missing_skills[:10],  # Top 10 missing
            "extra_skills": list(extra_skills)[:5],  # Top 5 extra
            "years_experience": user_profile.years_experience,
            "experience_match": self._calculate_experience_match(job, user_profile),
            "location_match": self._calculate_location_match(job, user_profile),
        }

    def _calculate_experience_match(self, job: JobListing, user_profile: UserProfile) -> str:
        """Calculate experience level match."""
        if not job.experience_level or not user_profile.years_experience:
            return "unknown"

        from enum import Enum

        class ExpLevel(Enum):
            ENTRY = 0
            MID = 1
            SENIOR = 2
            LEAD = 3

        job_exp = ExpLevel[job.experience_level.lower()].value
        user_exp_level = (
            0
            if user_profile.years_experience < 1
            else (1 if user_profile.years_experience < 3 else (2 if user_profile.years_experience < 7 else 3))
        )

        if job_exp == user_exp_level:
            return "exact_match"
        elif abs(job_exp - user_exp_level) == 1:
            return "close_match"
        else:
            return "mismatch"

    def _calculate_location_match(self, job: JobListing, user_profile: UserProfile) -> str:
        """Calculate location match status."""
        from ..services.job_normalization import normalize_location

        user_location = normalize_location(user_profile.location)
        job_location = normalize_location(job.location)

        if not user_location or not job_location:
            return "unknown"

        if user_location == job_location:
            return "exact_match"

        # Check if job is remote
        if job.is_remote:
            return "remote_ok"

        # Partial match (same country)
        return "partial"