"""Job Discovery API Endpoints"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import (
    JobSource, JobListing, Application, UserProfile, JobPreferences, MasterResume
)
from ..models.models import JobSource
from ..schemas.connector_schemas import JobSearchRequest, JobSourceHealth
from ..services.job_discovery_service import JobDiscoveryService, run_async


def model_to_dict(model):
    """Convert SQLAlchemy model instance to dictionary, excluding None values and private fields"""
    if model is None:
        return None
    result = {}
    for key, value in model.__dict__.items():
        if not key.startswith('_'):
            if value is not None:
                result[key] = value
    return result


router = APIRouter(prefix="/jobs", tags=["jobs"])


# No fixed response_model: returns List[dict] normally, or a
# {"total": n, "jobs": [...]} envelope when include_total=true.
@router.get("/")
async def list_jobs(
    query: Optional[str] = Query(None, description="Search by title, company, or keywords"),
    location: Optional[str] = Query(None, description="Filter by location"),
    country: Optional[str] = Query(None, description="Filter by country code"),
    employment_type: Optional[str] = Query(None, description="Filter by employment type"),
    work_arrangement: Optional[str] = Query(None, description="remote, hybrid, onsite"),
    remote_only: Optional[bool] = Query(None, description="Only remote jobs"),
    salary_min: Optional[int] = Query(None, description="Minimum salary"),
    salary_max: Optional[int] = Query(None, description="Maximum salary"),
    experience_level: Optional[str] = Query(None, description="entry, mid, senior"),
    source: Optional[str] = Query(None, description="Filter by source name"),
    posted_within_days: Optional[int] = Query(None, ge=1, le=365, description="Posted within N days"),
    status: Optional[str] = Query("discovered", description="Job status"),
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
    sort_by: str = Query("discovered_date"),
    sort_desc: bool = Query(True),
    include_total: bool = Query(False, description="Return {'total': n, 'jobs': [...]} envelope"),
    db: Session = Depends(get_db)
):
    """List jobs with filtering, sorting and pagination."""
    service = JobDiscoveryService(db)

    jobs = service.search_jobs(
        query=query,
        location=location,
        country=country,
        employment_type=employment_type,
        work_arrangement=work_arrangement,
        remote_only=remote_only,
        salary_min=salary_min,
        salary_max=salary_max,
        experience_level=experience_level,
        status=status,
        limit=limit,
        offset=offset,
        sort_by=sort_by,
        sort_desc=sort_desc,
        source=source,
        posted_within_days=posted_within_days,
    )

    if not include_total:
        return [model_to_dict(job) for job in jobs]

    total = service.count_jobs(
        query=query,
        location=location,
        country=country,
        employment_type=employment_type,
        work_arrangement=work_arrangement,
        remote_only=remote_only,
        salary_min=salary_min,
        salary_max=salary_max,
        experience_level=experience_level,
        status=status,
        source=source,
        posted_within_days=posted_within_days,
    )
    return {"total": total, "jobs": [model_to_dict(job) for job in jobs]}


@router.get("/facets", response_model=dict)
async def get_job_facets(db: Session = Depends(get_db)):
    """Real distinct filter values with counts from stored jobs."""
    service = JobDiscoveryService(db)
    return service.get_facets()


# ---------------------------------------------------------------------------
# Saved jobs (Phase 3) - reuses job_listings.status: 'discovered' | 'saved'
# ---------------------------------------------------------------------------

@router.post("/{job_id}/save", response_model=dict)
async def save_job(job_id: str, db: Session = Depends(get_db)):
    """Mark a discovered job as saved (idempotent - no duplicate saves)."""
    job = db.query(JobListing).filter(JobListing.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status == "saved":
        return {"id": job.id, "status": "saved", "already_saved": True}

    previous_status = job.status
    job.status = "saved"
    db.commit()
    return {
        "id": job.id, "status": "saved",
        "already_saved": False, "previous_status": previous_status,
    }


@router.post("/{job_id}/unsave", response_model=dict)
async def unsave_job(job_id: str, db: Session = Depends(get_db)):
    """Move a saved job back to discovered."""
    job = db.query(JobListing).filter(JobListing.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    previous_status = job.status
    job.status = "discovered"
    db.commit()
    return {"id": job.id, "status": "discovered", "previous_status": previous_status}


@router.get("/saved/list", response_model=List[dict])
async def list_saved_jobs(
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """List saved jobs, each flagged with whether an application record exists."""
    jobs = (
        db.query(JobListing)
        .filter(JobListing.status == "saved")
        .order_by(JobListing.discovered_date.desc().nullslast())
        .offset(offset)
        .limit(limit)
        .all()
    )

    results = []
    for job in jobs:
        data = model_to_dict(job)
        application = (
            db.query(Application)
            .filter(Application.job_listing_id == job.id)
            .first()
        )
        data["has_application"] = application is not None
        data["application_status"] = application.status if application else None
        results.append(data)
    return results


# ---------------------------------------------------------------------------
# AI matching (Phase 4) - deterministic scoring against profile + preferences
# ---------------------------------------------------------------------------

@router.post("/match", response_model=dict)
async def match_jobs(
    profile_id: Optional[str] = Query(None, description="Profile to match against (latest if omitted)"),
    limit: int = Query(50, le=200, description="Max jobs to evaluate"),
    min_score: float = Query(0.0, ge=0.0, le=100.0, description="Return jobs scoring at or above this"),
    persist: bool = Query(True, description="Persist scores to job_listings.match_score"),
    db: Session = Depends(get_db)
):
    """Score discovered jobs against a profile using the deterministic matcher.

    Missing preference data is neutral (never penalized); per-job
    explanations are returned and persisted to match_reasons.
    """
    from ..services.job_matching_service import JobMatchingService

    profile = None
    if profile_id:
        profile = db.query(UserProfile).filter(UserProfile.id == profile_id).first()
    else:
        profile = (
            db.query(UserProfile)
            .order_by(UserProfile.created_at.desc())
            .first()
        )
    if not profile:
        raise HTTPException(status_code=404, detail="No user profile found")

    preferences = (
        db.query(JobPreferences)
        .filter(JobPreferences.user_profile_id == profile.id)
        .first()
    )

    # Skills from the active master resume, when parsed data exists
    resume_skills = None
    resume = (
        db.query(MasterResume)
        .filter(
            MasterResume.user_profile_id == profile.id,
            MasterResume.is_active == True,  # noqa: E712
        )
        .order_by(MasterResume.updated_at.desc())
        .first()
    )
    if resume and resume.parsed_structured_data:
        skills = resume.parsed_structured_data.get("skills")
        if isinstance(skills, list):
            resume_skills = [str(s) for s in skills if s]

    matcher = JobMatchingService(profile, preferences, resume_skills)

    jobs = (
        db.query(JobListing)
        .filter(JobListing.status == "discovered")
        .order_by(JobListing.discovered_date.desc().nullslast())
        .limit(limit)
        .all()
    )

    results = []
    for job in jobs:
        result = matcher.apply_to_job(job) if persist else matcher.compute_match(job)
        results.append({
            "job_id": job.id,
            "title": job.title,
            "company_name": job.company_name,
            "url": job.url,
            "source_name": job.source_name,
            "location": job.location,
            "posted_at": job.posted_at.isoformat() if job.posted_at else None,
            **result,
        })

    if persist:
        db.commit()

    results.sort(key=lambda r: r["match_score"], reverse=True)
    if min_score > 0:
        results = [r for r in results if r["match_score"] >= min_score]

    return {
        "profile_id": profile.id,
        "evaluated": len(jobs),
        "returned": len(results),
        "matches": results,
    }


@router.post("/discover", response_model=dict)
async def discover_jobs(
    source_name: Optional[str] = Query(None, description="Specific source to discover from"),
    query: Optional[str] = Query(None, description="Search query"),
    limit: int = Query(20, le=100),
    boards: Optional[str] = Query(None, description="Greenhouse board tokens (comma-separated)"),
    companies: Optional[str] = Query(None, description="Lever company slugs (comma-separated)"),
    db: Session = Depends(get_db)
):
    """Trigger job discovery from configured sources.

    One unavailable source never blocks the others: failures are recorded
    per-source in the returned result and in ``sources_status``.
    """
    service = JobDiscoveryService(db)

    search_query = None
    if query:
        search_query = {"q": query}
    if boards:
        search_query = {**(search_query or {}), "boards": [
            b.strip() for b in boards.split(",") if b.strip()
        ]}
    if companies:
        search_query = {**(search_query or {}), "companies": [
            c.strip() for c in companies.split(",") if c.strip()
        ]}

    if source_name:
        result = service.discover_from_source(source_name, search_query, limit)
    else:
        result = service.discover_all(search_query, limit)

    return result


@router.get("/sources", response_model=List[dict])
async def list_sources(db: Session = Depends(get_db)):
    """List all job sources"""
    sources = db.query(JobSource).all()
    return [model_to_dict(s) for s in sources]


@router.get("/sources/{source_id}/health", response_model=JobSourceHealth)
async def get_source_health(source_id: str, db: Session = Depends(get_db)):
    """Check health status of a job source"""
    from ..services.connectors import ConnectorRegistry

    source = db.query(JobSource).filter(JobSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    connector = ConnectorRegistry.get_connector(source.source_type, source.id)
    if not connector:
        connector = ConnectorRegistry.get_connector(source.name.lower().replace(' ', '_'))

    if connector:
        try:
            is_healthy = run_async(connector.is_healthy())
            return JobSourceHealth(
                source_id=source_id,
                source_name=source.name,
                is_healthy=is_healthy
            )
        except Exception as e:
            return JobSourceHealth(
                source_id=source_id,
                source_name=source.name,
                is_healthy=False,
                error_message=str(e)
            )

    return JobSourceHealth(
        source_id=source_id,
        source_name=source.name,
        is_healthy=False,
        error_message="Connector not found"
    )




# Source Management Endpoints
from ..schemas.connector_schemas import JobSourceConfigCreate, JobSourceConfigUpdate
from pydantic import BaseModel


class JobSourceCreateRequest(BaseModel):
    """Request body for creating a job source"""
    name: str
    source_type: str  # api, scraper, rss
    base_url: Optional[str] = None
    is_enabled: bool = True
    api_key: Optional[str] = None  # Never stored in plain text
    app_id: Optional[str] = None


class JobSourceUpdateRequest(BaseModel):
    """Request body for updating a job source"""
    name: Optional[str] = None
    source_type: Optional[str] = None
    base_url: Optional[str] = None
    is_enabled: Optional[bool] = None
    rate_limit: Optional[int] = None
    schedule: Optional[str] = None


@router.post("/sources", status_code=201, response_model=dict)
async def create_source(
    source: JobSourceCreateRequest,
    db: Session = Depends(get_db)
):
    """Create a new job source"""
    # Check if source name already exists
    existing = db.query(JobSource).filter(JobSource.name == source.name).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Source '{source.name}' already exists")

    # Create source (credentials handled separately)
    db_source = JobSource(
        name=source.name,
        source_type=source.source_type,
        base_url=source.base_url,
        is_enabled=source.is_enabled
    )

    db.add(db_source)
    db.commit()
    db.refresh(db_source)

    return model_to_dict(db_source)


@router.put("/sources/{source_id}", response_model=dict)
async def update_source(
    source_id: str,
    updates: JobSourceUpdateRequest,
    db: Session = Depends(get_db)
):
    """Update a job source configuration"""
    source = db.query(JobSource).filter(JobSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    # Validate source_type if provided
    valid_types = ["api", "scraper", "rss"]
    if updates.source_type and updates.source_type not in valid_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid source_type. Must be one of: {valid_types}"
        )

    # Update only allowed fields
    update_data = updates.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(source, field, value)

    db.commit()
    db.refresh(source)

    return model_to_dict(source)


@router.delete("/sources/{source_id}", status_code=204)
async def delete_source(source_id: str, db: Session = Depends(get_db)):
    """Delete a job source and its configuration"""
    from sqlalchemy import text

    # Check if source exists
    source = db.query(JobSource).filter(JobSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    # Delete related configs first
    conn = db.connection()
    conn.execute(text("DELETE FROM job_source_configs WHERE job_source_id = :sid"), {"sid": source_id})
    conn.execute(text("DELETE FROM connector_configs WHERE source_name = :name"), {"name": source.name.lower().replace(' ', '_')})

    # Delete the source
    db.delete(source)
    db.commit()

    return None


# Job detail endpoint - must come AFTER /sources and /sources/{source_id}/health
@router.get("/{job_id:path}", response_model=dict)
async def get_job(job_id: str, db: Session = Depends(get_db)):
    """Get a specific job by ID"""
    service = JobDiscoveryService(db)
    job = service.get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return model_to_dict(job)

