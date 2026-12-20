#!/usr/bin/env python3
"""Unit tests for Greenhouse and Lever connectors.

All HTTP traffic is mocked via unittest.mock patching of aiohttp sessions,
so the suite never touches the network. Live verification lives in
backend/scripts/verification/ and is not collected by pytest.
"""

import sys
import os
import unittest
import asyncio
import aiohttp
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.getcwd())

from backend.app.services.connectors import ConnectorRegistry
from backend.app.services.connectors.greenhouse_connector import GreenhouseConnector
from backend.app.services.connectors.lever_connector import LeverConnector
from backend.app.schemas.connector_schemas import JobSourceConfigRead


# ---------------------------------------------------------------------------
# Shared mock helpers
# ---------------------------------------------------------------------------

def _mock_session(get_result):
    """Build a mock aiohttp session whose .get returns the given result.

    get_result: dict payload -> json() returns it; Exception -> json() raises;
    int -> response.status set to that code (json returns {}).
    """
    resp = MagicMock()

    if isinstance(get_result, int):
        resp.status = get_result

        async def json():
            return {}
    else:
        resp.status = 200

        async def json():
            if isinstance(get_result, Exception):
                raise get_result
            return get_result

    resp.json = json
    resp.__aenter__ = AsyncMock(return_value=resp)
    resp.__aexit__ = AsyncMock(return_value=False)

    session = MagicMock()
    session.get = MagicMock(return_value=resp)
    return session


def _patched(connector, get_result):
    """Patch connector._get_session to return a mock session."""
    session = _mock_session(get_result)
    cm = patch.object(connector, "_get_session", new_callable=AsyncMock)
    return cm, session


# ---------------------------------------------------------------------------
# Greenhouse fixtures (match verified live payload shape)
# ---------------------------------------------------------------------------

GH_JOB = {
    "id": 8805655002,
    "title": "Senior Software Engineer",
    "company_name": "Databricks",
    "absolute_url": "https://job-boards.greenhouse.io/databricks/jobs/8805655002",
    "location": {"name": "San Francisco, CA"},
    "first_published": "2026-09-16T09:11:57-04:00",
    "updated_at": "2026-12-15T19:36:52-05:00",
    "requisition_id": "CSQ427R266",
    "metadata": [
        {"name": "Employment Type", "value": "Full-time"},
        {"name": "Compensation", "value": "$150,000 - $220,000 USD"},
    ],
    "content": "&lt;p&gt;Build big data tools.&lt;/p&gt;",
    "departments": [{"name": "Engineering"}],
    "offices": [{"name": "SF HQ"}],
    "application_deadline": None,
}

GH_JOB_REMOTE = {
    "id": 111,
    "title": "Remote Platform Engineer",
    "company_name": "Figma",
    "absolute_url": "https://job-boards.greenhouse.io/figma/jobs/111",
    "location": {"name": "Remote - Worldwide"},
    "first_published": "2026-12-01T10:00:00Z",
    "metadata": [],
    "content": "%3Cp%3EURL-encoded HTML body.%3C%2Fp%3E",
}

GH_JOB_MINIMAL = {
    "id": 222,
    "title": "Minimal Role",
    "absolute_url": "https://job-boards.greenhouse.io/x/jobs/222",
}

GH_PAYLOAD = {"meta": {"total": 3}, "jobs": [GH_JOB, GH_JOB_REMOTE, GH_JOB_MINIMAL]}


# ---------------------------------------------------------------------------
# Lever fixtures (match verified live payload shape)
# ---------------------------------------------------------------------------

LV_JOB = {
    "id": "ad208490-4052-4f91-a57e-433f8112ec9e",
    "text": "Senior Backend Engineer",
    "hostedUrl": "https://jobs.lever.co/leverdemo/ad208490",
    "applyUrl": "https://jobs.lever.co/leverdemo/ad208490/apply",
    "createdAt": 1788199939703,
    "categories": {
        "commitment": "Regular Full Time (Salary)",
        "department": "Engineering",
        "location": "San Francisco, CA",
        "team": "Platform Team",
        "allLocations": ["San Francisco, CA"],
    },
    "workplaceType": "HYBRID",
    "salaryRange": "$120k - $160k",
    "descriptionPlain": "Build distributed systems in Python.",
    "country": None,
}

