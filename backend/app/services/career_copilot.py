"""Career Copilot AI Service for Mission 07.

Provides AI-powered career guidance and analysis capabilities.
"""

from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import random


class CareerCopilotService:
    """Service for providing career guidance and analysis."""
    
    def __init__(
        self,
        profile: Dict[str, Any],
        skills: List[str],
        education: List[Dict[str, Any]],
        experience_years: float
    ):
        """Initialize the career copilot service.
        
        Args:
            profile: User profile dict with full_name, headline, bio, years_experience
            skills: List of user's skills
            education: List of education records
            experience_years: Total years of experience
        """
        self.profile = profile
        self.skills = skills or []
        self.education = education or []
        self.experience_years = experience_years or 0.0
        self._response_counter = 0  # For generating unique IDs
    
    def _generate_id(self) -> str:
        """Generate a unique response ID."""
        self._response_counter += 1
        return f"resp-{int(datetime.now().timestamp())}-{self._response_counter}"
    
    def answer_career_direction(
        self,
        target_role: Optional[str] = None,
        interests: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Get career direction guidance based on profile and target role."""
        
        # Base recommendations
        directions = []
        strengths = []
        suggestions = []
        
        # Analyze experience level
        if self.experience_years < 1:
            career_stage = "entry"
            directions.append("Focus on building foundational experience")
        elif self.experience_years < 3:
            career_stage = "mid-level"
            directions.append("Seek roles with growth opportunities")
        elif self.experience_years < 7:
            career_stage = "senior"
            directions.append("Consider leadership or specialized roles")
        else:
            career_stage = "expert"
            directions.append("Explore architect or principal-level positions")
        
        # Analyze education
        degree_levels = [e.get('degree', '').lower() for e in self.education if e.get('degree')]
        has_graduate = any('master' in d or 'phd' in d or 'doctorate' in d for d in degree_levels)
        
        if has_graduate:
            strengths.append(f"Advanced education: {', '.join([d for d in degree_levels if 'master' in d or 'phd' in d])}")
        
        # Analyze skills
        if self.skills:
            # Categorize skills
            tech_skills = [s for s in self.skills if s.lower() in ['python', 'java', 'javascript', 'typescript', 'c++', 'go', 'rust', 'ruby', 'php']]
            cloud_skills = [s for s in self.skills if s.lower() in ['aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform']]
            data_skills = [s for s in self.skills if s.lower() in ['sql', 'pandas', 'numpy', 'tensorflow', 'pytorch', 'ml', 'ai', 'data']]
            
            if tech_skills:
                strengths.append(f"Technical expertise: {', '.join(tech_skills[:3])}")
            if data_skills:
                strengths.append(f"Data/AI skills: {', '.join(data_skills[:3])}")
            if cloud_skills:
                strengths.append(f"Cloud/DevOps: {', '.join(cloud_skills[:2])}")
        
        # Target role guidance
        if target_role:
            target_role_lower = target_role.lower()
            
            if 'engineer' in target_role_lower:
                suggestions.append("Build a portfolio of projects demonstrating technical skills")
                suggestions.append("Contribute to open-source to showcase coding abilities")
            elif 'manager' in target_role_lower or 'lead' in target_role_lower:
                suggestions.append("Identify and solve a problem in your current/team environment")
                suggestions.append("Seek mentorship opportunities to develop leadership skills")
            elif 'data' in target_role_lower or 'analytics' in target_role_lower:
                suggestions.append("Complete projects with real datasets and measurable outcomes")
                suggestions.append("Learn to tell a story with your data visualizations")
            elif 'product' in target_role_lower or 'strategy' in target_role_lower:
                suggestions.append("Practice product thinking: what problem are you solving?")
                suggestions.append("Build cross-functional communication skills")
            elif 'design' in target_role_lower or 'ux' in target_role_lower:
                suggestions.append("Create a design portfolio with case studies")
                suggestions.append("Learn user research and usability testing methods")
            elif 'sales' in target_role_lower or 'business' in target_role_lower:
                suggestions.append("Study your industry's value proposition and competitive landscape")
                suggestions.append("Practice articulating value in your own words")
        
        # Add interest-based suggestions
        if interests:
            for interest in interests[:3]:
                if 'python' in interest.lower():
                    suggestions.append("Python roles: web backend, data science, automation")
                elif 'cloud' in interest.lower():
                    suggestions.append("Cloud roles: DevOps, SRE, cloud architect")
                elif 'mobile' in interest.lower():
                    suggestions.append("Mobile: iOS/Swift or Android/Kotlin development")
        
        return {
            "id": self._generate_id(),
            "career_stage": career_stage,
            "recommended_directions": directions,
            "key_strengths": strengths,
            "next_step_suggestions": suggestions[:5],
            "confidence_level": "high" if strengths else "medium",
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def answer_skill_gap(self, target_skills: List[str]) -> Dict[str, Any]:
        """Analyze skill gaps and generate learning recommendations."""
        
        current_lower = set(s.lower() for s in self.skills)
        target_lower = set(s.lower() for s in (target_skills or []))
        
        matched = [s for s in target_skills if s.lower() in current_lower]
        missing = [s for s in target_skills if s.lower() not in current_lower]
        
        # Generate recommendations
        recommendations = []
        for skill in missing[:5]:
            skill_lower = skill.lower()
            
            if 'python' in skill_lower:
                resources = [
                    {"type": "course", "title": "Python for Everybody (Coursera)", "url": "https://www.coursera.org/specializations/python"},
                    {"type": "book", "title": "Automate the Boring Stuff with Python", "url": "https://automatetheboringstuff.com/"}
                ]
                time = "2-3 weeks"
                difficulty = "beginner"
            elif 'sql' in skill_lower or 'database' in skill_lower:
                resources = [
                    {"type": "course", "title": "SQL for Data Science (Coursera)", "url": "https://www.coursera.org/learn/sql-data-science"},
                    {"type": "doc", "title": "Mode Analytics SQL Tutorial", "url": "https://mode.com/sql-tutorial/"}
                ]
                time = "1 week"
                difficulty = "beginner"
            elif 'ml' in skill_lower or 'ai' in skill_lower:
                resources = [
                    {"type": "course", "title": "Machine Learning (Andrew Ng)", "url": "https://www.coursera.org/learn/machine-learning"},
                    {"type": "doc", "title": "Fast.ai Practical Deep Learning", "url": "https://www.fast.ai/"}
                ]
                time = "4-6 weeks"
                difficulty = "advanced"
            else:
                resources = [
                    {"type": "course", "title": f"{skill} Fundamentals", "url": "https://www.pluralsight.com/"},
                    {"type": "doc", "title": f"{skill} Official Docs", "url": f"https://www.google.com/search?q={skill}+documentation"}
                ]
                time = "1-2 weeks"
                difficulty = "beginner"
            
            recommendations.append({
                "skill": skill,
                "resources": resources,
                "estimated_time": time,
                "difficulty": difficulty,
                "priority": "high"
            })
        
        gap_percentage = ((len(target_skills) - len(matched)) / len(target_skills) * 100) if target_skills else 0
        
        return {
            "id": self._generate_id(),
            "current_skills": self.skills,
            "target_skills": list(target_skills),
            "matched_skills": matched,
            "missing_skills": missing,
            "gap_percentage": round(gap_percentage, 1),
            "recommendations": recommendations,
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def answer_job_suitability(
        self,
        job_title: str,
        job_skills: Optional[List[str]] = None,
        job_experience: Optional[float] = None
    ) -> Dict[str, Any]:
        """Analyze job suitability for the user."""
        
        job_title_lower = job_title.lower()
        current_skills_lower = set(s.lower() for s in self.skills)
        
        # Match skills
        job_skill_set = set(s.lower() for s in (job_skills or []))
        matched = [s for s in (job_skills or []) if s.lower() in current_skills_lower]
        missing = [s for s in (job_skills or []) if s.lower() not in current_skills_lower]
        
        # Experience match
        exp_match = None
        exp_score = 0.5  # Default neutral
        if job_experience is not None:
            if self.experience_years >= job_experience:
                exp_match = "matches"
                exp_score = 1.0
            elif self.experience_years >= job_experience * 0.7:
                exp_match = "close"
                exp_score = 0.7
            else:
                exp_match = "shortage"
                exp_score = max(0.1, self.experience_years / job_experience)
        
        # Overall score
        skill_ratio = len(matched) / len(job_skills) if job_skills else 0.5
        score = (skill_ratio * 0.7 + exp_score * 0.3)
        
        suitability = "high" if score >= 0.7 else "medium" if score >= 0.5 else "low"
        
        recommendations = []
        if missing:
            recommendations.append(f"Learn: {', '.join(missing[:3])}")
        if exp_match == "shortage":
            recommendations.append("Gain more experience in related roles or projects")
        if score < 0.5:
            recommendations.append("Consider roles with fewer experience requirements first")
        
        return {
            "id": self._generate_id(),
            "job_title": job_title,
            "suitability_score": round(score * 100, 1),
            "suitability_level": suitability,
            "skills_matched": len(matched),
            "skills_total": len(job_skills or []),
            "experience_match": exp_match,
            "recommendations": recommendations,
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def answer_career_milestones(self, timeframe: str = "30") -> Dict[str, Any]:
        """Get career milestone recommendations."""
        
        milestones_map = {
            "30": [
                "Complete profile to 80% completeness",
                "Add at least 3 new skills to your inventory",
                "Update work experience history",
                "Connect LinkedIn profile",
                "Set 30-day career goal"
            ],
            "90": [
                "Build 2 portfolio projects",
                "Earn one relevant certification",
                "Network with 5 professionals in target field",
                "Apply to 10-15 targeted positions",
                "Conduct informational interviews with 3 industry experts"
            ],
            "180": [
                "Achieve 90% profile completeness",
                "Complete a mentorship program",
                "Speak at a meetup or conference",
                "Lead a project or initiative",
                "Transition to next career stage"
            ]
        }
        
        next_steps_map = {
            "30": [
                "Prioritize skill gaps in your target role",
                "Research salary ranges for your experience level",
                "Draft your career goal statement",
                "Schedule weekly career development time",
                "Join relevant professional communities"
            ],
            "90": [
                "Track application progress and responses",
                "Refine your resume based on job feedback",
                "Prepare for common interview questions",
                "Build a personal projects showcase",
                "Set 6-month career objectives"
            ],
            "180": [
                "Review and adjust career roadmap",
                "Seek promotion or role expansion",
                "Consider additional certifications",
                "Build executive presence",
                "Plan next career milestone"
            ]
        }
        
        return {
            "id": self._generate_id(),
            "timeframe": timeframe,
            "milestones": {
                timeframe: {
                    "milestones": milestones_map.get(timeframe, milestones_map["30"])
                }
            },
            "next_steps": next_steps_map.get(timeframe, next_steps_map["30"]),
            "completion_estimate": f"{timeframe}-day focused plan",
            "generated_at": datetime.utcnow().isoformat()
        }