"""API package"""

from .health import router as health_router
from .resume import router as resume_router
from .profiles import router as profiles_router

__all__ = ["health_router", "resume_router", "profiles_router"]
