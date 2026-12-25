"""Automation API endpoints for the Autonomous Job Application Engine (Mission 06)."""

from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    JobListing,
    Application,
    UserProfile,
    AutomationTask,
    AutomationBatch,
    AutomationStatus,
    AutomationAction,
    MasterResume,
)
# Import FormTemplate model
from ..models.automation_models import FormTemplate
from ..schemas.automation_schemas import (
    TaskCreate,
    TaskStatusUpdate,
    TaskApprove,
    TaskCancel,
    TaskFilter,
    TaskResponse,
    TaskListResponse,
    TaskStatsResponse,
    SubmissionRequest,
    StartAutomation,
    PauseAutomation,
    ResumeAutomation,
    CancelAutomation,
    ExecutionHistory,
    AutomationStats,
    FormTemplateCreate,
    FormTemplateResponse,
    FormFieldMapping,
)
from ..services.automation_service import AutomationService


router = APIRouter(prefix="/automation", tags=["automation"])


def get_automation_service(db: Session = Depends(get_db)) -> AutomationService:
    return AutomationService(db)


@router.post("/tasks", response_model=TaskResponse, status_code=201)
async def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    service: AutomationService = Depends(get_automation_service),
):
    """Create a new automation task."""
    task = service.create_task(
        action=task_data.action,
        job_id=task_data.job_id,
        resume_id=task_data.resume_id,
        batch_id=task_data.batch_id,
        priority=task_data.priority,
        requires_approval=task_data.requires_approval,
        scheduled_at=task_data.scheduled_at,
    )
    return TaskResponse.from_orm(task)


@router.post("/start", response_model=dict)
async def start_automation(
    start_data: StartAutomation,
    db: Session = Depends(get_db),
    service: AutomationService = Depends(get_automation_service),
):
    """Start automation with given action and job IDs."""
    result = service.start_automation(
        action=start_data.action,
        job_ids=start_data.job_ids,
        resume_id=start_data.resume_id,
        priority=start_data.priority,
    )
    return result


@router.post("/{task_id}/pause", response_model=dict)
async def pause_task(
    task_id: str,
    pause_data: PauseAutomation,
    db: Session = Depends(get_db),
    service: AutomationService = Depends(get_automation_service),
):
    """Pause a running automation task."""
    result = service.pause_task(task_id=task_id, reason=pause_data.reason)
    return result


@router.post("/{task_id}/resume", response_model=dict)
async def resume_task(
    task_id: str,
    db: Session = Depends(get_db),
    service: AutomationService = Depends(get_automation_service),
):
    """Resume a paused automation task."""
    result = service.resume_task(task_id=task_id)
    return result


@router.post("/{task_id}/cancel", response_model=dict)
async def cancel_task(
    task_id: str,
    cancel_data: CancelAutomation,
    db: Session = Depends(get_db),
    service: AutomationService = Depends(get_automation_service),
):
    """Cancel an automation task."""
    result = service.cancel_task(task_id=task_id, reason=cancel_data.reason)
    return result


@router.get("/tasks", response_model=TaskListResponse)
async def list_tasks(
    filter: TaskFilter = Depends(),
    db: Session = Depends(get_db),
    service: AutomationService = Depends(get_automation_service),
):
    """List automation tasks with filtering."""
    tasks, total = service.list_tasks(
        status=filter.status,
        action=filter.action,
        batch_id=filter.batch_id,
        skip=filter.skip,
        limit=filter.limit,
    )
    return TaskListResponse(tasks=tasks, total=total, skip=filter.skip, limit=filter.limit)


@router.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: str,
    db: Session = Depends(get_db),
    service: AutomationService = Depends(get_automation_service),
):
    """Get a specific automation task by ID."""
    task = service.get_task(task_id=task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskResponse.from_orm(task)


@router.get("/stats", response_model=AutomationStats)
async def get_automation_stats(
    db: Session = Depends(get_db),
    service: AutomationService = Depends(get_automation_service),
):
    """Get automation statistics."""
    return service.get_stats()


@router.post("/{task_id}/submit", response_model=dict)
async def submit_task(
    task_id: str,
    submission: SubmissionRequest,
    db: Session = Depends(get_db),
    service: AutomationService = Depends(get_automation_service),
):
    """Submit an automation task (with optional approval bypass)."""
    result = service.submit_task(task_id=task_id, approve=submission.approve)
    return result


@router.post("/form-templates", response_model=FormTemplateResponse, status_code=201)
async def create_form_template(
    template_data: FormTemplateCreate,
    db: Session = Depends(get_db),
):
    """Create a form template for form-based automation."""
    from ..models.models import FormTemplate
    from ..database import Base
    from sqlalchemy import select

    existing = db.scalar(
        select(FormTemplate).where(FormTemplate.name == template_data.name)
    )
    if existing:
        raise HTTPException(status_code=409, detail=f"Form template '{template_data.name}' already exists")

    template = FormTemplate(
        name=template_data.name,
        domain_pattern=template_data.domain_pattern,
        field_mappings=template_data.field_mappings,
        is_public=template_data.is_public,
        created_by=None,  # Will be set by authenticated user
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return FormTemplateResponse.from_orm(template)


@router.get("/form-templates", response_model=List[FormTemplateResponse])
async def list_form_templates(
    db: Session = Depends(get_db),
):
    """List all form templates."""
    from ..models.models import FormTemplate

    templates = db.query(FormTemplate).all()
    return [FormTemplateResponse.from_orm(t) for t in templates]


@router.get("/form-templates/{template_id}", response_model=FormTemplateResponse)
async def get_form_template(
    template_id: str,
    db: Session = Depends(get_db),
):
    """Get a specific form template by ID."""
    from ..models.models import FormTemplate

    template = db.query(FormTemplate).filter(FormTemplate.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="Form template not found")
    return FormTemplateResponse.from_orm(template)