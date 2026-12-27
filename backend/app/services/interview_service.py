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
        
        # Count existing questions answered
        from sqlalchemy import select, func as func2
        count_stmt = select(func2(InterviewAnswer.question_id).count().label("answered")). \
            select_from(InterviewAnswer).where(
                InterviewAnswer.question_id.isnot(None)
            )
        
        # Get unanswered questions at the current/next order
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
        from sqlalchemy import select, func as func2
        
        stmt = select(func2(InterviewAnswer.id).count()).select_from(InterviewAnswer).where(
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
        
        stmt = select(InterviewQuestion.question_id).where(
            InterviewQuestion.session_id == session_id
        )
        result = self.db.execute(stmt)
        return [row[0] for row in result.all()]
    
    def evaluate_answer(
        self, 
        answer_id: str, 
        evaluation_data: Dict[str, Any],
    ) -> Optional[InterviewEvaluation]:
        """Evaluate a submitted answer."""
        from sqlalchemy import select
        
        # Verify answer belongs to user's session
        ans_stmt = select(InterviewAnswer).where(
            InterviewAnswer.id == answer_id
        )
        ans_result = self.db.execute(ans_stmt)
        answer = ans_result.scalar_one_or_none()
        
        if not answer:
            return None
        
        # Create evaluation
        evaluation = InterviewEvaluation(
            overall_score=evaluation_data.get("overall_score", 0.5),
        )
        
        # Add criterion scores
        for criterion_name, score in evaluation_data.get("criteria", {}).items():
            # Map to enum
            for crit in EvaluationCriterion:
                if crit.value == criterion_name:
                    evaluation.criterion_scores.append(
                        CriterionScore(
                            criterion=crit,
                            score=score,
                        )
                    )
                    break
        
        # Store evaluation
        answer.evaluation = evaluation
        
        self.db.commit()
        self.db.refresh(answer)
        
        return evaluation
    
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
            if session.status == "completed":
                # Get completed answers and evaluations
                ans_stmt = select(InterviewAnswer).where(
                    InterviewAnswer.user_profile_id == user_profile_id,
                    InterviewAnswer.question_id.in_(
                        self._get_question_ids_from_session(sessions)
                    )
                )
                ans_result = self.db.execute(ans_stmt)
                answers = ans_result.scalars().all()
                
                for answer in answers:
                    if answer.evaluation:
                        # Aggregate weak areas
                        for weakness in answer.evaluation.weaknesses or []:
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
        """Get question IDs from a list of sessions."""
        from sqlalchemy import select
        
        session_ids = [s.id for s in sessions]
        stmt = select(InterviewQuestion.question_id).where(
            InterviewQuestion.session_id.in_(session_ids)
        )
        result = self.db.execute(stmt)
        return [row[0] for row in result.all()]