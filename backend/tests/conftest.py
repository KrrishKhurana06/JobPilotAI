"""Pytest configuration for isolated test databases.

This conftest is imported by pytest BEFORE any test module, so setting the
DATABASE_URL environment variable here redirects every database the tests
create (including `backend.app.main`'s import-time `Base.metadata.create_all`)
to a temporary SQLite file. The real `storage/jobpilot.db` is never touched.

Application code is not modified: `backend.app.core.config.Settings` already
reads DATABASE_URL from the environment (pydantic-settings, case-insensitive).
"""

import os
import sys
import tempfile

# Ensure the project root is importable regardless of pytest invocation dir.
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# Redirect the app database to an isolated temp file before any app import.
_TEST_DB_DIR = tempfile.mkdtemp(prefix="jobpilot_test_")
os.environ["DATABASE_URL"] = (
    "sqlite:///" + os.path.join(_TEST_DB_DIR, "test_jobpilot.db")
)

import pytest
from sqlalchemy import text

from backend.app.database import Base, engine, SessionLocal
from backend.app.main import app  # noqa: F401 - creates tables on the test DB


@pytest.fixture(scope="session")
def isolated_engine():
    """Session-scoped engine bound to the isolated temporary SQLite database."""
    return engine


@pytest.fixture(scope="session", autouse=True)
def assert_all_extension_tables_exist():
    """Verify the fresh isolated test DB contains every expected table."""
    expected = [
        "user_profiles", "job_preferences", "master_resumes", "job_sources",
        "job_listings", "hr_contacts", "applications", "application_batches",
        "generated_resumes", "cover_letters", "email_messages", "follow_ups",
        "activity_logs", "job_source_configs", "job_content_hashes",
        "connector_configs", "resume_versions",
        # Mission 06 - Automation tables
        "automation_batches", "automation_tasks", "automation_queue",
        "application_automations", "email_integrations", "email_message_cache",
        "automation_logs", "form_templates",
    ]
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        existing = {row[0] for row in rows}
    missing = set(expected) - existing
    assert not missing, f"Isolated test DB missing tables: {missing}"


@pytest.fixture(autouse=True)
def isolated_database():
    """Yield with every test guaranteed to run against the isolated database.

    A sanity check aborts the test (rather than silently passing) if the
    database in use is the real development database.
    """
    db_url = str(engine.url)
    assert "jobpilot_test_" in db_url, (
        f"Test isolation failure: expected temp test database, got {db_url}"
    )
    yield


@pytest.fixture(autouse=True)
def clean_connector_registry():
    """Give every test a pristine connector registry.

    The registry auto-registers connectors at import time and caches
    instances on shared class-level dicts. Unit tests register mocks there;
    without this fixture, registry state leaks between tests and API
    discovery would run against leftover mocks. Snapshot and restore both
    dicts so auto-discovered registrations survive the test session.
    """
    from backend.app.services.connectors import ConnectorRegistry

    saved_registry = dict(ConnectorRegistry._registry)
    saved_instances = dict(ConnectorRegistry._instances)
    ConnectorRegistry._registry.clear()
    ConnectorRegistry._instances.clear()
    yield
    ConnectorRegistry._registry.clear()
    ConnectorRegistry._instances.clear()
    ConnectorRegistry._registry.update(saved_registry)
    ConnectorRegistry._instances.update(saved_instances)


@pytest.fixture()
def seeded_profile():
    """Create one UserProfile in the isolated database and clean it up after."""
    from backend.app.models.models import UserProfile
    import uuid

    profile = UserProfile(
        id=str(uuid.uuid4()),
        full_name="Seed Test User",
        email=f"seed-{uuid.uuid4().hex}@example.com",
        location="Test Location",
        skills=["python", "fastapi"],
    )

    session = SessionLocal()
    try:
        session.add(profile)
        session.commit()
        session.refresh(profile)
        profile_id = profile.id
    finally:
        session.close()

    yield profile

    session = SessionLocal()
    try:
        obj = session.get(UserProfile, profile_id)
        if obj is not None:
            session.delete(obj)
            session.commit()
    finally:
        session.close()


@pytest.fixture()
def seeded_preferences(seeded_profile):
    """Create JobPreferences for the seeded profile, cleaned up afterwards."""
    from backend.app.models.models import JobPreferences
    import uuid

    prefs = JobPreferences(
        id=str(uuid.uuid4()),
        user_profile_id=seeded_profile.id,
        target_roles=["Software Engineer"],
        desired_locations=["Remote"],
        job_types=["full-time"],
        remote_only=True,
    )
    session = SessionLocal()
    try:
        session.add(prefs)
        session.commit()
        prefs_id = prefs.id
    finally:
        session.close()

    yield prefs

    session = SessionLocal()
    try:
        obj = session.get(JobPreferences, prefs_id)
        if obj is not None:
            session.delete(obj)
            session.commit()
    finally:
        session.close()
