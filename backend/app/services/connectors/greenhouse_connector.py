"""Greenhouse public job board connector for job discovery.

Greenhouse exposes per-company PUBLIC job boards (no global search API):

    GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs
    GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true

The ``{board_token}`` is the slug in the company's board URL
(``https://job-boards.greenhouse.io/{board_token}/``). Boards are
configured via (in priority order):

1. ``query['boards']``      - list of board tokens for this fetch
2. ``config.base_url``      - comma-separated board tokens
3. ``DEFAULT_BOARDS``       - small starter set (documented below)

No API key is required. Attribution: jobs link back to the original
posting on the company's board (``absolute_url``).
"""

import asyncio
import html as html_lib
import re
import urllib.parse
from datetime import datetime, timezone
from typing import Dict, List, Optional

import aiohttp

from .base_connector import BaseConnector
from ...schemas.connector_schemas import JobListingNormalized, JobSourceConfigRead


class GreenhouseConnector(BaseConnector):
    """Connector for public Greenhouse job boards.

    Fetches each configured board independently and records per-board
    status in ``fetch_log`` so one broken board never fails the fetch.
    Results are cached for ``CACHE_TTL_SECONDS`` to avoid repeated
    unnecessary API requests (Remotive/Adzuna style rate courtesy).
    """

    BASE_URL = "https://boards-api.greenhouse.io/v1/boards"

    # Small starter set of public boards verified live (2026-12-19).
    # Configure real boards via query['boards'] or config.base_url.
    DEFAULT_BOARDS: List[str] = ["databricks", "figma", "stripe"]

    CACHE_TTL_SECONDS = 300.0
    MAX_JOBS_PER_BOARD = 200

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
            self.name = "greenhouse"
        self._session: Optional[aiohttp.ClientSession] = None
        self._session_loop: Optional[asyncio.AbstractEventLoop] = None
        self.fetch_log: List[Dict] = []
        self._cache: Dict[str, tuple] = {}  # board -> (monotonic_ts, jobs)

    # ------------------------------------------------------------------
    # Configuration helpers
    # ------------------------------------------------------------------
    def _configured_boards(self, query: Optional[dict]) -> List[str]:
        """Resolve board tokens: query override > config.base_url > defaults."""
        if query and query.get("boards"):
            boards = query["boards"]
            if isinstance(boards, str):
                boards = [b.strip() for b in boards.split(",") if b.strip()]
            return [str(b).strip().lower() for b in boards if str(b).strip()]
        if self.config and self.config.base_url:
            # base_url may be comma-separated tokens or full board URLs
            tokens = []
            for part in self.config.base_url.split(","):
                part = part.strip().rstrip("/")
                if not part:
                    continue
                segments = [s for s in part.split("/") if s]
                token = segments[-1] if segments else ""
                if token in ("jobs", "") and len(segments) >= 2:
                    # Full board URL like .../boards/{token}/jobs
                    token = segments[-2]
                if token and token != "jobs":
                    tokens.append(token.lower())
            if tokens:
                return tokens
        return list(self.DEFAULT_BOARDS)

    # ------------------------------------------------------------------
    # HTTP plumbing (loop-aware session like the other connectors)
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
        """Probe the first configured board."""
        boards = self._configured_boards(None)
        if not boards:
            self.last_error = "No Greenhouse board tokens configured"
            return False
        try:
            session = await self._get_session()
            url = f"{self.BASE_URL}/{boards[0]}/jobs"
            async with session.get(url, params={"content": "false"}) as response:
                if response.status == 404:
                    self.last_error = f"Board '{boards[0]}' not found (404)"
                    return False
                if response.status != 200:
                    self.last_error = f"API error: {response.status}"
                    return False
                data = await response.json()
                return isinstance(data, dict) and "jobs" in data
        except Exception as e:
            self.last_error = str(e)
            return False

    # ------------------------------------------------------------------
    # Fetch
    # ------------------------------------------------------------------
    async def fetch_jobs(
        self,
        query: Optional[dict] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[JobListingNormalized]:
        """Fetch jobs across all configured boards.

        Args:
            query: optional ``{'boards': [...]}`` to override the boards
                for this call, and ``{'q': ...}`` for client-side filtering.
            limit: max jobs returned (after offset and filtering).
            offset: number of jobs to skip.

        Per-board outcomes are recorded in ``self.fetch_log``:
            ``{'board', 'status', 'jobs', 'error'}``.
        """
        boards = self._configured_boards(query)
        self.fetch_log = []

        collected: List[JobListingNormalized] = []
        for i, board in enumerate(boards):
            if i > 0:
                # Courtesy delay between board requests
                await asyncio.sleep(min(self.get_rate_limit_delay(), 5.0))
            board_jobs, error = await self._fetch_board(board)
            if error:
                self.fetch_log.append(
                    {"board": board, "status": "error", "jobs": 0, "error": error}
                )
                self.last_error = f"{board}: {error}"
            else:
                self.fetch_log.append(
                    {"board": board, "status": "ok", "jobs": len(board_jobs), "error": None}
                )
                collected.extend(board_jobs)

        if any(entry["status"] == "ok" for entry in self.fetch_log):
            self.last_scraped_at = datetime.utcnow()
            self.last_error = None

        # Optional client-side search filter
        search_term = str((query or {}).get("q") or "").strip().lower()
        if search_term:
            collected = [
                j for j in collected
                if search_term in j.title.lower()
                or search_term in j.company_name.lower()
                or search_term in (j.description or "").lower()
                or any(search_term in s.lower() for s in (j.skills_required or []))
            ]

        # Client-side pagination (board API has no offset)
        end = offset + max(0, int(limit))
        return collected[offset:end]

    async def _fetch_board(self, board: str):
        """Fetch one board with TTL caching. Returns (jobs, error)."""
        import time

        cached = self._cache.get(board)
        now = time.monotonic()
        if cached and (now - cached[0]) < self.CACHE_TTL_SECONDS:
            return cached[1], None

        try:
            session = await self._get_session()
            url = f"{self.BASE_URL}/{board}/jobs"
            async with session.get(url, params={"content": "true"}) as response:
                if response.status == 404:
                    return [], f"Board '{board}' not found (404)"
                if response.status == 429:
                    return [], "Rate limited (429)"
                if response.status != 200:
                    return [], f"API error: {response.status}"
                data = await response.json()
        except Exception as e:
            return [], f"Fetch failed: {e}"

        raw_jobs = data.get("jobs") or []
        jobs: List[JobListingNormalized] = []
        for raw in raw_jobs[: self.MAX_JOBS_PER_BOARD]:
            normalized = self.parse_greenhouse_job(raw, board)
            if normalized:
                jobs.append(normalized)

        self._cache[board] = (now, jobs)
        return jobs, None

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------
    def parse_greenhouse_job(
        self, raw_job: dict, board: str
    ) -> Optional[JobListingNormalized]:
        """Parse one Greenhouse posting into the normalized schema."""
        try:
            title = (raw_job.get("title") or "").strip()
            url = (raw_job.get("absolute_url") or "").strip()
            if not title or not url:
                return None

            company = (
                (raw_job.get("company_name") or "").strip() or board.title()
            )

            location_obj = raw_job.get("location") or {}
            location = (location_obj.get("name") or "").strip() or None

            content = self._decode_content(raw_job.get("content"))
            departments = [
                d.get("name") for d in (raw_job.get("departments") or [])
                if d.get("name")
            ]
            offices = [
                o.get("name") for o in (raw_job.get("offices") or [])
                if o.get("name")
            ]

            posted_at = self._parse_timestamp(
                raw_job.get("first_published") or raw_job.get("updated_at")
            )

            metadata = raw_job.get("metadata") or []
            employment_type = self._extract_employment_type(metadata)
            salary_min, salary_max, currency = self._parse_metadata_salary(metadata)

            is_remote = bool(location and "remote" in location.lower())

            return JobListingNormalized(
                source_name=self.name,
                external_id=str(raw_job.get("id")) if raw_job.get("id") is not None else None,
                title=title,
                company_name=company,
                location=location,
                country=None,  # Greenhouse gives free-form location text
                is_remote=is_remote,
                work_arrangement="remote" if is_remote else ("onsite" if location else None),
                job_type=employment_type,
                employment_type=employment_type,
                description=content or "",
                skills_required=departments,  # departments are the closest tag signal
                skills_preferred=[],
                salary_min=salary_min,
                salary_max=salary_max,
                salary_currency=currency,
                url=url,
                posted_at=posted_at,
                application_url=url,
                source_metadata={
                    "board": board,
                    "updated_at": raw_job.get("updated_at"),
                    "requisition_id": raw_job.get("requisition_id"),
                    "offices": offices,
                    "departments": departments,
                    "application_deadline": raw_job.get("application_deadline"),
                },
            )
        except Exception as e:
            self.last_error = f"Parse error: {e}"
            return None

    @staticmethod
    def _decode_content(content: Optional[str]) -> str:
        """Greenhouse content is HTML-escaped and sometimes URL-encoded.

        Decode URL-encoding first (when present), then unescape HTML
        entities, leaving clean HTML for display.
        """
        if not content:
            return ""
        text = content.strip()
        if text.startswith("%3C") or text.startswith("%3c") or "%3C" in text[:50]:
            try:
                text = urllib.parse.unquote(text)
            except Exception:
                pass
        if "&lt;" in text or "&amp;" in text:
            try:
                text = html_lib.unescape(text)
            except Exception:
                pass
        return text

    @staticmethod
    def _parse_timestamp(value) -> Optional[datetime]:
        if not value:
            return None
        try:
            return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None

    @staticmethod
    def _extract_employment_type(metadata) -> Optional[str]:
        """Pull an employment type out of Greenhouse board metadata."""
        if not isinstance(metadata, list):
            return None
        for entry in metadata:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name") or "").lower()
            value = str(entry.get("value") or "").strip()
            if not value:
                continue
            if name in ("employment type", "employmenttype", "job type", "type"):
                return GreenhouseConnector._normalize_employment_type(value)
        return None

    @staticmethod
    def _normalize_employment_type(value: str) -> Optional[str]:
        v = value.strip().lower()
        if "intern" in v:
            return "internship"
        if "part" in v:
            return "part-time"
        if "contract" in v or "temporary" in v:
            return "contract"
        if "freelance" in v:
            return "freelance"
        if "full" in v:
            return "full-time"
        return v or None

    @staticmethod
    def _parse_metadata_salary(metadata):
        """Extract (min, max, currency) from compensation metadata if present."""
        if not isinstance(metadata, list):
            return (None, None, "USD")
        for entry in metadata:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name") or "").lower()
            if "compensation" not in name and "salary" not in name:
                continue
            value = str(entry.get("value") or "")
            parsed = GreenhouseConnector._parse_salary_text(value)
            if parsed[0] is not None:
                return parsed
        return (None, None, "USD")

    @classmethod
    def _parse_salary_text(cls, text: str):
        """Parse free-text salary like '$75k - $95k' or '€60,000-80,000'."""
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

