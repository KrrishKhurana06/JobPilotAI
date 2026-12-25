#!/usr/bin/env python3
"""E2E verification script for Job Discovery flow.

Tests the complete flow:
1. Trigger live discovery from Remotive
2. Verify jobs are persisted
3. Search/filter jobs
4. Save a job
5. Match against profile
6. Verify saved list and stats

Uses a temp database copy - does NOT touch the real development DB.
"""

import os
import sys
import sqlite3
import tempfile
import uuid
from datetime import datetime, timezone

# Project root for imports
PROJECT_ROOT = os.getcwd()

# Use a unique db name for this run
DB_UUID = uuid.uuid4().hex
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(tempfile.gettempdir(), f'e2e_{DB_UUID}.db')}"

sys.path.insert(0, PROJECT_ROOT)

from backend.app.database import SessionLocal, engine, Base
from backend.app.main import app
from backend.app.models.models import JobListing, UserProfile, JobPreferences, Application
from fastapi.testclient import TestClient

def setup_db():
    """Create tables in a fresh temp database."""
    Base.metadata.create_all(bind=engine)
    print("✓ Fresh temp database created")

def cleanup_db():
    """Remove temp database file."""
    db_path = os.path.join(tempfile.gettempdir(), f'e2e_{DB_UUID}.db')
    if os.path.exists(db_path):
        os.remove(db_path)
    print("✓ Temp database cleaned up")

def test_profile_setup(client):
    """Create a test profile with preferences."""
    profile_data = {
        "full_name": "E2E Test User",
        "email": f"e2e-{uuid.uuid4().hex[:8]}@test.com",
        "location": "Remote",
        "skills": ["python", "fastapi", "react"],
    }
    resp = client.post("/profiles/", json=profile_data)
    assert resp.status_code == 201, f"Profile creation failed: {resp.text}"
    profile_id = resp.json()["id"]
    
    prefs_data = {
        "user_profile_id": profile_id,
        "target_roles": ["Backend Engineer"],
        "desired_locations": ["Remote"],
        "job_types": ["full-time"],
        "remote_only": True,
    }
    resp = client.post("/preferences/", json=prefs_data, params={"user_id": profile_id})
    assert resp.status_code == 201, f"Prefs creation failed: {resp.text}"
    
    print(f"✓ Profile {profile_id} with preferences created")
    return profile_id

def test_discovery(client):
    """Trigger live job discovery."""
    resp = client.post("/api/v1/jobs/discover", params={"source": "remotive", "limit": 10})
    assert resp.status_code == 200, f"Discovery failed: {resp.text}"
    data = resp.json()
    print(f"✓ Discovery: {data['total_jobs_fetched']} fetched, {data['total_jobs_added']} added, {data['total_duplicates_skipped']} duplicates")
    return data

def test_search_and_filters(client):
    """Test job search and filtering."""
    # List all jobs
    resp = client.get("/api/v1/jobs", params={"include_total": True, "limit": 50})
    assert resp.status_code == 200
    data = resp.json()
    total = data.get("total", 0)
    jobs = data.get("jobs", [])
    print(f"✓ Jobs searchable: {total} total, {len(jobs)} on first page")
    assert total > 0, "No jobs found after discovery"
    
    # Test facets
    resp = client.get("/api/v1/jobs/facets")
    assert resp.status_code == 200
    facets = resp.json()
    print(f"✓ Facets available: {len(facets.get('sources', []))} sources, {len(facets.get('countries', []))} countries")
    
    return jobs

def test_save_job(client, job_id):
    """Test saving a job."""
    resp = client.post(f"/api/v1/jobs/{job_id}/save")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "saved"
    assert not data["already_saved"]
    print(f"✓ Job {job_id[:8]} saved successfully")

def test_saved_list(client):
    """Test retrieving saved jobs."""
    resp = client.get("/api/v1/jobs/saved/list")
    assert resp.status_code == 200
    saved = resp.json()
    print(f"✓ Saved jobs list: {len(saved)} jobs")
    for job in saved:
        assert "has_application" in job
        if job["has_application"]:
            print(f"  - {job['title'][:40]}... has application: {job['application_status']}")
    return saved

def test_match_jobs(client, profile_id):
    """Test job matching against profile."""
    resp = client.post("/api/v1/jobs/match", params={
        "profile_id": profile_id,
        "min_score": 0,
        "persist": True
    })
    assert resp.status_code == 200
    data = resp.json()
    print(f"✓ Match jobs: {data['evaluated']} evaluated, {data['returned']} matches >=0 score")
    return data

def test_stats(client):
    """Test stats endpoint."""
    resp = client.get("/api/v1/jobs/stats")
    assert resp.status_code == 200, f"Stats failed: {resp.text}"
    stats = resp.json()
    print(f"✓ Stats: {stats['total_jobs']} total, {stats['saved_jobs']} saved, {stats['matched_jobs']} matched, {stats['source_count']} sources")
    return stats

def test_real_db_unchanged():
    """Verify the real development DB was never touched."""
    db_path = "E:/Development/JobPilotAI/storage/jobpilot.db"
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        counts = {}
        for t in tables:
            if not t.startswith('sqlite_'):
                cnt = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                if cnt > 0:
                    counts[t] = cnt
        conn.close()
        print(f"✓ Real DB unchanged: {counts}")
        assert counts.get('user_profiles', 0) == 79, f"Unexpected profile count: {counts.get('user_profiles', 0)}"
        assert counts.get('job_listings', 0) == 0, f"Unexpected jobs in real DB: {counts.get('job_listings', 0)}"

def main():
    print("=" * 60)
    print("JobPilot AI - E2E Verification Script")
    print("=" * 60)
    
    setup_db()
    client = TestClient(app)
    
    try:
        # 1. Profile setup
        profile_id = test_profile_setup(client)
        
        # 2. Live discovery
        discovery_result = test_discovery(client)
        assert discovery_result['total_jobs_added'] > 0, "No jobs were added during discovery"
        
        # 3. Search and filters
        jobs = test_search_and_filters(client)
        
        # 4. Save a job
        if jobs:
            test_save_job(client, jobs[0]["id"])
        
        # 5. Saved list
        saved = test_saved_list(client)
        assert len(saved) > 0, "Saved jobs list is empty after save"
        
        # 6. Match jobs
        match_result = test_match_jobs(client, profile_id)
        
        # 7. Stats
        stats = test_stats(client)
        
        print("=" * 60)
        print("✅ ALL E2E CHECKS PASSED")
        print("=" * 60)
        
    finally:
        cleanup_db()
    
    # Test real DB at end (without temp DB in scope)
    test_real_db_unchanged()

if __name__ == "__main__":
    main()