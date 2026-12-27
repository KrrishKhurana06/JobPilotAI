"""Interview Intelligence - Mission 08 Answer Evaluation Service.

Provides structured evaluation of interview answers on multiple criteria.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime


class EvaluationCriterion(Enum):
    """Scoring criteria for interview answer evaluation."""
    TECHNICAL_CORRECTNESS = "technical_correctness"
    CONCEPTUAL_UNDERSTANDING = "conceptual understanding"
    RELEVANCE = "relevance"
    COMPLETENESS = "completeness"
    CLARITY = "clarity"
    PROBLEM_SOLVING = "problem-solving"
    PRACTICAL_APPLICATION = "practical application"
    COMMUNICATION_QUALITY = "communication quality"


@dataclass
class CriterionScore:
    """Score for a single evaluation criterion."""
    criterion: EvaluationCriterion
    score: float  # 0.0 to 1.0
    max_score: float = 1.0
    feedback: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "criterion": self.criterion.value,
            "score": round(self.score, 2),
            "max_score": self.max_score,
            "feedback": self.feedback,
        }
    
    @property
    def percentage(self) -> float:
        return round(self.score / self.max_score * 100, 1) if self.max_score > 0 else 0.0


@dataclass
class InterviewEvaluation:
    """Complete evaluation of an interview answer."""
    overall_score: float  # 0.0 to 1.0
    criterion_scores: List[CriterionScore] = field(default_factory=list)
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)
    missing_concepts: List[str] = field(default_factory=list)
    suggested_improvements: List[str] = field(default_factory=list)
    example_improved_answer: str = ""
    evaluation_time_seconds: float = 0.0
    evaluated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_score": round(self.overall_score, 2),
            "criterion_scores": [cs.to_dict() for cs in self.criterion_scores],
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "missing_concepts": self.missing_concepts,
            "suggested_improvements": self.suggested_improvements,
            "example_improved_answer": self.example_improved_answer,
            "evaluation_time_seconds": round(self.evaluation_time_seconds, 2),
            "evaluated_at": self.evaluated_at,
        }
    
    @property
    def overall_percentage(self) -> float:
        return round(self.overall_score * 100, 1)
    
    @property
    def average_criterion_score(self) -> float:
        if not self.criterion_scores:
            return 0.0
        return round(
            sum(cs.score for cs in self.criterion_scores) / len(self.criterion_scores), 
            2
        )


class AnswerEvaluationService:
    """Evaluates interview answers against a structured rubric."""
    
    def __init__(self, use_llm: bool = False):
        self.use_llm = use_llm
    
    def evaluate(
        self,
        answer_text: str,
        question_category: str,
        question_type: str,
        user_skills: List[str],
        target_skills: Optional[List[str]] = None,
        job_context: Optional[Dict[str, Any]] = None,
    ) -> InterviewEvaluation:
        """Evaluate an interview answer and return structured feedback."""
        
        # If LLM is not available, use rule-based evaluation
        if not self.use_llm:
            return self._rule_based_evaluation(
                answer_text, question_category, user_skills, target_skills, job_context
            )
        
        # LLM-based evaluation would go here
        # For now, fall back to rule-based
        return self._rule_based_evaluation(
            answer_text, question_category, user_skills, target_skills, job_context
        )
    
    def _rule_based_evaluation(
        self,
        answer_text: str,
        question_category: str,
        user_skills: List[str],
        target_skills: Optional[List[str]],
        job_context: Optional[Dict[str, Any]],
    ) -> InterviewEvaluation:
        """Rule-based answer evaluation."""
        
        evaluation = InterviewEvaluation(overall_score=0.5)  # Neutral start
        
        answer_lower = answer_text.lower().strip()
        answer_length = len(answer_text)
        answer_words = len(answer_text.split()) if answer_text else 0
        
        # Initialize criteria
        criteria = [
            EvaluationCriterion.TECHNICAL_CORRECTNESS,
            EvaluationCriterion.CONCEPTUAL_UNDERSTANDING,
            EvaluationCriterion.RELEVANCE,
            EvaluationCriterion.COMPLETENESS,
            EvaluationCriterion.CLARITY,
            EvaluationCriterion.PROBLEM_SOLVING,
            EvaluationCriterion.PRACTICAL_APPLICATION,
            EvaluationCriterion.COMMUNICATION_QUALITY,
        ]
        
        # Initialize all scores at neutral 0.5
        for criterion in criteria:
            evaluation.criterion_scores.append(
                CriterionScore(criterion=criterion, score=0.5)
            )
        
        # Score based on answer length (very short or very long penalizes)
        if answer_words < 20:
            # Penalize very short answers
            for cs in evaluation.criterion_scores:
                if cs.criterion in [
                    EvaluationCriterion.COMPLETENESS,
                    EvaluationCriterion.CLARITY,
                    EvaluationCriterion.COMMUNICATION_QUALITY,
                ]:
                    cs.score -= 0.1
        elif answer_words > 500:
            # Penalize excessively long answers
            for cs in evaluation.criterion_scores:
                if cs.criterion in [
                    EvaluationCriterion.CLARITY,
                    EvaluationCriterion.COMMUNICATION_QUALITY,
                ]:
                    cs.score -= 0.1
        
        # Check for technical keywords based on user skills
        if user_skills:
            skill_keywords = [s.lower() for s in user_skills]
            found_skills = [s for s in skill_keywords if s in answer_lower]
            
            # Technical correctness
            tech_cs = evaluation.criterion_scores[0]
            if found_skills:
                tech_cs.score += 0.1 * min(len(found_skills), 3) / 3
            # Conceptual understanding
            conceptual_cs = evaluation.criterion_scores[1]
            if found_skills:
                conceptual_cs.score += 0.05 * len(found_skills)
        
        # Relevance check - answer should mention key concepts
        relevance_cs = evaluation.criterion_scores[2]
        key_indicators = ["because", "therefore", "however", "however", "my experience"]
        if any(indicator in answer_lower for indicator in key_indicators):
            relevance_cs.score += 0.1
        
        # Completeness - longer answers tend to be more complete (up to a point)
        comp_cs = evaluation.criterion_scores[3]
        if 50 <= answer_words <= 300:
            comp_cs.score += 0.1
        
        # Clarity - check for complete sentences
        clarity_cs = evaluation.criterion_scores[4]
        sentence_count = answer_text.count(".") + answer_text.count("!") + answer_text.count("?")
        if sentence_count >= 3:
            clarity_cs.score += 0.1
        
        # Problem-solving approach
        problem_cs = evaluation.criterion_scores[5]
        problem_indicators = ["problem", "solution", "approach", "method", "framework"]
        if any(indicator in answer_lower for indicator in problem_indicators):
            problem_cs.score += 0.1
        
        # Practical application
        practical_cs = evaluation.criterion_scores[6]
        practical_indicators = ["project", "used", "implemented", "experience", "real"]
        if any(indicator in answer_lower for indicator in practical_indicators):
            practical_cs.score += 0.1
        
        # Communication quality
        comm_cs = evaluation.criterion_scores[7]
        # Check for structured format
        if "\n" in answer_text:
            comm_cs.score += 0.05
        if answer_words > 30:
            comm_cs.score += 0.05
        
        # Cap scores at 1.0
        for cs in evaluation.criterion_scores:
            cs.score = min(1.0, max(0.0, cs.score))
        
        # Calculate overall score as average of criteria
        total = sum(cs.score for cs in evaluation.criterion_scores)
        evaluation.overall_score = round(total / len(evaluation.criterion_scores), 2)
        
        # Extract strengths and weaknesses
        evaluation.strengths = self._extract_strengths(evaluation)
        evaluation.weaknesses = self._extract_weaknesses(evaluation)
        evaluation.missing_concepts = self._identify_missing_concepts(evaluation)
        evaluation.suggested_improvements = self._generate_suggestions(evaluation)
        evaluation.example_improved_answer = self._generate_example_improvement(evaluation)
        
        return evaluation
    
    def _extract_strengths(self, evaluation: InterviewEvaluation) -> List[str]:
        """Extract strengths from the evaluation."""
        strengths = []
        
        for cs in evaluation.criterion_scores:
            if cs.score >= 0.7:
                if cs.criterion == EvaluationCriterion.TECHNICAL_CORRECTNESS:
                    strengths.append("Strong technical foundation")
                elif cs.criterion == EvaluationCriterion.CONCEPTUAL_UNDERSTANDING:
                    strengths.append("Good conceptual grasp")
                elif cs.criterion == EvaluationCriterion.COMMUNICATION_QUALITY:
                    strengths.append("Clear communication")
                elif cs.criterion == EvaluationCriterion.PROBLEM_SOLVING:
                    strengths.append("Effective problem-solving approach")
        
        if not strengths:
            strengths.append("Provided a complete answer")
        
        return strengths
    
    def _extract_weaknesses(self, evaluation: InterviewEvaluation) -> List[str]:
        """Extract weaknesses from the evaluation."""
        weaknesses = []
        
        for cs in evaluation.criterion_scores:
            if cs.score < 0.3:
                if cs.criterion == EvaluationCriterion.TECHNICAL_CORRECTNESS:
                    weaknesses.append("Limited technical depth")
                elif cs.criterion == EvaluationCriterion.CONCEPTUAL_UNDERSTANDING:
                    weaknesses.append("Missing key concepts")
                elif cs.criterion == EvaluationCriterion.COMPLETENESS:
                    weaknesses.append("Answer lacks detail")
                elif cs.criterion == EvaluationCriterion.COMMUNICATION_QUALITY:
                    weaknesses.append("Unclear communication")
        
        if not weaknesses:
            weaknesses.append("Could benefit from more structured responses")
        
        return weaknesses
    
    def _identify_missing_concepts(self, evaluation: InterviewEvaluation) -> List[str]:
        """Identify concepts that were likely missing."""
        missing = []
        
        for cs in evaluation.criterion_scores:
            if cs.score < 0.3:
                if cs.criterion == EvaluationCriterion.TECHNICAL_CORRECTNESS:
                    missing.append("Technical depth")
                elif cs.criterion == EvaluationCriterion.CONCEPTUAL_UNDERSTANDING:
                    missing.append("Key concepts")
                elif cs.criterion == EvaluationCriterion.COMPLETENESS:
                    missing.append("Details and examples")
                elif cs.criterion == EvaluationCriterion.PRACTICAL_APPLICATION:
                    missing.append("Real-world application")
        
        return missing
    
    def _generate_suggestions(self, evaluation: InterviewEvaluation) -> List[str]:
        """Generate improvement suggestions based on evaluation."""
        suggestions = []
        
        for cs in evaluation.criterion_scores:
            if cs.score < 0.5:
                if cs.criterion == EvaluationCriterion.TECHNICAL_CORRECTNESS:
                    suggestions.append("Review fundamental concepts and practice technical explanations")
                elif cs.criterion == EvaluationCriterion.CONCEPTUAL_UNDERSTANDING:
                    suggestions.append("Study core concepts with practical examples")
                elif cs.criterion == EvaluationCriterion.COMPLETENESS:
                    suggestions.append("Provide more specific examples and details")
                elif cs.criterion == EvaluationCriterion.COMMUNICATION_QUALITY:
                    suggestions.append("Structure answers with clear introduction, body, and conclusion")
        
        if not suggestions:
            suggestions.append("Continue practicing with varied interview questions")
        
        return suggestions
    
    def _generate_example_improvement(self, evaluation: InterviewEvaluation) -> str:
        """Generate a sample improved answer based on evaluation."""
        # This is a simplified placeholder - in a full implementation,
        # this would generate a genuinely improved version
        if evaluation.weaknesses:
            return f"[Improved answer would address: {', '.join(evaluation.weaknesses[:2])}]"
        return "No specific improvement needed; answer was well-structured and complete."