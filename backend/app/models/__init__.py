"""Database models package"""

from .models import (
    UserProfile,
    JobPreferences,
    MasterResume,
    JobSource,
    JobListing,
    Application,
    ApplicationBatch,
    GeneratedResume,
    CoverLetter,
    EmailMessage,
    FollowUp,
    ActivityLog,
    ResumeVersion,
)
# Import automation models for Mission 06
from .automation_models import (
    AutomationStatus,
    AutomationAction,
    ApplicationStatus,
    OAuthProvider,
    AutomationBatch,
    AutomationTask,
    AutomationQueue,
    ApplicationAutomation,
    EmailIntegration,
    EmailMessageCache,
    AutomationLog,
    FormTemplate,
)
# Import connectors models so they register with Base
from . import connectors

__all__ = [
    "UserProfile",
    "JobPreferences",
    "MasterResume",
    "JobSource",
    "JobListing",
    "Application",
    "ApplicationBatch",
    "GeneratedResume",
    "CoverLetter",
    "EmailMessage",
    "FollowUp",
    "ActivityLog",
    "ResumeVersion",
    # Automation models (Mission 06)
    "AutomationStatus",
    "AutomationAction",
    "ApplicationStatus",
    "OAuthProvider",
    "AutomationBatch",
    "AutomationTask",
    "AutomationQueue",
    "ApplicationAutomation",
    "EmailIntegration",
    "EmailMessageCache",
    "AutomationLog",
    "FormTemplate",
]
