#!/usr/bin/env python3
"""Tests for the extended Job Discovery API (facets, save/unsave, match,
include_total envelope, source/posted filters, salary/posted sorts).

Runs against the isolated temp database via conftest.py; every row created
here is cleaned up afterwards.
"""

import os
import sys
import unittest
import uuid
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.getcwd())

from fastapi.testclient import TestClient

from backend.app.database import SessionLocal
from backend.app.main import app
from backend.app.models.models import Application, JobListing, UserProfile


def _unique(base):
    return f"{base}_{uuid.uuid4().hex[:8]}"


def _make_job(**overrides):
    defaults = dict(
        title="Backend Engineer",
        company_name=_unique("FacetCo"),
        description="We are hiring engineers.",
        url=f"https://example.com/job/{uuid.uuid4().hex[:8]}",
        status="discovered",
        discovered_date=datetime.now(timezone.utc),
        source_name="unittest",
        employment_type="full-time",
        work_arrangement="remote",
        is_remote=True,
        country="US",
        salary_currency="USD",
    )
    defaults.update(overrides)
    return JobListing(**defaults)


class _JobSeeder:
    """Creates JobListing rows and removes every row it created afterwards."""

    def __init__(self):
        self._ids = []

    def add(self, **overrides):
        session = SessionLocal()
        try:
            job = _make_job(**overrides)
            session.add(job)
            session.commit()
            session.refresh(job)
            self._ids.append(job.id)
            return job.id
        finally:
            session.close()

    def cleanup(self):
        session = SessionLocal()
        try:
            for job_id in self._ids:
                job = session.get(JobListing, job_id)
                if job is not None:
                    # Applications reference the job
                    session.query(Application).filter(
                        Application.job_listing_id == job_id
                    ).delete()
                    session.delete(job)
            session.commit()
        finally:
            session.close()


