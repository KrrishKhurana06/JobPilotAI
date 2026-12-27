"""Interview Intelligence - Mission 08 API Router.

REST API endpoints for interview session management, question generation,
answer submission, evaluation, and analytics.
"""

from typing import Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Path, Body
from sqlalchemy.orm import Session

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
from ..services.answer_evaluation_service import AnswerEvaluationService, EvaluationCriterion, CriterionScore, InterviewEvaluation as IEvaluation
from ..models.models import UserProfile

router = APIRouter(prefix="/api/v1/interview", tags=["interview"])

# Initialize services (will be injected per-request in actual deployment)
_interview_service: Optional[InterviewService] = None
_question_service: Optional[QuestionGenerationService] = None
_evaluation_service: Optional[AnswerEvaluationService] = None


def get_interview_service(db: Session = Depends(get_db)) -> InterviewService:
    """Get interview service instance."""
    global _interview_service
    if _interview_service is None:
        _interview_service = InterviewService(db)
    return _interview_service


def get_question_service(
    profile: UserProfile, db: Session = Depends(get_db)
) -> QuestionGenerationService:
    """Get question generation service with user context."""
    global _question_service
    if _question_service is None:
        _question_service = QuestionGenerationService(
            profile=profile,
            skills=profile.skills or [],
            experience_years=profile.years_experience or 0.0,
            education=[],  # Would load from DB in production
            certifications=[],  # Would load from DB in production
        )
    return _question_service


def get_evaluation_service() -> AnswerEvaluationService:
    """Get answer evaluation service."""
    global _evaluation_service
    if _evaluation_service is None:
        _evaluation_service = AnswerEvaluationService(use_llm=False)
    return _evaluation_service


