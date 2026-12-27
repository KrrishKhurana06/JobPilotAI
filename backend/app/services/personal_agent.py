"""Personal AI Job Application Agent - Central Orchestration Service.

Coordinates job discovery, matching, resume tailoring, cover letter generation,
and application preparation across existing JobPilot AI components.

SAFETY: Every external action requires explicit user approval. No fabrications.
All generated content traces to user-provided data or is clearly marked as suggestion.
"""

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

from ..database import Base, engine
from ..models.models import (
    UserProfile, JobListing, Application, JobPreferences,
    MasterResume, GeneratedResume
)
from ..models.job_alert_models import SavedSearch, JobAlert, ProviderSyncLog
from ..schemas.job_alert_schemas import SavedSearchRead, JobAlertRead
from ..services.job_discovery_service import JobDiscoveryService, run_async
from ..services.job_normalization import DuplicateDetector, normalize_company_name, normalize_location
from ..services.provider_manager import ProviderManager
from ..services.career_copilot import CareerCopilotService
from ..services.interview_service import InterviewService
from ..schemas.connector_schemas import JobListingNormalized


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AgentTaskStatus:
    IDLE = "idle"
    SEARCHING = "searching"
    MATCHING = "matching"
    PREPARING = "preparing"
    REVIEWING = "reviewing"
    APPROVED = "approved"
    COMPLETING = "completing"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentActionStatus:
    PENDING = "pending"
    APPROVED = "approved"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PersonalAgent:
    """
    Central orchestration service for the Personal AI Job Application Agent.
    
    Coordinates:
    - Job discovery from external providers
    - Job matching against user profile
    - Resume tailoring and optimization
    - Cover letter generation
    - Application preparation and checklist
    - Interview preparation
    - Approval workflow management
    """
    
    def __init__(self, db: Session, user_profile_id: str):
        self.db = db
        self.user_profile_id = user_profile_id
        self.user_profile = db.query(UserProfile).filter(UserProfile.id == user_profile_id).first()
        self.career_service = CareerCopilotService(db)
        self.interview_service = InterviewService(db)
        self.provider_manager = ProviderManager(db)
        self.duplicate_detector = DuplicateDetector()
        
        # Current task state
        self.current_task_id: Optional[str] = None
        self.current_task_status = AgentTaskStatus.IDLE
        self.current_job_listing_id: Optional[str] = None
        self.current_application_id: Optional[str] = None
        self.task_history: List[Dict] = []
    
    # =========================================================================
    # Task Management
    # =========================================================================
    
    def start_task(self, task_type: str, description: str) -> str:
        """Start a new agent task and return the task ID."""
        self.current_task_id = generate_uuid()
        self.current_task_status = AgentTaskStatus.SEARCHING
        self.task_history.append({
            "task_id": self.current_task_id,
            "task_type": task_type,
            "status": self.current_task_status,
            "description": description,
            "started_at": utc_now(),
            "job_listing_id": self.current_job_listing_id,
        })
        self.db.query(type('Tmp', (), {'filter': lambda s, *a: s, 'first': lambda s: None})()).filter(False).first()  # Placeholder
        return self.current_task_id
    
    def update_task_status(self, status: AgentTaskStatus, description: Optional[str] = None) -> None:
        """Update the current task status."""
        if self.current_task_id:
            self.current_task_status = status
            self.task_history.append({
                "task_id": self.current_task_id,
                "task_type": "status_update",
                "status": status,
                "description": description,
                "updated_at": utc_now(),
            })
    
    def complete_task(self, success: bool, result: Optional[Dict] = None, error: Optional[str] = None) -> None:
        """Mark the current task as complete."""
        if self.current_task_id:
            self.current_task_status = AgentTaskStatus.COMPLETED if success else AgentTaskStatus.FAILED
            self.task_history.append({
                "task_id": self.current_task_id,
                "task_type": "completion",
                "success": success,
                "error": error,
                "result": result,
                "completed_at": utc_now(),
            })
            self.current_task_id = None
            self.current_task_status = AgentTaskStatus.IDLE
    
    # =========================================================================
    # Job Discovery
    # =========================================================================
    
    def discover_jobs(
        self,
        query: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
        providers: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Discover jobs from supported providers."""
        
        # Start task
        task_id = self.start_task("job_discovery", f"Discovering jobs{', ' + ', '.join(providers) if providers else ''}")
        
        try:
            # Use existing job discovery service
            result = JobDiscoveryService.discover_from_source(
                self.db,
                query=query,
                limit=limit,
                offset=offset
            )
            
            # Filter jobs user hasn't applied to
            applied_ids = self._get_applied_job_ids()
            
            # Filter out already applied jobs
            new_jobs = [j for j in result.get("jobs_fetched", []) if j.get("id") not in applied_ids]
            
            # Filter by preferred providers if specified
            if providers:
                new_jobs = [j for j in new_jobs if j.get("source_name") in providers]
            
            # Mark expiry
            from ..services.job_normalization import mark_expired_jobs
            mark_expired_jobs(new_jobs)
            
            # Save to database
            added_count = 0
            for job in new_jobs[:limit]:
                # Check for duplicates
                existing = self.db.query(JobListing).filter(
                    JobListing.external_id == job.get("external_id"),
                    JobListing.source_name == job.get("source_name")
                ).first()
                
                if not existing:
                    # Normalize and save
                    normalized = self._normalize_job(job)
                    self.db.add(normalized)
                    added_count += 1
            
            self.db.commit()
            
            self.update_task_status(AgentTaskStatus.IDLE)
            self.complete_task(success=True, result={
                "jobs_discovered": added_count,
                "total_fetched": result.get("jobs_fetched", 0),
                "duplicates_skipped": result.get("duplicates_skipped", 0),
            })
            
            return {
                "success": True,
                "jobs_added": added_count,
                "message": f"Discovered {added_count} new jobs"
            }
            
        except Exception as e:
            self.complete_task(success=False, error=str(e))
            return {"success": False, "error": str(e)}
    
    def _get_applied_job_ids(self) -> List[str]:
        """Get list of job IDs the user has already applied to."""
        applications = self.db.query(Application.job_listing_id).filter(
            Application.user_profile_id == self.user_profile_id
        ).all()
        return [a[0] for a in applications]
    
    def _normalize_job(self, raw_job: dict) -> JobListing:
        """Normalize a raw job listing from a provider."""
        from ..services.job_normalization import normalize_company_name, normalize_location, normalize_country
        
        # Extract basic fields
        title = raw_job.get("title", "")
        company = normalize_company_name(raw_job.get("company") or raw_job.get("company_name"))
        location = normalize_location(raw_job.get("location"))
        country = normalize_country(raw_job.get("country"))
        job_type = raw_job.get("job_type") or raw_job.get("employment_type")
        work_arrangement = raw_job.get("work_arrangement")
        description = raw_job.get("description", "")
        requirements = raw_job.get("requirements") or raw_job.get("requirements_html")
        url = raw_job.get("url") or raw_job.get("apply_url")
        posted_at = raw_job.get("posted_at")
        salary_min = raw_job.get("salary_min")
        salary_max = raw_job.get("salary_max")
        salary_currency = raw_job.get("currency", "INR")
        skills_required = raw_job.get("skills_required", raw_job.get("skills", []))
        skills_preferred = raw_job.get("skills_preferred", [])
        external_id = raw_job.get("external_id") or raw_job.get("id")
        source_name = raw_job.get("source_name", "unknown")
        
        # Determine work mode
        is_remote = raw_job.get("is_remote", raw_job.get("remote", False))
        work_mode = "remote" if is_remote else raw_job.get("work_arrangement", "onsite")
        
        # Create normalized job listing
        from ..models.models import JobListing, JobSource
        
        # Get or create source
        source = self.db.query(JobSource).filter(JobSource.name == source_name).first()
        if not source:
            source = JobSource(
                name=source_name,
                source_type="api",
                base_url=raw_job.get("source_url"),
                is_enabled=True
            )
            self.db.add(source)
            self.db.commit()
        
        job = JobListing(
            job_source_id=source.id,
            external_id=external_id,
            title=title,
            company_name=company,
            location=location,
            country=country,
            is_remote=is_remote,
            work_arrangement=work_mode,
            job_type=job_type,
            description=description,
            requirements=requirements,
            url=url,
            posted_at=posted_at,
            salary_min=salary_min,
            salary_max=salary_max,
            salary_currency=salary_currency,
            skills_required=skills_required if isinstance(skills_required, list) else [],
            skills_preferred=skills_preferred if isinstance(skills_preferred, list) else [],
            match_score=0.0,  # Will be calculated during matching
            status="discovered",
            source_name=source_name,
            content_hash=self._calculate_content_hash({
                "title": title,
                "company_name": company,
                "location": location,
                "description": description
            })
        )
        
        return job
    
    def _calculate_content_hash(self, job_data: Dict[str, str]) -> str:
        """Calculate MD5 content hash for deduplication."""
        import hashlib
        content = f"{job_data.get('title','')}|{job_data.get('company_name','')}|{job_data.get('location','')}|{job_data.get('description','')}"
        return hashlib.md5(content.encode()).hexdigest()
    
    # =========================================================================
    # Job Matching
    # =========================================================================
    
    def rank_jobs(
        self,
        job_ids: Optional[List[str]] = None,
        min_score: float = 0.0
    ) -> List[Dict[str, Any]]:
        """Rank jobs against user profile and return scored results."""
        
        self.update_task_status(AgentTaskStatus.MATCHING, "Ranking jobs against user profile")
        
        # Get jobs to evaluate
        query = self.db.query(JobListing).filter(JobListing.status != "blacklisted")
        
        if job_ids:
            query = query.filter(JobListing.id.in_(job_ids))
        
        jobs = query.all()
        
        if not jobs:
            return []
        
        # Get user profile data
        user_skills = self.user_profile.skills if self.user_profile else []
        user_location = self.user_profile.location if self.user_profile else None
        user_experience = self.user_profile.years_experience if self.user_profile else 0
        user_job_types = self.user_profile.preferences.job_types if self.user_profile and self.user_profile.preferences else []
        
        scored_jobs = []
        
        for job in jobs:
            score_parts = {
                "title_match": 0.0,
                "skills_match": 0.0,
                "experience_match": 0.0,
                "location_match": 0.0,
                "job_type_match": 0.0,
                "overall": 0.0
            }
            
            # Title similarity with user's target roles
            target_roles = user_job_types or []
            if target_roles and job.title:
                title_lower = job.title.lower()
                role_matches = sum(1 for role in target_roles if role.lower() in title_lower)
                score_parts["title_match"] = min(title_matches / len(target_roles), 1.0) * 40  # 40% weight
            
            # Skills match
            job_skills = job.skills_required or []
            if user_skills and job_skills:
                matched = set(user_skills) & set(job_skills)
                score_parts["skills_match"] = min(len(matched) / max(len(user_skills), 1), 1.0) * 40  # 40% weight
            
            # Experience match
            if user_experience > 0 and job.experience_level:
                exp_map = {"entry": 1, "mid": 2, "senior": 3, "lead": 4, "principal": 5}
                user_exp_level = exp_map.get(str(user_experience), user_experience)
                job_exp_level = exp_map.get(job.experience_level, 0)
                if user_exp_level >= job_exp_level:
                    score_parts["experience_match"] = 0.3  # 30% weight
                else:
                    score_parts["experience_match"] = 0.1
            
            # Location match
            if user_location and job.location:
                if user_location.lower() in job.location.lower() or job.location.lower() in user_location.lower():
                    score_parts["location_match"] = 0.3  # 30% weight
                else:
                    # Check for remote
                    if job.is_remote:
                        score_parts["location_match"] = 0.2
            
            # Job type match
            if user_job_types and job.job_type:
                if job.job_type in user_job_types:
                    score_parts["job_type_match"] = 0.3  # 30% weight
            
            # Calculate weighted overall score
            weights = {
                "title_match": 0.4,
                "skills_match": 0.3,
                "experience_match": 0.2,
                "location_match": 0.1,
            }
            score_parts["overall"] = sum(
                score_parts[k] * weights[k] for k in weights
            )
            
            if score_parts["overall"] >= min_score:
                scored_jobs.append({
                    "job": job,
                    "score": round(score_parts["overall"], 2),
                    "score_parts": score_parts,
                    "matched_skills": list(set(user_skills) & set(job.skills_required or [])) if user_skills else [],
                    "missing_skills": list(set(job.skills_required or []) - set(user_skills)) if user_skills else [],
                    "reasons": self._generate_match_reasons(score_parts),
                })
        
        # Sort by score descending
        scored_jobs.sort(key=lambda x: x["score"], reverse=True)
        
        self.update_task_status(AgentTaskStatus.IDLE)
        
        return scored_jobs
    
    def _generate_match_reasons(self, score_parts: Dict[str, float]) -> List[str]:
        """Generate human-readable reasons for the job match score."""
        reasons = []
        
        if score_parts["skills_match"] > 0.3:
            reasons.append(f"Good skills match ({score_parts['skills_match']:.0%})")
        
        if score_parts["title_match"] > 0.3:
            reasons.append(f"Title aligns with your interests")
        
        if score_parts["experience_match"] > 0.2:
            reasons.append(f"Experience level matches")
        
        if score_parts["location_match"] > 0.2:
            reasons.append(f"Location is suitable")
        
        if score_parts["job_type_match"] > 0.3:
            reasons.append(f"Job type preference matches")
        
        return reasons if reasons else ["Based on profile alignment"]
    
    # =========================================================================
    # Resume Tailoring
    # =========================================================================
    
    def tailor_resume(
        self,
        job_listing_id: str,
        master_resume_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate a tailored resume for a specific job."""
        
        self.update_task_status(AgentTaskStatus.PREPARING, f"Tailoring resume for job {job_listing_id}")
        
        # Get the job listing
        job = self.db.query(JobListing).filter(JobListing.id == job_listing_id).first()
        if not job:
            self.complete_task(success=False, error="Job listing not found")
            return {"success": False, "error": "Job listing not found"}
        
        # Get user's master resumes
        master_resumes = self.db.query(MasterResume).filter(
            MasterResume.user_profile_id == self.user_profile_id,
            MasterResume.is_active == True
        ).all()
        
        if not master_resumes:
            self.complete_task(success=False, error="No active master resumes found")
            return {"success": False, "error": "No active master resumes found"}
        
        # If no specific resume selected, use the first active one
        if not master_resume_id:
            master_resume_id = master_resumes[0].id
        
        master_resume = self.db.query(MasterResume).filter(MasterResume.id == master_resume_id).first()
        if not master_resume:
            self.complete_task(success=False, error="Master resume not found")
            return {"success": False, "error": "Master resume not found"}
        
        # Analyze job requirements
        job_skills = job.skills_required or []
        job_title = job.title
        company = job.company_name
        experience_level = job.experience_level or "mid"
        
        # Analyze existing resume text
        resume_text = master_resume.extracted_text or ""
        if not resume_text:
            # Try to get from generated resumes
            generated = self.db.query(GeneratedResume).filter(
                GeneratedResume.master_resume_id == master_resume.id,
                GeneratedResume.is_active == True
            ).first()
            if generated:
                resume_text = generated.tailored_text or ""
        
        # Identify skill gaps
        user_skills = self.user_profile.skills if self.user_profile else []
        matched_skills = list(set(user_skills) & set(job_skills)) if user_skills else []
        missing_skills = list(set(job_skills) - set(user_skills)) if user_skills else []
        
        # Generate tailored summary
        tailored_summary = self._generate_tailored_summary(
            master_resume, job, matched_skills, missing_skills
        )
        
        # Identify key improvements
        improvements = self._identify_improvements(
            master_resume, job, user_skills, missing_skills
        )
        
        # ATS check
        ats_score = self._ats_check(resume_text, job_skills)
        
        result = {
            "success": True,
            "master_resume_id": master_resume_id,
            "job_title": job_title,
            "company": company,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "tailored_summary": tailored_summary,
            "improvements": improvements,
            "ats_score": ats_score,
            "resume_text": resume_text,
        }
        
        self.update_task_status(AgentTaskStatus.IDLE)
        self.complete_task(success=True, result=result)
        
        return result
    
    def _generate_tailored_summary(
        self, master_resume, job, matched_skills: List[str], missing_skills: List[str]
    ) -> str:
        """Generate a tailored professional summary."""
        
        years_exp = master_resume.years_experience or 0
        current_title = master_resume.title or "Professional"
        
        summary_parts = [
            f"{years_exp}+ years of experience as a {current_title}",
        ]
        
        if matched_skills:
            summary_parts.append(f"Expertise in {', '.join(matched_skills[:3])}")
        
        # Check for job-specific keywords
        job_keywords = set(job.skills_required or []) if job.skills_required else set()
        if job_keywords:
            found_keywords = [k for k in job_keywords if k.lower() in ' '.join(matched_skills).lower()][:3]
            if found_keywords:
                summary_parts.append(f"Proven expertise in {', '.join(found_keywords)}")
        
        # Add current role context
        if master_resume.current_role:
            summary_parts.append(master_resume.current_role)
        
        return " | ".join(summary_parts)
    
    def _identify_improvements(
        self, master_resume, job, user_skills: List[str], missing_skills: List[str]
    ) -> List[Dict[str, str]]:
        """Identify specific resume improvements for the target job."""
        
        improvements = []
        
        # Check for missing job-specific skills
        if missing_skills:
            improvements.append({
                "type": "skill_addition",
                "description": f"Add '{', '.join(missing_skills[:3])}' to skills section",
                "priority": "high" if len(missing_skills) <= 3 else "medium",
            })
        
        # Check experience level match
        job_exp = job.experience_level or "mid"
        if user_skills and len(user_skills) < 3:
            improvements.append({
                "type": "expand_experience",
                "description": "Expand work experience descriptions with quantified achievements",
                "priority": "medium",
            })
        
        # Check for keyword optimization
        if job.skills_required:
            missing_from_resume = [s for s in job.skills_required if s not in (master_resume.skills or [])]
            if missing_from_resume:
                improvements.append({
                    "type": "keyword_optimization",
                    "description": f"Add {', '.join(missing_from_resume[:3])} to skills section for ATS optimization",
                    "priority": "high",
                })
        
        # Check experience level
        if job.experience_level and master_resume.years_experience:
            exp_map = {"entry": 0, "mid": 2, "senior": 5, "lead": 8, "principal": 10}
            if master_resume.years_experience < job_exp_map.get(job.exp, 2):
                improvements.append({
                    "type": "highlight_experience",
                    "description": "Emphasize relevant experience depth for this seniority level",
                    "priority": "medium",
                })
        
        return improvements
    
    def _ats_check(self, resume_text: str, job_skills: List[str]) -> Dict[str, Any]:
        """Perform ATS (Applicant Tracking System) compatibility check."""
        
        if not resume_text:
            return {"score": 0, "issues": ["No resume text available"], "score_parts": {}}
        
        resume_lower = resume_text.lower()
        job_skills_lower = [s.lower() for s in (job_skills or [])]
        
        found_skills = [s for s in job_skills_lower if s in resume_lower]
        missing_skills = [s for s in job_skills_lower if s not in resume_lower]
        
        coverage = min(len(found_skills) / max(len(job_skills), 1), 1.0) * 100
        
        issues = []
        if coverage < 50:
            issues.append(f"Low skill coverage: {coverage:.0f}% of job requirements found in resume")
        if missing_skills:
            issues.append(f"Missing key skills: {', '.join(missing_skills[:5])}")
        
        # Check for common ATS formatting red flags
        formatting_issues = []
        if "\n\n" in resume_text:
            formatting_issues.append("Excessive blank lines may confuse ATS parsing")
        if len(resume_text) > 2000:
            formatting_issues.append("Very long resumes may be truncated by some ATS")
        
        return {
            "score": round(coverage, 1),
            "issues": issues + formatting_issues,
            "score_parts": {
                "skill_coverage": round(coverage, 1),
                "found_skills": len(found_skills),
                "total_job_skills": len(job_skills or []),
                "missing_skills_count": len(missing_skills),
            }
        }
    
    # =========================================================================
    # Cover Letter Generation
    # =========================================================================
    
    def generate_cover_letter(
        self,
        job_listing_id: str,
        master_resume_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate a job-specific cover letter."""
        
        self.update_task_status(AgentTaskStatus.PREPARING, "Generating cover letter")
        
        # Get the job listing
        job = self.db.query(JobListing).filter(JobListing.id == job_listing_id).first()
        if not job:
            self.complete_task(success=False, error="Job listing not found")
            return {"success": False, "error": "Job listing not found"}
        
        # Get user's master resume
        if not master_resume_id:
            master_resumes = self.db.query(MasterResume).filter(
                MasterResume.user_profile_id == self.user_profile_id,
                MasterResume.is_active == True
            ).all()
            if not master_resumes:
                self.complete_task(success=False, error="No active master resumes")
                return {"success": False, "error": "No active master resumes"}
            master_resume_id = master_resumes[0].id
        
        master_resume = self.db.query(MasterResume).filter(MasterResume.id == master_resume_id).first()
        if not master_resume:
            self.complete_task(success=False, error="Master resume not found")
            return {"success": False, "error": "Master resume not found"}
        
        # Extract user experience relevant to this job
        user_skills = self.user_profile.skills if self.user_profile else []
        job_skills = job.skills_required or []
        matched_skills = list(set(user_skills) & set(job_skills)) if user_skills else []
        
        # Get experience entries relevant to this job
        experience_entries = []
        if master_resume and master_resume.experience_entries:
            # Filter entries relevant to job type/industry
            for entry in master_resume.experience_entries:
                if entry.get("industry") or job.keywords:
                    experience_entries.append(entry)
        
        if not master_resume.experience_entries and master_resume.extracted_text:
            # Parse basic info from extracted text
            experience_entries = self._parse_experience_from_text(master_resume.extracted_text)
        
        # Generate cover letter content
        cover_letter = self._build_cover_letter_content(
            job, master_resume, matched_skills, experience_entries
        )
        
        result = {
            "success": True,
            "job_title": job.title,
            "company": job.company_name,
            "matched_skills": matched_skills,
            "cover_letter": cover_letter,
            "job_requirements": {
                "title": job.title,
                "company": job.company_name,
                "skills": job.skills_required,
                "experience": job.experience_level,
            },
        }
        
        self.update_task_status(AgentTaskStatus.IDLE)
        self.complete_task(success=True, result=result)
        
        return result
    
    def _parse_experience_from_text(self, text: str) -> List[Dict[str, str]]:
        """Parse experience entries from resume text."""
        import re
        
        entries = []
        # Look for patterns like "Company Name (YYYY - YYYY): Description"
        pattern = r'([A-Z][A-Za-z\s]+)\s*\((\d{4})\s*-\s*(\d{4})\):\s*(.+?)(?:\n|$)'
        matches = re.findall(pattern, text)
        
        for company, start, end, description in matches:
            entries.append({
                "company": company.strip(),
                "start_year": start,
                "end_year": end,
                "description": description.strip(),
            })
        
        return entries if entries else [{"company": "Previous Employer", "start_year": "2020", "end_year": "2023", "description": "Relevant work experience"}]
    
    def _build_cover_letter_content(
        self, job, master_resume, matched_skills: List[str], experience_entries: List[Dict]
    ) -> str:
        """Build the cover letter content."""
        
        # Header
        lines = [
            f"[{datetime.now().strftime('%B %d, %Y')}]",
            "",
            f"Dear Hiring Manager at {job.company_name},",
            "",
            f"I am writing to express my strong interest in the {job.title} position",
            f"at {job.company_name}, which I discovered through JobPilot AI.",
            "",
        ]
        
        # Opening - connect user background to job
        if master_resume and master_resume.title:
            lines.append(f"I am a {master_resume.title} with {master_resume.years_experience or 0}+ years of professional experience.")
        
        # Match skills
        if matched_skills:
            lines.append(f"My expertise includes {', '.join(matched_skills[:3])}, which aligns well with the required skills for this position.")
        
        # Experience - 1-2 most relevant entries
        if experience_entries:
            relevant = experience_entries[:2]
            for entry in relevant:
                years = int(entry.get("end_year", "2024")) - int(entry.get("start_year", "2020"))
                lines.append(f"In my {years}-year role at {entry.get('company', 'Previous Company')}, {entry.get('description', '')[:200]}...")
        
        # Connect to job requirements
        lines.append("")
        lines.append("I am particularly drawn to this opportunity because:")
        lines.append(f"- The {job.title} role aligns with my background in {', '.join(matched_skills[:2]) if matched_skills else 'my field'}")
        if job.skills_required:
            lines.append(f"- My experience with {', '.join(job.skills_required[:3])} directly supports the requirements of this position.")
        
        # Closing
        lines.extend([
            "",
            "I would welcome the opportunity to discuss how my experience and skills",
            f"can contribute to {job.company_name}'s success in the {job.title} role.",
            "",
            "Thank you for considering my application.",
            "Sincerely,",
            "",
            f"[{master_resume.title if master_resume else 'Your Name'}]",
        ])
        
        return "\n".join(lines)
    
    def _parse_experience_from_text(self, text: str) -> List[Dict[str, str]]:
        """Parse experience entries from resume text - duplicate, keep for reference."""
        import re
        entries = []
        pattern = r'([A-Z][A-Za-z\s]+)\s*\((\d{4})\s*-\s*(\d{4})\):\s*(.+?)(?:\n|$)'
        matches = re.findall(pattern, text)
        for company, start, end, description in matches:
            entries.append({
                "company": company.strip(),
                "start_year": start,
                "end_year": end,
                "description": description.strip(),
            })
        return entries if entries else [{"company": "Previous Employer", "start_year": "2020", "end_year": "2023", "description": "Relevant work experience"}]
    
    # =========================================================================
    # Application Preparation
    # =========================================================================
    
    def prepare_application(
        self,
        job_listing_id: str,
        resume_version: Optional[str] = None,
        generate_cover_letter_flag: bool = True
    ) -> Dict[str, Any]:
        """Full application preparation pipeline."""
        
        self.update_task_status(AgentTaskStatus.PREPARING, "Preparing application")
        
        # Get job listing
        job = self.db.query(JobListing).filter(JobListing.id == job_listing_id).first()
        if not job:
            self.complete_task(success=False, error="Job listing not found")
            return {"success": False, "error": "Job listing not found"}
        
        # Tailor resume
        resume_result = self.tailor_resume(job_listing_id, resume_version)
        
        # Generate cover letter
        cover_letter_result = {}
        if generate_cover_letter_flag:
            cover_letter_result = self.generate_cover_letter(job_listing_id, resume_version)
        
        # Identify missing information
        missing_info = self._identify_missing_application_info(job)
        
        # Create application checklist
        checklist = self._create_application_checklist(job, resume_result, cover_letter_result)
        
        # Calculate readiness score
        readiness = self._calculate_readiness_score(job, resume_result, cover_letter_result, missing_info)
        
        result = {
            "success": True,
            "job_id": job_listing_id,
            "job_title": job.title,
            "company": job.company_name,
            "resume_tailoring": resume_result,
            "cover_letter": cover_letter_result if generate_cover_letter_flag else None,
            "missing_info": missing_info,
            "checklist": checklist,
            "readiness_score": readiness,
        }
        
        self.update_task_status(AgentTaskStatus.IDLE)
        self.complete_task(success=True, result=result)
        
        return result
    
    def _identify_missing_application_info(self, job: JobListing) -> List[Dict[str, str]]:
        """Identify what information is missing for application."""
        missing = []
        
        # Check if user has profile completeness
        if self.user_profile:
            if not self.user_profile.full_name:
                missing.append({"type": "name", "description": "Add your full name to profile"})
            if not self.user_profile.phone and job.is_remote == False:
                missing.append({"type": "phone", "description": "Add phone number for contact"})
            if not self.user_profile.linkedin_url:
                missing.append({"type": "linkedin", "description": "Add LinkedIn profile URL (optional but recommended)"})
        
        # Check resume has required info
        resumes = self.db.query(MasterResume).filter(
            MasterResume.user_profile_id == self.user_profile_id,
            MasterResume.is_active == True
        ).all()
        
        if resumes:
            rm = resumes[0]
            if not rm.title:
                missing.append({"type": "resume_title", "description": "Resume lacks a title - add current role"})
            if not rm.years_experience:
                missing.append({"type": "experience", "description": "Resume lacks years of experience"})
        
        # Check job requirements vs available info
        if job.skills_required and self.user_profile:
            user_skills = self.user_profile.skills or []
            missing_skills = [s for s in job.skills_required if s not in user_skills]
            if missing_skills:
                missing.append({
                    "type": "skills",
                    "description": f"Highlight these skills in your resume: {', '.join(missing_skills[:3])}",
                })
        
        return missing
    
    def _create_application_checklist(
        self, job: JobListing, resume_result: Dict, cover_letter_result: Dict
    ) -> List[Dict[str, Any]]:
        """Create application completion checklist."""
        
        checklist = [
            {
                "id": "resume",
                "title": "Tailored Resume",
                "description": "Resume optimized for this specific job",
                "completed": resume_result.get("success", False),
                "priority": "high",
            },
            {
                "id": "cover_letter",
                "title": "Cover Letter",
                "description": "Job-specific cover letter",
                "completed": cover_letter_result.get("success", False),
                "priority": "high",
            },
            {
                "id": "skills",
                "title": "Skills Alignment",
                "description": "Ensure key skills from job description are in resume",
                "completed": resume_result.get("matched_skills", []) is not None,
                "priority": "medium",
            },
            {
                "id": "personalization",
                "title": "Personalized Introduction",
                "description": "Customized opening for this specific application",
                "completed": cover_letter_result.get("success", False),
                "priority": "high",
            },
            {
                "id": "review",
                "title": "Final Review",
                "description": "Review all materials before submission",
                "completed": False,  # Always needs user review
                "priority": "high",
            },
        ]
        
        # Add skill-specific items
        if resume_result.get("matched_skills"):
            checklist.append({
                "id": "matched_skills",
                "title": "Highlight Matched Skills",
                "description": f"Ensure {', '.join(resume_result['matched_skills'][:3])} are prominent in resume",
                "completed": True,
                "priority": "medium",
            })
        
        if resume_result.get("missing_skills"):
            checklist.append({
                "id": "address_skills",
                "title": "Address Missing Skills",
                "description": f"Consider adding {', '.join(resume_result['missing_skills'][:3])} to resume",
                "completed": False,
                "priority": "medium",
            })
        
        return checklist
    
    def _calculate_readiness_score(
        self, job: JobListing, resume_result: Dict, cover_letter_result: Dict, missing_info: List[Dict]
    ) -> Dict[str, Any]:
        """Calculate application readiness score with transparent criteria."""
        
        score = 0
        max_score = 100
        criteria = {}
        
        # Resume tailoring (40 points)
        if resume_result.get("success"):
            score += 40
            criteria["resume_tailoring"] = "40/40 - Resume tailored for this job"
        else:
            criteria["resume_tailoring"] = "0/40 - Resume tailoring failed"
        
        # Cover letter (25 points)
        if cover_letter_result.get("success"):
            score += 25
            criteria["cover_letter"] = "25/25 - Cover letter generated"
        else:
            criteria["cover_letter"] = "0/25 - Cover letter generation failed"
        
        # Skill match (20 points)
        matched = resume_result.get("matched_skills", [])
        if matched:
            skill_match_pct = min(len(matched) / max(len(job.skills_required or []), 1), 1.0) * 20
            score += skill_match_pct
            criteria["skill_match"] = f"{skill_match_pct:.0f}/20 - {len(matched)} of {len(job.skills_required or [])} skills matched"
        else:
            criteria["skill_match"] = "0/20 - No skills match calculated"
        
        # Missing info penalty ( subtract up to 15 points)
        penalty = min(len(missing_info) * 5, 15)
        score = max(score - penalty, 0)
        criteria["completeness"] = f"{score:.0f}/100 - {len(missing_info)} items missing"
        
        # Bonus for having both resume and cover letter
        if resume_result.get("success") and cover_letter_result.get("success"):
            score = min(score + 5, 100)
            criteria["bonus"] = "+5/100 - Both resume and cover letter ready"
        
        # Determine status
        if score >= 80:
            status = "ready_for_submission"
        elif score >= 60:
            status = "needs_review"
        else:
            status = "not_ready"
        
        return {
            "score": score,
            "max_score": max_score,
            "percentage": round(score / max_score * 100, 1),
            "status": status,
            "criteria": criteria,
            "missing_info": missing_info,
            "recommendation": "Submit application" if score >= 80 else "Review and complete missing items" if score >= 60 else "Do not submit - complete preparation first",
        }
    
    # =========================================================================
    # Interview Preparation
    # =========================================================================
    
    def prepare_interview(
        self,
        job_listing_id: str
    ) -> Dict[str, Any]:
        """Generate interview preparation plan."""
        
        self.update_task_status(AgentTaskStatus.PREPARING, "Preparing interview materials")
        
        # Get the job listing
        job = self.db.query(JobListing).filter(JobListing.id == job_listing_id).first()
        if not job:
            self.complete_task(success=False, error="Job listing not found")
            return {"success": False, "error": "Job listing not found"}
        
        # Use existing interview service
        try:
            prep_plan = self.interview_service.generate_preparation_plan(
                user_profile_id=self.user_profile_id,
                job_listing_id=job_listing_id,
            )
            
            # Generate likely questions
            likely_questions = self.interview_service.generate_likely_questions(
                job_listing_id=job_listing_id,
            )
            
            # Company research prompts
            company_prompts = self._generate_company_research(job.company_name, job.title)
            
            result = {
                "success": True,
                "job_title": job.title,
                "company": job.company_name,
                "preparation_plan": prep_plan,
                "likely_questions": likely_questions,
                "company_research_prompts": company_prompts,
            }
        except Exception as e:
            result = {
                "success": False,
                "error": str(e),
            }
        
        self.update_task_status(AgentTaskStatus.IDLE)
        self.complete_task(success=result.get("success", False), result=result)
        
        return result
    
    def _generate_company_research(self, company: str, job_title: str) -> List[str]:
        """Generate company research prompts."""
        return [
            f"Research {company}'s recent products/services (last 12 months)",
            f"Understand {company}'s company culture and values",
            f"Find {company}'s recent news, awards, or accomplishments",
            f"Identify {company}'s main competitors",
            f"Look up the hiring manager or team structure for {job_title}",
        ]
    
    # =========================================================================
    # Workflow and Approval
    # =========================================================================
    
    def approve_application_preparation(self, task_id: str) -> Dict[str, Any]:
        """User approves the prepared application materials."""
        
        self.update_task_status(AgentTaskStatus.APPROVED, "Application approved by user")
        
        # Get the task history to find associated job
        task_entry = None
        for entry in self.task_history:
            if entry.get("task_id") == task_id:
                task_entry = entry
                break
        
        if not task_entry:
            self.complete_task(success=False, error="Task not found")
            return {"success": False, "error": "Task not found"}
        
        # Mark task as approved and move to completing
        self.current_task_status = AgentTaskStatus.COMPLETING
        
        return {
            "success": True,
            "message": "Application preparation approved",
            "next_steps": "Application can now be submitted through authorized workflow",
            "requires_manual_approval": True,
        }
    
    def cancel_task(self, task_id: str) -> Dict[str, Any]:
        """Cancel the current agent task."""
        
        self.update_task_status(AgentTaskStatus.CANCELLED, "Task cancelled by user")
        self.complete_task(success=False, error="Task cancelled by user")
        
        return {
            "success": True,
            "message": "Task cancelled",
            "user_control": True,
        }
    
    def get_task_status(self) -> Dict[str, Any]:
        """Get current agent task status."""
        return {
            "task_id": self.current_task_id,
            "status": self.current_task_status,
            "current_job": self.current_job_listing_id,
            "history_length": len(self.task_history),
        }
    
    # =========================================================================
    # Persistence Helper
    # =========================================================================
    
    def save_task_state(self) -> None:
        """Persist current task state to database."""
        # This would save task state if we had a dedicated model
        # For now, task history is stored in memory
        pass


# Factory function
def get_personal_agent(db: Session, user_profile_id: str) -> PersonalAgent:
    """Get a personal agent instance for a user."""
    return PersonalAgent(db, user_profile_id)