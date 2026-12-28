"""API package"""

from .health import router as health_router
from .resume import router as resume_router
from .profiles import router as profiles_router
from .jobs import router as jobs_router
from .applications import router as applications_router
from .preferences import router as preferences_router
from .stats import router as stats_router
from .automation_router import router as automation_router
from .career_profile_router import router as career_profile_router
from .skill_gap_router import router as skill_gap_router
from .recommendations_router import router as recommendations_router
from .command_center_router import router as command_center_router
from .interview_router import router as interview_router
from .job_alerts_router import router as job_alerts_router

# Auth router - import from auth module and create separate router
from ..auth import router as auth_router

# NEW: Mission 12 Personal Agent router
from .personal_agent_router import router as personal_agent_router

__all__ = [
    "health_router",
    "resume_router",
    "profiles_router",
    "jobs_router",
    "applications_router",
    "preferences_router",
    "stats_router",
    "automation_router",
    "career_profile_router",
    "skill_gap_router",
    "recommendations_router",
    "command_center_router",
    "interview_router",
    "job_alerts_router",
    "auth_router",
    "personal_agent_router",
]