"""Remotive API Connector for job discovery.

Remotive publishes a free, unauthenticated public API:
    GET https://remotive.com/api/remote-jobs
    GET https://remotive.com/api/remote-jobs/categories

Documented query parameters: ``category``, ``search``, ``limit``,
``company_name``. The API does not support server-side offset pagination,
so this connector enforces ``limit``/``offset`` client-side.

Note: the live API currently ignores its query parameters and returns a
fixed dataset (verified 2026-12-19), so filtering, slicing and search are
also applied client-side here to guarantee correct behavior regardless of
server-side support.

Rate-limit guidance from Remotive: no more than ~2 requests/minute.
"""

import asyncio
import re
from datetime import datetime
from typing import List, Optional

import aiohttp

from .base_connector import BaseConnector
from ...schemas.connector_schemas import JobListingNormalized, JobSourceConfigRead


class RemotiveConnector(BaseConnector):
    """Connector for the Remotive public remote-jobs API.

    No API key is required. All Remotive jobs are remote, so every parsed
    job is normalized with ``is_remote=True`` and
    ``work_arrangement='remote'``.
    """

    BASE_URL = "https://remotive.com/api/remote-jobs"
    CATEGORIES_URL = "https://remotive.com/api/remote-jobs/categories"

    # Map Remotive category slugs/names to our canonical experience levels
    # is not applicable (Remotive has no experience field), but job_type
    # uses Remotive's own vocabulary: full_time, part_time, contract, etc.

    _SALARY_RE = re.compile(
        r"(?P<cur>[$€£₹])\s*"
        r"(?P<min>\d[\d,.]*\s*[kK]?)"
        r"(?:\s*[-–—to]+\s*"
        r"(?P<cur2>[$€£₹])?\s*"
        r"(?P<max>\d[\d,.]*\s*[kK]?))?"
    )

    _CURRENCY_BY_SYMBOL = {"$": "USD", "€": "EUR", "£": "GBP", "₹": "INR"}

    def __init__(self, config: Optional[JobSourceConfigRead] = None):
        super().__init__(config)
        if not config:
            # Registry key as default source_name (nicer than class name)
            self.name = "remotive"
        self._session: Optional[aiohttp.ClientSession] = None
        self._session_loop: Optional[asyncio.AbstractEventLoop] = None
        # Respect Remotive's rate guidance (2 req/min) unless overridden
        if not (config and config.rate_limit and config.rate_limit != 60):
            self.rate_limit = 2

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create the aiohttp session bound to the running loop.

        aiohttp sessions are bound to the event loop that created them.
        This connector may be called from different loops (e.g. a health
        check in one ``asyncio.run`` / worker thread and a fetch in
        another), so a cached session from a different (possibly closed)
        loop must be discarded and recreated.
        """
        loop = asyncio.get_running_loop()
        if (
            self._session is None
            or self._session.closed
            or self._session_loop is not loop
        ):
            if self._session is not None and not self._session.closed:
                try:
                    await self._session.close()
                except Exception:
                    pass  # session belonged to a dead loop
            timeout = aiohttp.ClientTimeout(total=30)
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                headers={
                    "User-Agent": "JobPilotAI/1.0 (job discovery connector)",
                    "Accept": "application/json",
                },
            )
            self._session_loop = loop
        return self._session

    async def close(self) -> None:
        """Close the aiohttp session."""
        if self._session and not self._session.closed:
            await self._session.close()

    async def is_healthy(self) -> bool:
        """Check that the Remotive API is reachable and returns valid JSON."""
        try:
            session = await self._get_session()
            async with session.get(self.BASE_URL, params={"limit": 1}) as response:
                if response.status != 200:
                    self.last_error = f"API error: {response.status}"
                    return False
                data = await response.json()
                return isinstance(data, dict) and "jobs" in data
        except Exception as e:
            self.last_error = str(e)
            return False

    async def fetch_jobs(
        self,
        query: Optional[dict] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[JobListingNormalized]:
        """Fetch and normalize jobs from Remotive.

        Args:
            query: Optional dict with keys ``q`` (search term),
                ``category`` (Remotive category slug or name) and/or
                ``company_name`` (partial, case-insensitive match).
            limit: Maximum number of jobs to return (after offset).
            offset: Number of jobs to skip (client-side pagination).

        Returns:
            List of normalized job listings. On HTTP or parse failure an
            empty list is returned and ``self.last_error`` is set.
        """
        query = query or {}
        jobs: List[JobListingNormalized] = []

        params = {}
        if query.get("q"):
            params["search"] = query["q"]
        if query.get("category"):
            params["category"] = query["category"]
        if query.get("company_name"):
            params["company_name"] = query["company_name"]

        try:
            session = await self._get_session()
            async with session.get(self.BASE_URL, params=params) as response:
                if response.status != 200:
                    self.last_error = f"API error: {response.status}"
                    return jobs
                data = await response.json()
        except Exception as e:
            self.last_error = f"Fetch failed: {e}"
            return jobs

        raw_jobs = data.get("jobs") or []
        for raw_job in raw_jobs:
            normalized = self.parse_remotive_job(raw_job)
            if normalized:
                jobs.append(normalized)

        self.last_scraped_at = datetime.utcnow()
        self.last_error = None

        # Client-side search filtering (server may ignore 'search')
        search_term = str(query.get("q") or "").strip().lower()
        if search_term:
            jobs = [
                j for j in jobs
                if search_term in j.title.lower()
                or search_term in j.company_name.lower()
                or search_term in (j.description or "").lower()
                or any(search_term in s.lower() for s in (j.skills_required or []))
            ]

        # Client-side category filtering (server may ignore 'category')
        category_term = str(query.get("category") or "").strip().lower()
        if category_term:
            jobs = [
                j for j in jobs
                if category_term in (j.source_metadata or {}).get("category", "").lower()
                or category_term in (j.employment_type or "").lower()
            ]

        # Client-side pagination (API has no offset support)
        end = offset + max(0, int(limit))
        return jobs[offset:end]

    def parse_remotive_job(self, raw_job: dict) -> Optional[JobListingNormalized]:
        """Parse one Remotive job object into the normalized schema."""
        try:
            title = (raw_job.get("title") or "").strip()
            company = (raw_job.get("company_name") or "").strip()
            url = (raw_job.get("url") or "").strip()
            description = raw_job.get("description") or ""

            if not title or not url:
                # A listing without a title or link cannot be applied to
                return None

            salary_min, salary_max, currency = self._parse_salary(
                raw_job.get("salary")
            )

            posted_at = None
            pub = raw_job.get("publication_date")
            if pub:
                try:
                    posted_at = datetime.fromisoformat(str(pub).replace("Z", "+00:00"))
                except ValueError:
                    posted_at = None

            tags = raw_job.get("tags") or []
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]

            job_type = self._normalize_job_type(raw_job.get("job_type"))

            return JobListingNormalized(
                source_name=self.name,
                external_id=str(raw_job.get("id")) if raw_job.get("id") is not None else None,
                title=title,
                company_name=company,
                location=raw_job.get("candidate_required_location") or None,
                country=None,  # Remotive gives free-form location, not ISO codes
                is_remote=True,
                work_arrangement="remote",
                job_type=job_type,
                employment_type=job_type,
                description=description,
                requirements=None,
                skills_required=list(tags),
                skills_preferred=[],
                salary_min=salary_min,
                salary_max=salary_max,
                salary_currency=currency,
                url=url,
                posted_at=posted_at,
                application_url=url,
                source_metadata={
                    "category": raw_job.get("category"),
                    "company_logo": raw_job.get("company_logo"),
                    "tags": tags,
                    "salary_raw": raw_job.get("salary"),
                },
            )
        except Exception as e:
            self.last_error = f"Parse error: {e}"
            return None

    @staticmethod
    def _normalize_job_type(raw_type: Optional[str]) -> Optional[str]:
        """Normalize Remotive job_type vocabulary to our canonical forms."""
        if not raw_type:
            return None
        t = str(raw_type).strip().lower().replace("-", "_").replace(" ", "_")
        mapping = {
            "full_time": "full-time",
            "part_time": "part-time",
            "contract": "contract",
            "contractor": "contract",
            "internship": "internship",
            "freelance": "freelance",
            "temporary": "contract",
            "other": None,
        }
        return mapping.get(t, t)

    def _parse_salary(self, salary_raw) -> tuple:
        """Parse Remotive's free-text salary (e.g. '$75k - $95k').

        Returns (salary_min, salary_max, currency); None values when the
        salary cannot be parsed. 'k'/'K' suffixes are expanded (75k -> 75000).
        """
        if not salary_raw or not isinstance(salary_raw, str):
            return (None, None, "USD")

        match = self._SALARY_RE.search(salary_raw)
        if not match:
            return (None, None, "USD")

        def _to_int(value: str) -> Optional[int]:
            value = value.strip().lower().replace(",", "")
            multiplier = 1000 if value.endswith("k") else 1
            value = value.rstrip("k")
            try:
                number = float(value)
            except ValueError:
                return None
            return int(number * multiplier)

        currency = self._CURRENCY_BY_SYMBOL.get(match.group("cur"), "USD")
        salary_min = _to_int(match.group("min"))
        salary_max = _to_int(match.group("max")) if match.group("max") else None

        # Sanity: swap if reversed, drop implausible values
        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            salary_min, salary_max = salary_max, salary_min
        if salary_min is not None and salary_min > 2_000_000:
            salary_min = None
        if salary_max is not None and salary_max > 2_000_000:
            salary_max = None

        return (salary_min, salary_max, currency)

