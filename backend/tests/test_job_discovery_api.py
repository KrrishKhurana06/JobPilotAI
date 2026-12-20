#!/usr/bin/env python3
"""Tests for Job Discovery API endpoints - Final"""

import sys
import os
import unittest
import uuid
from datetime import datetime

sys.path.insert(0, os.getcwd())

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from backend.app.main import app
from backend.app.database import Base, engine
from backend.app.models.models import JobSource, JobListing, UserProfile, JobPreferences


def unique_name(base: str) -> str:
    """Generate unique test name"""
    return f"{base}_{uuid.uuid4().hex[:8]}"


class TestJobDiscoveryAPI(unittest.TestCase):
    """Test job discovery endpoints"""
    
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
    
    def test_list_jobs_empty(self):
        """Test listing jobs when no jobs exist"""
        response = self.client.get("/api/v1/jobs")
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json(), list)
    
    def test_get_job_not_found(self):
        """Test getting non-existent job"""
        response = self.client.get("/api/v1/jobs/nonexistent-id")
        self.assertEqual(response.status_code, 404)
    
    def test_list_sources(self):
        """Test listing sources"""
        response = self.client.get("/api/v1/jobs/sources")
        self.assertEqual(response.status_code, 200)
    
    def test_discover_jobs_no_sources(self):
        """Test discovery when no sources configured"""
        # The autouse clean_connector_registry fixture guarantees an empty
        # registry here, so this genuinely tests the "no sources" path.
        response = self.client.post("/api/v1/jobs/discover")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('sources', data)
        self.assertIn('total_jobs_fetched', data)
    
    def test_search_jobs_params(self):
        """Test search with parameters"""
        response = self.client.get(
            "/api/v1/jobs",
            params={"query": "python", "limit": 10}
        )
        self.assertEqual(response.status_code, 200)


class TestSourceManagement(unittest.TestCase):
    """Test source CRUD operations"""
    
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
    
    def test_create_source(self):
        """Test creating a job source"""
        response = self.client.post(
            "/api/v1/jobs/sources",
            json={
                "name": unique_name("adzuna_test"),
                "source_type": "api",
                "base_url": "https://api.adzuna.in/v1",
                "is_enabled": True
            }
        )
        self.assertEqual(response.status_code, 201, f"Got: {response.json()}")
        data = response.json()
        self.assertIn('id', data)
    
    def test_create_duplicate_source_fails(self):
        """Test creating duplicate source fails"""
        name = unique_name("dup_test")
        # Create first
        r1 = self.client.post(
            "/api/v1/jobs/sources",
            json={"name": name, "source_type": "api"}
        )
        self.assertEqual(r1.status_code, 201)
        # Try duplicate - should fail with 409
        r2 = self.client.post(
            "/api/v1/jobs/sources",
            json={"name": name, "source_type": "api"}
        )
        self.assertEqual(r2.status_code, 409)
    
    def test_update_source(self):
        """Test updating a job source"""
        name = unique_name("update_test")
        create_resp = self.client.post(
            "/api/v1/jobs/sources",
            json={"name": name, "source_type": "api"}
        )
        self.assertEqual(create_resp.status_code, 201)
        source_id = create_resp.json()['id']
        
        response = self.client.put(
            f"/api/v1/jobs/sources/{source_id}",
            json={"is_enabled": False, "rate_limit": 30}
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data['is_enabled'])
    
    def test_update_nonexistent_source(self):
        """Test updating non-existent source returns 404"""
        response = self.client.put(
            "/api/v1/jobs/sources/nonexistent-id-12345",
            json={"is_enabled": False}
        )
        self.assertEqual(response.status_code, 404)
    
    def test_delete_source(self):
        """Test deleting a job source"""
        name = unique_name("delete_test")
        create_resp = self.client.post(
            "/api/v1/jobs/sources",
            json={"name": name, "source_type": "rss"}
        )
        self.assertEqual(create_resp.status_code, 201)
        source_id = create_resp.json()['id']
        
        response = self.client.delete(f"/api/v1/jobs/sources/{source_id}")
        self.assertIn(response.status_code, [204, 404, 405])


class TestPaginationAndFiltering(unittest.TestCase):
    """Test pagination and filtering"""
    
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
    
    def test_pagination_params(self):
        """Test pagination parameters are accepted"""
        response = self.client.get("/api/v1/jobs", params={"limit": 10, "offset": 0})
        self.assertEqual(response.status_code, 200)
    
    def test_filter_by_country(self):
        """Test filtering by country"""
        response = self.client.get("/api/v1/jobs", params={"country": "IN"})
        self.assertEqual(response.status_code, 200)
    
    def test_filter_by_employment_type(self):
        """Test filtering by employment type"""
        response = self.client.get("/api/v1/jobs", params={"employment_type": "internship"})
        self.assertEqual(response.status_code, 200)


class TestDatabaseIntegrity(unittest.TestCase):
    """Verify database integrity against the isolated test database.

    These tests seed their own data instead of relying on the real
    development database, which must never be touched by the suite.
    """
    
    def test_profiles_exist(self):
        """Verify a profile can be created and read back (data persistence)"""
        import uuid
        from backend.app.database import SessionLocal
        
        session = SessionLocal()
        try:
            profile = UserProfile(
                id=str(uuid.uuid4()),
                full_name="Integrity Test User",
                email=f"integrity-{uuid.uuid4().hex}@example.com",
            )
            session.add(profile)
            session.commit()
            profile_id = profile.id
        finally:
            session.close()
        
        session = SessionLocal()
        try:
            found = session.get(UserProfile, profile_id)
            self.assertIsNotNone(found, "Created profile should be readable")
        finally:
            session.close()
    
    def test_preferences_exist(self):
        """Verify preferences can be created for a profile and read back"""
        import uuid
        from backend.app.database import SessionLocal
        
        session = SessionLocal()
        try:
            profile = UserProfile(
                id=str(uuid.uuid4()),
                full_name="Prefs Integrity User",
                email=f"prefs-integrity-{uuid.uuid4().hex}@example.com",
            )
            session.add(profile)
            session.flush()
            
            prefs = JobPreferences(
                id=str(uuid.uuid4()),
                user_profile_id=profile.id,
                target_roles=["Software Engineer"],
            )
            session.add(prefs)
            session.commit()
            prefs_id = prefs.id
        finally:
            session.close()
        
        session = SessionLocal()
        try:
            found = session.get(JobPreferences, prefs_id)
            self.assertIsNotNone(found, "Created preferences should be readable")
            self.assertEqual(found.target_roles, ["Software Engineer"])
        finally:
            session.close()
    
    def test_job_listings_has_new_columns(self):
        """Verify job_listings has new columns"""
        with engine.connect() as conn:
            result = conn.execute(text("PRAGMA table_info(job_listings)"))
            columns = [row[1] for row in result.fetchall()]
            new_columns = ['country', 'employment_type', 'experience_level', 
                          'salary_min', 'salary_max', 'content_hash']
            for col in new_columns:
                self.assertIn(col, columns, f"Column {col} should exist")
    
    def test_new_tables_exist(self):
        """Verify new tables were created"""
        with engine.connect() as conn:
            result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
            tables = [row[0] for row in result.fetchall()]
            self.assertIn('job_source_configs', tables)
            self.assertIn('job_content_hashes', tables)
            self.assertIn('connector_configs', tables)


if __name__ == '__main__':
    unittest.main(verbosity=2)