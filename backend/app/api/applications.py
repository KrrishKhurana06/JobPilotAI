"""Application Management API Endpoints

Provides full application lifecycle tracking:
- Create, read, update, delete applications
- Status transitions with history
- Batch preparation
- Follow-up management
- Dashboard statistics
"""

from datetime import datetime, timezone
from typing import List, Optional
from enum import Enum

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..database import get_db
from ..models.models import (
    Application, JobListing, UserProfile, MasterResume, CoverLetter, FollowUp
)


router = APIRouter(prefix="/applications", tags=["applications"])


# Application status lifecycle
class ApplicationStatus(str):
    DRAFT = "draft"
    INTERESTED = "interested"
    PREPARING = "preparing"
    READY_FOR_APPROVAL = "ready_for_approval"
    APPROVED = "approved"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    INTERVIEW = "interview"
    ASSESSMENT = "assessment"
    OFFER = "offer"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


# Status transitions - map each status to valid next statuses
VALID_TRANSITIONS = {
    ApplicationStatus.DRAFT: [
        ApplicationStatus.INTERESTED,
        ApplicationStatus.DRAFT
    ],
    ApplicationStatus.INTERESTED: [
        ApplicationStatus.PREPARING,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
        ApplicationStatus.INTERESTED
    ],
    ApplicationStatus.PREPARING: [
        ApplicationStatus.READY_FOR_APPROVAL,
        ApplicationStatus.INTERESTED  # Back to interested
    ],
    ApplicationStatus.READY_FOR_APPROVAL: [
        ApplicationStatus.APPROVED,
        ApplicationStatus.PREPARING  # Back to preparing
    ],
    ApplicationStatus.APPROVED: [
        ApplicationStatus.SUBMITTED,
        ApplicationStatus.READY_FOR_APPROVAL  # Back to ready
    ],
    ApplicationStatus.SUBMITTED: [
        ApplicationStatus.UNDER_REVIEW,
        ApplicationStatus.REJECTED,
        ApplicationStatus.OFFER,
        ApplicationStatus.WITHDRAWN
    ],
    ApplicationStatus.UNDER_REVIEW: [
        ApplicationStatus.INTERVIEW,
        ApplicationStatus.REJECTED,
        ApplicationStatus.OFFER
    ],
    ApplicationStatus.INTERVIEW: [
        ApplicationStatus.ASSESSMENT,
        ApplicationStatus.REJECTED,
        ApplicationStatus.OFFER
    ],
    ApplicationStatus.ASSESSMENT: [
        ApplicationStatus.OFFER,
        ApplicationStatus.REJECTED
    ],
    ApplicationStatus.OFFER: [
      ApplicationStatus.OFFER,  # Can stay on offer
      ApplicationStatus.REJECTED
    ],
    ApplicationStatus.REJECTED: [ApplicationStatus.WITHDRAWN],
    ApplicationStatus.WITHDRAWN: [],
}


def validate_status_transition(current: str, new_status: str) -> bool:
    """Validate if a status transition is allowed"""
    valid_next = VALID_TRANSITIONS.get(current, [])
    return new_status in valid_next


class ApplicationResponse(dict):
    """Response model for application data"""
    pass


@router.get("/", response_model=List[dict])
async def list_applications(
    user_id: Optional[str] = Query(None, description="Filter by user profile"),
    status: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_db)
):
    """List applications with optional filtering"""
    query = db.query(Application).join(JobListing)

    if user_id:
        query = query.filter(Application.user_profile_id == user_id)

    if status:
        query = query.filter(Application.status == status)

    applications = query.order_by(Application.created_at.desc()).all()

    results = []
    for app in applications:
        data = {
            "id": app.id,
            "status": app.status,
            "match_score": app.match_score,
            "notes": app.notes,
            "created_at": app.created_at.isoformat() if app.created_at else None,
            "applied_at": app.applied_at.isoformat() if app.applied_at else None,
            "job": {
                "id": app.job_listing.id,
                "title": app.job_listing.title,
                "company_name": app.job_listing.company_name,
                "url": app.job_listing.url,
                "source_name": app.job_listing.source_name,
            },
            "resume": {
                "id": app.generated_resume.id if app.generated_resume else None,
                "title": app.generated_resume.title if app.generated_resume else None,
            } if app.generated_resume else None,
            "cover_letter": {
                "id": app.cover_letter.id if app.cover_letter else None,
            } if app.cover_letter else None,
        }
        results.append(data)

    return results


