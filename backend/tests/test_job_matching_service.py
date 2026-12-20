#!/usr/bin/env python3
"""Tests for the deterministic job matching service (Phase 4).

All tests run against the isolated temp database (see conftest.py).
The matcher is rule-based and deterministic, so every expected score here
is a fixed value, not a tolerance guess.
"""

import os
import sys
import unittest
import uuid

sys.path.insert(0, os.getcwd())

from backend.app.database import SessionLocal
from backend.app.models.models import JobListing, UserProfile
from backend.app.services.job_matching_service import (
    COMPONENT_WEIGHTS,
    JobMatchingService,
    _token_overlap,
    _tokens,
)


def make_profile(**overrides):
    """Build an unsaved UserProfile for pure unit tests."""
    defaults = dict(
        id=str(uuid.uuid4()),
        full_name="Match Test User",
        email=f"match-{uuid.uuid4().hex[:8]}@example.com",
    )
    defaults.update(overrides)
    return UserProfile(**defaults)


def FakePrefs(**overrides):
    """Lightweight preference stand-in exposing every attribute the
    JobMatchingService constructor reads."""
    defaults = dict(
        target_roles=[],
        desired_locations=[],
        job_types=[],
        remote_only=False,
        min_salary=None,
        currency=None,
        excluded_companies=[],
    )
    defaults.update(overrides)
    return type("Prefs", (), defaults)()


def make_job(**overrides):
    """Build an unsaved JobListing for pure unit tests."""
    defaults = dict(
        title="Backend Engineer",
        company_name="Acme Corp",
        description="We are hiring engineers.",
        url="https://example.com/job/1",
        status="discovered",
    )
    defaults.update(overrides)
    return JobListing(**defaults)


class TestTokenHelpers(unittest.TestCase):
    def test_tokens_lowercases_and_strips_stopwords(self):
        self.assertEqual(
            _tokens("Senior Python Developer"),
            ["python", "developer"],
        )

    def test_token_overlap_containment_is_one(self):
        self.assertEqual(_token_overlap({"python"}, {"python", "java"}), 1.0)

    def test_token_overlap_empty_sets(self):
        self.assertEqual(_token_overlap(set(), {"python"}), 0.0)
        self.assertEqual(_token_overlap(set(), set()), 0.0)


class TestRoleScoring(unittest.TestCase):
    def test_exact_title_match_scores_one(self):
        svc = JobMatchingService(make_profile(), FakePrefs(target_roles=["Backend Engineer"]))
        svc.target_roles = ["Backend Engineer"]
        job = make_job(title="Backend Engineer")
        score, available, detail = svc.score_role(job)
        self.assertTrue(available)
        self.assertEqual(score, 1.0)

    def test_no_target_roles_is_unavailable(self):
        svc = JobMatchingService(make_profile(), None)
        score, available, _ = svc.score_role(make_job(title="Anything"))
        self.assertFalse(available)
        self.assertEqual(score, 0.0)

    def test_description_only_partial_credit(self):
        svc = JobMatchingService(make_profile(), None)
        svc.target_roles = ["Data Scientist"]
        job = make_job(
            title="Analytics Ninja",
            description="Looking for a data scientist to join our team.",
        )
        score, available, _ = svc.score_role(job)
        self.assertTrue(available)
        # title overlap 0 + description overlap 1 * 0.3 = 0.3
        self.assertAlmostEqual(score, 0.3, places=6)


class TestSkillsScoring(unittest.TestCase):
    def test_skills_matched_and_missing(self):
        svc = JobMatchingService(make_profile(skills=["python", "sql"]), None)
        job = make_job(
            description="",
            skills_required=["Python", "Kubernetes", "sql"],
        )
        score, available, detail = svc.score_skills(job)
        self.assertTrue(available)
        self.assertAlmostEqual(score, 2.0 / 3.0, places=6)
        self.assertEqual(sorted(detail["matched_skills"]), ["python", "sql"])
        self.assertEqual(detail["missing_skills"], ["kubernetes"])

    def test_no_user_skills_unavailable(self):
        svc = JobMatchingService(make_profile(skills=None), None)
        score, available, _ = svc.score_skills(make_job(skills_required=["python"]))
        self.assertFalse(available)

    def test_job_without_skills_uses_description_evidence(self):
        svc = JobMatchingService(make_profile(skills=["docker"]), None)
        job = make_job(description="Must know docker and kubernetes.")
        score, available, detail = svc.score_skills(job)
        self.assertTrue(available)
        self.assertAlmostEqual(score, 0.2, places=6)
        self.assertIn("docker", detail["matched_skills"])

    def test_multi_word_job_skill_matched_via_tokens(self):
        svc = JobMatchingService(make_profile(skills=["machine", "learning"]), None)
        job = make_job(description="", skills_required=["Machine Learning"])
        score, available, detail = svc.score_skills(job)
        self.assertTrue(available)
        self.assertEqual(score, 1.0)
        self.assertEqual(detail["matched_skills"], ["machine learning"])