LV_JOB_REMOTE = {
    "id": "b-uuid-2",
    "text": "Remote Data Scientist",
    "hostedUrl": "https://jobs.lever.co/leverdemo/b-uuid-2",
    "applyUrl": "https://jobs.lever.co/leverdemo/b-uuid-2/apply",
    "createdAt": 1700000000000,
    "categories": {"commitment": "Internship", "location": "Remote"},
    "workplaceType": "Remote",
    "salaryRange": None,
    "description": "<p>ML models.</p>",
}

LV_JOB_MINIMAL = {
    "id": "c-uuid-3",
    "text": "Bare Role",
    "hostedUrl": "https://jobs.lever.co/leverdemo/c-uuid-3",
}

LV_PAYLOAD = [LV_JOB, LV_JOB_REMOTE, LV_JOB_MINIMAL]


# ---------------------------------------------------------------------------
# Greenhouse tests
# ---------------------------------------------------------------------------

class TestGreenhouseBasics(unittest.TestCase):
    def test_registered_in_registry(self):
        # Re-register explicitly because conftest empties the registry per test
        ConnectorRegistry.register("greenhouse", GreenhouseConnector)
        self.assertIs(ConnectorRegistry.get_connector_class("greenhouse"), GreenhouseConnector)

    def test_default_boards(self):
        c = GreenhouseConnector()
        self.assertEqual(c.name, "greenhouse")
        self.assertIn("databricks", c._configured_boards(None))

    def test_query_board_override(self):
        c = GreenhouseConnector()
        self.assertEqual(c._configured_boards({"boards": ["acme"]}), ["acme"])

    def test_config_base_url_extraction(self):
        cfg = JobSourceConfigRead(
            id="g1", name="GH", source_type="api",
            base_url="https://boards-api.greenhouse.io/v1/boards/acme/jobs,rocket",
        )
        c = GreenhouseConnector(cfg)
        self.assertEqual(c._configured_boards(None), ["acme", "rocket"])

    def test_url_encoded_content_decoded(self):
        self.assertEqual(
            GreenhouseConnector._decode_content("%3Cp%3Ehi%3C%2Fp%3E"), "<p>hi</p>"
        )

    def test_html_entity_content_decoded(self):
        self.assertEqual(
            GreenhouseConnector._decode_content("&lt;p&gt;hi&lt;/p&gt;"), "<p>hi</p>"
        )

    def test_plain_content_passthrough(self):
        self.assertEqual(GreenhouseConnector._decode_content("<p>hi</p>"), "<p>hi</p>")
        self.assertEqual(GreenhouseConnector._decode_content(None), "")


class TestGreenhouseParsing(unittest.TestCase):
    def setUp(self):
        self.c = GreenhouseConnector()

    def test_parse_full_job(self):
        job = self.c.parse_greenhouse_job(GH_JOB, "databricks")
        self.assertIsNotNone(job)
        self.assertEqual(job.external_id, "8805655002")
        self.assertEqual(job.title, "Senior Software Engineer")
        self.assertEqual(job.company_name, "Databricks")
        self.assertEqual(job.location, "San Francisco, CA")
        self.assertFalse(job.is_remote)
        self.assertEqual(job.employment_type, "full-time")
        self.assertEqual(job.salary_min, 150000)
        self.assertEqual(job.salary_max, 220000)
        self.assertEqual(job.salary_currency, "USD")
        self.assertIn("<p>", job.description)
        self.assertEqual(job.source_metadata["board"], "databricks")
        self.assertEqual(job.source_metadata["departments"], ["Engineering"])
        self.assertEqual(
            job.posted_at, datetime.fromisoformat("2026-09-16T09:11:57-04:00")
        )

    def test_parse_remote_job(self):
        job = self.c.parse_greenhouse_job(GH_JOB_REMOTE, "figma")
        self.assertIsNotNone(job)
        self.assertTrue(job.is_remote)
        self.assertEqual(job.work_arrangement, "remote")
        # URL-encoded content decoded
        self.assertIn("URL-encoded HTML body", job.description)

    def test_parse_minimal_missing_fields(self):
        job = self.c.parse_greenhouse_job(GH_JOB_MINIMAL, "acme")
        self.assertIsNotNone(job)
        self.assertEqual(job.company_name, "Acme")  # falls back to board title
        self.assertIsNone(job.location)
        self.assertIsNone(job.salary_min)
        self.assertEqual(job.employment_type, None)

    def test_parse_rejects_missing_title_or_url(self):
        self.assertIsNone(self.c.parse_greenhouse_job({"id": 1, "title": "x"}, "b"))
        self.assertIsNone(
            self.c.parse_greenhouse_job({"id": 2, "absolute_url": "https://x"}, "b")
        )


