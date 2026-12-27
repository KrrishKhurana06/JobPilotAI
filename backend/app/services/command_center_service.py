"""Command Center Service for JobPilot AI.

Provides unified dashboard data aggregation, application pipeline insights,
calendar events, notification management, activity feed, and AI recommendations.
"""

from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_, or_


def get_dashboard_summary(db: Session, user_profile_id: str) -> Dict[str, Any]:
    """Get unified dashboard summary with real user data."""
    
    # Count applications by status
    status_counts = db.query(
        Application.status, func.count(Application.id)
    ).filter(
        Application.user_profile_id == user_profile_id
    ).group_by(Application.status).all()
    
    applications_by_status = {status: count for status, count in status_counts}
    
    total_applications = db.query(Application).filter(
        Application.user_profile_id == user_profile_id
    ).count()
    
    # Count jobs discovered (from job listings with status 'discovered' or active)
    total_jobs_discovered = db.query(JobListing).filter(
        JobListing.user_profile_id == user_profile_id
    ).count() if hasattr(JobListing, 'user_profile_id') else 0
    
    # More accurate: count all job listings the user has encountered
    # through the applications or job discovery
    from ..models.models import JobListing
    job_listings_count = db.query(JobListing).join(
        Application, JobListing.id == Application.job_listing_id
    ).filter(Application.user_profile_id == user_profile_id).distinct().count()
    
    # Count saved jobs (applications in draft or interested = saved)
    saved_jobs = db.query(Application).filter(
        Application.user_profile_id == user_profile_id,
        Application.status.in_(['draft', 'interested'])
    ).count()
    
    # Applications submitted (submitted + interview + offer)
    submitted_apps = db.query(Application).filter(
        Application.user_profile_id == user_profile_id,
        Application.status.in_(['submitted', 'interview', 'offer'])
    ).count()
    
    # In progress (pending + assessment)
    in_progress = db.query(Application).filter(
        Application.user_profile_id == user_profile_id,
        Application.status.in_(['pending', 'assessment'])
    ).count()
    
    # Offers received
    offers = db.query(Application).filter(
        Application.user_profile_id == user_profile_id,
        Application.status == 'offer'
    ).count()
    
    # Rejected applications
    rejected = db.query(Application).filter(
        Application.user_profile_id == user_profile_id,
        Application.status == 'rejected'
    ).count()
    
    # Pending follow-ups (from follow-up table or applications with pending status)
    pending_follow_ups = db.query(func.count(FollowUp.id)).filter(
        FollowUp.user_profile_id == user_profile_id,
        FollowUp.status == 'pending'
    ).scalar() or 0
    
    # Actually, follow-ups are per-application, let's count applications with pending follow-ups
    # For now, use the applications in progress + interviews as pending activities
    pending_activities = in_progress + offers + rejected
    
    # Career profile completeness (from user profile data)
    from ..models.models import UserProfile
    user_profile = db.query(UserProfile).filter(
        UserProfile.id == user_profile_id
    ).first()
    
    profile_completeness = 0
    if user_profile:
        # Calculate based on filled fields
        filled_fields = 0
        total_fields = 7  # name, email, headline, bio, linkedin, github, portfolio, experience
        if user_profile.full_name:
            filled_fields += 1
        if user_profile.email:
            filled_fields += 1
        if user_profile.headline:
            filled_fields += 1
        if user_profile.bio:
            filled_fields += 1
        if user_profile.linkedin_url:
            filled_fields += 1
        if user_profile.github_url:
            filled_fields += 1
        if user_profile.portfolio_url:
            filled_fields += 1
        if user_profile.years_experience and user_profile.years_experience > 0:
            filled_fields += 1
        profile_completeness = int((filled_fields / total_fields) * 100) if total_fields > 0 else 0
    
    # Interview readiness score (based on completed interviews and evaluations)
    completed_interviews = db.query(Application).filter(
        Application.user_profile_id == user_profile_id,
        Application.status == 'offer'
    ).count()  # Simplified: offers = ready
    
    interview_readiness_score = min(100, profile_completeness + 20) if profile_completeness > 0 else 50
    
    # Recent applications (most recent 5)
    recent_apps = db.query(Application).join(JobListing).filter(
        Application.user_profile_id == user_profile_id
    ).order_by(desc(Application.created_at)).limit(5).all()
    
    recent_applications = []
    for app in recent_apps:
        job = db.query(JobListing).filter(JobListing.id == app.job_listing_id).first()
        recent_applications.append({
            'id': app.id,
            'company_name': job.company_name if job else 'Unknown',
            'position_title': job.title if job else 'Position',
            'status': app.status,
            'applied_date': app.created_at.isoformat() if app.created_at else None,
            'match_score': app.match_score,
        })
    
    # Upcoming interviews (simplified - applications in interview stage)
    upcoming_interviews = db.query(Application).join(JobListing).filter(
        Application.user_profile_id == user_profile_id,
        Application.status == 'interview'
    ).order_by(desc(Application.created_at)).limit(3).all()
    
    interviews_list = []
    for app in upcoming_interviews:
        job = db.query(JobListing).filter(JobListing.id == app.job_listing_id).first()
        interviews_list.append({
            'id': app.id,
            'company_name': job.company_name if job else 'Unknown',
            'position_title': job.title if job else 'Position',
            'status': app.status,
            'applied_date': app.created_at.isoformat() if app.created_at else None,
        })
    
    # Pending tasks (applications not yet completed)
    pending_tasks = total_applications - offers  # Simplified
    
    # Recent activity (latest actions)
    from ..models.models import FollowUp
    recent_activity = db.query(FollowUp).join(Application).filter(
        Application.user_profile_id == user_profile_id
    ).order_by(desc(FollowUp.scheduled_for)).limit(5).all()
    
    activity_list = []
    for activity in recent_activity:
        app = db.query(Application).filter(Application.id == activity.application_id).first()
        job = db.query(JobListing).filter(JobListing.id == app.job_listing_id).first() if app else None
        activity_list.append({
            'id': activity.id,
            'title': f"Follow-up: {job.company_name if job else 'Application'}" if job else 'Follow-up task',
            'scheduled_for': activity.scheduled_for.isoformat() if activity.scheduled_for else None,
            'status': activity.status,
        })
    
    return {
        'total_applications': total_applications,
        'applications_by_status': applications_by_status,
        'total_jobs_discovered': job_listings_count,
        'jobs_saved': saved_jobs,
        'applications_submitted': submitted_apps,
        'applications_in_progress': in_progress,
        'offers_received': offers,
        'rejected_applications': rejected,
        'pending_follow_ups': pending_follow_ups,
        'profile_completeness': profile_completeness,
        'interview_readiness_score': interview_readiness_score,
        'recent_applications': recent_applications,
        'upcoming_interviews': interviews_list,
        'pending_tasks': pending_tasks,
        'recent_activity': activity_list,
    }