class TestLocationScoring(unittest.TestCase):
    def test_remote_job_satisfies_any_location(self):
        svc = JobMatchingService(make_profile(), None)
        svc.desired_locations = ["Berlin, Germany"]
        score, available, detail = svc.score_location(
            make_job(location=None, is_remote=True)
        )
        self.assertTrue(available)
        self.assertEqual(score, 1.0)
        self.assertTrue(detail["location_compatible"])

    def test_location_token_overlap(self):
        svc = JobMatchingService(make_profile(), None)
        svc.desired_locations = ["New York"]
        score, available, _ = svc.score_location(
            make_job(location="New York, NY", is_remote=False)
        )
        self.assertTrue(available)
        self.assertEqual(score, 1.0)

    def test_no_desired_locations_unavailable(self):
        svc = JobMatchingService(make_profile(), None)
        score, available, _ = svc.score_location(make_job(location="Paris"))
        self.assertFalse(available)


class TestWorkModeScoring(unittest.TestCase):
    def test_remote_only_preference_remote_job(self):
        prefs = FakePrefs(remote_only=True)
        svc = JobMatchingService(make_profile(), prefs)
        svc.remote_only = True
        score, available, detail = svc.score_work_mode(make_job(is_remote=True))
        self.assertTrue(available)
        self.assertEqual(score, 1.0)
        self.assertTrue(detail["work_mode_compatible"])

    def test_remote_only_preference_onsite_job(self):
        svc = JobMatchingService(make_profile(), None)
        svc.remote_only = True
        score, available, detail = svc.score_work_mode(make_job(is_remote=False))
        self.assertTrue(available)
        self.assertEqual(score, 0.0)
        self.assertFalse(detail["work_mode_compatible"])

    def test_no_remote_preference_unavailable(self):
        svc = JobMatchingService(make_profile(), None)
        svc.remote_only = False
        score, available, _ = svc.score_work_mode(make_job(is_remote=False))
        self.assertFalse(available)


class TestEmploymentTypeScoring(unittest.TestCase):
    def test_matching_type(self):
        svc = JobMatchingService(make_profile(), None)
        svc.job_types = ["full-time", "contract"]
        score, available, detail = svc.score_employment_type(
            make_job(employment_type="Full-Time")
        )
        self.assertTrue(available)
        self.assertEqual(score, 1.0)

    def test_mismatching_type(self):
        svc = JobMatchingService(make_profile(), None)
        svc.job_types = ["internship"]
        score, available, detail = svc.score_employment_type(
            make_job(employment_type="full-time")
        )
        self.assertTrue(available)
        self.assertEqual(score, 0.0)

    def test_job_without_type_unavailable(self):
        svc = JobMatchingService(make_profile(), None)
        svc.job_types = ["full-time"]
        score, available, _ = svc.score_employment_type(
            make_job(employment_type=None)
        )
        self.assertFalse(available)


class TestSalaryScoring(unittest.TestCase):
    def _prefs(self, min_salary=80000, currency="USD"):
        return FakePrefs(min_salary=min_salary, currency=currency)

    def test_salary_meets_minimum(self):
        svc = JobMatchingService(make_profile(), self._prefs(80000))
        svc.min_salary = 80000
        job = make_job(salary_max=95000, salary_currency="USD")
        score, available, detail = svc.score_salary(job)
        self.assertTrue(available)
        self.assertEqual(score, 1.0)
        self.assertTrue(detail["salary_compatible"])

    def test_salary_below_minimum(self):
        svc = JobMatchingService(make_profile(), self._prefs(100000))
        svc.min_salary = 100000
        job = make_job(salary_max=90000, salary_currency="USD")
        score, available, detail = svc.score_salary(job)
        self.assertTrue(available)
        self.assertEqual(score, 0.0)
        self.assertFalse(detail["salary_compatible"])

    def test_currency_mismatch_unavailable(self):
        svc = JobMatchingService(make_profile(), self._prefs(80000, "USD"))
        svc.min_salary = 80000
        job = make_job(salary_max=200000, salary_currency="INR")
        score, available, detail = svc.score_salary(job)
        self.assertFalse(available)
        self.assertEqual(detail, {"salary_currency_mismatch": "INR"})

    def test_job_without_salary_unavailable(self):
        svc = JobMatchingService(make_profile(), self._prefs(80000))
        svc.min_salary = 80000
        score, available, _ = svc.score_salary(make_job(salary_max=None))
        self.assertFalse(available)