class TestGreenhouseFetch(unittest.TestCase):
    def _run(self, coro):
        return asyncio.run(coro)

    def test_fetch_success_and_log(self):
        c = GreenhouseConnector()
        cm, session = _patched(c, GH_PAYLOAD)
        with cm as gs:
            gs.return_value = session
            jobs = self._run(c.fetch_jobs(boards=["databricks"]) if False else c.fetch_jobs(query={"boards": ["databricks"]}))
        self.assertEqual(len(jobs), 3)
        self.assertEqual(c.fetch_log[0]["status"], "ok")
        self.assertEqual(c.fetch_log[0]["jobs"], 3)
        self.assertIsNone(c.last_error)

    def test_fetch_404_board_records_error_not_raise(self):
        c = GreenhouseConnector()
        cm, session = _patched(c, 404)
        with cm as gs:
            gs.return_value = session
            jobs = self._run(c.fetch_jobs(query={"boards": ["ghost-board"]}))
        self.assertEqual(jobs, [])
        self.assertEqual(c.fetch_log[0]["status"], "error")
        self.assertIn("404", c.fetch_log[0]["error"])

    def test_fetch_http_500(self):
        c = GreenhouseConnector()
        cm, session = _patched(c, 500)
        with cm as gs:
            gs.return_value = session
            jobs = self._run(c.fetch_jobs(query={"boards": ["b1"]}))
        self.assertEqual(jobs, [])
        self.assertIn("500", (c.last_error or ""))

    def test_fetch_network_error(self):
        c = GreenhouseConnector()
        cm, session = _patched(c, aiohttp.ClientError("boom"))
        with cm as gs:
            gs.return_value = session
            jobs = self._run(c.fetch_jobs(query={"boards": ["b1"]}))
        self.assertEqual(jobs, [])
        self.assertIsNotNone(c.last_error)

    def test_fetch_cache_avoids_second_request(self):
        c = GreenhouseConnector()
        cm, session = _patched(c, GH_PAYLOAD)
        with cm as gs:
            gs.return_value = session
            self._run(c.fetch_jobs(query={"boards": ["b1"]}))
            calls_after_first = session.get.call_count
            self._run(c.fetch_jobs(query={"boards": ["b1"]}))
            self.assertEqual(session.get.call_count, calls_after_first)  # cached

    def test_search_filter_client_side(self):
        c = GreenhouseConnector()
        cm, session = _patched(c, GH_PAYLOAD)
        with cm as gs:
            gs.return_value = session
            jobs = self._run(
                c.fetch_jobs(query={"boards": ["b1"], "q": "platform"})
            )
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].title, "Remote Platform Engineer")

    def test_limit_and_offset(self):
        c = GreenhouseConnector()
        cm, session = _patched(c, GH_PAYLOAD)
        with cm as gs:
            gs.return_value = session
            jobs = self._run(c.fetch_jobs(query={"boards": ["b1"]}, limit=2, offset=1))
        self.assertEqual(len(jobs), 2)
        self.assertEqual(jobs[0].title, "Remote Platform Engineer")

    def test_is_healthy_true(self):
        c = GreenhouseConnector()
        cm, session = _patched(c, GH_PAYLOAD)
        with cm as gs:
            gs.return_value = session
            self.assertTrue(self._run(c.is_healthy()))

    def test_is_healthy_false_on_404(self):
        c = GreenhouseConnector()
        cm, session = _patched(c, 404)
        with cm as gs:
            gs.return_value = session
            self.assertFalse(self._run(c.is_healthy()))

    def test_unhealthy_board_does_not_break_other_boards(self):
        """Two boards: first 404s, second works - jobs still collected."""
        c = GreenhouseConnector()
        session = MagicMock()

        ok_resp = MagicMock()
        ok_resp.status = 200
        ok_resp.json = AsyncMock(return_value=GH_PAYLOAD)
        ok_resp.__aenter__ = AsyncMock(return_value=ok_resp)
        ok_resp.__aexit__ = AsyncMock(return_value=False)

        not_found_resp = MagicMock()
        not_found_resp.status = 404
        not_found_resp.__aenter__ = AsyncMock(return_value=not_found_resp)
        not_found_resp.__aexit__ = AsyncMock(return_value=False)

        session.get = MagicMock(side_effect=[not_found_resp, ok_resp])

        with patch.object(c, "_get_session", new_callable=AsyncMock) as gs:
            gs.return_value = session
            jobs = self._run(c.fetch_jobs(query={"boards": ["bad", "good"]}))
        self.assertEqual(len(jobs), 3)
        statuses = [entry["status"] for entry in c.fetch_log]
        self.assertEqual(statuses, ["error", "ok"])


