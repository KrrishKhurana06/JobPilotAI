#!/usr/bin/env python3
"""Unit tests for the Remotive connector.

All HTTP traffic is mocked (unittest.mock patching of aiohttp) so the
suite never touches the network. A manual live-API verification script
lives in backend/scripts/verification/ and is not collected by pytest.
"""

import sys
import os
import unittest
import asyncio
import aiohttp
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.getcwd())

from backend.app.services.connectors import ConnectorRegistry, RemotiveConnector
from backend.app.schemas.connector_schemas import (
    JobListingNormalized, JobSourceConfigRead
)


# ---------------------------------------------------------------------------
# Fixtures: representative payloads matching the verified live API shape
# ---------------------------------------------------------------------------

REMOTIVE_JOB_FULL = {
    "id": 2091220,
    "url": "https://remotive.com/remote-jobs/finance/payments-ops-2091220",
    "title": "Payments Operations Specialist",
    "company_name": "YNAB",
    "category": "Finance",
    "tags": ["accounting", "sql", "fintech"],
    "job_type": "full_time",
    "publication_date": "2026-12-17T08:53:56",
    "candidate_required_location": "USA",
    "salary": "$75k - $95k",
    "description": "<p>Bookkeeping, payroll and fintech experience required.</p>",
}

REMOTIVE_JOB_MINIMAL = {
    "id": 42,
    "url": "https://remotive.com/remote-jobs/dev/minimal-42",
    "title": "Backend Engineer",
    "company_name": "Acme",
    "job_type": "contract",
    "description": "Python and Go microservices.",
}

REMOTIVE_JOB_NO_TITLE = {
    "id": 43,
    "url": "https://remotive.com/remote-jobs/x/43",
    "title": "",
    "company_name": "Ghost Corp",
    "description": "No title.",
}

REMOTIVE_JOB_NO_URL = {
    "id": 44,
    "title": "No Link Role",
    "company_name": "Ghost Corp",
    "description": "No apply URL.",
}


def _job_payload(jobs, job_count=None):
    return {
        "00-warning": "Remotive main domain moved to remotive.com",
        "job-count": job_count if job_count is not None else len(jobs),
        "total-job-count": job_count if job_count is not None else len(jobs),
        "jobs": jobs,
    }


def _mock_get(payload, status=200):
    """Build a mock of aiohttp session.get returning the given payload."""
    resp = MagicMock()
    resp.status = status

    async def json():
        if isinstance(payload, Exception):
            raise payload
        return payload

    resp.json = json
    resp.__aenter__ = AsyncMock(return_value=resp)
    resp.__aexit__ = AsyncMock(return_value=False)

    get = MagicMock()
    get.return_value.__aenter__ = AsyncMock(return_value=resp)
    get.return_value.__aexit__ = AsyncMock(return_value=False)
    return get


class TestRemotiveRegistration(unittest.TestCase):
    """The connector integrates with the ConnectorRegistry contract.

    Note: the autouse ``clean_connector_registry`` conftest fixture empties
    the registry during every test (isolation against mock leakage) and
    restores the import-time snapshot afterwards, so these tests register
    the class explicitly rather than asserting on import-time contents.
    """

    def test_remotive_can_be_registered_and_resolved(self):
        ConnectorRegistry.register('remotive', RemotiveConnector)
        self.assertIn('remotive', ConnectorRegistry.list_connectors())
        instance = ConnectorRegistry.get_connector('remotive')
        self.assertIsInstance(instance, RemotiveConnector)

    def test_remotive_exported_by_connectors_package(self):
        import backend.app.services.connectors as pkg
        self.assertIn('RemotiveConnector', pkg.__all__)
        self.assertIs(pkg.RemotiveConnector, RemotiveConnector)


