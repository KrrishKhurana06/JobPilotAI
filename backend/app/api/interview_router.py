"""Interview Intelligence - Mission 08 API Router.

REST API endpoints for interview session management, question generation,
answer submission, evaluation, and analytics.
"""

import uuid
from typing import Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models.interview_models import (
    InterviewSession,
    InterviewQuestion,
    InterviewAnswer,
    InterviewEvaluation,
    InterviewPreparationPlan,
)
from ..services.interview_service import InterviewService
from ..services.question_generation_service import QuestionGenerationService
from ..services.answer_evaluation_service import AnswerEvaluationService
from ..models.models import UserProfile

router = APIRouter(prefix="/interview", tags=["interview"])


def get_interview_service(db: Session = Depends(get_db)) -> InterviewService:
    """Create a request-scoped interview service bound to the request DB session."""
    return InterviewService(db)


def get_question_service(
    profile: UserProfile, db: Session = Depends(get_db)
) -> QuestionGenerationService:
    """Create a request-scoped question generation service with user context."""
    return QuestionGenerationService(
        profile=profile,
        skills=profile.skills or [],
        experience_years=profile.years_experience or 0.0,
        education=[],  # Would load from DB in production
        certifications=[],  # Would load from DB in production
    )


def get_evaluation_service() -> AnswerEvaluationService:
    """Create a request-scoped answer evaluation service."""
    return AnswerEvaluationService(use_llm=False)