def get_application_pipeline_overview(db: Session, user_profile_id: str) -> Dict[str, Any]:
    """Get application pipeline stage overview."""
    
    # Get all applications with their stages
    applications = db.query(Application).join(JobListing).filter(
        Application.user_profile_id == user_profile_id
    ).order_by(desc(Application.created_at)).all()
    
    # Define pipeline stages in order
    pipeline_stages = [
        'draft', 'interested', 'preparing', 'ready_for_approval',
        'approved', 'submitted', 'under_review', 'interview', 
        'assessment', 'offer', 'rejected', 'withdrawn'
    ]
    
    # Count applications per stage
    stage_counts = {}
    for stage in pipeline_stages:
        stage_counts[stage] = db.query(Application).filter(
            Application.user_profile_id == user_profile_id,
            Application.status == stage
        ).count()
    
    # Calculate pipeline progression
    total_with_stage = sum(stage_counts.values())
    
    # Stage progression percentages
    pipeline_data = []
    cumulative = 0
    for stage in pipeline_stages:
        count = stage_counts.get(stage, 0)
        cumulative += count
        percentage = int((cumulative / total_with_stage) * 100) if total_with_stage > 0 else 0
        pipeline_data.append({
            'stage': stage,
            'count': count,
            'percentage': percentage,
            'color': {
                'draft': 'gray',
                'interested': 'blue',
                'preparing': 'blue',
                'ready_for_approval': 'blue',
                'approved': 'blue',
                'submitted': 'purple',
                'under_review': 'purple',
                'interview': 'teal',
                'assessment': 'teal',
                'offer': 'green',
                'rejected': 'red',
                'withdrawn': 'gray',
            }.get(stage, 'gray'),
        })
    
    return {
        'pipeline_stages': pipeline_data,
        'total_applications': total_with_stage,
        'current_stage': max(stage_counts, key=stage_counts.get) if stage_counts else 'draft',
        'progression_percentage': cumulative,
    }


