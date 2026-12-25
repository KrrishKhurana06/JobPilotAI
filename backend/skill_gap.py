"""Skill Gap Analysis for Mission 07.

Analyzes current skills against target role requirements and generates
gap reports with priority scoring and recommended learning resources.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime


def analyze_skill_gap(
    current_skills: List[Dict[str, Any]],
    target_skills: List[Dict[str, Any]],
    skill_proficiency_map: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Analyze skill gap between current and target skills.
    
    Args:
        current_skills: List of skills the user currently has,
            each with {name, proficiency, years_experience}
        target_skills: List of skills required for target role,
            each with {name, proficiency_level, importance}
        skill_proficiency_map: Optional map of current proficiency levels
    
    Returns:
        Dict with gap analysis including:
        - matched_skills: skills user has at required level
        - missing_skills: skills user doesn't have
        - partial_skills: skills user has but at lower proficiency
        - priority_ranking: skills to learn first
        - gap_percentage: overall gap percentage
    """
    current_skill_names = {
        skill.get('name', '').lower(): skill 
        for skill in current_skills
    }
    
    matched = []
    missing = []
    partial = []
    
    for target in target_skills:
        name = target.get('name', '').lower()
        target_proficiency = target.get('proficiency_level', 'intermediate')
        importance = target.get('importance', 'high')
        
        if name in current_skill_names:
            current = current_skill_names[name]
            current_proficiency = current.get('proficiency', 'beginner')
            
            # Check if current proficiency meets or exceeds target
            proficiency_levels = ['beginner', 'intermediate', 'advanced', 'expert']
            if proficiency_levels.index(current_proficiency) >= proficiency_levels.index(target_proficiency):
                matched.append({
                    'name': target.get('name', ''),
                    'current_proficiency': current_proficiency,
                    'target_proficiency': target_proficiency,
                    'importance': importance,
                    'years_experience': current.get('years_experience', 0),
                })
            else:
                partial.append({
                    'name': target.get('name', ''),
                    'current_proficiency': current_proficiency,
                    'target_proficiency': target_proficiency,
                    'importance': importance,
                    'years_experience': current.get('years_experience', 0),
                })
        else:
            missing.append({
                'name': target.get('name', ''),
                'target_proficiency': target_proficiency,
                'importance': importance,
                'years_experience_required': target.get('years_experience', 0),
            })
    
    # Calculate gap percentage
    total_target = len(target_skills)
    total_matched = len(matched)
    gap_percentage = round((1 - total_matched / total_target) * 100) if total_target > 0 else 0
    
    # Priority ranking: importance + gap size
    def priority_score(item):
        importance_vals = {'critical': 3, 'high': 2, 'medium': 1, 'low': 0}
        importance_score = importance_vals.get(item.get('importance', 'high'), 1)
        gap_size = 1  # All missing/partial skills have a gap
        return importance_score + gap_size
    
    all_gap_skills = partial + missing
    ranked_skills = sorted(all_gap_skills, key=priority_score, reverse=True)
    
    return {
        'matched_skills': matched,
        'missing_skills': missing,
        'partial_skills': partial,
        'priority_ranking': ranked_skills,
        'gap_percentage': gap_percentage,
        'total_target': total_target,
        'matched_count': total_matched,
        'analysis_timestamp': datetime.utcnow().isoformat(),
    }


def generate_learning_recommendations(
    gap_analysis: Dict[str, Any],
    available_resources: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Generate recommended learning resources for skill gaps."""
    recommendations = []
    
    for skill in gap_analysis['priority_ranking'][:10]:  # Top 10 priority skills
        skill_name = skill['name']
        target_proficiency = skill['target_proficiency']
        importance = skill.get('importance', 'high')
        
        resource_type = 'course'
        if 'python' in skill_name.lower():
            resource_type = 'python_course'
        elif 'sql' in skill_name.lower():
            resource_type = 'sql_course'
        elif 'javascript' in skill_name.lower():
            resource_type = 'js_course'
        
        rec = {
            'skill': skill_name,
            'target_proficiency': target_proficiency,
            'importance': importance,
            'resource_type': resource_type,
            'estimated_hours': _estimate_learning_hours(target_proficiency),
            'practice_projects': _suggest_practice_projects(skill_name),
        }
        
        if available_resources:
            # Filter resources matching this skill
            matching = [
                r for r in available_resources 
                if skill_name.lower() in r.get('topic', '').lower()
            ]
            rec['recommended_resources'] = matching[:3] if matching else None
        else:
            rec['recommended_resources'] = None
        
        recommendations.append(rec)
    
    return recommendations


def _estimate_learning_hours(proficiency: str) -> int:
    """Estimate hours needed to reach proficiency level."""
    hours_map = {
        'beginner': 40,
        'intermediate': 80,
        'advanced': 120,
        'expert': 160,
    }
    return hours_map.get(proficiency, 80)


def _suggest_practice_projects(skill_name: str) -> List[str]:
    """Suggest practice projects for a skill."""
    projects_map = {
        'python': ['automate tasks', 'data analysis script', 'web scraper'],
        'sql': ['database design', 'reporting query', 'optimization task'],
        'javascript': ['interactive widget', 'form validation', 'api client'],
        'machine learning': ['prediction model', 'clustering analysis', 'classification'],
        'aws': ['static website', 'serverless function', 'database backup'],
    }
    
    return projects_map.get(skill_name.lower(), ['practice exercises', 'small application'])


def generate_skill_heatmap(
    gap_analysis: Dict[str, Any],
    include_matched: bool = True,
) -> Dict[str, Any]:
    """Generate a skill gap heatmap data structure."""
    categories = {
        'matched': [],
        'partial': [],
        'missing': [],
    }
    
    for skill in gap_analysis['matched_skills'] if include_matched else []:
        categories['matched'].append({
            'name': skill['name'],
            'current': skill['current_proficiency'],
            'target': skill['target_proficiency'],
            'importance': skill.get('importance', 'high'),
        })
    
    for skill in gap_analysis['partial_skills']:
        categories['partial'].append({
            'name': skill['name'],
            'current': skill['current_proficiency'],
            'target': skill['target_proficiency'],
            'importance': skill.get('importance', 'high'),
        })
    
    for skill in gap_analysis['missing_skills']:
        categories['missing'].append({
            'name': skill['name'],
            'target': skill['target_proficiency'],
            'importance': skill.get('importance', 'high'),
        })
    
    return {
        'categories': categories,
        'gap_percentage': gap_analysis['gap_percentage'],
        'total_skills': gap_analysis['total_target'],
        'matched_count': gap_analysis['matched_count'],
    }