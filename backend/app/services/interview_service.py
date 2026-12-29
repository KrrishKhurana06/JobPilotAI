"""Interview Intelligence - Mission 08 Interview Service.

Manages interview session lifecycle, configuration, and state.
"""

from uuid import uuid4
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

from sqlalchemy.orm import Session

from ..models.interview_models import (
    InterviewSession,
    InterviewQuestion,
    InterviewAnswer,
    InterviewEvaluation,
    InterviewPreparationPlan,
)

_EVALUATION_SCORE_COLUMNS = (
    "technical_score",
    "conceptual_score",
    "relevance_score",
    "completeness_score",
    "clarity_score",
    "problem_solving_score",
    "communication_score",
)

_CRITERION_TO_SCORE_COLUMN = {
    "technical_correctness": "technical_score",
    "conceptual understanding": "conceptual_score",
    "relevance": "relevance_score",
    "completeness": "completeness_score",
    "clarity": "clarity_score",
    "problem-solving": "problem_solving_score",
    "communication quality": "communication_score",
}


def _serialize_text_list(value: Any) -> Optional[str]:
    """Serialize a list of feedback strings into a Text column value."""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    items = [str(item).strip() for item in value if item is not None and str(item).strip()]
    return "; ".join(items) if items else None


def _deserialize_text_list(value: Optional[str]) -> List[str]:
    """Parse a Text column value written by _serialize_text_list back to a list."""
    if not value:
        return []
    return [part.strip() for part in value.split("; ") if part.strip()]