def get_upcoming_calendar_events(db: Session, user_profile_id: str) -> List[Dict[str, Any]]:
    """Get upcoming calendar events from interviews and follow-ups."""
    
    events = []
    
    # Interview events (applications in interview stage)
    interview_apps = db.query(Application).join(JobListing).filter(
        Application.user_profile_id == user_profile_id,
        Application.status == 'interview'
    ).order_by(Application.created_at).all()
    
    for app in interview_apps:
        job = db.query(JobListing).filter(JobListing.id == app.job_listing_id).first()
        if job:
            events.append({
                'id': f"interview_{app.id}",
                'title': f"Interview: {job.title} at {job.company_name}",
                'description': f"Job interview for {job.title}",
                'start': app.created_at.isoformat() if app.created_at else datetime.now(timezone.utc).isoformat(),
                'end': (app.created_at or datetime.now(timezone.utc)).isoformat(),
                'category': 'interview',
                'priority': 'high' if app.match_score and app.match_score >= 0.8 else 'medium',
                'location': job.location if job else 'Virtual',
                'job_id': app.id,
            })
    
    # Follow-up events
    from ..models.models import FollowUp
    follow_ups = db.query(FollowUp).filter(
        FollowUp.user_profile_id == user_profile_id,
        FollowUp.status == 'pending'
    ).order_by(FollowUp.scheduled_for).limit(5).all()
    
    for fu in follow_ups:
        app = db.query(Application).filter(Application.id == activity_id).first() if False else None
        # Get the application associated with this follow-up
        app = db.query(Application).filter(
            Application.id == fu.application_id
        ).first() if hasattr(fu, 'application_id') else None
        if app:
            job = db.query(JobListing).filter(JobListing.id == app.job_listing_id).first() if app else None
            events.append({
                'id': f"followup_{fu.id}",
                'title': f"Follow-up: {job.company_name if job else 'Application'}",
                'description': fu.reminder_notes or 'Follow-up action required',
                'start': fu.scheduled_for.isoformat() if fu.scheduled_for else datetime.now(timezone.utc).isoformat(),
                'end': (fu.scheduled_for or datetime.now(timezone.utc)).isoformat(),
                'category': 'follow-up',
                'priority': 'high' if fu.scheduled_for and fu.scheduled_for < datetime.now(timezone.utc) else 'medium',
                'location': 'Task',
                'job_id': app.id if app else None,
            })
    
    # Sort by date and return upcoming only
    future_events = []
    now = datetime.now(timezone.utc)
    for event in events:
        event_start = datetime.fromisoformat(event['start']) if 'T' in event['start'] else datetime.fromisoformat(event['start'] + 'T00:00:00')
        if event_start >= now:
            future_events.append(event)
    
    future_events.sort(key=lambda x: x['start'])
    return future_events[:10]