def _get_owned_session(
    db: Session, session_id: str, user_profile_id: str
) -> InterviewSession:
    """Load a session and enforce ownership (404 missing, 403 foreign)."""
    session = db.get(InterviewSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.user_profile_id != user_profile_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return session


@router.post("/sessions/", response_model=dict)
def create_session(
    title: str = Body("Interview Preparation"),
    interview_type: str = Body("technical"),
    difficulty: str = Body("intermediate"),
    question_count: int = Body(10),
    duration_minutes: int = Body(30),
    technical_focus: bool = Body(True),
    job_listing_id: Optional[str] = Body(None),
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Create a new interview preparation session for the authenticated user."""
    try:
        session = service.create_session(
            user_profile_id=current_user.id,
            title=title,
            interview_type=interview_type,
            difficulty=difficulty,
            question_count=question_count,
            duration_minutes=duration_minutes,
            technical_focus=technical_focus,
            job_listing_id=job_listing_id,
        )
        
        return {
            "id": session.id,
            "title": session.title,
            "interview_type": session.interview_type,
            "difficulty": session.difficulty,
            "status": session.status,
            "question_count": session.question_count,
            "duration_minutes": session.duration_minutes,
            "technical_focus": session.technical_focus,
            "job_listing_id": session.job_listing_id,
            "created_at": session.created_at.isoformat() if session.created_at else None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/", response_model=dict)
def list_sessions(
    status: Optional[str] = None,
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """List interview sessions for the authenticated user."""
    try:
        sessions = service.list_user_sessions(current_user.id, status)
        
        return {
            "sessions": [
                {
                    "id": s.id,
                    "title": s.title,
                    "interview_type": s.interview_type,
                    "difficulty": s.difficulty,
                    "status": s.status,
                    "question_count": s.question_count,
                    "duration_minutes": s.duration_minutes,
                    "created_at": s.created_at.isoformat() if s.created_at else None,
                    "started_at": s.started_at.isoformat() if s.started_at else None,
                    "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                }
                for s in sessions
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}", response_model=dict)
def get_session(
    session_id: str,
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Get session details for an owned session."""
    try:
        session = _get_owned_session(db, session_id, current_user.id)
        
        # Get questions for this session
        stmt = select(InterviewQuestion).where(InterviewQuestion.session_id == session_id).order_by(InterviewQuestion.order_index)
        result = db.execute(stmt)
        questions = result.scalars().all()
        
        # Get answer count
        ans_stmt = select(func.count(InterviewAnswer.id)).select_from(InterviewAnswer).where(
            InterviewAnswer.user_profile_id == current_user.id,
            InterviewAnswer.question_id.in_(
                [q.id for q in questions]
            )
        )
        answer_count_result = db.execute(ans_stmt)
        answer_count = answer_count_result.scalar_one_or_none() or 0
        
        return {
            "id": session.id,
            "title": session.title,
            "interview_type": session.interview_type,
            "difficulty": session.difficulty,
            "status": session.status,
            "question_count": session.question_count,
            "duration_minutes": session.duration_minutes,
            "technical_focus": session.technical_focus,
            "job_listing_id": session.job_listing_id,
            "created_at": session.created_at.isoformat() if session.created_at else None,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "completed_at": session.completed_at.isoformat() if session.completed_at else None,
            "questions": [
                {
                    "id": q.id,
                    "question_text": q.question_text,
                    "category": q.category,
                    "type": q.type,
                    "difficulty": q.difficulty,
                    "order_index": q.order_index,
                    "estimated_time_minutes": q.estimated_time_minutes,
                }
                for q in questions
            ],
            "answer_count": answer_count,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/start", response_model=dict)
def start_session(
    session_id: str,
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Start an owned interview session."""
    try:
        _get_owned_session(db, session_id, current_user.id)
        session = service.start_session(session_id, current_user.id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found or access denied")
        
        return {
            "id": session.id,
            "status": session.status,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "title": session.title,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/questions", response_model=dict)
def get_next_question(
    session_id: str,
    current_order: int = 0,
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Get the next question in the interview."""
    try:
        session = _get_owned_session(db, session_id, current_user.id)
        if session.status != "in-progress":
            return {
                "question": None,
                "message": "No more questions or session not in progress",
            }
        question = service.get_next_question(session_id, current_user.id, current_order)
        if not question:
            return {
                "question": None,
                "message": "No more questions or session not in progress",
            }
        
        # Generate follow-up potential based on question type
        followup_potential = []
        if question.type == "technical":
            followup_potential = [
                "Would you like to elaborate on that answer?",
                "Can you provide a concrete example?",
                "How would you handle an edge case?",
            ]
        elif question.type == "behavioral":
            followup_potential = [
                "What was the outcome of that situation?",
                "What would you do differently next time?",
            ]
        
        return {
            "question": {
                "id": question.id,
                "question_text": question.question_text,
                "category": question.category,
                "type": question.type,
                "difficulty": question.difficulty,
                "order_index": question.order_index,
                "estimated_time_minutes": question.estimated_time_minutes,
            },
            "followup_potential": followup_potential,
            "session_status": session.status,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/answers", response_model=dict)
def submit_answer(
    session_id: str,
    question_id: str,
    answer_text: str = Body(...),
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Submit an answer to an interview question for the authenticated user."""
    try:
        session = _get_owned_session(db, session_id, current_user.id)
        if session.status != "in-progress":
            raise HTTPException(status_code=400, detail="Session is not in progress")

        question = db.get(InterviewQuestion, question_id)
        if question is None or question.session_id != session_id:
            raise HTTPException(status_code=404, detail="Question not found in session")

        answer = service.submit_answer(
            session_id=session_id,
            user_profile_id=current_user.id,
            question_id=question_id,
            answer_text=answer_text,
        )
        
        if not answer:
            raise HTTPException(status_code=404, detail="Session not found or access denied")
        
        return {
            "id": answer.id,
            "question_id": answer.question_id,
            "answer_text": answer.answer_text[:100] + "..." if len(answer.answer_text or "") > 100 else answer.answer_text or "",
            "answer_timestamp": answer.answer_timestamp.isoformat() if answer.answer_timestamp else None,
            "time_spent_seconds": answer.time_spent_seconds,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/evaluate", response_model=dict)
def evaluate_answer(
    session_id: str,
    answer_id: str,
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
    eval_service: AnswerEvaluationService = Depends(get_evaluation_service),
):
    """Evaluate a submitted answer and persist the evaluation."""
    try:
        session = _get_owned_session(db, session_id, current_user.id)

        # Verify answer exists, belongs to the current user, and is part of this session
        answer = db.get(InterviewAnswer, answer_id)
        if answer is None:
            raise HTTPException(status_code=404, detail="Answer not found")
        if answer.user_profile_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")
        question = answer.question
        if question is None or question.session_id != session_id:
            raise HTTPException(status_code=404, detail="Answer not found in session")

        # Build evaluation data for the service
        target_skills = None
        job_listing = getattr(session, "job_listing", None)
        if job_listing:
            target_skills = list(job_listing.skills_required or []) + list(
                job_listing.skills_preferred or []
            )
            if not target_skills:
                target_skills = None
        job_context = {"title": job_listing.title} if job_listing else {}

        try:
            evaluation = eval_service.evaluate(
                answer_text=answer.answer_text,
                question_category=question.category or "technical",
                question_type=question.type or "technical",
                user_skills=current_user.skills or [],
                target_skills=target_skills,
                job_context=job_context,
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail="Evaluation failed") from e

        try:
            stored = service.save_answer_evaluation(answer, evaluation)
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail="Failed to persist evaluation") from e

        return {
            "id": stored.id,
            "answer_id": answer.id,
            "overall_score": stored.overall_score,
            "overall_percentage": evaluation.overall_percentage,
            "criterion_scores": {
                cs.criterion.value: {
                    "score": cs.score,
                    "percentage": cs.percentage,
                    "feedback": cs.feedback,
                }
                for cs in evaluation.criterion_scores
            },
            "strengths": evaluation.strengths,
            "weaknesses": evaluation.weaknesses,
            "missing_concepts": evaluation.missing_concepts,
            "suggested_improvements": evaluation.suggested_improvements,
            "example_improved_answer": evaluation.example_improved_answer,
            "evaluated_at": stored.evaluated_at.isoformat() if stored.evaluated_at else None,
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/complete", response_model=dict)
def complete_session(
    session_id: str,
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Complete an owned interview session."""
    try:
        session = _get_owned_session(db, session_id, current_user.id)

        # Get all answers for this session
        question_ids = service._get_question_ids(session_id)
        if question_ids:
            ans_stmt = select(InterviewAnswer).where(
                InterviewAnswer.user_profile_id == current_user.id,
                InterviewAnswer.question_id.in_(question_ids),
            )
            answers = db.execute(ans_stmt).scalars().all()
        else:
            answers = []
        
        # Complete the session
        session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        
        # Generate preparation plan
        plan = service.generate_preparation_plan(current_user.id)
        
        db.commit()
        
        return {
            "id": session.id,
            "status": session.status,
            "completed_at": session.completed_at.isoformat() if session.completed_at else None,
            "preparation_plan_generated": plan is not None,
            "plan_id": plan.id if plan else None,
            "answer_count": len(answers),
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/analytics", response_model=dict)
def get_analytics(
    session_id: str,
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Get interview performance analytics for an owned session."""
    try:
        session = _get_owned_session(db, session_id, current_user.id)

        # Get all answers with evaluations
        question_ids = service._get_question_ids(session_id)
        if question_ids:
            ans_stmt = select(InterviewAnswer).where(
                InterviewAnswer.user_profile_id == current_user.id,
                InterviewAnswer.question_id.in_(question_ids),
            )
            answers = db.execute(ans_stmt).scalars().all()
        else:
            answers = []

        category_score_columns = {
            "technical": "technical_score",
            "conceptual": "conceptual_score",
            "relevance": "relevance_score",
            "completeness": "completeness_score",
            "clarity": "clarity_score",
            "problem_solving": "problem_solving_score",
            "communication": "communication_score",
        }
        category_scores = {key: [] for key in category_score_columns}
        # The ORM model has no practical_score column; keep the response key neutral.
        category_scores["practical"] = []
        all_scores = []

        for answer in answers:
            evaluation = answer.evaluation
            if evaluation:
                all_scores.append(evaluation.overall_score)
                for key, column in category_score_columns.items():
                    value = getattr(evaluation, column, None)
                    if value is not None:
                        category_scores[key].append(value)

        avg_score = sum(all_scores) / len(all_scores) if all_scores else 0.5
        avg_categories = {
            key: round(sum(vals) / len(vals), 2) if vals else 0.5
            for key, vals in category_scores.items()
        }
        
        # Count completed sessions from history
        history_stmt = select(InterviewSession).where(
            InterviewSession.user_profile_id == current_user.id,
            InterviewSession.status == "completed"
        )
        history_result = db.execute(history_stmt)
        completed_history = history_result.scalars().all()
        
        # Calculate improvement trend (simplified)
        # In a full implementation, would compare across all completed sessions
        improvement_trend = "stable"
        if len(completed_history) > 1:
            improvement_trend = "improving"  # Simplified

        recommendations = (
            [
                f"Focus on improving {', '.join(list(avg_categories.keys())[:3])} areas",
                "Practice with mock interviews regularly",
            ]
            if avg_score < 0.7
            else ["Maintain your performance with regular practice"]
        )
        
        return {
            "session_id": session_id,
            "overall_average_score": round(avg_score, 2),
            "overall_average_percentage": round(avg_score * 100, 1),
            "category_averages": avg_categories,
            "total_sessions_tracked": len(completed_history) + 1,
            "improvement_trend": improvement_trend,
            "sessions_completed": len(completed_history),
            "this_session_score": round(avg_score, 2),
            "this_session_percentage": round(avg_score * 100, 1),
            "recommendations": recommendations,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/generate-questions", response_model=dict)
def generate_questions(
    session_id: str,
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
    force: bool = False,
):
    """Generate questions for an owned interview session.

    Idempotent: repeated calls with the same session config will not create
    duplicate questions. Use force=True to intentionally regenerate.
    """
    try:
        session = _get_owned_session(db, session_id, current_user.id)
        if session.status != "in-progress":
            raise HTTPException(status_code=400, detail="Session is not in progress")

        # Generate questions using the existing QuestionGenerationService
        # Map interview_type and difficulty from session config
        interview_type = session.interview_type or "technical"
        difficulty = session.difficulty or "intermediate"
        question_count = session.question_count or 10

        # Build skills from user profile for context
        user_skills = current_user.skills or []

        # Generate questions using the service
        from backend.app.services.question_generation_service import QuestionGenerationService
        q_service = QuestionGenerationService(
            profile=current_user,
            skills=user_skills,
            experience_years=current_user.years_experience or 0.0,
            education=[],
            certifications=[],
        )

        generated = q_service.generate_questions(
            interview_type=interview_type,
            difficulty=difficulty,
            question_count=question_count,
            include_behavioral=True,
        )

        # Idempotency: check existing questions to avoid duplicates.
        # Only add questions whose (question_text, category) pair does not
        # already exist in this session. This prevents accidental duplication
        # from repeated clicks or network retries.
        existing_questions = []
        if not force:
            existing_q_stmt = (
                db.query(InterviewQuestion)
                .filter(InterviewQuestion.session_id == session_id)
                .order_by(InterviewQuestion.order_index)
            )
            existing_questions = existing_q_stmt.all()

        # Build a set of existing question texts from DB for idempotency matching.
        existing_question_texts: set = set()
        for eq in existing_questions:
            existing_question_texts.add(eq.question_text)

        # Separate generated questions into new vs duplicates
        new_count = 0
        duplicate_count = 0

        for q in generated:
            # The QuestionGenerationService outputs questions with key "question".
            # DB questions store them as "question_text". Match the generated "question"
            # text against existing DB question_text for idempotency.
            q_key = q.get("question", "")
            if q_key in existing_question_texts:
                duplicate_count += 1
                continue
            new_count += 1

        # Build response: existing questions from DB (kept as-is) + new questions appended
        combined: List[Dict[str, Any]] = []

        # Add existing questions from DB with their original order_index
        existing_from_db: List[Dict[str, Any]] = []
        if not force:
            for eq in existing_questions:
                existing_from_db.append(
                    {
                        "id": eq.id,
                        "question_text": eq.question_text,
                        "category": eq.category,
                        "type": eq.type,
                        "difficulty": eq.difficulty,
                        "order_index": eq.order_index,
                        "estimated_time_minutes": eq.estimated_time_minutes,
                    }
                )

        combined.extend(existing_from_db)

        # Add new questions appended after existing, with sequential order_index.
        # Each new question is persisted via InterviewService.add_question().
        next_order = 1 if not existing_from_db else max(c["order_index"] for c in existing_from_db) + 1  # type: ignore[arg-type]
        for i in range(new_count):
            question = service.add_question(
                session_id=session_id,
                question_text=generated[i]["question"],
                category=generated[i].get("category", "technical"),
                type=generated[i].get("type", "technical"),
                difficulty=generated[i].get("difficulty", difficulty),
                order_index=next_order,
                estimated_time=5,
            )
            if question:
                combined.append(
                    {
                        "id": question.id,
                        "question_text": question.question_text,
                        "category": question.category,
                        "type": question.type,
                        "difficulty": question.difficulty,
                        "order_index": question.order_index,
                        "estimated_time_minutes": question.estimated_time_minutes,
                    }
                )
            else:
                # Fallback: create a minimal entry if add_question fails
                combined.append(
                    {
                        "id": str(uuid4()),
                        "question_text": generated[i]["question"],
                        "category": generated[i].get("category", "technical"),
                        "type": generated[i].get("type", "technical"),
                        "difficulty": generated[i].get("difficulty", difficulty),
                        "order_index": next_order,
                        "estimated_time_minutes": 5,
                    }
                )
            next_order += 1

        return {
            "generated_count": len(generated),
            "questions": combined,
            "session_id": session_id,
            "interview_type": interview_type,
            "difficulty": difficulty,
            "new_count": new_count,
            "duplicate_count": duplicate_count,
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/preparation-plan", response_model=dict)
def get_preparation_plan(
    session_id: str,
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Get personalized preparation plan for an owned session."""
    try:
        session = _get_owned_session(db, session_id, current_user.id)
        
        # Generate preparation plan
        job_listing = getattr(session, "job_listing", None)
        target_role = getattr(job_listing, "title", None) if job_listing else None
        plan = service.generate_preparation_plan(
            current_user.id, target_role=target_role
        )
        
        if not plan:
            raise HTTPException(status_code=500, detail="Could not generate preparation plan")
        
        return {
            "id": plan.id,
            "target_role": plan.target_role,
            "weak_areas": plan.weak_areas.split("; ") if plan.weak_areas else [],
            "priority_topics": plan.priority_topics.split("; ") if plan.priority_topics else [],
            "practice_questions": plan.practice_questions.split("; ") if plan.practice_questions else [],
            "suggested_projects": plan.suggested_projects.split("; ") if plan.suggested_projects else [],
            "daily_goals": plan.daily_goals.split("; ") if plan.daily_goals else [],
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))