@router.get("/stats", response_model=dict)
async def get_application_stats(user_id: str, db: Session = Depends(get_db)):
    """Get application statistics for a user"""
    total = db.query(Application).filter(
        Application.user_profile_id == user_id
    ).count()

    stats = {
        "total": total,
        "draft": db.query(Application).filter(
            Application.user_profile_id == user_id,
            Application.status == ApplicationStatus.DRAFT
        ).count(),
        "interested": db.query(Application).filter(
            Application.user_profile_id == user_id,
            Application.status == ApplicationStatus.INTERESTED
        ).count(),
        "submitted": db.query(Application).filter(
            Application.user_profile_id == user_id,
            Application.status == ApplicationStatus.SUBMITTED
        ).count(),
        "under_review": db.query(Application).filter(
            Application.user_profile_id == user_id,
            Application.status == ApplicationStatus.UNDER_REVIEW
        ).count(),
        "interview": db.query(Application).filter(
            Application.user_profile_id == user_id,
            Application.status == ApplicationStatus.INTERVIEW
        ).count(),
        "offer": db.query(Application).filter(
            Application.user_profile_id == user_id,
            Application.status == ApplicationStatus.OFFER
        ).count(),
        "rejected": db.query(Application).filter(
            Application.user_profile_id == user_id,
            Application.status == ApplicationStatus.REJECTED
        ).count(),
    }

    # True per-status counts (the old code mislabeled submitted+under_review+
    # interview+offer as "ready_for_approval", hiding the real count).
    stats["ready_for_approval"] = db.query(Application).filter(
        Application.user_profile_id == user_id,
        Application.status == ApplicationStatus.READY_FOR_APPROVAL
    ).count()
    stats["preparing"] = db.query(Application).filter(
        Application.user_profile_id == user_id,
        Application.status == ApplicationStatus.PREPARING
    ).count()
    stats["approved"] = db.query(Application).filter(
        Application.user_profile_id == user_id,
        Application.status == ApplicationStatus.APPROVED
    ).count()
    stats["withdrawn"] = db.query(Application).filter(
        Application.user_profile_id == user_id,
        Application.status == ApplicationStatus.WITHDRAWN
    ).count()

    return stats


@router.get("/{application_id}", response_model=dict)
async def get_application(application_id: str, db: Session = Depends(get_db)):
    """Get a specific application by ID"""
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    return {
        "id": app.id,
        "status": app.status,
        "match_score": app.match_score,
        "notes": app.notes,
        "created_at": app.created_at.isoformat() if app.created_at else None,
        "updated_at": app.updated_at.isoformat() if app.updated_at else None,
        "applied_at": app.applied_at.isoformat() if app.applied_at else None,
        "job": {
            "id": app.job_listing.id,
            "title": app.job_listing.title,
            "company_name": app.job_listing.company_name,
            "location": app.job_listing.location,
            "url": app.job_listing.url,
            "source_name": app.job_listing.source_name,
            "employment_type": app.job_listing.employment_type,
            "work_arrangement": app.job_listing.work_arrangement,
            "description": app.job_listing.description[:500] if app.job_listing.description else None,
            "match_score": app.job_listing.match_score,
        },
        "resume": {
            "id": app.generated_resume.id if app.generated_resume else None,
            "title": app.generated_resume.title if app.generated_resume else None,
            "tailored_text_preview": app.generated_resume.tailored_text[:500] if app.generated_resume and app.generated_resume.tailored_text else None,
        } if app.generated_resume else None,
        "cover_letter": {
            "id": app.cover_letter.id if app.cover_letter else None,
            "title": app.cover_letter.title if app.cover_letter else None,
            "content_preview": app.cover_letter.content[:500] if app.cover_letter and app.cover_letter.content else None,
        } if app.cover_letter else None,
        "email_messages": [
            {
                "id": msg.id,
                "subject": msg.subject,
                "direction": msg.direction,
                "status": msg.status,
                "sent_at": msg.sent_at.isoformat() if msg.sent_at else None,
            }
            for msg in app.email_messages
        ],
        "follow_ups": [
            {
                "id": fu.id,
                "scheduled_for": fu.scheduled_for.isoformat() if fu.scheduled_for else None,
                "status": fu.status,
                "reminder_notes": fu.reminder_notes,
            }
            for fu in app.follow_ups
        ],
    }


