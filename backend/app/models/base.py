"""SQLAlchemy Base for models"""

# Re-export Base from the database package
from ..database import Base

__all__ = ["Base"]