class TestGreenhouseSalary(unittest.TestCase):
    def test_plain_range(self):
        self.assertEqual(
            GreenhouseConnector._parse_salary_text("$60,000 - $80,000"),
            (60000, 80000, "USD"),
        )

    def test_k_suffix(self):
        self.assertEqual(
            GreenhouseConnector._parse_salary_text("$75k - $95k"), (75000, 95000, "USD")
        )

    def test_currency_symbols(self):
        self.assertEqual(GreenhouseConnector._parse_salary_text("€40k – €55k")[2], "EUR")
        self.assertEqual(GreenhouseConnector._parse_salary_text("₹5L - ₹8L")[2], "INR")

    def test_unparseable(self):
        self.assertEqual(
            GreenhouseConnector._parse_salary_text("Competitive"), (None, None, "USD")
        )
        self.assertEqual(GreenhouseConnector._parse_salary_text(None), (None, None, "USD"))


# ---------------------------------------------------------------------------
# Lever tests
# ---------------------------------------------------------------------------

class TestLeverBasics(unittest.TestCase):
    def test_registered_in_registry(self):
        ConnectorRegistry.register("lever", LeverConnector)
        self.assertIs(ConnectorRegistry.get_connector_class("lever"), LeverConnector)

    def test_default_companies(self):
        c = LeverConnector()
        self.assertEqual(c.name, "lever")
        self.assertIn("leverdemo", c._configured_companies(None))

    def test_query_companies_override(self):
        c = LeverConnector()
        self.assertEqual(c._configured_companies({"companies": ["acme"]}), ["acme"])

    def test_config_base_url_extraction(self):
        cfg = JobSourceConfigRead(
            id="l1", name="LV", source_type="api", base_url="acme,rocket"
        )
        c = LeverConnector(cfg)
        self.assertEqual(c._configured_companies(None), ["acme", "rocket"])


class TestLeverParsing(unittest.TestCase):
    def setUp(self):
        self.c = LeverConnector()

    def test_parse_full_job(self):
        job = self.c.parse_lever_job(LV_JOB, "leverdemo")
        self.assertIsNotNone(job)
        self.assertEqual(job.title, "Senior Backend Engineer")
        self.assertEqual(job.company_name, "Leverdemo")
        self.assertEqual(job.location, "San Francisco, CA")
        self.assertEqual(job.employment_type, "full-time")
        self.assertEqual(job.work_arrangement, "hybrid")
        self.assertFalse(job.is_remote)
        self.assertEqual(job.salary_min, 120000)
        self.assertEqual(job.salary_max, 160000)
        self.assertEqual(job.url, "https://jobs.lever.co/leverdemo/ad208490")
        self.assertEqual(job.application_url, "https://jobs.lever.co/leverdemo/ad208490/apply")
        self.assertEqual(
            job.posted_at,
            datetime.fromtimestamp(1788199939703 / 1000, tz=timezone.utc),
        )
        self.assertEqual(job.skills_required, ["Engineering"])

    def test_parse_remote_internship(self):
        job = self.c.parse_lever_job(LV_JOB_REMOTE, "leverdemo")
        self.assertIsNotNone(job)
        self.assertTrue(job.is_remote)
        self.assertEqual(job.work_arrangement, "remote")
        self.assertEqual(job.employment_type, "internship")
        self.assertIsNone(job.salary_min)

    def test_parse_minimal_missing_fields(self):
        job = self.c.parse_lever_job(LV_JOB_MINIMAL, "leverdemo")
        self.assertIsNotNone(job)
        self.assertIsNone(job.location)
        self.assertIsNone(job.employment_type)
        self.assertIsNone(job.salary_min)

    def test_parse_rejects_missing_title_or_url(self):
        self.assertIsNone(self.c.parse_lever_job({"id": "x", "text": "t"}, "c"))
        self.assertIsNone(self.c.parse_lever_job({"id": "x", "hostedUrl": "https://x"}, "c"))

    def test_bad_epoch_tolerated(self):
        raw = dict(LV_JOB_MINIMAL, createdAt="not-a-number")
        job = self.c.parse_lever_job(raw, "leverdemo")
        self.assertIsNotNone(job)
        self.assertIsNone(job.posted_at)

    def test_commitment_normalization(self):
        cases = {
            "Regular Full Time (Salary)": "full-time",
            "Part-Time": "part-time",
            "Contract": "contract",
            "Internship": "internship",
            "Freelance": "freelance",
            None: None,
            "": None,
        }
        for raw, expected in cases.items():
            self.assertEqual(LeverConnector._normalize_commitment(raw), expected)


