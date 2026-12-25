"""Career Profile Intelligence for Mission 07.

Unified career profile using existing JobPilot AI data models:
- Master resume
- Education
- Work experience
- Skills
- Certifications
- Job applications
- Career preferences
"""

from typing import Dict, List, Optional, Any
from datetime import datetime


def calculate_profile_completeness(profile_data: Dict[str, Any]) -> int:
    """Calculate profile completeness score (0-100).
    
    Uses existing profile data from:
    - Master resume (parsed information)
    - Education
    - Work experience
    - Technical skills
    - Certifications
    - Job applications
    - Career preferences
    """
    score = 0
    max_score = 100
    
    # Resume presence (25 points)
    if profile_data.get('resume_id'):
        score += 25
    
    # Parsed resume data (15 points)
    if profile_data.get('parsed_resume') and profile_data['parsed_resume'].get('skills'):
        score += 15
    
    # Education (15 points)
    education = profile_data.get('education', [])
    if isinstance(education, list):
        if len(education) >= 1:
            score += 10
        if len(education) >= 2:
            score += 5
    
    # Work experience (15 points)
    work_experience = profile_data.get('work_experience', [])
    if isinstance(work_experience, list):
        if len(work_experience) >= 1:
            score += 10
        if len(work_experience) >= 2:
            score += 5
    
    # Technical skills (15 points)
    skills = profile_data.get('skills', [])
    if isinstance(skills, list) and len(skills) >= 1:
        score += 10
    if isinstance(skills, list) and len(skills) >= 3:
        score += 5
    
    # Certifications (15 points)
    certifications = profile_data.get('certifications', [])
    if isinstance(certifications, list):
        if len(certifications) >= 1:
            score += 10
        if len(certifications) >= 3:
            score += 5
    
    # Job applications (15 points)
    job_applications = profile_data.get('job_applications', [])
    if isinstance(job_applications, list):
        if len(job_applications) >= 1:
            score += 10
        if len(job_applications) >= 3:
            score += 5
    
    # Career preferences (15 points)
    preferences = profile_data.get('preferences', {})
    if isinstance(preferences, dict):
        if preferences.get('target_roles'):
            score += 5
        if preferences.get('desired_locations'):
            score += 5
        if preferences.get('job_types'):
            score += 5
    
    return min(score, max_score)


def get_profile_strengths(profile_data: Dict[str, Any]) -> List[str]:
    """Get list of profile strengths."""
    strengths = []
    
    if profile_data.get('resume_id'):
        strengths.append("Resume on file")
    
    if profile_data.get('parsed_resume', {}).get('skills'):
        strengths.append("Skills parsed")
    
    if profile_data.get('education'):
        strengths.append("Education complete")
    
    if profile_data.get('skills', []):
        strengths.append("Technical skills listed")
    
    if profile_data.get('certifications'):
        strengths.append("Certifications present")
    
    if profile_data.get('job_applications', []):
        strengths.append("Applications submitted")
    
    if preferences and preferences.get('target_roles'):
        strengths.append("Target roles specified")
        if preferences.get('desired_locations'):
            strengths.append("Location preferences set")
    
    return strengths


def get_profile_weaknesses(profile_data: Dict[str, Any]) -> List[str]:
    """Get list of profile weaknesses/areas for improvement."""
    weaknesses = []
    
    if not profile_data.get('resume_id'):
        weaknesses.append("No resume on file")
    
    if not profile_data.get('parsed_resume', {}).get('skills'):
        weaknesses.append("Skills not parsed")
    
    if not profile_data.get('education'):
        weaknesses.append("Education not added")
    
    if not profile_data.get('skills', []):
        weaknesses.append("Technical skills missing")
    
    if not profile_data.get('certifications'):
        weaknesses.append("No certifications")
    
    if not profile_data.get('job_applications', []):
        weaknesses.append("No applications submitted")
    
    preferences = profile_data.get('preferences', {})
    if not preferences:
        weaknesses.append("Career preferences not set")
    elif not preferences.get('target_roles'):
        weaknesses.append("Target roles not specified")
    elif not preferences.get('desired_locations'):
        weaknesses.append("Location preferences not set")
    
    return weaknesses


def generate_profile_summary(profile_data: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a comprehensive profile summary."""
    completeness = calculate_profile_completeness(profile_data)
    strengths = get_profile_strengths(profile_data)
    weaknesses = get_profile_weaknesses(profile_data)
    
    # Determine next actions
    next_actions = []
    if not profile_data.get('resume_id'):
        next_actions.append("Add resume")
    if not profile_data.get('parsed_resume', {}).get('skills'):
        next_actions.append("Parse resume for skills")
    if not profile_data.get('education'):
        next_actions.append("Add education")
    if not profile_data.get('skills', []):
        next_actions.append("Add technical skills")
    if not profile_data.get('certifications'):
        next_actions.append("Add certifications")
    
    return {
        'completeness_percentage': completeness,
        'strengths': strengths,
        'weaknesses': weaknesses,
        'next_actions': next_actions,
        'is_complete': completeness >= 80,
    }