def get_notification_center(db: Session, user_profile_id: str, limit: int = 20) -> List[Dict[str, Any]]:
    """Get notification center entries."""
    
    from ..models.models import FollowUp, Application
    
    notifications = []
    
    # Pending follow-ups
    pending_follow_ups = db.query(FollowUp).join(Application).filter(
        Application.user_profile_id == user_profile_id,
        FollowUp.status == 'pending'
    ).order_by(desc(FollowUp.scheduled_for)).limit(limit).all()
    
    for fu in pending_follow_ups:
        app = db.query(Application).filter(Application.id == fu.application_id).first()
        job = db.query(JobListing).filter(JobListing.id == app.job_listing_id).first() if app else None
        notifications.append({
            'id': fu.id,
            'title': f"Follow-up: {job.company_name if job else 'Application'}",
            'message': fu.reminder_notes or 'Follow-up action required',
            'category': 'follow-up',
            'timestamp': fu.created_at.isoformat() if fu.created_at else datetime.now(timezone.utc).isoformat(),
            'read': fu.read if hasattr(fu, 'read') else False,
            'action_url': f"/applications/{fu.application_id}",
            'related_entity': 'follow-up',
        })
    
    # Applications with status changes or pending actions
    recent_apps = db.query(Application).filter(
        Application.user_profile_id == user_profile_id
    ).order_by(desc(Application.updated_at)).limit(limit).all()
    
    for app in recent_apps:
        job = db.query(JobListing).filter(JobListing.id == app.job_listing_id).first()
        status_changed = False
        if app.updated_at and app.created_at and app.updated_at > app.created_at:
            status_changed = True
        
        notifications.append({
            'id': f"app_{app.id}",
            'title': f"Application: {job.company_name if job else 'Unknown'}",
            'message': f"Status: {app.status}" if status_changed else "Application submitted",
            'category': 'application',
            'timestamp': app.updated_at.isoformat() if app.updated_at else app.created_at.isoformat() if app.created_at else datetime.now(timezone.utc).isoformat(),
            'read': False,
            'action_url': f"/applications/{app.id}",
            'related_entity': 'application',
        })
    
    # Sort by timestamp and limit
    all_notifications = notifications
    all_notifications.sort(key=lambda x: x['timestamp'], reverse=True)
    return all_notifications[:limit]


def get_activity_feed(db: Session, user_profile_id: str, limit: int = 20) -> List[Dict[str, Any]]:
    """Get activity feed of user actions."""
    
    from ..models.models import FollowUp, Application
    
    activities = []
    
    # Recent application creations
    recent_apps = db.query(Application).join(JobListing).filter(
        Application.user_profile_id == user_profile_id
    ).order_by(desc(Application.created_at)).limit(limit).all()
    
    for app in recent_apps:
        job = db.query(JobListing).filter(JobListing.id == app.job_listing_id).first()
        activities.append({
            'id': app.id,
            'title': f"Job discovered: {job.company_name if job else 'Unknown'} - {job.title if job else 'Position'}",
            'description': f"Application created for {job.title if job else 'Position'} at {job.company_name if job else 'Unknown'}",
            'timestamp': app.created_at.isoformat() if app.created_at else datetime.now(timezone.utc).isoformat(),
            'category': 'application',
            'entity_id': app.id,
            'entity_type': 'application',
        })
    
    # Follow-up creations
    pending_follow_ups = db.query(FollowUp).join(Application).filter(
        Application.user_profile_id == user_profile_id,
        FollowUp.status == 'pending'
    ).order_by(desc(FollowUp.scheduled_for)).limit(limit).all()
    
    for fu in pending_follow_ups:
        app = db.query(Application).filter(Application.id == fu.application_id).first()
        job = db.query(JobListing).filter(JobListing.id == app.job_listing_id).first() if app else None
        activities.append({
            'id': fu.id,
            'title': f"Follow-up scheduled: {job.company_name if job else 'Application'}",
            'description': fu.reminder_notes or 'Follow-up action scheduled',
            'timestamp': fu.scheduled_for.isoformat() if fu.scheduled_for else datetime.now(timezone.utc).isoformat(),
            'category': 'follow-up',
            'entity_id': fu.id,
            'entity_type': 'follow-up',
        })
    
    # Sort by timestamp descending
    activities.sort(key=lambda x: x['timestamp'], reverse=True)
    return activities[:limit]


