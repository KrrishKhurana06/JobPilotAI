"""Resume API endpoints"""

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..auth import get_current_user
from ..models.models import MasterResume, UserProfile, JobListing
from ..schemas.schemas import MasterResumeRead, MasterResumeUpload
from ..schemas.resume_analysis import (
    ResumeAnalysisResponse,
    ATSAnalysisResponse,
    JobMatchResponse,
)
from ..services.resume_service import ResumeService
from ..services.resume_analysis_service import ResumeAnalysisService
from ..services.ats_analysis_service import ATSAnalysisService
from ..services.resume_job_matching import ResumeJobMatchingService
from ..services.resume_parser import parse_resume
from ..services.resume_optimization_service import ResumeOptimizationService
from ..services.tailored_resume import generate_tailored_resume
from ..schemas.resume_optimization import (
    OptimizeResumeRequest,
    OptimizationResponse,
    SuggestionActionRequest,
    SuggestionActionResponse,
    TailorResumeRequest,
    TailorResumeResponse,
    ResumeVersionRead,
    ResumeVersionCreate,
)

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/upload", response_model=MasterResumeRead)
async def upload_resume(
    upload_file: UploadFile = File(...),
    title: str = "Master Resume",
    is_master: bool = True,
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload and extract text from a resume file (PDF or DOCX)"""

    if upload_file.content_type not in ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Please upload PDF or DOCX files."
        )

    # Read file content
    content = await upload_file.read()

    # Save file
    safe_filename = f"{current_user.id}_{upload_file.filename}"
    saved_path = resume_service.save_uploaded_file(content, safe_filename)

    # Extract text
    extract_result = resume_service.extract_text(saved_path)
    if not extract_result.success:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Text extraction failed: {extract_result.error}"
        )

    # Create database record
    db_resume = MasterResume(
        title=title,
        user_profile_id=current_user.id,
        file_type=extract_result.file_type,
        file_path=str(saved_path),
        extracted_text=extract_result.text,
        parsed_structured_data=extract_result.parsed_data,
        is_master=is_master
    )

    db.add(db_resume)
    db.commit()
    db.refresh(db_resume)

    return {
        "id": db_resume.id,
        "title": db_resume.title,
        "file_type": db_resume.file_type,
        "is_master": db_resume.is_master,
        "version": db_resume.version,
        "created_at": db_resume.created_at
    }


@router.get("/{resume_id}", response_model=MasterResumeRead)
async def get_resume(resume_id: str, db: Session = Depends(get_db)):
    """Get a resume by ID"""
    resume = db.query(MasterResume).filter(MasterResume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume


@router.get("/", response_model=list[MasterResumeRead])
async def list_resumes(user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """List all resumes, optionally filtered by user"""
    query = db.query(MasterResume)
    if user_id:
        query = query.filter(MasterResume.user_profile_id == user_id)
    return query.all()


@router.get("/{resume_id}/parsed")
@router.get("/{resume_id}/parse")
async def get_parsed_resume(resume_id: str, db: Session = Depends(get_db)):
    """Get structured parsed data for a resume"""
    resume = db.query(MasterResume).filter(MasterResume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    if resume.parsed_structured_data:
        return resume.parsed_structured_data
    
    # If not yet parsed, parse on the fly from extracted text
    if resume.extracted_text:
        parsed = parse_resume(resume.extracted_text)
        resume.parsed_structured_data = parsed
        db.commit()
        return parsed
    
    raise HTTPException(status_code=400, detail="Resume has no extracted text to parse")


@router.get("/{resume_id}/analysis")
@router.post("/{resume_id}/analyze")
async def analyze_resume(resume_id: str, db: Session = Depends(get_db)):
    """Run comprehensive quality analysis on a resume."""
    resume = db.query(MasterResume).filter(MasterResume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    parsed = resume.parsed_structured_data
    if not parsed and resume.extracted_text:
        parsed = parse_resume(resume.extracted_text)
        resume.parsed_structured_data = parsed
        db.commit()

    if not parsed:
        raise HTTPException(status_code=400, detail="Resume has no content to analyze")

    analysis_service = ResumeAnalysisService()
    result = analysis_service.analyze(parsed)
    return result


@router.get("/{resume_id}/ats")
@router.post("/{resume_id}/ats-check")
async def analyze_ats_compatibility(resume_id: str, db: Session = Depends(get_db)):
    """Evaluate resume compatibility with ATS parsers."""
    resume = db.query(MasterResume).filter(MasterResume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    parsed = resume.parsed_structured_data
    if not parsed and resume.extracted_text:
        parsed = parse_resume(resume.extracted_text)
        resume.parsed_structured_data = parsed
        db.commit()

    if not parsed:
        raise HTTPException(status_code=400, detail="Resume has no content to analyze")

    ats_service = ATSAnalysisService()
    result = ats_service.analyze(parsed)
    return result


@router.post("/{resume_id}/match/{job_id}")
async def match_resume_to_job(resume_id: str, job_id: str, db: Session = Depends(get_db)):
    """Match a resume against a job listing."""
    resume = db.query(MasterResume).filter(MasterResume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    job = db.query(JobListing).filter(JobListing.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job listing not found")

    # Ensure parsed data exists
    if not resume.parsed_structured_data and resume.extracted_text:
        resume.parsed_structured_data = parse_resume(resume.extracted_text)
        db.commit()

    matcher = ResumeJobMatchingService(db)
    result = matcher.match_resume_to_job(resume_id, job_id)
    return result


@router.post("/optimize", response_model=OptimizationResponse)
async def optimize_resume(
    request: OptimizeResumeRequest,
    db: Session = Depends(get_db),
):
    """Generate optimization suggestions for a resume."""
    resume = db.query(MasterResume).filter(MasterResume.id == request.resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    # Ensure parsed data exists
    parsed = resume.parsed_structured_data
    if not parsed and resume.extracted_text:
        parsed = parse_resume(resume.extracted_text)
        resume.parsed_structured_data = parsed
        db.commit()

    if not parsed:
        raise HTTPException(status_code=400, detail="Resume has no content to optimize")

    job_requirements = None
    target_job = None
    if request.job_id:
        job = db.query(JobListing).filter(JobListing.id == request.job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job listing not found")
        job_requirements = {
            "title": job.title,
            "description": job.description,
            "requirements": job.requirements,
            "skills": getattr(job, "skills_required", None) or [],
            "target_roles": [job.title],
        }
        target_job = job.title

    # Build ParsingResult from stored parsed data
    from ..services.resume_parser import ParsingResult, ParsedResume
    parsing_result = ParsingResult(
        success=True,
        resume=ParsedResume.model_validate(parsed),
        raw_text=resume.extracted_text or "",
        extraction_metadata={},
    )

    optimizer = ResumeOptimizationService(parsing_result, job_requirements)
    result = optimizer.optimize()
    result["resume_id"] = request.resume_id
    result["job_id"] = request.job_id
    result["target_job"] = target_job

    return result


@router.post("/{resume_id}/optimize", response_model=OptimizationResponse)
async def optimize_resume_by_id(
    resume_id: str,
    job_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Generate optimization suggestions for a resume (alias by path params)."""
    return await optimize_resume(
        OptimizeResumeRequest(resume_id=resume_id, job_id=job_id),
        db,
    )


@router.post("/{resume_id}/tailor/{job_id}", response_model=TailorResumeResponse)
async def tailor_resume_for_job(
    resume_id: str,
    job_id: str,
    db: Session = Depends(get_db),
):
    """Tailor a resume for a specific job without fabricating content."""
    resume = db.query(MasterResume).filter(MasterResume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    job = db.query(JobListing).filter(JobListing.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job listing not found")

    parsed = resume.parsed_structured_data
    if not parsed and resume.extracted_text:
        parsed = parse_resume(resume.extracted_text)
        resume.parsed_structured_data = parsed
        db.commit()

    if not parsed:
        raise HTTPException(status_code=400, detail="Resume has no content to tailor")

    job_requirements = {
        "title": job.title,
        "description": job.description,
        "requirements": job.requirements,
        "skills": getattr(job, "skills_required", None) or [],
    }

    tailored = generate_tailored_resume(parsed, job_requirements)

    return TailorResumeResponse(
        resume_id=resume_id,
        job_id=job_id,
        job_title=job.title,
        company_name=job.company_name,
        tailored_content=tailored,
        missing_skills=tailored.get("missing_skills", []),
        skill_match_percentage=tailored.get("skill_match_percentage", 0.0),
        relevance_score=tailored.get("relevance_score", 0.0),
        no_fabrication=True,
    )


@router.get("/{resume_id}/versions", response_model=list[ResumeVersionRead])
async def list_resume_versions(resume_id: str, db: Session = Depends(get_db)):
    """List all versions of a resume."""
    resume = db.query(MasterResume).filter(MasterResume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume.versions


@router.post("/{resume_id}/versions", response_model=ResumeVersionRead)
async def create_resume_version(
    resume_id: str,
    version: ResumeVersionCreate,
    db: Session = Depends(get_db),
):
    """Create a new version of a resume (original, optimized, or job-tailored)."""
    resume = db.query(MasterResume).filter(MasterResume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    # If setting as active, deactivate all other versions
    if version.is_active:
        db.query(__import__("..models.models", fromlist=["ResumeVersion"]).ResumeVersion).filter(
            __import__("..models.models", fromlist=["ResumeVersion"]).ResumeVersion.master_resume_id == resume_id
        ).update({__import__("..models.models", fromlist=["ResumeVersion"]).ResumeVersion.is_active: False})

    from ..models.models import ResumeVersion
    db_version = ResumeVersion(
        master_resume_id=resume_id,
        job_id=version.job_id,
        name=version.name,
        version_type=version.version_type,
        content=version.content,
        is_active=version.is_active,
    )
    db.add(db_version)
    db.commit()
    db.refresh(db_version)
    return db_version


@router.get("/{resume_id}/versions/{version_id}", response_model=ResumeVersionRead)
async def get_resume_version(
    resume_id: str,
    version_id: str,
    db: Session = Depends(get_db),
):
    """Get a specific resume version."""
    from ..models.models import ResumeVersion
    version = (
        db.query(ResumeVersion)
        .filter(ResumeVersion.id == version_id, ResumeVersion.master_resume_id == resume_id)
        .first()
    )
    if not version:
        raise HTTPException(status_code=404, detail="Resume version not found")
    return version


@router.post("/{resume_id}/versions/{version_id}/restore")
async def restore_resume_version(
    resume_id: str,
    version_id: str,
    db: Session = Depends(get_db),
):
    """Restore a resume version as the active version."""
    from ..models.models import ResumeVersion
    version = (
        db.query(ResumeVersion)
        .filter(ResumeVersion.id == version_id, ResumeVersion.master_resume_id == resume_id)
        .first()
    )
    if not version:
        raise HTTPException(status_code=404, detail="Resume version not found")

    # Deactivate all versions, activate this one
    db.query(ResumeVersion).filter(ResumeVersion.master_resume_id == resume_id).update(
        {ResumeVersion.is_active: False}
    )
    version.is_active = True
    db.commit()
    return {"message": f"Version '{version.name}' restored as active", "version_id": version_id}


@router.post("/suggestions/{suggestion_id}/action", response_model=SuggestionActionResponse)
async def suggestion_action(
    suggestion_id: str,
    action_request: SuggestionActionRequest,
):
    """Accept or reject an optimization suggestion."""
    if action_request.action not in ("accept", "reject"):
        raise HTTPException(status_code=400, detail="Action must be 'accept' or 'reject'")
    # Suggestions are stateless in the rule-based engine; return confirmation
    return SuggestionActionResponse(
        suggestion_id=suggestion_id,
        action=action_request.action,
        status=action_request.action,
        suggested_content=None,
    )


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(resume_id: str, db: Session = Depends(get_db)):
    """Delete a resume"""
    resume = db.query(MasterResume).filter(MasterResume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    db.delete(resume)
    db.commit()
    return None