@router.post("/sessions/", response_model=dict)
def create_session(
    user_profile_id: str = Body(...),
    title: str = Body("Interview Preparation"),
    interview_type: str = Body("technical"),
    difficulty: str = Body("intermediate"),
    question_count: int = Body(10),
    duration_minutes: int = Body(30),
    technical_focus: bool = Body(True),
    job_listing_id: Optional[str] = Body(None),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Create a new interview preparation session."""
    try:
        session = service.create_session(
            user_profile_id=user_profile_id,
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
    user_profile_id: str,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """List interview sessions for a user."""
    try:
        sessions = service.list_user_sessions(user_profile_id, status)
        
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
    user_profile_id: str,
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Get session details."""
    try:
        session = service.get_session(session_id, user_profile_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get questions for this session
        from sqlalchemy import select
        stmt = select(InterviewQuestion).where(InterviewQuestion.session_id == session_id).order_by(InterviewQuestion.order_index)
        result = db.execute(stmt)
        questions = result.scalars().all()
        
        # Get answer count
        from sqlalchemy import select, func as func2
        ans_stmt = select(func2(InterviewAnswer.id).count()).select_from(InterviewAnswer).where(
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
            "question_count": session.question_count,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/start", response_model=dict)
def start_session(
    session_id: str,
    user_profile_id: str,
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Start an interview session."""
    try:
        session = service.start_session(session_id, user_profile_id)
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
    user_profile_id: str,
    current_order: int = 0,
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Get the next question in the interview."""
    try:
        question = service.get_next_question(session_id, user_profile_id, current_order)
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
            "session_status": session.status if 'session' in dir() else "unknown",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/answers", response_model=dict)
def submit_answer(
    session_id: str,
    user_profile_id: str,
    question_id: str,
    answer_text: str = Body(...),
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Submit an answer to an interview question."""
    try:
        answer = service.submit_answer(
            session_id=session_id,
            user_profile_id=user_profile_id,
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
    user_profile_id: str,
    answer_id: str,
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
    eval_service: AnswerEvaluationService = Depends(get_evaluation_service),
):
    """Evaluate a submitted answer."""
    try:
        # Verify answer belongs to user's session
        ans_stmt = select(InterviewAnswer).where(
            InterviewAnswer.id == answer_id,
            InterviewAnswer.user_profile_id == user_profile_id,
            InterviewAnswer.question_id.in_(
                service._get_question_ids(session_id)
            )
        )
        ans_result = db.execute(ans_stmt)
        answer = ans_result.scalar_one_or_none()
        
        if not answer:
            raise HTTPException(status_code=404, detail="Answer not found or access denied")
        
        # Build evaluation data for the service
        target_skills = None
        # Get session first
        session = service.get_session(session_id, user_profile_id)
        if session:
            # Extract target skills from job listing if available
            target_skills = getattr(session, 'job_listing', None)
        
        # Evaluate the answer
        evaluation = eval_service.evaluate(
            answer_text=answer.answer_text,
            question_category=answer.question.category if answer.question else "technical",
            question_type=answer.question.type if answer.question else "technical",
            user_skills=session.user_profile.skills or [] if session else [],
            target_skills=target_skills,
            job_context={"title": getattr(session, 'job_listing', None).title if session and session.job_listing else None},
        )
        
        # Store evaluation on the answer
        answer.evaluation = evaluation
        db.commit()
        
        return {
            "id": evaluation.id,
            "overall_score": evaluation.overall_score,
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
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/complete", response_model=dict)
def complete_session(
    session_id: str,
    user_profile_id: str,
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Complete an interview session."""
    try:
        # Get all answers for this session
        from sqlalchemy import select, func as func2
        
        ans_stmt = select(InterviewAnswer).where(
            InterviewAnswer.user_profile_id == user_profile_id,
            InterviewAnswer.question_id.in_(
                service._get_question_ids(session_id)
            )
        )
        ans_result = db.execute(ans_stmt)
        answers = ans_result.scalars().all()
        
        # Get session
        session = service.get_session(session_id, user_profile_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Complete the session
        session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        
        # Generate preparation plan
        plan = service.generate_preparation_plan(user_profile_id)
        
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
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/analytics", response_model=dict)
def get_analytics(
    session_id: str,
    user_profile_id: str,
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Get interview performance analytics."""
    try:
        session = service.get_session(session_id, user_profile_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get all answers with evaluations
        from sqlalchemy import select, func as func2
        
        ans_stmt = select(InterviewAnswer).where(
            InterviewAnswer.user_profile_id == user_profile_id,
            InterviewAnswer.question_id.in_(
                service._get_question_ids(session_id)
            )
        )
        ans_result = db.execute(ans_stmt)
        answers = ans_result.scalars().all()
        
        # Calculate analytics
        total_sessions = 1  # Current session
        
        if answers:
            # Aggregate scores from evaluations
            all_scores = []
            category_scores = {
                "technical": [],
                "conceptual": [],
                "relevance": [],
                "completeness": [],
                "clarity": [],
                "problem_solving": [],
                "communication": [],
                "practical": [],
            }
            
            for answer in answers:
                if answer.evaluation:
                    all_scores.append(answer.evaluation.overall_score)
                    
                    for cs in answer.evaluation.criterion_scores:
                        criterion_name = cs.criterion.value.lower()
                        if criterion_name in category_scores:
                            category_scores[criterion_name].append(cs.score)
            
            avg_score = sum(all_scores) / len(all_scores) if all_scores else 0
            
            # Average category scores
            avg_categories = {
                key: round(sum(vals) / len(vals), 2) if vals else 0.5
                for key, vals in category_scores.items()
            }
        else:
            avg_score = 0.5
            avg_categories = {
                "technical": 0.5,
                "conceptual": 0.5,
                "relevance": 0.5,
                "completeness": 0.5,
                "clarity": 0.5,
                "problem_solving": 0.5,
                "communication": 0.5,
                "practical": 0.5,
            }
        
        # Count completed sessions from history
        history_stmt = select(InterviewSession).where(
            InterviewSession.user_profile_id == user_profile_id,
            InterviewSession.status == "completed"
        )
        history_result = db.execute(history_stmt)
        completed_history = history_result.scalars().all()
        
        # Calculate improvement trend (simplified)
        # In a full implementation, would compare across all completed sessions
        improvement_trend = "stable"
        if len(completed_history) > 1:
            improvement_trend = "improving"  # Simplified
        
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
            "recommendations": [
                f"Focus on improving {', '.join(list(category_scores.keys())[:3])} areas",
                "Practice with mock interviews regularly",
            ] if avg_score < 0.7 else [
                "Maintain your performance with regular practice",
            ],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/preparation-plan", response_model=dict)
def get_preparation_plan(
    session_id: str,
    user_profile_id: str,
    db: Session = Depends(get_db),
    service: InterviewService = Depends(get_interview_service),
):
    """Get personalized preparation plan."""
    try:
        session = service.get_session(session_id, user_profile_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Generate preparation plan
        plan = service.generate_preparation_plan(user_profile_id, 
                                                  target_role=getattr(session, 'job_listing', None) and 
                                                      getattr(session.job_listing, 'title', None) or None)
        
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
        raise HTTPException(status_code=500, detail=str(e))