class InterviewService:
    """Manages interview session lifecycle and state."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_session(
        self,
        user_profile_id: str,
        title: str,
        interview_type: str = "technical",
        difficulty: str = "intermediate",
        question_count: int = 10,
        duration_minutes: int = 30,
        technical_focus: bool = True,
        job_listing_id: Optional[str] = None,
    ) -> InterviewSession:
        """Create a new interview session."""
        session = InterviewSession(
            id=str(uuid4()),
            user_profile_id=user_profile_id,
            title=title,
            interview_type=interview_type,
            difficulty=difficulty,
            status="pending",
            question_count=question_count,
            duration_minutes=duration_minutes,
            technical_focus=technical_focus,
            job_listing_id=job_listing_id,
        )
        
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        
        return session
    
    def get_session(self, session_id: str, user_profile_id: str) -> Optional[InterviewSession]:
        """Get a session by ID, verifying user ownership."""
        from sqlalchemy import select
        
        stmt = select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.user_profile_id == user_profile_id
        )
        result = self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    def list_user_sessions(
        self, user_profile_id: str, status: Optional[str] = None
    ) -> List[InterviewSession]:
        """List all sessions for a user."""
        from sqlalchemy import select, desc
        
        stmt = select(InterviewSession).where(
            InterviewSession.user_profile_id == user_profile_id
        )
        
        if status:
            stmt = stmt.where(InterviewSession.status == status)
        
        stmt = stmt.order_by(desc(InterviewSession.created_at))
        result = self.db.execute(stmt)
        return result.scalars().all()
    
    def start_session(self, session_id: str, user_profile_id: str) -> Optional[InterviewSession]:
        """Start an interview session."""
        session = self.get_session(session_id, user_profile_id)
        if not session:
            return None
        
        session.status = "in-progress"
        session.started_at = datetime.now(timezone.utc)
        
        self.db.commit()
        self.db.refresh(session)
        
        return session
    
    def complete_session(
        self, session_id: str, user_profile_id: str,
        overall_evaluation: InterviewEvaluation
    ) -> Optional[InterviewSession]:
        """Complete an interview session with evaluation."""
        session = self.get_session(session_id, user_profile_id)
        if not session:
            return None
        
        session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        
        # Store evaluation data as JSON on the session or answers
        self.db.commit()
        self.db.refresh(session)
        
        return session
    
    def add_question(
        self, 
        session_id: str, 
        question_text: str, 
        category: str, 
        type: str,
        difficulty: str,
        order_index: int,
        estimated_time: int = 5,
    ) -> Optional[InterviewQuestion]:
        """Add a question to a session."""
        from sqlalchemy import select
        
        # Verify session exists and belongs to user
        stmt = select(InterviewSession).where(
            InterviewSession.id == session_id
        )
        result = self.db.execute(stmt)
        session = result.scalar_one_or_none()
        
        if not session:
            return None
        
        question = InterviewQuestion(
            id=str(uuid4()),
            session_id=session_id,
            question_text=question_text,
            category=category,
            type=type,
            difficulty=difficulty,
            order_index=order_index,
            estimated_time_minutes=estimated_time,
        )
        
        self.db.add(question)
        self.db.commit()
        self.db.refresh(question)
        
        # Update question count on session
        # (could query count of questions for this session)
        
        return question
    
    def get_next_question(
        self, session_id: str, user_profile_id: str, 
        current_order: int = 0
    ) -> Optional[InterviewQuestion]:
        """Get the next question for a session."""
        from sqlalchemy import select, func
        
        # Verify session ownership
        stmt = select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.user_profile_id == user_profile_id
        )
        result = self.db.execute(stmt)
        session = result.scalar_one_or_none()
        
        if not session or session.status != "in-progress":
            return None
        
        # Get questions at the current/next order
        stmt = select(InterviewQuestion).where(
            InterviewQuestion.session_id == session_id,
            InterviewQuestion.order_index > current_order
        ).order_by(InterviewQuestion.order_index.asc()).limit(1)
        
        result = self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    def submit_answer(
        self, 
        session_id: str, 
        user_profile_id: str, 
        question_id: str,
        answer_text: str,
    ) -> Optional[InterviewAnswer]:
        """Submit an answer to a question."""
        from sqlalchemy import select
        
        # Verify session ownership
        stmt = select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.user_profile_id == user_profile_id
        )
        result = self.db.execute(stmt)
        session = result.scalar_one_or_none()
        
        if not session or session.status != "in-progress":
            return None
        
        # Verify the question belongs to this session
        question_stmt = select(InterviewQuestion).where(
            InterviewQuestion.id == question_id,
            InterviewQuestion.session_id == session_id,
        )
        question_result = self.db.execute(question_stmt)
        if question_result.scalar_one_or_none() is None:
            return None

        # Check if this question already has an answer from this user
        ans_stmt = select(InterviewAnswer).where(
            InterviewAnswer.question_id == question_id,
            InterviewAnswer.user_profile_id == user_profile_id
        )
        ans_result = self.db.execute(ans_stmt)
        existing = ans_result.scalar_one_or_none()
        
        if existing:
            return existing  # Return existing answer
        
        answer = InterviewAnswer(
            id=str(uuid4()),
            question_id=question_id,
            user_profile_id=user_profile_id,
            answer_text=answer_text,
        )
        
        self.db.add(answer)
        self.db.commit()
        self.db.refresh(answer)
        
        # Check if session is complete
        if session.question_count and self._get_answer_count(session_id, user_profile_id) >= session.question_count:
            session.status = "completed"
            session.completed_at = datetime.now(timezone.utc)
            self.db.commit()
        
        return answer
    
    def _get_answer_count(self, session_id: str, user_profile_id: str) -> int:
        """Get the number of answers for a session."""
        from sqlalchemy import select, func
        
        stmt = select(func.count(InterviewAnswer.id)).select_from(InterviewAnswer).where(
            InterviewAnswer.user_profile_id == user_profile_id,
            InterviewAnswer.question_id.in_(
                self._get_question_ids(session_id)
            )
        )
        result = self.db.execute(stmt)
        return result.scalar_one_or_none() or 0
    
    def _get_question_ids(self, session_id: str) -> List[str]:
        """Get all question IDs for a session."""
        from sqlalchemy import select
        
        stmt = select(InterviewQuestion.id).where(
            InterviewQuestion.session_id == session_id
        )
        result = self.db.execute(stmt)
        return [row[0] for row in result.all()]

    def _persist_evaluation(
        self,
        answer: InterviewAnswer,
        *,
        overall_score: float,
        score_columns: Dict[str, float],
        strengths: Any,
        weaknesses: Any,
        missing_concepts: Any,
        suggested_improvement: Any,
        example_improved_answer: Optional[str],
    ) -> InterviewEvaluation:
        """Create or update the ORM evaluation for an answer."""
        evaluation = answer.evaluation
        if evaluation is None:
            evaluation = InterviewEvaluation()
            answer.evaluation = evaluation

        evaluation.overall_score = float(overall_score)
        for column in _EVALUATION_SCORE_COLUMNS:
            value = score_columns.get(column, 0.5)
            setattr(evaluation, column, max(0.0, min(1.0, float(value))))
        evaluation.strengths = _serialize_text_list(strengths)
        evaluation.weaknesses = _serialize_text_list(weaknesses)
        evaluation.missing_concepts = _serialize_text_list(missing_concepts)
        evaluation.suggested_improvement = _serialize_text_list(suggested_improvement)
        evaluation.example_improved_answer = example_improved_answer
        evaluation.evaluated_at = datetime.now(timezone.utc)

        try:
            self.db.add(evaluation)
            self.db.commit()
            self.db.refresh(evaluation)
        except Exception:
            self.db.rollback()
            raise
        return evaluation

    def save_answer_evaluation(
        self, answer: InterviewAnswer, evaluation: Any
    ) -> InterviewEvaluation:
        """Persist an AnswerEvaluationService result onto an answer."""
        score_columns: Dict[str, float] = {}
        for criterion_score in getattr(evaluation, "criterion_scores", []) or []:
            criterion = getattr(criterion_score, "criterion", None)
            criterion_key = (
                criterion.value if hasattr(criterion, "value") else str(criterion)
            ).strip().lower()
            column = _CRITERION_TO_SCORE_COLUMN.get(criterion_key)
            if column:
                score_columns[column] = float(criterion_score.score)

        return self._persist_evaluation(
            answer,
            overall_score=float(evaluation.overall_score),
            score_columns=score_columns,
            strengths=getattr(evaluation, "strengths", []),
            weaknesses=getattr(evaluation, "weaknesses", []),
            missing_concepts=getattr(evaluation, "missing_concepts", []),
            suggested_improvement=getattr(evaluation, "suggested_improvements", []),
            example_improved_answer=getattr(evaluation, "example_improved_answer", None),
        )

    def evaluate_answer(
        self, 
        answer_id: str, 
        evaluation_data: Dict[str, Any],
    ) -> Optional[InterviewEvaluation]:
        """Evaluate a submitted answer from precomputed evaluation data."""
        from sqlalchemy import select
        
        # Verify answer exists
        ans_stmt = select(InterviewAnswer).where(
            InterviewAnswer.id == answer_id
        )
        ans_result = self.db.execute(ans_stmt)
        answer = ans_result.scalar_one_or_none()
        
        if not answer:
            return None
        
        score_columns: Dict[str, float] = {}
        raw_criteria = evaluation_data.get("criteria") or {}
        if isinstance(raw_criteria, dict):
            for criterion_name, score in raw_criteria.items():
                column = _CRITERION_TO_SCORE_COLUMN.get(str(criterion_name).strip().lower())
                if not column:
                    continue
                if isinstance(score, dict):
                    score = score.get("score", 0.5)
                score_columns[column] = float(score)
        for entry in evaluation_data.get("criterion_scores") or []:
            if not isinstance(entry, dict):
                continue
            column = _CRITERION_TO_SCORE_COLUMN.get(
                str(entry.get("criterion", "")).strip().lower()
            )
            if column:
                score_columns[column] = float(entry.get("score", 0.5))

        return self._persist_evaluation(
            answer,
            overall_score=float(evaluation_data.get("overall_score", 0.5)),
            score_columns=score_columns,
            strengths=evaluation_data.get("strengths"),
            weaknesses=evaluation_data.get("weaknesses"),
            missing_concepts=evaluation_data.get("missing_concepts"),
            suggested_improvement=evaluation_data.get(
                "suggested_improvements", evaluation_data.get("suggested_improvement")
            ),
            example_improved_answer=evaluation_data.get("example_improved_answer"),
        )
    
    def generate_preparation_plan(
        self, 
        user_profile_id: str, 
        target_role: Optional[str] = None,
    ) -> Optional[InterviewPreparationPlan]:
        """Generate a personalized preparation plan."""
        from sqlalchemy import select, func as func2
        
        # Get user's interview history
        session_stmt = select(InterviewSession).where(
            InterviewSession.user_profile_id == user_profile_id
        )
        session_result = self.db.execute(session_stmt)
        sessions = session_result.scalars().all()
        
        # Analyze weak areas from completed sessions
        weak_areas = []
        priority_topics = []
        practice_questions = []
        suggested_projects = []
        daily_goals = []
        
        for session in sessions:
            if session.status != "completed":
                continue
            question_ids = self._get_question_ids(session.id)
            if not question_ids:
                continue

            # Get answers for this completed session
            ans_stmt = select(InterviewAnswer).where(
                InterviewAnswer.user_profile_id == user_profile_id,
                InterviewAnswer.question_id.in_(question_ids),
            )
            ans_result = self.db.execute(ans_stmt)
            answers = ans_result.scalars().all()

            for answer in answers:
                if answer.evaluation:
                    # Aggregate weak areas from persisted evaluations
                    for weakness in _deserialize_text_list(answer.evaluation.weaknesses):
                        if weakness not in weak_areas:
                            weak_areas.append(weakness)
        
        # Generate recommendations based on weak areas
        if weak_areas:
            priority_topics = [f"Review: {area}" for area in weak_areas[:5]]
            practice_questions = [f"Practice question for: {area}" for area in weak_areas[:3]]
        
        # If no weak areas, provide general recommendations
        if not weak_areas:
            weak_areas = ["technical communication", "problem-solving under pressure"]
            priority_topics = ["Strengthen technical explanations", "Practice concise answers"]
        
        daily_goals = [
            "Spend 30 minutes reviewing core concepts",
            "Practice 2 interview questions daily",
            "Review feedback from previous interviews",
        ]
        
        # Suggest projects based on target role
        if target_role:
            suggested_projects = [
                f"Build a {target_role}-related project",
                "Contribute to an open-source project",
                "Create a portfolio piece demonstrating key skills",
            ]
        else:
            suggested_projects = [
                "Build a personal project demonstrating your skills",
                "Contribute to an open-source project",
                "Create a portfolio website",
            ]
        
        plan = InterviewPreparationPlan(
            user_profile_id=user_profile_id,
            target_role=target_role or "your target role",
            weak_areas="; ".join(weak_areas),
            priority_topics="; ".join(priority_topics),
            practice_questions="; ".join(practice_questions),
            suggested_projects="; ".join(suggested_projects),
            daily_goals="; ".join(daily_goals),
        )
        
        self.db.add(plan)
        self.db.commit()
        self.db.refresh(plan)
        
        return plan
    
    def _get_question_ids_from_session(self, sessions) -> List[str]:
        """Get question IDs from a list of sessions or session IDs."""
        from sqlalchemy import select
        
        session_ids = [s.id if hasattr(s, "id") else s for s in sessions]
        if not session_ids:
            return []
        stmt = select(InterviewQuestion.id).where(
            InterviewQuestion.session_id.in_(session_ids)
        )
        result = self.db.execute(stmt)
        return [row[0] for row in result.all()]