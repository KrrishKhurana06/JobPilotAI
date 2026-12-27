"""Database package - this file is kept for backward compatibility.

The actual database implementation is in the database/ package (database/__init__.py).
This file re-exports from the database package for backwards compatibility.
"""

from .database import Base, engine, get_db, SessionLocal, engine

__all__ = ["Base", "engine", "get_db", "SessionLocal"]