class TestLeverFetch(unittest.TestCase):
    def _run(self, coro):
        return asyncio.run(coro)

    def test_fetch_success_and_log(self):
        c = LeverConnector()
        cm, session = _patched(c, LV_PAYLOAD)
        with cm as gs:
            gs.return_value = session
            jobs = self._run(c.fetch_jobs(query={"companies": ["leverdemo"]}))
        self.assertEqual(len(jobs), 3)
        self.assertEqual(c.fetch_log[0]["status"], "ok")
        self.assertIsNone(c.last_error)

    def test_fetch_404(self):
        c = LeverConnector()
        cm, session = _patched(c, 404)
        with cm as gs:
            gs.return_value = session
            jobs = self._run(c.fetch_jobs(query={"companies": ["ghost"]}))
        self.assertEqual(jobs, [])
        self.assertEqual(c.fetch_log[0]["status"], "error")
        self.assertIn("404", c.fetch_log[0]["error"])

    def test_fetch_network_error(self):
        c = LeverConnector()
        cm, session = _patched(c, aiohttp.ClientError("boom"))
        with cm as gs:
            gs.return_value = session
            jobs = self._run(c.fetch_jobs(query={"companies": ["acme"]}))
        self.assertEqual(jobs, [])
        self.assertIsNotNone(c.last_error)

    def test_fetch_invalid_payload_format(self):
        c = LeverConnector()
        cm, session = _patched(c, {"unexpected": "dict"})
        with cm as gs:
            gs.return_value = session
            jobs = self._run(c.fetch_jobs(query={"companies": ["acme"]}))
        self.assertEqual(jobs, [])
        self.assertIn("Unexpected response format", c.fetch_log[0]["error"])

    def test_fetch_cache(self):
        c = LeverConnector()
        cm, session = _patched(c, LV_PAYLOAD)
        with cm as gs:
            gs.return_value = session
            self._run(c.fetch_jobs(query={"companies": ["c1"]}))
            calls_after_first = session.get.call_count
            self._run(c.fetch_jobs(query={"companies": ["c1"]}))
            self.assertEqual(session.get.call_count, calls_after_first)

    def test_search_and_pagination(self):
        c = LeverConnector()
        cm, session = _patched(c, LV_PAYLOAD)
        with cm as gs:
            gs.return_value = session
            jobs = self._run(
                c.fetch_jobs(query={"companies": ["c1"], "q": "data"}, limit=1, offset=0)
            )
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].title, "Remote Data Scientist")

    def test_is_healthy(self):
        c = LeverConnector()
        cm, session = _patched(c, LV_PAYLOAD)
        with cm as gs:
            gs.return_value = session
            self.assertTrue(self._run(c.is_healthy()))

    def test_is_healthy_404(self):
        c = LeverConnector()
        cm, session = _patched(c, 404)
        with cm as gs:
            gs.return_value = session
            self.assertFalse(self._run(c.is_healthy()))


class TestLeverSalary(unittest.TestCase):
    def test_range(self):
        self.assertEqual(
            LeverConnector._parse_salary_text("$120k - $160k"), (120000, 160000, "USD")
        )

    def test_full_numbers(self):
        self.assertEqual(
            LeverConnector._parse_salary_text("$120,000 - $160,000"),
            (120000, 160000, "USD"),
        )

    def test_unparseable(self):
        self.assertEqual(
            LeverConnector._parse_salary_text("Negotiable"), (None, None, "USD")
        )
        self.assertEqual(LeverConnector._parse_salary_text(None), (None, None, "USD"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
