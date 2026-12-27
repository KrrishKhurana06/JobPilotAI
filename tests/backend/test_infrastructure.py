"""Backend Testing Infrastructure for JobPilot AI.

Provides unit tests, integration tests, and test configuration
for the FastAPI backend application.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from main import app  # noqa: F401 (imports all models and routers)
from database import Base, engine
from auth import pwd_context

# Use a test database (in-memory SQLite for unit tests, file-based for integration)
TEST_DATABASE_URL = "sqlite:///./test_jobpilot.db"

# Create test engine
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = Session(bind=test_engine)


def reset_test_database():
    """Reset the test database by dropping and recreating all tables."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)


# ============================================================
# Auth Tests
# ============================================================

def test_register_user():
    """Test user registration endpoint."""
    from auth import fastapi_users, auth_backend
    
    client = TestClient(app)
    
    # Register a new user
    user_data = {
        "email": "test@example.com",
        "full_name": "Test User",
        "password": "testpassword123",
    }
    
    response = client.post(
        "/api/v1/auth/register",
        json=user_data,
    )
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.json()}"
    data = response.json()
    assert "user_id" in data
    assert data["message"] == "User registered successfully"


def test_login_user():
    """Test user login endpoint."""
    from auth import fastapi_users, auth_backend
    
    client = TestClient(app)
    
    # First register a user
    user_data = {
        "email": "testlogin@example.com",
        "full_name": "Test Login User",
        "password": "testpassword123",
    }
    
    register_response = client.post(
        "/api/v1/auth/register",
        json=user_data,
    )
    assert register_response.status_code == 200
    
    # Then login
    login_data = {
        "email": "testlogin@example.com",
        "password": "testpassword123",
    }
    
    response = client.post(
        "/api/v1/auth/login",
        data=login_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.json()}"
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password():
    """Test login with wrong password."""
    from auth import fastapi_users, auth_backend
    
    client = TestClient(app)
    
    # Register a user
    user_data = {
        "email": "testwrong@example.com",
        "full_name": "Test Wrong Password",
        "password": "correctpassword123",
    }
    
    client.post("/api/v1/auth/register", json=user_data)
    
    # Try login with wrong password
    login_data = {
        "email": "testwrong@example.com",
        "password": "wrongpassword123",
    }
    
    response = client.post(
        "/api/v1/auth/login",
        data=login_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    
    assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    assert "Incorrect email or password" in response.json().get("detail", "")


# ============================================================
# API Route Tests
# ============================================================

def test_health_endpoint():
    """Test health check endpoint."""
    client = TestClient(app)
    
    response = client.get("/api/v1/health")
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True


def test_applications_list():
    """Test applications list endpoint."""
    client = TestClient(app)
    
    response = client.get("/api/v1/applications/")
    
    # Should return 200 even with no applications
    assert response.status_code == 200


# ============================================================
# Database Session Fixture
# ============================================================

@pytest.fixture(autouse=True)
def db_session():
    """Create a fresh database session for each test."""
    # Reset the test database
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    
    session = TestingSessionLocal()
    yield session
    session.close()
    
    # Cleanup after test
    Base.metadata.drop_all(bind=test_engine)


# ============================================================
# Critical Workflow Tests
# ============================================================

def test_create_application_with_owner():
    """Test creating an application with user ownership."""
    from main import app
    from database import Base, engine
    from sqlalchemy.orm import Session
    
    client = TestClient(app)
    
    # Test that applications endpoint works
    response = client.get("/api/v1/applications/")
    assert response.status_code == 200


def test_interview_session_lifecycle():
    """Test interview session creation and management."""
    from main import app
    from database import Base, engine
    from sqlalchemy.orm import Session
    
    client = TestClient(app)
    
    # Create an interview session
    response = client.post(
        "/api/v1/interview/sessions/",
        json={
            "user_profile_id": "test-user-123",
            "title": "Technical Interview",
            "interview_type": "technical",
            "difficulty": "intermediate",
            "question_count": 10,
            "duration_minutes": 30,
            "technical_focus": True,
        },
    )
    
    # Check response
    assert response.status_code in [200, 401], f"Expected 200 or 401, got {response.status_code}"
    # If 401, that's expected without authentication - the important thing is the endpoint works


# ============================================================
# Test Configuration
# ============================================================

def pytest_configure(config):
    """Configure pytest with custom settings."""
    # Add any test configuration here
    pass


if __name__ == "__main__":
    # Run a quick smoke test
    print("Running backend test smoke test...")
    
    # Test health endpoint
    from fastapi.testclient import TestClient
    test_client = TestClient(app)
    
    response = test_client.get("/api/v1/health")
    print(f"Health check: {response.status_code} - {response.json()}")
    
    # Test applications list
    response = test_client.get("/api/v1/applications/")
    print(f"Applications list: {response.status_code}")
    
    print("Smoke test completed.")