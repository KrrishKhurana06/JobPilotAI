#!/usr/bin/env python3
"""Backend verification - Milestone 1 Final Audit"""

import sys
import os
import sqlite3

sys.path.insert(0, os.getcwd())

print("=" * 60)
print("JOBPILOT AI - MILESTONE 1 FINAL VERIFICATION")
print("=" * 60)

# Track results
results = {"passed": 0, "failed": 0, "tests": []}

def test(name):
    def decorator(func):
        def wrapper():
            try:
                func()
                results["passed"] += 1
                results["tests"].append((name, "PASS", None))
                print(f"âœ“ {name}")
                return True
            except Exception as e:
                results["failed"] += 1
                results["tests"].append((name, "FAIL", str(e)))
                print(f"âœ— {name}: {e}")
                return False
        return wrapper
    return decorator

# Test 1: Database tables
@test("Database tables exist")
def test_database_tables():
    from backend.app.database import engine
    from sqlalchemy import text
    expected = [
        'activity_logs', 'application_batches', 'applications',
        'cover_letters', 'email_messages', 'follow_ups',
        'generated_resumes', 'hr_contacts', 'job_listings',
        'job_sources', 'master_resumes', 'user_profiles', 'job_preferences'
    ]
    with engine.connect() as conn:
        result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        existing = [row[0] for row in result.fetchall()]
    missing = set(expected) - set(existing)
    assert len(missing) == 0, f"Missing: {missing}"

# Test 2: Backend imports
@test("Backend module imports")
def test_backend_imports():
    from backend.app.main import app
    from backend.app.core.config import settings
    from backend.app.database import Base, engine
    from backend.app.models import UserProfile, JobListing, Application
    print("    (all core modules import successfully)")

# Test 3: App configuration
@test("App configuration loaded")
def test_config():
    from backend.app.core.config import settings
    assert settings.APP_NAME == "JobPilot AI"
    assert settings.API_V1_STR == "/api/v1"
    assert "sqlite" in settings.DATABASE_URL

# Test 4: Routes exist
@test("API routes registered")
def test_routes():
    from backend.app.main import app
    routes = [r.path for r in app.routes if hasattr(r, 'path')]
    assert "/" in routes
    assert "/docs" in routes
    # Check health endpoint exists in health_router
    from backend.app.api.health import router
    for r in router.routes:
        if hasattr(r, 'path') and r.path == '':
            return
    assert False, "Health router not found"

# Test 5: Models work correctly
@test("SQLAlchemy models")
def test_models():
    from backend.app.models.models import UserProfile
    # Check model has correct attributes
    assert hasattr(UserProfile, '__tablename__')
    assert UserProfile.__tablename__ == 'user_profiles'

# Test 6: Schemas validate
@test("Pydantic schemas")
def test_schemas():
    from backend.app.schemas import UserProfileBase
    from backend.app.schemas import HealthCheck

    # Test creating a schema instance
    profile = UserProfileBase(full_name="Test User", email="test@example.com")
    assert profile.full_name == "Test User"

# Test 7: Resume service structure
@test("Resume service structure")
def test_resume_service():
    from backend.app.services.resume_service import ResumeService, ResumeExtractionResult

    service = ResumeService()

    # Test that service has correct methods
    assert hasattr(service, 'extract_text')
    assert hasattr(service, 'save_uploaded_file')
    assert hasattr(service, 'get_metadata')

    # Verify pypdf and python-docx are installed
    from pypdf import PdfReader
    from docx import Document
    print("    (pypdf and python-docx libraries available)")

# Test 8: Unsupported file type handling
@test("Resume service rejects unsupported files")
def test_resume_unsupported():
    from backend.app.services.resume_service import ResumeService
    from pathlib import Path
    import tempfile

    service = ResumeService()

    # Test that txt files are rejected (correct behavior)
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write('Test resume content')
        temp_path = f.name

    result = service.extract_text(Path(temp_path))
    os.unlink(temp_path)

    # This SHOULD fail for txt - that's correct behavior
    assert result.success == False, "TXT should not be supported"
    assert "Unsupported" in result.error

# Test 8: AI engine components
@test("AI engine components")
def test_ai_engine():
    from ai_engine import OllamaProvider, SentenceTransformersEmbedding, LLMService

    # Test provider creation (without requiring service to be running)
    ollama = OllamaProvider(base_url="http://localhost:11434")
    assert ollama.provider_name == "ollama"

    embedder = SentenceTransformersEmbedding(model_name="all-MiniLM-L6-v2")
    assert embedder.provider_name == "sentence_transformers"

    service = LLMService()
    service.register_llm("ollama", ollama)
    service.register_embedding("test", embedder)

# Test 9: Database connection
@test("Database connection")
def test_db_connection():
    from backend.app.database import engine
    from sqlalchemy import text
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        assert result.scalar() == 1

# Test 10: Alembic migration
@test("Alembic migration configured")
def test_alembic():
    import os
    assert os.path.exists("alembic.ini")
    assert os.path.exists("alembic/env.py")
    assert os.path.exists("alembic/versions")

    # Check there's at least one migration
    versions = os.listdir("alembic/versions")
    assert len(versions) > 0

# Run all tests
print("\nRunning verification tests...")
print("-" * 40)
test_database_tables()
test_backend_imports()
test_config()
test_routes()
test_models()
test_schemas()
test_resume_service()
test_ai_engine()
test_db_connection()
test_alembic()

# Summary
print("\n" + "=" * 60)
print("VERIFICATION SUMMARY")
print("=" * 60)
passed = sum(1 for _, status, _ in results["tests"] if status == "PASS")
failed = sum(1 for _, status, _ in results["tests"] if status == "FAIL")

print(f"\nTotal: {passed} passed, {failed} failed")
completion = (passed / (passed + failed)) * 100 if (passed + failed) > 0 else 0
print(f"Milestone 1 Completion: {completion:.0f}%")

if failed > 0:
    print("\nFailed tests:")
    for name, status, error in results["tests"]:
        if status == "FAIL":
            print(f"  - {name}: {error}")

sys.exit(0 if failed == 0 else 1)