class TestRemotiveParsing(unittest.TestCase):
    """parse_remotive_job normalization behavior."""

    def setUp(self):
        self.connector = RemotiveConnector()

    def test_parse_full_job(self):
        job = self.connector.parse_remotive_job(REMOTIVE_JOB_FULL)
        self.assertIsNotNone(job)
        self.assertEqual(job.external_id, "2091220")
        self.assertEqual(job.title, "Payments Operations Specialist")
        self.assertEqual(job.company_name, "YNAB")
        self.assertEqual(job.location, "USA")
        self.assertTrue(job.is_remote)
        self.assertEqual(job.work_arrangement, "remote")
        self.assertEqual(job.job_type, "full-time")
        self.assertEqual(job.employment_type, "full-time")
        self.assertEqual(job.skills_required, ["accounting", "sql", "fintech"])
        self.assertEqual(
            job.url,
            "https://remotive.com/remote-jobs/finance/payments-ops-2091220",
        )
        self.assertEqual(job.posted_at, datetime(2026, 12, 17, 8, 53, 56))
        # salary '$75k - $95k' parsed
        self.assertEqual(job.salary_min, 75000)
        self.assertEqual(job.salary_max, 95000)
        self.assertEqual(job.salary_currency, "USD")
        self.assertEqual(job.source_metadata.get("category"), "Finance")

    def test_parse_minimal_job_missing_fields(self):
        """Missing optional fields must not break parsing."""
        job = self.connector.parse_remotive_job(REMOTIVE_JOB_MINIMAL)
        self.assertIsNotNone(job)
        self.assertEqual(job.title, "Backend Engineer")
        self.assertEqual(job.company_name, "Acme")
        self.assertEqual(job.job_type, "contract")
        self.assertIsNone(job.location)
        self.assertIsNone(job.salary_min)
        self.assertIsNone(job.salary_max)
        self.assertEqual(job.skills_required, [])
        self.assertIsNone(job.posted_at)

    def test_parse_rejects_job_without_title(self):
        self.assertIsNone(self.connector.parse_remotive_job(REMOTIVE_JOB_NO_TITLE))

    def test_parse_rejects_job_without_url(self):
        self.assertIsNone(self.connector.parse_remotive_job(REMOTIVE_JOB_NO_URL))

    def test_all_jobs_are_remote(self):
        for raw in (REMOTIVE_JOB_FULL, REMOTIVE_JOB_MINIMAL):
            job = self.connector.parse_remotive_job(raw)
            self.assertTrue(job.is_remote)
            self.assertEqual(job.work_arrangement, "remote")

    def test_job_type_normalization(self):
        cases = {
            "full_time": "full-time",
            "part_time": "part-time",
            "contract": "contract",
            "internship": "internship",
            "freelance": "freelance",
            None: None,
            "": None,
        }
        for raw, expected in cases.items():
            self.assertEqual(
                RemotiveConnector._normalize_job_type(raw), expected,
                f"job_type {raw!r} should map to {expected!r}",
            )

    def test_bad_publication_date_is_tolerated(self):
        raw = dict(REMOTIVE_JOB_MINIMAL, publication_date="not-a-date")
        job = self.connector.parse_remotive_job(raw)
        self.assertIsNotNone(job)
        self.assertIsNone(job.posted_at)

    def test_tags_as_string_are_split(self):
        raw = dict(REMOTIVE_JOB_MINIMAL, tags="python, fastapi, sql")
        job = self.connector.parse_remotive_job(raw)
        self.assertEqual(job.skills_required, ["python", "fastapi", "sql"])


class TestRemotiveSalaryParsing(unittest.TestCase):
    """Free-text salary extraction from Remotive's 'salary' field."""

    def setUp(self):
        self.connector = RemotiveConnector()

    def _parse(self, raw):
        return self.connector._parse_salary(raw)

    def test_k_suffix_range(self):
        self.assertEqual(self._parse("$75k - $95k"), (75000, 95000, "USD"))

    def test_plain_range(self):
        self.assertEqual(self._parse("$60,000 - $80,000"), (60000, 80000, "USD"))

    def test_single_value(self):
        result = self._parse("$50k")
        self.assertEqual(result[0], 50000)
        self.assertIsNone(result[1])

    def test_euro_currency(self):
        result = self._parse("\u20ac40k \u2013 \u20ac60k")
        self.assertEqual(result, (40000, 60000, "EUR"))

    def test_rupee_currency(self):
        result = self._parse("\u20b95,00,000 - \u20b98,00,000")
        self.assertEqual(result[2], "INR")
        self.assertIsNotNone(result[0])

    def test_reversed_range_is_swapped(self):
        result = self._parse("$95k - $75k")
        self.assertEqual(result[0], 75000)
        self.assertEqual(result[1], 95000)

    def test_unparseable_returns_nones(self):
        self.assertEqual(self._parse("Competitive salary"), (None, None, "USD"))
        self.assertEqual(self._parse(""), (None, None, "USD"))
        self.assertEqual(self._parse(None), (None, None, "USD"))

    def test_implausible_values_rejected(self):
        # 1,200,000,000 is not a sane yearly salary
        result = self._parse("$1200000000")
        self.assertEqual(result, (None, None, "USD"))