@router.post("/", response_model=dict)
async def create_application(
    job_id: str,
    user_id: str,
    resume_id: Optional[str] = None,
    cover_letter_id: Optional[str] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Create a new application from a job listing"""
    # Verify job exists
    job = db.query(JobListing).filter(JobListing.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Check for duplicate application
    existing = db.query(Application).filter(
        Application.user_profile_id == user_id,
        Application.job_listing_id == job_id
    ).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Application for this job already exists"
        )

    # Verify user profile exists
    user = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User profile not found")

    # Create application
    app = Application(
        user_profile_id=user_id,
        job_listing_id=job_id,
        status=ApplicationStatus.INTERESTED,
        notes=notes,
    )

    db.add(app)
    db.commit()
    db.refresh(app)

    return {
        "application_id": app.id,
        "status": app.status,
        "created_at": app.created_at.isoformat() if app.created_at else None,
    }


@router.put("/{application_id}/status", response_model=dict)
async def update_application_status(
    application_id: str,
    new_status: str,
    db: Session = Depends(get_db)
):
    """Update application status with validation"""
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    # Validate status
    if new_status not in VALID_TRANSITIONS:
        raise HTTPException(status_code=400, detail=f"Invalid status: {new_status}")

    # Validate transition
    if not validate_status_transition(app.status, new_status):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition from {app.status} to {new_status}"
        )

    # Update status
    old_status = app.status
    app.status = new_status

    # If marking as submitted, record the submission time
    if new_status == ApplicationStatus.SUBMITTED and not app.applied_at:
        app.applied_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(app)

    return {
        "application_id": app.id,
        "previous_status": old_status,
        "current_status": app.status,
        "applied_at": app.applied_at.isoformat() if app.applied_at else None,
    }


@router.put("/{application_id}/notes", response_model=dict)
async def update_application_notes(
    application_id: str,
    notes: str,
    db: Session = Depends(get_db)
):
    """Update application notes"""
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    app.notes = notes
    db.commit()

    return {"success": True, "notes": app.notes}


@router.delete("/{application_id}", response_model=dict)
async def delete_application(application_id: str, db: Session = Depends(get_db)):
    """Delete an application"""
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    db.delete(app)
    db.commit()

    return {"success": True, "message": "Application deleted"}


# =============================================================================
# BATCH OPERATIONS
# =============================================================================

@router.post("/batch-prepare", response_model=dict)
async def batch_prepare_applications(
    job_ids: List[str],
    user_id: str,
    db: Session = Depends(get_db)
):
    """Batch prepare applications for multiple jobs"""
    results = {
        "prepared": [],
        "missing_info": [],
        "already_exists": []
    }

    user_profile = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not user_profile:
        raise HTTPException(status_code=404, detail="User profile not found")

    # Get user's resumes
    resumes = db.query(MasterResume).filter(
        MasterResume.user_profile_id == user_id,
        MasterResume.is_active == True
    ).all()

    master_resume = resumes[0] if resumes else None

    for job_id in job_ids:
        # Check if job exists
        job = db.query(JobListing).filter(JobListing.id == job_id).first()
        if not job:
            results["missing_info"].append({
                "job_id": job_id,
                "reason": "Job not found"
            })
            continue

        # Check if application already exists
        existing = db.query(Application).filter(
            Application.user_profile_id == user_id,
            Application.job_listing_id == job_id
        ).first()
        if existing:
            results["already_exists"].append({
                "job_id": job_id,
                "application_id": existing.id,
                "status": existing.status
            })
            continue

        # Prepare application data
        app_data = {
            "job_id": job_id,
            "job_title": job.title,
            "company": job.company_name,
            "url": job.url,
            "source": job.source_name,
            "missing_info": [],
            "has_resume": master_resume is not None,
            "ready_for_approval": True,
        }

        if not master_resume:
            app_data["missing_info"].append("No master resume available")
            app_data["ready_for_approval"] = False

        results["prepared"].append(app_data)

    return results


@router.post("/batch-create", response_model=dict)
async def batch_create_applications(
    preparations: List[dict],
    user_id: str,
    db: Session = Depends(get_db)
):
    """Create multiple applications from prepared data"""
    created = []
    errors = []

    for prep in preparations:
        try:
            job_id = prep.get("job_id")
            if not job_id:
                continue

            # Check for duplicate
            existing = db.query(Application).filter(
                Application.user_profile_id == user_id,
                Application.job_listing_id == job_id
            ).first()
            if existing:
                continue

            app = Application(
                user_profile_id=user_id,
                job_listing_id=job_id,
                status=ApplicationStatus.READY_FOR_APPROVAL,
            )

            db.add(app)
            created.append({
                "application_id": app.id,
                "job_id": job_id,
                "status": app.status
            })
        except Exception as e:
            errors.append({
                "job_id": prep.get("job_id"),
                "error": str(e)
            })

    db.commit()

    return {
        "created_count": len(created),
        "created": created,
        "errors": errors
    }


# =============================================================================
# APPLICATION PREPARATION & APPROVAL ENDPOINTS
# =============================================================================

@router.post("/{application_id}/ready-for-approval", response_model=dict)
async def set_ready_for_approval(
    application_id: str,
    notes: Optional[str] = None,
    resume_id: Optional[str] = None,
    cover_letter_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Mark application as ready for approval with optional resume and cover letter"""
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    # Invalidate approval if material data changes
    if app.approved_at:
        app.approved_at = None
        app.submission_confirmation = False

    app.ready_for_approval = True
    app.ready_for_approval_notes = notes
    app.status = ApplicationStatus.READY_FOR_APPROVAL

    db.commit()
    db.refresh(app)

    return {
        "application_id": app.id,
        "ready_for_approval": True,
        "notes": notes,
        "status": app.status
    }


@router.post("/{application_id}/approve", response_model=dict)
async def approve_application(
    application_id: str,
    db: Session = Depends(get_db)
):
    """Approve application for submission (records approval timestamp)"""
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    if app.status != ApplicationStatus.READY_FOR_APPROVAL:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve application in status: {app.status}. Must be 'ready_for_approval'"
        )

    app.approved_at = datetime.now(timezone.utc)
    app.submission_confirmation = False  # Not yet submitted, user confirmation pending
    db.commit()
    db.refresh(app)

    return {
        "application_id": app.id,
        "approved_at": app.approved_at.isoformat(),
        "status": app.status,
        "submission_confirmation": False
    }


