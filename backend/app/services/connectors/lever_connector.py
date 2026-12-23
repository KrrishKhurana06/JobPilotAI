"""Lever public postings connector for job discovery.

Lever exposes per-company PUBLIC postings APIs (no global search API):

    GET https://api.lever.co/v0/postings/{company}?mode=json

``{company}`` is the slug in the company's Lever board URL
(``https://jobs.lever.co/{company}``). Companies are configured via
(in priority order):

1. ``query['companies']``   - list of company slugs for this fetch
2. ``config.base_url``      - comma-separated company slugs
3. ``DEFAULT_COMPANIES``    - small starter set (documented below)

No API key is required. Attribution: jobs link back to the original
posting (``hostedUrl`` / ``applyUrl``).
"""

import asyncio
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional

import aiohttp

from .base_connector import BaseConnector
from ...schemas.connector_schemas import JobListingNormalized, JobSourceConfigRead


class LeverConnector(BaseConnector):
    """Connector for public Lever postings.

    Fetches each configured company independently, records per-company
    status in ``fetch_log``, and caches results to avoid repeat requests.
    """

    BASE_URL = "https://api.lever.co/v0/postings"

    # Starter set verified live (2026-12-19). Lever demo board.
    # Configure real companies via query['companies'] or config.base_url.
    DEFAULT_COMPANIES: List[str] = ["leverdemo"]

    CACHE_TTL_SECONDS = 300.0
    MAX_JOBS_PER_COMPANY = 200

    _SALARY_RE = re.compile(
        r"(?P<cur>[$€£₹])\s*"
        r"(?P<min>\d[\d,.]*\s*[kKmM]?)"
        r"(?:\s*[-–—to]+\s*"
        r"(?P<cur2>[$€£₹])?\s*"
        r"(?P<max>\d[\d,.]*\s*[kKmM]?))?"
    )
    _CURRENCY_BY_SYMBOL = {"$": "USD", "€": "EUR", "£": "GBP", "₹": "INR"}

    def __init__(self, config: Optional[JobSourceConfigRead] = None):
        super().__init__(config)
        if not config:
            self.name = "lever"
        self._session: Optional[aiohttp.ClientSession] = None
        self._session_loop: Optional[asyncio.AbstractEventLoop] = None
        self.fetch_log: List[Dict] = []
        self._cache: Dict[str, tuple] = {}

    # ------------------------------------------------------------------
    def _configured_companies(self, query: Optional[dict]) -> List[str]:
        if query and query.get("companies"):
            companies = query["companies"]
            if isinstance(companies, str):
                companies = [c.strip() for c in companies.split(",") if c.strip()]
            return [str(c).strip().lower() for c in companies if str(c).strip()]
        if self.config and self.config.base_url:
            tokens = []
            for part in self.config.base_url.split(","):
                part = part.strip().rstrip("/")
                if not part:
                    continue
                token = part.rstrip("/").split("/")[-1]
                if token and token != "postings":
                    tokens.append(token.lower())
            if tokens:
                return tokens
        return list(self.DEFAULT_COMPANIES)

    # ------------------------------------------------------------------
    async def _get_session(self) -> aiohttp.ClientSession:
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
                    pass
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
        if self._session and not self._session.closed:
            await self._session.close()

    async def is_healthy(self) -> bool:
        companies = self._configured_companies(None)
        if not companies:
            self.last_error = "No Lever company slugs configured"
            return False
        try:
            session = await self._get_session()
            url = f"{self.BASE_URL}/{companies[0]}"
            async with session.get(url, params={"mode": "json"}) as response:
                if response.status == 404:
                    self.last_error = f"Company '{companies[0]}' not found (404)"
                    return False
                if response.status != 200:
                    self.last_error = f"API error: {response.status}"
                    return False
                data = await response.json()
                return isinstance(data, list)
        except Exception as e:
            self.last_error = str(e)
            return False

    # ------------------------------------------------------------------
    async def fetch_jobs(
        self,
        query: Optional[dict] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[JobListingNormalized]:
        """Fetch postings across configured Lever company boards.

        Args:
            query: optional ``{'companies': [...]}`` override and
                ``{'q': ...}`` client-side search filter.
            limit: max jobs returned (after offset and filtering).
            offset: number of jobs to skip.

        Per-company outcomes recorded in ``self.fetch_log``.
        """
        companies = self._configured_companies(query)
        self.fetch_log = []

        collected: List[JobListingNormalized] = []
        for i, company in enumerate(companies):
            if i > 0:
                await asyncio.sleep(min(self.get_rate_limit_delay(), 5.0))
            company_jobs, error = await self._fetch_company(company)
            if error:
                self.fetch_log.append(
                    {"company": company, "status": "error", "jobs": 0, "error": error}
                )
                self.last_error = f"{company}: {error}"
            else:
                self.fetch_log.append(
                    {"company": company, "status": "ok", "jobs": len(company_jobs), "error": None}
                )
                collected.extend(company_jobs)

        if any(entry["status"] == "ok" for entry in self.fetch_log):
            self.last_scraped_at = datetime.utcnow()
            self.last_error = None

        search_term = str((query or {}).get("q") or "").strip().lower()
        if search_term:
            collected = [
                j for j in collected
                if search_term in j.title.lower()
                or search_term in j.company_name.lower()
                or search_term in (j.description or "").lower()
                or any(search_term in s.lower() for s in (j.skills_required or []))
            ]

        end = offset + max(0, int(limit))
        return collected[offset:end]

    async def _fetch_company(self, company: str):
        import time

        cached = self._cache.get(company)
        now = time.monotonic()
        if cached and (now - cached[0]) < self.CACHE_TTL_SECONDS:
            return cached[1], None

        try:
            session = await self._get_session()
            url = f"{self.BASE_URL}/{company}"
            async with session.get(url, params={"mode": "json"}) as response:
                if response.status == 404:
                    return [], f"Company '{company}' not found (404)"
                if response.status == 429:
                    return [], "Rate limited (429)"
                if response.status != 200:
                    return [], f"API error: {response.status}"
                data = await response.json()
        except Exception as e:
            return [], f"Fetch failed: {e}"

        if not isinstance(data, list):
            return [], "Unexpected response format (expected list)"

        jobs: List[JobListingNormalized] = []
        for raw in data[: self.MAX_JOBS_PER_COMPANY]:
            normalized = self.parse_lever_job(raw, company)
            if normalized:
                jobs.append(normalized)

        self._cache[company] = (now, jobs)
        return jobs, None

    # ------------------------------------------------------------------
    def parse_lever_job(self, raw_job: dict, company: str) -> Optional[JobListingNormalized]:
        """Parse one Lever posting into the normalized schema."""
        try:
            title = (raw_job.get("text") or "").strip()
            url = (raw_job.get("hostedUrl") or raw_job.get("applyUrl") or "").strip()
            if not title or not url:
                return None

            categories = raw_job.get("categories") or {}
            location = (categories.get("location") or "").strip() or None
            commitment = (categories.get("commitment") or "").strip() or None
            department = (categories.get("department") or "").strip() or None

            employment_type = self._normalize_commitment(commitment)

            workplace = str(raw_job.get("workplaceType") or "").strip().lower()
            arrangement_map = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite"}
            work_arrangement = arrangement_map.get(workplace)
            if work_arrangement is None and location and "remote" in location.lower():
                work_arrangement = "remote"
            is_remote = work_arrangement == "remote"

            posted_at = self._parse_epoch_ms(raw_job.get("createdAt"))

            salary_min, salary_max, currency = self._parse_salary_text(
                raw_job.get("salaryRange")
            )

            description = (raw_job.get("description") or raw_job.get("descriptionPlain") or "")
            skills = [department] if department else []

            country = (raw_job.get("country") or "").strip() or None

            return JobListingNormalized(
                source_name=self.name,
                external_id=str(raw_job.get("id")) if raw_job.get("id") is not None else None,
                title=title,
                company_name=company.title(),
                location=location,
                country=country,
                is_remote=is_remote,
                work_arrangement=work_arrangement or ("onsite" if location else None),
                job_type=employment_type,
                employment_type=employment_type,
                description=description,
                skills_required=skills,
                skills_preferred=[],
                salary_min=salary_min,
                salary_max=salary_max,
                salary_currency=currency,
                url=url,
                posted_at=posted_at,
                application_url=(raw_job.get("applyUrl") or url),
                source_metadata={
                    "company": company,
                    "department": department,
                    "team": categories.get("team"),
                    "allLocations": categories.get("allLocations"),
                    "workplaceType": raw_job.get("workplaceType"),
                    "salaryRange": raw_job.get("salaryRange"),
                },
            )
        except Exception as e:
            self.last_error = f"Parse error: {e}"
            return None

    @staticmethod
    def _normalize_commitment(commitment: Optional[str]) -> Optional[str]:
        """Lever commitments like 'Regular Full Time (Salary)' -> full-time."""
        if not commitment:
            return None
        v = commitment.strip().lower()
        if "intern" in v:
            return "internship"
        if "part" in v:
            return "part-time"
        if "contract" in v:
            return "contract"
        if "freelance" in v:
            return "freelance"
        if "temporary" in v:
            return "contract"
        if "full" in v:
            return "full-time"
        return v or None

    @staticmethod
    def _parse_epoch_ms(value) -> Optional[datetime]:
        """Lever createdAt is epoch milliseconds."""
        if value is None:
            return None
        try:
            ms = int(value)
            return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)
        except (ValueError, TypeError, OSError, OverflowError):
            return None

    @classmethod
    def _parse_salary_text(cls, text):
        """Parse Lever salaryRange strings like '$120k - $160k'."""
        if not text or not isinstance(text, str):
            return (None, None, "USD")
        match = cls._SALARY_RE.search(text)
        if not match:
            return (None, None, "USD")

        def to_int(val: str) -> Optional[int]:
            val = val.strip().lower().replace(",", "")
            mult = 1_000_000 if val.endswith("m") else (1000 if val.endswith("k") else 1)
            val = val.rstrip("km")
            try:
                return int(float(val) * mult)
            except ValueError:
                return None

        currency = cls._CURRENCY_BY_SYMBOL.get(match.group("cur"), "USD")
        salary_min = to_int(match.group("min"))
        salary_max = to_int(match.group("max")) if match.group("max") else None
        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            salary_min, salary_max = salary_max, salary_min
        return (salary_min, salary_max, currency)

