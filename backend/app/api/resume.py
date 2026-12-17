"""Resume API endpoints"""

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import MasterResume, UserProfile
from ..schemas.schemas import MasterResumeRead, MasterResumeUpload
from ..services.resume_service import ResumeService

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/upload", response_model=MasterResumeRead)
async def upload_resume(
    upload_file: UploadFile = File(...),
    title: str = "Master Resume",
    is_master: bool = True,
    user_id: Optional[str] = None,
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
    resume_service = ResumeService()
    safe_filename = f"{user_id}_{upload_file.filename}" if user_id else upload_file.filename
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
        user_profile_id=user_id,
        file_type=extract_result.file_type,
        file_path=str(saved_path),
        extracted_text=extract_result.text,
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


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(resume_id: str, db: Session = Depends(get_db)):
    """Delete a resume"""
    resume = db.query(MasterResume).filter(MasterResume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    db.delete(resume)
    db.commit()
    return None
