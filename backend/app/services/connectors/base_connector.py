"""Abstract base class for job discovery connectors"""

from abc import ABC, abstractmethod
from typing import List, Optional
from datetime import datetime

from ...schemas.connector_schemas import JobListingNormalized, JobSourceConfigRead


class BaseConnector(ABC):
    """
    Abstract base class for all job source connectors.

    Each connector must implement:
    - fetch_jobs: Fetch jobs from the source
    - is_healthy: Check if the source is accessible
    - parse_job: Parse a raw job listing to normalized format
    """

    def __init__(self, config: Optional[JobSourceConfigRead] = None):
        """Initialize connector with optional configuration"""
        self.config = config
        self.name = config.name if config else self.__class__.__name__
        self.source_type = config.source_type if config else "api"
        self.is_enabled = config.is_enabled if config else True
        self.rate_limit = config.rate_limit if config and config.rate_limit else 60
        self.last_scraped_at: Optional[datetime] = None
        self.last_error: Optional[str] = None

    @abstractmethod
    async def fetch_jobs(
        self,
        query: Optional[dict] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[JobListingNormalized]:
        """
        Fetch jobs from the source.

        Args:
            query: Search query parameters
            limit: Maximum number of jobs to return
            offset: Number of jobs to skip

        Returns:
            List of normalized job listings
        """
        pass

    @abstractmethod
    async def is_healthy(self) -> bool:
        """Check if the source is accessible and healthy"""
        pass

    def get_rate_limit_delay(self) -> float:
        """Calculate delay between requests based on rate limit"""
        return 60.0 / self.rate_limit

    def normalize_job(self, raw_job: dict) -> JobListingNormalized:
        """
        Normalize a raw job listing to standard format.

        Override in subclasses to handle source-specific formatting.
        """
        return JobListingNormalized(
            source_name=self.name,
            external_id=raw_job.get('id') or raw_job.get('job_id'),
            title=raw_job.get('title', ''),
            company_name=raw_job.get('company') or raw_job.get('company_name', ''),
            location=raw_job.get('location'),
            country=raw_job.get('country'),
            is_remote=raw_job.get('is_remote', raw_job.get('remote', False)),
            work_arrangement=raw_job.get('work_arrangement'),
            job_type=raw_job.get('type') or raw_job.get('job_type'),
            employment_type=raw_job.get('employment_type'),
            experience_level=raw_job.get('experience_level'),
            description=raw_job.get('description', ''),
            requirements=raw_job.get('requirements') or raw_job.get('requirements_html'),
            skills_required=raw_job.get('skills_required', raw_job.get('skills', [])),
            skills_preferred=raw_job.get('skills_preferred', []),
            salary_min=raw_job.get('salary_min') or raw_job.get('min_salary'),
            salary_max=raw_job.get('salary_max') or raw_job.get('max_salary'),
            salary_currency=raw_job.get('currency', 'INR'),
            url=raw_job.get('url') or raw_job.get('apply_url') or raw_job.get('application_url', ''),
            posted_at=raw_job.get('posted_at'),
            source_metadata=raw_job
        )

    def calculate_content_hash(self, job: JobListingNormalized) -> str:
        """Calculate MD5 hash for deduplication"""
        import hashlib
        content = f"{job.title}|{job.company_name}|{job.location}|{job.description}"
        return hashlib.md5(content.encode()).hexdigest()

    def extract_skills(self, description: str) -> List[str]:
        """Extract skills from job description (basic implementation)"""
        # This should be overridden with proper NLP extraction
        common_skills = [
            'python', 'java', 'javascript', 'typescript', 'react', 'angular',
            'nodejs', 'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'ml', 'ai',
            'tensorflow', 'pytorch', 'sql', 'postgresql', 'mongodb', 'redis'
        ]
        desc_lower = description.lower()
        return [skill for skill in common_skills if skill in desc_lower]

