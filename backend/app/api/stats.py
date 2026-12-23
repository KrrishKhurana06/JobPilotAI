"""Dashboard Stats API Endpoints"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import JobSource, JobListing

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=dict)
async def get_dashboard_stats(db: Session = Depends(get_db)):
    """Return aggregate job counts for dashboard purposes."""
    from sqlalchemy import func

    total_jobs = db.query(JobListing).count()
    saved_jobs = db.query(JobListing).filter(JobListing.status == "saved").count()
    discovered_jobs = db.query(JobListing).filter(JobListing.status == "discovered").count()
    matched_jobs = db.query(JobListing).filter(
        JobListing.status == "discovered",
        JobListing.match_score.isnot(None)
    ).count()

    source_count = db.query(JobSource).count()

    # Match score distribution
    all_matched = db.query(JobListing.match_score).filter(
        JobListing.status == "discovered",
        JobListing.match_score.isnot(None)
    ).all()
    matched_values = [m[0] for m in all_matched if m[0] is not None]
    high_matches = sum(1 for s in matched_values if s >= 0.7)
    medium_matches = sum(1 for s in matched_values if 0.4 <= s < 0.7)

    return {
        "total_jobs": total_jobs,
        "saved_jobs": saved_jobs,
        "discovered_jobs": discovered_jobs,
        "matched_jobs": matched_jobs,
        "source_count": source_count,
        "match_score_distribution": {
            "high_matches": high_matches,
            "medium_matches": medium_matches,
        }
    }

