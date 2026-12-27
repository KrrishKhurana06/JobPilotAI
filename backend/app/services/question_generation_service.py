"""Interview Intelligence - Mission 08 Question Generation Service.

Provides context-aware question generation based on user profile,
resume data, target job, and interview configuration.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from uuid import uuid4


class QuestionGenerationService:
    """Generates interview questions based on contextual data."""
    
    def __init__(
        self,
        profile,
        skills: List[str],
        experience_years: float,
        education: List[Dict[str, Any]],
        certifications: List[Dict[str, Any]],
        target_role: Optional[str] = None,
        job_skills: Optional[List[str]] = None,
    ):
        self.profile = profile
        self.skills = skills or []
        self.experience_years = experience_years or 0.0
        self.education = education or []
        self.certifications = certifications or []
        self.target_role = target_role
        self.job_skills = job_skills or []
    
    def _get_skill_categories(self) -> Dict[str, List[str]]:
        """Categorize skills for question generation."""
        categories = {
            "technical": [],
            "programming": [],
            "dsa": [],
            "frameworks": [],
            "tools": [],
        }
        
        tech_keywords = {
            "python": "programming",
            "javascript": "programming",
            "typescript": "programming",
            "java": "programming",
            "c++": "programming",
            "go": "programming",
            "rust": "programming",
            "sql": "dsa",
            "algorithms": "dsa",
            "data structures": "dsa",
            "react": "frameworks",
            "angular": "frameworks",
            "vue": "frameworks",
            "node": "tools",
            "docker": "tools",
            "kubernetes": "tools",
            "aws": "tools",
            "azure": "tools",
            "gcp": "tools",
        }
        
        for skill in self.skills:
            skill_lower = skill.lower()
            for keyword, category in tech_keywords.items():
                if keyword in skill_lower:
                    categories[category].append(skill)
        
        return categories
    
    def generate_questions(
        self,
        interview_type: str = "technical",
        difficulty: str = "intermediate",
        question_count: int = 10,
        include_behavioral: bool = True,
        include_system_design: bool = False,
    ) -> List[Dict[str, Any]]:
        """Generate a list of interview questions."""
        questions = []
        
        # Technical questions
        tech_questions = self._generate_technical_questions(
            difficulty, question_count // 2
        )
        questions.extend(tech_questions)
        
        # Behavioral questions
        if include_behavioral:
            behavioral_count = question_count // 4
            behavioral_questions = self._generate_behavioral_questions(
                difficulty, behavioral_count
            )
            questions.extend(behavioral_questions)
        
        # System design questions
        if include_system_design:
            system_count = question_count // 4
            system_questions = self._generate_system_design_questions(
                difficulty, system_count
            )
            questions.extend(system_questions)
        
        # Fill remaining with mixed questions
        while len(questions) < question_count:
            question = self._generate_mixed_question(
                difficulty, len(questions) + 1
            )
            if question and question not in questions:
                questions.append(question)
        
        # Trim to exact count
        questions = questions[:question_count]
        
        # Add metadata
        for i, q in enumerate(questions):
            q["id"] = str(uuid4())
            q["order"] = i + 1
            q["difficulty"] = difficulty
            q["generated_at"] = datetime.utcnow().isoformat()
        
        return questions
    
    def _generate_technical_questions(
        self, difficulty: str, count: int
    ) -> List[Dict[str, Any]]:
        """Generate technical interview questions."""
        questions = []
        
        skill_categories = self._get_skill_categories()
        
        # Skill-based questions
        for skill in self.skills[:5]:
            q = {
                "question": f"Explain your experience with {skill} and how you've used it in real projects.",
                "category": "technical",
                "type": "knowledge",
            }
            questions.append(q)
        
        # DSA questions based on difficulty
        dsa_topics = [
            "arrays and hash tables",
            "linked lists",
            "trees and graphs",
            "dynamic programming",
            "time and space complexity",
        ]
        
        for topic in dsa_topics[:count]:
            q = {
                "question": f"Describe a {topic} problem you've solved and your approach.",
                "category": "dsa",
                "type": "problem-solving",
            }
            questions.append(q)
        
        return questions[:count]
    
    def _generate_behavioral_questions(
        self, difficulty: str, count: int
    ) -> List[Dict[str, Any]]:
        """Generate behavioral interview questions."""
        questions = []
        
        behavioral_templates = [
            "Tell me about a time you faced a significant challenge at work and how you handled it.",
            "Describe a situation where you had to work with a difficult team member.",
            "Give an example of a project you led from conception to delivery.",
            "Describe a time you had to learn a new technology quickly.",
            "Tell me about a mistake you made and what you learned from it.",
        ]
        
        for template in behavioral_templates[:count]:
            q = {
                "question": template,
                "category": "behavioral",
                "type": "behavioral",
            }
            questions.append(q)
        
        return questions[:count]
    
    def _generate_system_design_questions(
        self, difficulty: str, count: int
    ) -> List[Dict[str, Any]]:
        """Generate system design interview questions."""
        questions = []
        
        system_topics = [
            "Design a scalable web application architecture",
            "Design a distributed caching system",
            "Design a database schema for a high-traffic application",
            "Design a microservices architecture for an e-commerce platform",
        ]
        
        for topic in system_topics[:count]:
            q = {
                "question": f"{topic}. Consider scalability, reliability, and maintenance.",
                "category": "system-design",
                "type": "system-design",
            }
            questions.append(q)
        
        return questions[:count]
    
    def _generate_mixed_question(
        self, difficulty: str, order_index: int
    ) -> Optional[Dict[str, Any]]:
        """Generate a mixed-category question."""
        # Mix of technical and behavioral based on order
        if order_index % 3 == 1:
            return {
                "question": f"Walk me through your most significant technical project and your role in it.",
                "category": "technical",
                "type": "project-discussion",
            }
        elif order_index % 3 == 2:
            return {
                "question": "Describe a situation where you had to persuade your team to adopt a different approach.",
                "category": "behavioral",
                "type": "leadership",
            }
        else:
            return {
                "question": f"What is your experience with {self.skills[min(order_index - 1, len(self.skills) - 1)] if self.skills else 'programming'} and how have you applied it?",
                "category": "technical",
                "type": "knowledge",
            }