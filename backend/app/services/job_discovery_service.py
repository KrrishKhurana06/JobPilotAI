"""Job Discovery Service - orchestrates connectors and persistence"""

import uuid
import asyncio
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, text, func

from ..database import Base
from ..models.models import JobSource, JobListing
from .connectors import ConnectorRegistry
from ..schemas.connector_schemas import JobListingNormalized, JobSourceConfigRead
from .job_normalization import (
    normalize_company_name,
    normalize_location,
    normalize_country,
    DuplicateDetector,
    calculate_content_hash,
    is_expired,
    mark_expired_jobs,
)


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def run_async(coro):
    """Run a coroutine from sync code, whether or not a loop is already running.

    ``asyncio.run`` raises ``RuntimeError`` when called from inside a running
    event loop (e.g. an ``async def`` FastAPI route executing on the main
    loop). Fall back to a worker thread with its own loop in that case.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(asyncio.run, coro).result()


class JobDiscoveryService:
    """
    Service for discovering and persisting jobs from multiple sources.

    Handles:
    - Fetching jobs from registered connectors
    - Normalization to standard format
    - Deduplication via content hash
    - Error handling for failed connectors
    """

    def __init__(self, db: Session):
        self.db = db
        self.duplicate_detector = DuplicateDetector()

    def discover_from_source(
        self,
        source_name: str,
        query: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Discover jobs from a specific connector source.

        Returns:
            Dict with 'jobs_fetched', 'jobs_added', 'duplicates_skipped', 'errors'
        """
        result = {
            'jobs_fetched': 0,
            'jobs_added': 0,
            'duplicates_skipped': 0,
            'errors': []
        }

        # Get connector
        connector = ConnectorRegistry.get_connector(source_name)
        if not connector:
            result['errors'].append(f"Connector '{source_name}' not found")
            return result

        # Check health
        try:
            if not run_async(connector.is_healthy()):
                result['errors'].append(f"Connector '{source_name}' is unhealthy")
                return result
        except Exception as e:
            result['errors'].append(f"Health check failed: {str(e)}")
            return result

        # Fetch jobs
        try:
            jobs = run_async(connector.fetch_jobs(query=query, limit=limit, offset=offset))
            result['jobs_fetched'] = len(jobs)
        except Exception as e:
            result['errors'].append(f"Fetch failed: {str(e)}")
            return result

        # Persist jobs
        for job in jobs:
            added = self._persist_job(job)
            if added:
                result['jobs_added'] += 1
            else:
                result['duplicates_skipped'] += 1

        return result

    def discover_all(
        self,
        query: Optional[Dict[str, Any]] = None,
        limit: int = 100
    ) -> Dict[str, Any]:
        """
        Discover jobs from all enabled connectors.
        """
        result = {
            'sources': {},
            'sources_status': [],
            'total_jobs_fetched': 0,
            'total_jobs_added': 0,
            'total_duplicates_skipped': 0,
            'errors': []
        }

        for source_name in ConnectorRegistry.list_connectors():
            source_result = self.discover_from_source(source_name, query, limit)
            result['sources'][source_name] = source_result

            ok = not source_result.get('errors')
            result['sources_status'].append({
                'source': source_name,
                'status': 'ok' if ok else 'error',
                'jobs_fetched': source_result['jobs_fetched'],
                'jobs_added': source_result['jobs_added'],
                'duplicates_skipped': source_result['duplicates_skipped'],
                'errors': source_result.get('errors', []),
            })

            result['total_jobs_fetched'] += source_result['jobs_fetched']
            result['total_jobs_added'] += source_result['jobs_added']
            result['total_duplicates_skipped'] += source_result['duplicates_skipped']
            for err in source_result.get('errors', []):
                result['errors'].append(f"{source_name}: {err}")

        return result

    def _persist_job(self, job: JobListingNormalized) -> bool:
        """
        Persist a normalized job to the database.
        Returns True if added, False if duplicate (already exists).
        """
        job_dict = job.model_dump()

        # Normalize fields for comparison
        job_dict["company_name_normalized"] = normalize_company_name(job.company_name)
        job_dict["location_normalized"] = normalize_location(job.location)
        job_dict["country_normalized"] = normalize_country(job.country)

        # MD5 content hash for exact duplicate detection
        content_hash = calculate_content_hash(job_dict)

        # Check if job already exists by exact content hash
        existing = self.db.query(JobListing).filter(
            JobListing.content_hash == content_hash
        ).first()

        if existing:
            return False  # Exact duplicate

        # Similarity-based duplicate detection against recent jobs
        recent_jobs = (
            self.db.query(JobListing)
            .order_by(JobListing.discovered_date.desc())
            .limit(200)
            .all()
        )
        for existing_job in recent_jobs:
            existing_dict = {
                "title": existing_job.title,
                "company_name": existing_job.company_name,
                "description": existing_job.description or "",
                "location": existing_job.location,
            }
            is_dup, score, field_scores = self.duplicate_detector.is_duplicate(
                job_dict, existing_dict
            )
            if is_dup:
                return False  # Similar duplicate

        # Convert to database model
        db_job = JobListing(
            id=generate_uuid(),
            external_id=job.external_id,
            title=job.title,
            company_name=job.company_name,
            location=job.location,
            is_remote=job.is_remote,
            job_type=job.job_type or 'full-time',
            description=job.description,
            requirements=job.requirements,
            url=job.url,
            salary_range=f"{job.salary_min}-{job.salary_max}" if job.salary_min and job.salary_max else None,
            match_score=None,
            match_reasons=None,
            status='discovered',
            country=job.country,
            employment_type=job.employment_type,
            experience_level=job.experience_level,
            salary_min=job.salary_min,
            salary_max=job.salary_max,
            salary_currency=job.salary_currency,
            work_arrangement=job.work_arrangement,
            discovered_date=datetime.now(timezone.utc),
            posted_at=job.posted_at,
            skills_required=job.skills_required,
            skills_preferred=job.skills_preferred,
            source_name=job.source_name,
            source_metadata=(
                job.source_metadata
                if isinstance(job.source_metadata, dict)
                else (job.source_metadata.model_dump() if job.source_metadata else {})
            ),
            content_hash=content_hash
        )

        self.db.add(db_job)
        self.db.commit()

        return True

    def search_jobs(
        self,
        query: Optional[str] = None,
        location: Optional[str] = None,
        country: Optional[str] = None,
        employment_type: Optional[str] = None,
        work_arrangement: Optional[str] = None,
        remote_only: Optional[bool] = None,
        salary_min: Optional[int] = None,
        salary_max: Optional[int] = None,
        experience_level: Optional[str] = None,
        status: Optional[str] = 'discovered',
        limit: int = 20,
        offset: int = 0,
        sort_by: str = 'discovered_date',
        sort_desc: bool = True,
        source: Optional[str] = None,
        posted_within_days: Optional[int] = None
    ) -> List[JobListing]:
        """
        Search jobs with filters and pagination.
        """
        db_query = self.db.query(JobListing)

        # Build filters
        filters = []

        if query:
            filters.append(
                or_(
                    JobListing.title.ilike(f'%{query}%'),
                    JobListing.description.ilike(f'%{query}%'),
                    JobListing.company_name.ilike(f'%{query}%')
                )
            )

        if location:
            filters.append(JobListing.location.ilike(f'%{location}%'))

        if country:
            filters.append(JobListing.country == country)

        if employment_type:
            filters.append(JobListing.employment_type == employment_type)

        if work_arrangement:
            filters.append(JobListing.work_arrangement == work_arrangement)

        if remote_only is not None:
            filters.append(JobListing.is_remote == remote_only)

        if salary_min is not None:
            filters.append(text(f"CAST(salary_min AS INTEGER) >= {salary_min}"))

        if salary_max is not None:
            filters.append(text(f"CAST(salary_max AS INTEGER) <= {salary_max}"))

        if experience_level:
            filters.append(JobListing.experience_level == experience_level)

        if source:
            filters.append(JobListing.source_name == source)

        if posted_within_days is not None:
            cutoff = datetime.now(timezone.utc) - timedelta(days=int(posted_within_days))
            filters.append(JobListing.posted_at >= cutoff)

        if status:
            filters.append(JobListing.status == status)

        # Apply filters
        if filters:
            db_query = db_query.filter(and_(*filters))

        # Sort
        if sort_by == 'discovered_date':
            if sort_desc:
                db_query = db_query.order_by(JobListing.discovered_date.desc())
            else:
                db_query = db_query.order_by(JobListing.discovered_date.asc())
        elif sort_by == 'match_score':
            db_query = db_query.order_by(JobListing.match_score.desc().nullslast())
        elif sort_by == 'salary_min':
            db_query = db_query.order_by(
                JobListing.salary_min.desc().nullslast()
            )
        elif sort_by == 'posted_at':
            if sort_desc:
                db_query = db_query.order_by(JobListing.posted_at.desc().nullslast())
            else:
                db_query = db_query.order_by(JobListing.posted_at.asc().nullslast())

        # Paginate
        jobs = db_query.offset(offset).limit(limit).all()

        return jobs

    def count_jobs(self, **kwargs) -> int:
        """Count jobs matching the same filters as search_jobs (for pagination)."""
        db_query = self.db.query(JobListing)
        filters = []

        if kwargs.get('query'):
            q = kwargs['query']
            filters.append(
                or_(
                    JobListing.title.ilike(f'%{q}%'),
                    JobListing.description.ilike(f'%{q}%'),
                    JobListing.company_name.ilike(f'%{q}%')
                )
            )
        if kwargs.get('location'):
            filters.append(JobListing.location.ilike(f"%{kwargs['location']}%"))
        if kwargs.get('country'):
            filters.append(JobListing.country == kwargs['country'])
        if kwargs.get('employment_type'):
            filters.append(JobListing.employment_type == kwargs['employment_type'])
        if kwargs.get('work_arrangement'):
            filters.append(JobListing.work_arrangement == kwargs['work_arrangement'])
        if kwargs.get('remote_only') is not None:
            filters.append(JobListing.is_remote == kwargs['remote_only'])
        if kwargs.get('salary_min') is not None:
            filters.append(text(f"CAST(salary_min AS INTEGER) >= {kwargs['salary_min']}"))
        if kwargs.get('salary_max') is not None:
            filters.append(text(f"CAST(salary_max AS INTEGER) <= {kwargs['salary_max']}"))
        if kwargs.get('experience_level'):
            filters.append(JobListing.experience_level == kwargs['experience_level'])
        if kwargs.get('status'):
            filters.append(JobListing.status == kwargs['status'])
        if kwargs.get('source'):
            filters.append(JobListing.source_name == kwargs['source'])
        if kwargs.get('posted_within_days') is not None:
            cutoff = datetime.now(timezone.utc) - timedelta(days=int(kwargs['posted_within_days']))
            filters.append(JobListing.posted_at >= cutoff)

        if filters:
            db_query = db_query.filter(and_(*filters))
        return db_query.count()

    def get_facets(self) -> Dict[str, List[Dict[str, Any]]]:
        """Distinct filter values with real counts from stored jobs."""
        def distinct_with_count(column):
            rows = (
                self.db.query(column, func.count(JobListing.id))
                .filter(column.isnot(None), column != '')
                .group_by(column)
                .order_by(func.count(JobListing.id).desc())
                .all()
            )
            return [
                {"value": value, "count": count}
                for value, count in rows
                if value is not None
            ]

        return {
            "countries": distinct_with_count(JobListing.country),
            "sources": distinct_with_count(JobListing.source_name),
            "employment_types": distinct_with_count(JobListing.employment_type),
            "work_arrangements": distinct_with_count(JobListing.work_arrangement),
            "experience_levels": distinct_with_count(JobListing.experience_level),
            "salary_currencies": distinct_with_count(JobListing.salary_currency),
        }

    def get_job(self, job_id: str) -> Optional[JobListing]:
        """Get a specific job by ID."""
        return self.db.query(JobListing).filter(JobListing.id == job_id).first()

    def get_job_count(self, filters: Optional[Dict] = None) -> int:
        """Get total count for pagination."""
        query = self.db.query(JobListing)
        if filters:
            for key, value in filters.items():
                if hasattr(JobListing, key) and value:
                    query = query.filter(getattr(JobListing, key) == value)
        return query.count()

