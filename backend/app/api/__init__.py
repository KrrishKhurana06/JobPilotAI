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
]