@router.post("/{application_id}/confirm-submission", response_model=dict)
async def confirm_submission(
    application_id: str,
    db: Session = Depends(get_db)
):
    """User manually confirms actual submission"""
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    if not app.approved_at:
        raise HTTPException(
            status_code=400,
            detail="Application must be approved before submission confirmation"
        )

    app.status = ApplicationStatus.SUBMITTED
    app.submission_confirmation = True
    app.applied_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(app)

    return {
        "application_id": app.id,
        "status": app.status,
        "applied_at": app.applied_at.isoformat(),
        "submission_confirmation": True
    }


@router.post("/{application_id}/follow-up", response_model=dict)
async def create_follow_up(
    application_id: str,
    scheduled_for: str,
    reminder_notes: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Create a follow-up task for an application"""
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    from ..models.models import FollowUp

    try:
        scheduled = datetime.fromisoformat(scheduled_for.replace('Z', '+00:00'))
    except ValueError:
        scheduled = datetime.fromisoformat(scheduled_for)

    follow_up = FollowUp(
        application_id=application_id,
        scheduled_for=scheduled,
        reminder_notes=reminder_notes,
        status="pending"
    )

    db.add(follow_up)
    db.commit()
    db.refresh(follow_up)

    return {
        "follow_up_id": follow_up.id,
        "application_id": application_id,
        "scheduled_for": follow_up.scheduled_for.isoformat(),
        "status": follow_up.status
    }


@router.get("/{application_id}/overdue-follow-ups", response_model=list[dict])
async def get_overdue_follow_ups(
    application_id: str,
    db: Session = Depends(get_db)
):
    """Get overdue follow-ups for an application"""
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    from sqlalchemy import func
    from datetime import datetime, timezone

    overdue = db.query(FollowUp).filter(
        FollowUp.application_id == application_id,
        FollowUp.status == "pending",
        FollowUp.scheduled_for < datetime.now(timezone.utc)
    ).all()

    return [
        {
            "id": fu.id,
            "scheduled_for": fu.scheduled_for.isoformat(),
            "reminder_notes": fu.reminder_notes,
            "status": fu.status
        }
        for fu in overdue
    ]


@router.get("/{application_id}/job-application-data", response_model=dict)
async def get_job_application_data(
    application_id: str,
    db: Session = Depends(get_db)
):
    """Get all data needed to view/create an application for a job"""
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    job = db.query(JobListing).filter(JobListing.id == app.job_listing_id).first()
    user = db.query(UserProfile).filter(UserProfile.id == app.user_profile_id).first()
    resumes = db.query(MasterResume).filter(
        MasterResume.user_profile_id == user.id,
        MasterResume.is_active == True
    ).all()

    return {
        "application": {
            "id": app.id,
            "status": app.status,
            "ready_for_approval": app.ready_for_approval,
            "ready_for_approval_notes": app.ready_for_approval_notes,
            "approved_at": app.approved_at.isoformat() if app.approved_at else None,
            "submission_confirmation": app.submission_confirmation,
            "applied_at": app.applied_at.isoformat() if app.applied_at else None,
        },
        "job": {
            "id": job.id,
            "title": job.title,
            "company_name": job.company_name,
            "url": job.url,
            "location": job.location,
            "is_remote": job.is_remote,
            "employment_type": job.employment_type,
            "work_arrangement": job.work_arrangement,
            "description": job.description,
            "salary_range": job.salary_range,
            "posted_at": job.posted_at.isoformat() if job.posted_at else None,
            "match_score": job.match_score,
        },
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "headline": user.headline,
        },
        "resumes": [
            {
                "id": r.id,
                "title": r.title,
                "file_type": r.file_type,
                "is_master": r.is_master,
                "parsed_structured_data": r.parsed_structured_data
            }
            for r in resumes
        ],
        "cover_letters": [],  # TODO: Implement cover letter listing
    }

