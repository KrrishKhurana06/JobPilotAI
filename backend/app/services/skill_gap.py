"""Skill Gap Analysis module for Mission 07 Backend.

This module provides skill gap analysis functions that complement the API router.
"""

from typing import Dict, List, Any, Optional
from datetime import datetime


# Tier definitions for proficiency levels
PROFICIENCY_TIERS = ['beginner', 'intermediate', 'advanced', 'expert']


def analyze_skill_gap(
    current_skills: List[Dict[str, Any]],
    target_skills: List[Dict[str, Any]],
    skill_proficiency_map: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """Analyze skill gaps between current and target skills.
    
    Args:
        current_skills: List of dicts with 'skill_name' and optionally 'proficiency'
        target_skills: List of dicts with 'skill_name', 'target_proficiency', 'priority'
        skill_proficiency_map: Optional map of skill name -> proficiency level
    
    Returns:
        Dict with gap analysis including matched, missing, partial skills
    """
    if not target_skills:
        return {
            'matched_skills': [],
            'missing_skills': [],
            'partial_skills': [],
            'gap_percentage': 0,
            'total_target': 0,
            'matched_count': 0,
            'analysis_timestamp': datetime.utcnow().isoformat()
        }
    
    # Build current skills map
    current_map = {}
    for skill in (current_skills or []):
        if isinstance(skill, dict):
            name = skill.get('skill_name', '').lower()
            proficiency = skill.get('proficiency', skill_proficiency_map.get(name, 'beginner') if name else 'beginner')
        else:
            name = str(skill).lower()
            proficiency = 'beginner'
        
        if name:
            current_map[name] = proficiency
    
    # Build target skills map
    target_map = {}
    for skill in target_skills:
        if isinstance(skill, dict):
            name = skill.get('skill_name', '').lower()
        else:
            name = str(skill).lower()
        
        if name:
            target_map[name] = {
                'proficiency': skill.get('target_proficiency', 'intermediate') if isinstance(skill, dict) else 'intermediate',
                'priority': skill.get('priority', 'medium') if isinstance(skill, dict) else 'medium',
                'gap': None
            }
    
    # Analyze gaps
    matched = []
    missing = []
    partial = []
    priority_ranking = []
    
    for skill_name, target_info in target_map.items():
        if skill_name in current_map:
            current_prof = current_map[skill_name]
            target_prof = target_info['proficiency']
            
            current_tier = PROFICIENCY_TIERS.index(current_prof) if current_prof in PROFICIENCY_TIERS else 0
            target_tier = PROFICIENCY_TIERS.index(target_prof) if target_prof in PROFICIENCY_TIERS else 1
            
            gap = max(0, target_tier - current_tier)
            target_info['gap'] = gap
            
            if gap == 0:
                matched.append(skill_name)
            else:
                missing.append({
                    'skill': skill_name,
                    'current_proficiency': current_prof,
                    'target_proficiency': target_prof,
                    'gap': f'Need to advance from {current_prof} to {target_prof}'
                })
        else:
            missing.append({
                'skill': skill_name,
                'current_proficiency': 'none',
                'target_proficiency': target_info['proficiency'],
                'gap': 'Need to learn from scratch'
            })
            target_info['gap'] = 3  # Maximum gap
    
    # Calculate priority ranking based on target priority and gap size
    for skill_name, target_info in target_map.items():
        priority_ranking.append({
            'skill': skill_name,
            'priority': target_info['priority'],
            'gap': target_info['gap'] or 0,
            'urgency_score': _calculate_urgency(target_info['priority'], target_info['gap'] or 0)
        })
    
    # Sort by urgency
    priority_ranking.sort(key=lambda x: x['urgency_score'], reverse=True)
    
    total = len(target_map)
    matched_count = len(matched)
    gap_percentage = ((total - matched_count) / total * 100) if total > 0 else 0
    
    return {
        'matched_skills': matched,
        'missing_skills': missing,
        'partial_skills': partial,
        'gap_percentage': round(gap_percentage, 1),
        'total_target': total,
        'matched_count': matched_count,
        'priority_ranking': priority_ranking,
        'analysis_timestamp': datetime.utcnow().isoformat()
    }


def _calculate_urgency(priority: str, gap: int) -> int:
    """Calculate urgency score based on priority and skill gap."""
    priority_scores = {'high': 3, 'medium': 2, 'low': 1}
    base = priority_scores.get(priority, 2)
    return base + (gap * 2)  # Larger gap = higher urgency


def generate_learning_recommendations(
    gap_analysis: Dict[str, Any],
    available_resources: Optional[List[Dict[str, Any]]] = None
) -> List[Dict[str, Any]]:
    """Generate learning recommendations based on skill gap analysis."""
    recommendations = []
    
    for missing in gap_analysis.get('missing_skills', []):
        if isinstance(missing, dict):
            skill_name = missing.get('skill', '')
        else:
            continue
        
        if not skill_name:
            continue
            
        # Generate recommendations based on skill category
        skill_lower = skill_name.lower()
        
        if 'python' in skill_lower:
            resources = [
                {'type': 'course', 'title': 'Python for Everybody (Coursera)', 
                 'url': 'https://www.coursera.org/specializations/python'},
                {'type': 'book', 'title': "Automate the Boring Stuff with Python", 
                 'url': 'https://automatetheboringstuff.com/'},
            ]
            estimated_time = '2-4 weeks'
            difficulty = 'beginner'
            
        elif 'javascript' in skill_lower or 'react' in skill_lower:
            resources = [
                {'type': 'course', 'title': 'React - The Complete Guide', 
                 'url': 'https://www.udemy.com/course/react-the-complete-guide/'},
                {'type': 'doc', 'title': 'React Official Documentation', 
                 'url': 'https://react.dev/'},
            ]
            estimated_time = '3-6 weeks'
            difficulty = 'beginner'
            
        elif 'sql' in skill_lower or 'database' in skill_lower:
            resources = [
                {'type': 'course', 'title': 'SQL for Data Science (Coursera)', 
                 'url': 'https://www.coursera.org/learn/sql-data-science'},
                {'type': 'doc', 'title': 'Mode Analytics SQL Tutorial', 
                 'url': 'https://mode.com/sql-tutorial/'},
            ]
            estimated_time = '1-2 weeks'
            difficulty = 'beginner'
            
        elif 'ml' in skill_lower or 'machine' in skill_lower or 'ai' in skill_lower:
            resources = [
                {'type': 'course', 'title': 'Machine Learning Course (Andrew Ng)', 
                 'url': 'https://www.coursera.org/learn/machine-learning'},
                {'type': 'doc', 'title': 'Fast.ai Practical Deep Learning', 
                 'url': 'https://www.fast.ai/'},
            ]
            estimated_time = '4-8 weeks'
            difficulty = 'advanced'
            
        elif 'docker' in skill_lower or 'kubernetes' in skill_lower:
            resources = [
                {'type': 'course', 'title': 'Docker Mastery (Udemy)', 
                 'url': 'https://www.udemy.com/course/docker-mastery/'},
                {'type': 'doc', 'title': 'Kubernetes Documentation', 
                 'url': 'https://kubernetes.io/docs/'},
            ]
            estimated_time = '2-3 weeks'
            difficulty = 'intermediate'
            
        elif 'cloud' in skill_lower or 'aws' in skill_lower or 'azure' in skill_lower or 'gcp' in skill_lower:
            resources = [
                {'type': 'course', 'title': 'AWS Certified Developer Associate', 
                 'url': 'https://aws.amazon.com/certification/certified-developer-associate/'},
                {'type': 'doc', 'title': 'Official AWS Documentation', 
                 'url': 'https://docs.aws.amazon.com/'},
            ]
            estimated_time = '3-4 weeks'
            difficulty = 'intermediate'
            
        else:
            # Generic recommendation
            resources = [
                {'type': 'course', 'title': f'{skill_name.capitalize()} Fundamentals', 
                 'url': 'https://www.pluralsight.com/'},
                {'type': 'doc', 'title': f'{skill_name.capitalize()} Official Documentation', 
                 'url': f'https://www.google.com/search?q={skill_name}+documentation'},
            ]
            estimated_time = '1-2 weeks'
            difficulty = 'beginner'
        
        recommendations.append({
            'skill_name': skill_name,
            'resources': resources,
            'estimated_time': estimated_time,
            'difficulty': difficulty
        })
    
    return recommendations


def generate_skill_heatmap(gap_analysis: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a skill heatmap visualization data."""
    items = []
    labels = []
    heatmap = []
    
    # Process matched skills
    for skill in gap_analysis.get('matched_skills', []):
        if isinstance(skill, str):
            skill_name = skill
            proficiency = 0.9  # High proficiency for matched skills
        else:
            skill_name = skill.get('skill', 'unknown')
            proficiency = skill.get('current_proficiency_score', 0.8)
        
        labels.append(skill_name)
        items.append({
            'skill': skill_name,
            'proficiency': proficiency,
            'gap': 0,
            'status': 'matched'
        })
        heatmap.append([round(proficiency, 2), 0])
    
    # Process missing skills
    for missing in gap_analysis.get('missing_skills', []):
        if isinstance(missing, dict):
            skill_name = missing.get('skill', 'unknown')
        else:
            skill_name = str(missing)
        
        labels.append(skill_name)
        
        # Map proficiency to numeric
        prof_map = {'beginner': 0.3, 'intermediate': 0.5, 'advanced': 0.7, 'expert': 0.9}
        proficiency = 0.1  # Not yet skilled
        target_num = 0.5  # Default target
        gap = target_num - proficiency
        
        items.append({
            'skill': skill_name,
            'proficiency': proficiency,
            'gap': round(gap, 2),
            'status': 'missing'
        })
        heatmap.append([round(proficiency, 2), round(gap, 2)])
    
    return {
        'items': items,
        'heatmap': heatmap,
        'labels': labels,
        'legend': {
            'proficiency': 'Current Proficiency',
            'gap': 'Gap to Target'
        }
    }