class TestRemotiveFetch(unittest.TestCase):
    """fetch_jobs with mocked HTTP responses."""

    def setUp(self):
        self.connector = RemotiveConnector()

    def _run(self, coro):
        return asyncio.run(coro)

    def test_fetch_success(self):
        get = _mock_get(_job_payload([REMOTIVE_JOB_FULL, REMOTIVE_JOB_MINIMAL]))
        with patch.object(self.connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            jobs = self._run(self.connector.fetch_jobs())
        self.assertEqual(len(jobs), 2)
        self.assertEqual(jobs[0].title, "Payments Operations Specialist")
        self.assertIsNone(self.connector.last_error)
        self.assertIsNotNone(self.connector.last_scraped_at)

    def test_fetch_respects_limit(self):
        payload = _job_payload([REMOTIVE_JOB_FULL, REMOTIVE_JOB_MINIMAL,
                                dict(REMOTIVE_JOB_MINIMAL, id=7, title="Third")])
        get = _mock_get(payload)
        with patch.object(self.connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            jobs = self._run(self.connector.fetch_jobs(limit=2))
        self.assertEqual(len(jobs), 2)

    def test_fetch_respects_offset(self):
        payload = _job_payload([REMOTIVE_JOB_FULL, REMOTIVE_JOB_MINIMAL,
                                dict(REMOTIVE_JOB_MINIMAL, id=7, title="Third")])
        get = _mock_get(payload)
        with patch.object(self.connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            jobs = self._run(self.connector.fetch_jobs(limit=10, offset=1))
        self.assertEqual(len(jobs), 2)
        self.assertEqual(jobs[0].title, "Backend Engineer")

    def test_fetch_client_side_search(self):
        """Search is applied client-side (live API may ignore params)."""
        payload = _job_payload([REMOTIVE_JOB_FULL, REMOTIVE_JOB_MINIMAL])
        get = _mock_get(payload)
        with patch.object(self.connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            jobs = self._run(self.connector.fetch_jobs(query={"q": "python"}))
        # 'python' only appears in the minimal job's description
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].title, "Backend Engineer")

    def test_fetch_empty_results(self):
        get = _mock_get(_job_payload([]))
        with patch.object(self.connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            jobs = self._run(self.connector.fetch_jobs())
        self.assertEqual(jobs, [])

    def test_fetch_http_error_returns_empty(self):
        get = _mock_get(_job_payload([]), status=503)
        with patch.object(self.connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            jobs = self._run(self.connector.fetch_jobs())
        self.assertEqual(jobs, [])
        self.assertIn("503", (self.connector.last_error or ""))

    def test_fetch_network_error_returns_empty(self):
        get = _mock_get(aiohttp.ClientError("connection refused"))
        with patch.object(self.connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            jobs = self._run(self.connector.fetch_jobs())
        self.assertEqual(jobs, [])
        self.assertIsNotNone(self.connector.last_error)

    def test_fetch_invalid_json_returns_empty(self):
        get = _mock_get(ValueError("invalid json"))
        with patch.object(self.connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            jobs = self._run(self.connector.fetch_jobs())
        self.assertEqual(jobs, [])
        self.assertIsNotNone(self.connector.last_error)

    def test_fetch_skips_unparseable_jobs(self):
        payload = _job_payload([REMOTIVE_JOB_FULL, REMOTIVE_JOB_NO_TITLE])
        get = _mock_get(payload)
        with patch.object(self.connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            jobs = self._run(self.connector.fetch_jobs())
        self.assertEqual(len(jobs), 1)


class TestRemotiveHealth(unittest.TestCase):
    """is_healthy probes the API without raising."""

    def _run(self, coro):
        return asyncio.run(coro)

    def test_healthy(self):
        connector = RemotiveConnector()
        get = _mock_get(_job_payload([REMOTIVE_JOB_MINIMAL]))
        with patch.object(connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            self.assertTrue(self._run(connector.is_healthy()))

    def test_unhealthy_on_http_error(self):
        connector = RemotiveConnector()
        get = _mock_get(_job_payload([]), status=500)
        with patch.object(connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            self.assertFalse(self._run(connector.is_healthy()))
            self.assertIsNotNone(connector.last_error)

    def test_unhealthy_on_network_error(self):
        connector = RemotiveConnector()
        get = _mock_get(asyncio.TimeoutError())
        with patch.object(connector, "_get_session", new_callable=AsyncMock) as gs:
            session = MagicMock()
            session.get = get
            gs.return_value = session
            self.assertFalse(self._run(connector.is_healthy()))


class TestRemotiveDefaults(unittest.TestCase):
    """Connector defaults: no credentials needed, conservative rate."""

    def test_no_credentials_required(self):
        """Remotive is a public API - fetch must not raise for missing keys."""
        connector = RemotiveConnector()
        self.assertIsNone(getattr(connector, "api_key", None))
        self.assertIsNone(getattr(connector, "app_id", None))

    def test_rate_limit_defaults_to_2_per_minute(self):
        connector = RemotiveConnector()
        self.assertEqual(connector.rate_limit, 2)
        self.assertGreaterEqual(connector.get_rate_limit_delay(), 30.0)

    def test_config_rate_limit_respected(self):
        config = JobSourceConfigRead(
            id="cfg",
            name="Remotive Fast",
            source_type="api",
            base_url="https://remotive.com/api/remote-jobs",
            rate_limit=30,
        )
        connector = RemotiveConnector(config)
        self.assertEqual(connector.rate_limit, 30)

    def test_config_name_used_as_source_name(self):
        config = JobSourceConfigRead(
            id="cfg2",
            name="Remotive Primary",
            source_type="api",
        )
        connector = RemotiveConnector(config)
        job = connector.parse_remotive_job(REMOTIVE_JOB_MINIMAL)
        self.assertEqual(job.source_name, "Remotive Primary")


if __name__ == '__main__':
    unittest.main(verbosity=2)