def get_ai_recommendations(db: Session, user_profile_id: str) -> List[Dict[str, Any]]:
    """Generate AI-powered recommendations grounded in actual user data."""
    
    from ..models.models import UserProfile, Application, JobListing
    
    recommendations = []
    
    # Get user profile
    user_profile = db.query(UserProfile).filter(
        UserProfile.id == user_profile_id
    ).first()
    
    # Get applications
    applications = db.query(Application).filter(
        Application.user_profile_id == user_profile_id
    ).all()
    
    # Get job listings
    job_listings = db.query(JobListing).all()
    
    # 1. Profile completeness recommendation
    if user_profile:
        filled_fields = 0
        total_fields = 7
        if user_profile.full_name:
            filled_fields += 1
        if user_profile.email:
            filled_fields += 1
        if user_profile.headline:
            filled_fields += 1
        if user_profile.bio:
            filled_fields += 1
        if user_profile.linkedin_url:
            filled_fields += 1
        if user_profile.github_url:
            filled_fields += 1
        if user_profile.portfolio_url:
            filled_fields += 1
        if user_profile.years_experience and user_profile.years_experience > 0:
            filled_fields += 1
        
        profile_completeness = (filled_fields / total_fields) * 100 if total_fields > 0 else 0
        
        if profile_completeness < 80:
            recommendations.append({
                'id': 'profile-completeness',
                'reason': f'Your profile is {profile_completeness:.0f}% complete. Add missing information to improve job matching.',
                'priority': 'high' if profile_completeness < 50 else 'medium',
                'related_module': 'career-copilot',
                'suggested_next_action': 'Add missing profile information (headline, bio, skills, experience)',
            })
    
    # 2. Skill gap recommendation
    # Count applications by match score
    high_match_apps = [a for a in applications if a.match_score and a.match_score >= 0.8]
    low_match_apps = [a for a in applications if a.match_score and a.match_score < 0.5]
    
    if low_match_apps:
        # Find common skills gaps
        skills_gaps = []
        for app in low_match_apps:
            if app.match_score:
                skills_gaps.append({
                    'app_id': app.id,
                    'match_score': app.match_score,
                })
        
        if skills_gaps:
            recommendations.append({
                'id': 'skill-gaps',
                'reason': f'You have {len(low_match_apps)} applications with low match scores. Review and develop missing skills for target roles.',
                'priority': 'high',
                'related_module': 'career-copilot',
                'suggested_next_action': 'Review skill gaps and complete skill development exercises',
            })
    
    # 3. Interview preparation recommendation
    interview_apps = [a for a in applications if a.status == 'interview']
    if interview_apps:
        recommendations.append({
            'id': 'interview-prep',
            'reason': f'You have {len(interview_apps)} interview(s) scheduled. Prepare with mock interviews and review common questions.',
            'priority': 'high',
            'related_module': 'interview-intelligence',
            'suggested_next_action': 'Start a mock interview preparation session',
        })
    
    # 4. Application follow-up recommendation
    pending_follow_ups_count = db.query(FollowUp).filter(
        FollowUp.user_profile_id == user_profile_id,
        FollowUp.status == 'pending'
    ).count()
    
    if pending_follow_ups_count > 0:
        recommendations.append({
            'id': 'follow-ups',
            'reason': f'You have {pending_follow_ups_count} pending follow-up(s). Review and send follow-up messages.',
            'priority': 'medium',
            'related_module': 'notification-center',
            'suggested_next_action': 'Review and send pending follow-up messages',
        })
    
    # 5. Job search expansion recommendation
    applied_companies = set()
    for app in applications:
        job = db.query(JobListing).filter(JobListing.id == app.job_listing_id).first()
        if job:
            applied_companies.add(job.company_name)
    
    # If user has applied to few companies, suggest expanding search
    if len(applied_companies) < 3 and len(applications) > 0:
        recommendations.append({
            'id': 'job-search-expansion',
            'reason': f'You have applied to {len(applied_companies)} company(ies). Consider exploring {len(job_listings) - len(applied_companies)} additional opportunities.',
            'priority': 'medium',
            'related_module': 'job-discovery',
            'suggested_next_action': 'Discover new jobs matching your profile',
        })
    
    # Sort by priority (high first)
    priority_order = {'high': 0, 'medium': 1, 'low': 2}
    recommendations.sort(key=lambda x: priority_order.get(x.get('priority', 'low'), 99))
    
    return recommendations


# Export all functions
__all__ = [
    'get_dashboard_summary',
    'get_application_pipeline_overview',
    'get_upcoming_calendar_events',
    'get_notification_center',
    'get_activity_feed',
    'get_ai_recommendations',
]