class TestExcludedCompanies(unittest.TestCase):
    def test_excluded_company_vetoes_score(self):
        svc = JobMatchingService(make_profile(), None)
        svc.excluded_companies = ["spam corp"]
        result = svc.compute_match(make_job(company_name="Spam Corp"))
        self.assertEqual(result["match_score"], 0.0)
        self.assertTrue(result["excluded"])
        self.assertIn("excluded list", result["explanation"][0])

    def test_exclusion_case_insensitive_via_prefs(self):
        # Constructor lowercases preference entries.
        svc = JobMatchingService(make_profile(), FakePrefs(excluded_companies=["BigCo"]))
        result = svc.compute_match(make_job(company_name="BigCo Inc"))
        self.assertFalse(result["excluded"])  # substring alone is not enough
        result_exact = svc.compute_match(make_job(company_name="bigco"))
        self.assertTrue(result_exact["excluded"])


class TestNeutralAndRedistribution(unittest.TestCase):
    def test_no_data_at_all_is_neutral_fifty(self):
        svc = JobMatchingService(make_profile(), None)
        result = svc.compute_match(make_job())
        self.assertEqual(result["match_score"], 50.0)
        self.assertFalse(result["excluded"])
        self.assertIn("neutral", result["explanation"][0].lower())

    def test_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(COMPONENT_WEIGHTS.values()), 1.0, places=9)

    def test_single_available_component_wins_full_weight(self):
        # Only work_mode is available (remote_only + remote job) -> 100
        svc = JobMatchingService(make_profile(), None)
        svc.remote_only = True
        result = svc.compute_match(make_job(is_remote=True))
        self.assertEqual(result["match_score"], 100.0)
        self.assertIn("Remote-only preference satisfied", result["explanation"])

    def test_missing_data_never_penalizes(self):
        # Perfect role + skills, everything else unset -> 100
        svc = JobMatchingService(
            make_profile(skills=["python"]), None
        )
        svc.target_roles = ["Python Developer"]
        job = make_job(
            title="Python Developer",
            description="",
            skills_required=["Python"],
        )
        result = svc.compute_match(job)
        self.assertEqual(result["match_score"], 100.0)

    def test_mixed_scores_weighted_proportionally(self):
        # Available: role (1.0, w=.30) and work_mode (0.0, w=.10) -> 75.0
        svc = JobMatchingService(make_profile(), None)
        svc.target_roles = ["Backend Engineer"]
        svc.remote_only = True
        result = svc.compute_match(make_job(title="Backend Engineer", is_remote=False))
        self.assertEqual(result["match_score"], 75.0)


class TestPersistence(unittest.TestCase):
    """apply_to_job must persist match_score + match_reasons."""

    def tearDown(self):
        session = SessionLocal()
        try:
            session.query(JobListing).filter(
                JobListing.company_name == "Persist Test Co"
            ).delete()
            session.commit()
        finally:
            session.close()

    def test_apply_to_job_persists_score_and_reasons(self):
        session = SessionLocal()
        try:
            job = make_job(company_name="Persist Test Co")
            session.add(job)
            session.commit()
            session.refresh(job)

            svc = JobMatchingService(make_profile(skills=["python"]), None)
            svc.target_roles = ["Backend Engineer"]
            result = svc.apply_to_job(job)
            session.commit()

            self.assertIn("match_score", result)
            reloaded = session.get(JobListing, job.id)
            self.assertIsNotNone(reloaded.match_score)
            self.assertAlmostEqual(
                reloaded.match_score, result["match_score"] / 100.0, places=6
            )
            self.assertIsInstance(reloaded.match_reasons, list)
            self.assertTrue(len(reloaded.match_reasons) > 0)
        finally:
            session.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