class TestFacets(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.seeder = _JobSeeder()
        self.seeder.add(country="US", source_name="remotive",
                        employment_type="full-time", work_arrangement="remote")
        self.seeder.add(country="US", source_name="remotive",
                        employment_type="full-time", work_arrangement="onsite")
        self.seeder.add(country="DE", source_name="greenhouse",
                        employment_type="contract", work_arrangement="remote",
                        experience_level="senior", salary_currency="EUR")

    def tearDown(self):
        self.seeder.cleanup()

    def test_facets_returns_all_groups_with_counts(self):
        resp = self.client.get("/api/v1/jobs/facets")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        for key in ("countries", "sources", "employment_types",
                    "work_arrangements", "experience_levels", "salary_currencies"):
            self.assertIn(key, data)

        countries = {f["value"]: f["count"] for f in data["countries"]}
        self.assertGreaterEqual(countries.get("US", 0), 2)
        self.assertGreaterEqual(countries.get("DE", 0), 1)

        sources = {f["value"] for f in data["sources"]}
        self.assertIn("remotive", sources)
        self.assertIn("greenhouse", sources)

        exp = {f["value"] for f in data["experience_levels"]}
        self.assertIn("senior", exp)


class TestSavedJobs(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.seeder = _JobSeeder()

    def tearDown(self):
        self.seeder.cleanup()

    def test_save_unsave_cycle(self):
        job_id = self.seeder.add(status="discovered")

        resp = self.client.post(f"/api/v1/jobs/{job_id}/save")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["status"], "saved")
        self.assertFalse(body["already_saved"])

        # Idempotent second save
        resp2 = self.client.post(f"/api/v1/jobs/{job_id}/save")
        self.assertEqual(resp2.status_code, 200)
        self.assertTrue(resp2.json()["already_saved"])

        # Appears in saved list with has_application False
        resp3 = self.client.get("/api/v1/jobs/saved/list")
        self.assertEqual(resp3.status_code, 200)
        saved_ids = [j["id"] for j in resp3.json()]
        self.assertIn(job_id, saved_ids)
        saved_entry = next(j for j in resp3.json() if j["id"] == job_id)
        self.assertFalse(saved_entry["has_application"])
        self.assertIsNone(saved_entry["application_status"])

        # Unsave returns it to discovered
        resp4 = self.client.post(f"/api/v1/jobs/{job_id}/unsave")
        self.assertEqual(resp4.status_code, 200)
        self.assertEqual(resp4.json()["status"], "discovered")

        resp5 = self.client.get("/api/v1/jobs/saved/list")
        self.assertNotIn(job_id, [j["id"] for j in resp5.json()])

    def test_save_nonexistent_job_404(self):
        resp = self.client.post("/api/v1/jobs/no-such-job-id/save")
        self.assertEqual(resp.status_code, 404)

    def test_unsave_nonexistent_job_404(self):
        resp = self.client.post("/api/v1/jobs/no-such-job-id/unsave")
        self.assertEqual(resp.status_code, 404)

    def test_saved_list_flags_application(self):
        job_id = self.seeder.add(status="saved")
        session = SessionLocal()
        try:
            profile = UserProfile(
                id=str(uuid.uuid4()),
                full_name="App Flag User",
                email=f"appflag-{uuid.uuid4().hex[:8]}@example.com",
            )
            session.add(profile)
            session.flush()
            app_row = Application(
                id=str(uuid.uuid4()),
                user_profile_id=profile.id,
                job_listing_id=job_id,
                status="submitted",
            )
            session.add(app_row)
            session.commit()
            app_id = app_row.id
            profile_id = profile.id
        finally:
            session.close()

        resp = self.client.get("/api/v1/jobs/saved/list")
        self.assertEqual(resp.status_code, 200)
        entry = next(j for j in resp.json() if j["id"] == job_id)
        self.assertTrue(entry["has_application"])
        self.assertEqual(entry["application_status"], "submitted")

        session = SessionLocal()
        try:
            session.query(Application).filter(Application.id == app_id).delete()
            p = session.get(UserProfile, profile_id)
            if p is not None:
                session.delete(p)
            session.commit()
        finally:
            session.close()


class TestIncludeTotalEnvelope(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.seeder = _JobSeeder()
        self.marker = _unique("envmarker")
        self.seeder.add(title=f"{self.marker} one", company_name="EnvCo")
        self.seeder.add(title=f"{self.marker} two", company_name="EnvCo")
        self.seeder.add(title=f"{self.marker} three", company_name="Other")

    def tearDown(self):
        self.seeder.cleanup()

    def test_plain_list_without_flag(self):
        resp = self.client.get("/api/v1/jobs", params={"query": self.marker})
        self.assertEqual(resp.status_code, 200)
        self.assertIsInstance(resp.json(), list)

    def test_envelope_with_total(self):
        resp = self.client.get(
            "/api/v1/jobs", params={"query": self.marker, "include_total": True}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("total", data)
        self.assertIn("jobs", data)
        self.assertEqual(data["total"], 3)
        self.assertEqual(len(data["jobs"]), 3)

    def test_envelope_respects_pagination(self):
        resp = self.client.get(
            "/api/v1/jobs",
            params={"query": self.marker, "include_total": True, "limit": 2},
        )
        data = resp.json()
        self.assertEqual(data["total"], 3)
        self.assertEqual(len(data["jobs"]), 2)


class TestSourceAndRecencyFilters(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.seeder = _JobSeeder()
        self.marker = _unique("srcmarker")
        now = datetime.now(timezone.utc)
        self.seeder.add(title=f"{self.marker} a", source_name="alpha_src",
                        posted_at=now - timedelta(days=2))
        self.seeder.add(title=f"{self.marker} b", source_name="beta_src",
                        posted_at=now - timedelta(days=40))
        self.seeder.add(title=f"{self.marker} c", source_name="alpha_src",
                        posted_at=None)

    def tearDown(self):
        self.seeder.cleanup()

    def test_filter_by_source(self):
        resp = self.client.get("/api/v1/jobs", params={
            "query": self.marker, "source": "alpha_src"})
        titles = [j["title"] for j in resp.json()]
        self.assertEqual(len(titles), 2)
        self.assertTrue(all("c" in t or "a" in t for t in titles))

    def test_filter_posted_within_days(self):
        resp = self.client.get("/api/v1/jobs", params={
            "query": self.marker, "posted_within_days": 7})
        self.assertEqual(resp.status_code, 200)
        titles = [j["title"] for j in resp.json()]
        self.assertEqual(len(titles), 1)  # only the 2-day-old job

    def test_posted_within_days_with_null_posted_at(self):
        # posted_at IS NULL rows must be excluded by the filter
        resp = self.client.get("/api/v1/jobs", params={
            "query": self.marker, "posted_within_days": 365})
        titles = [j["title"] for j in resp.json()]
        self.assertEqual(len(titles), 2)


class TestSortOptions(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.seeder = _JobSeeder()
        self.marker = _unique("sortmarker")
        self.seeder.add(title=f"{self.marker} low", company_name="SortCo",
                        salary_min=40000, salary_max=60000,
                        posted_at=datetime.now(timezone.utc) - timedelta(days=10))
        self.seeder.add(title=f"{self.marker} high", company_name="SortCo",
                        salary_min=120000, salary_max=150000,
                        posted_at=datetime.now(timezone.utc))
        self.seeder.add(title=f"{self.marker} nosalary", company_name="SortCo",
                        salary_min=None, salary_max=None,
                        posted_at=datetime.now(timezone.utc) - timedelta(days=5))

    def tearDown(self):
        self.seeder.cleanup()

    def test_sort_by_salary_min_desc(self):
        resp = self.client.get("/api/v1/jobs", params={
            "query": self.marker, "sort_by": "salary_min", "sort_desc": True})
        titles = [j["title"] for j in resp.json()]
        self.assertEqual(titles[0], f"{self.marker} high")
        self.assertEqual(titles[-1], f"{self.marker} nosalary")  # nulls last

    def test_sort_by_posted_at_desc(self):
        resp = self.client.get("/api/v1/jobs", params={
            "query": self.marker, "sort_by": "posted_at", "sort_desc": True})
        titles = [j["title"] for j in resp.json()]
        self.assertEqual(titles[0], f"{self.marker} high")
        self.assertEqual(titles[1], f"{self.marker} nosalary")
        self.assertEqual(titles[2], f"{self.marker} low")


class TestMatchEndpoint(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.seeder = _JobSeeder()

        # Seed profile + preferences
        session = SessionLocal()
        try:
            profile = UserProfile(
                id=str(uuid.uuid4()),
                full_name="Match API Test",
                email=f"matchapi-{uuid.uuid4().hex[:8]}@example.com",
                skills=["python", "sql"],
            )
            session.add(profile)
            session.commit()
            self.profile_id = profile.id
        finally:
            session.close()

    def tearDown(self):
        self.seeder.cleanup()
        session = SessionLocal()
        try:
            p = session.get(UserProfile, self.profile_id)
            if p is not None:
                session.delete(p)
            session.commit()
        finally:
            session.close()

    def test_match_requires_existing_profile(self):
        resp = self.client.post("/api/v1/jobs/match",
                                params={"profile_id": "no-such-profile"})
        self.assertEqual(resp.status_code, 404)

    def test_match_scores_and_persists(self):
        job_id = self.seeder.add(
            title="Python SQL Engineer",
            company_name="Matchy Co",
            description="",
            skills_required=["python", "sql"],
        )
        resp = self.client.post("/api/v1/jobs/match", params={
            "profile_id": self.profile_id, "min_score": 0})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["profile_id"], self.profile_id)
        self.assertGreaterEqual(data["evaluated"], 1)

        entry = next((m for m in data["matches"] if m["job_id"] == job_id), None)
        self.assertIsNotNone(entry)
        self.assertIsInstance(entry["match_score"], (int, float))
        self.assertTrue(entry["explanation"])

        # Score persisted on the job row (0..1 scale)
        session = SessionLocal()
        try:
            job = session.get(JobListing, job_id)
            self.assertIsNotNone(job.match_score)
            self.assertAlmostEqual(job.match_score, entry["match_score"] / 100.0)
            self.assertIsInstance(job.match_reasons, list)
        finally:
            session.close()

    def test_match_min_score_filter(self):
        self.seeder.add(title="Python SQL Engineer", company_name="Hi Co",
                        skills_required=["python", "sql"])
        self.seeder.add(title="Totally Different Role", company_name="Lo Co",
                        skills_required=["weaving", "pottery"])
        resp = self.client.post("/api/v1/jobs/match", params={
            "profile_id": self.profile_id, "min_score": 60})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertLessEqual(data["returned"], data["evaluated"])
        for m in data["matches"]:
            self.assertGreaterEqual(m["match_score"], 60)

    def test_match_without_persist(self):
        job_id = self.seeder.add(title="Python SQL Engineer",
                                 company_name="NoPersist Co",
                                 skills_required=["python", "sql"])
        resp = self.client.post("/api/v1/jobs/match", params={
            "profile_id": self.profile_id, "persist": False})
        self.assertEqual(resp.status_code, 200)
        session = SessionLocal()
        try:
            job = session.get(JobListing, job_id)
            self.assertIsNone(job.match_score)
        finally:
            session.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
