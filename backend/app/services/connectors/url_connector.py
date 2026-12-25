"""URL-based Job Connector for user-submitted job listing URLs.

Fetches individual job pages submitted by users. Extracts job details
from the HTML using heuristics and meta tags. Does not bypass
authentication, paywalls, or anti-bot protections — if a page requires
login or blocks bots, it is reported as unavailable.

This connector is intentionally conservative: it only reads publicly
accessible HTML and never executes JavaScript, submits forms, or
interacts with CAPTCHAs.

Uses only Python standard library for HTML parsing (no external dependencies).
"""

import asyncio
import html as html_lib
import json
import re
import urllib.parse
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import List, Optional

import aiohttp

from .base_connector import BaseConnector
from ...schemas.connector_schemas import JobListingNormalized, JobSourceConfigRead


class _JobHTMLParser(HTMLParser):
    """Extracts job-relevant fields from HTML using tag/attribute heuristics."""

    def __init__(self):
        super().__init__()
        self.title = None
        self.company = None
        self.description_parts = []
        self.location = None
        self.posted_at = None
        self._in_title = False
        self._in_h1 = False
        self._in_main = False
        self._in_article = False
        self._meta_props = {}
        self._ld_json_blocks = []
        self._current_script_type = None
        self._script_text = []

    def handle_starttag(self, tag, attrs):
        attr_dict = dict(attrs)
        tag_lower = tag.lower()

        # Open Graph / meta tags
        if tag_lower == "meta":
            prop = attr_dict.get("property") or attr_dict.get("name")
            content = attr_dict.get("content")
            if prop and content:
                key = prop.lower()
                if key in (
                    "og:title",
                    "og:site_name",
                    "application-name",
                    "author",
                    "article:published_time",
                    "datepublished",
                    "publish_date",
                    "description",
                ):
                    self._meta_props[key] = content

        # JSON-LD
        if tag_lower == "script":
            stype = attr_dict.get("type", "")
            if "application/ld+json" in stype.lower():
                self._current_script_type = "ld+json"
                self._script_text = []

        # Structural tracking for text extraction
        if tag_lower == "title":
            self._in_title = True
        if tag_lower == "h1":
            self._in_h1 = True
        if tag_lower == "main":
            self._in_main = True
        if tag_lower == "article":
            self._in_article = True

    def handle_endtag(self, tag):
        tag_lower = tag.lower()
        if tag_lower == "title":
            self._in_title = False
        if tag_lower == "h1":
            self._in_h1 = False
        if tag_lower == "main":
            self._in_main = False
        if tag_lower == "article":
            self._in_article = False
        if tag_lower == "script" and self._current_script_type == "ld+json":
            text = "".join(self._script_text).strip()
            if text:
                try:
                    self._ld_json_blocks.append(json.loads(text))
                except Exception:
                    pass
            self._current_script_type = None
            self._script_text = []

    def handle_data(self, data):
        if self._current_script_type == "ld+json":
            self._script_text.append(data)
            return

        text = data.strip()
        if not text:
            return

        if self._in_title and not self.title:
            self.title = text
        if self._in_h1 and not self.title:
            self.title = text

        # Collect main article text for description
        if self._in_main or self._in_article:
            if len(text) > 20:
                self.description_parts.append(text)

    def get_description(self, max_chars: int = 5000) -> Optional[str]:
        text = " ".join(self.description_parts)
        text = html_lib.unescape(re.sub(r"\s+", " ", text)).strip()
        return text[:max_chars] if text else None

    def get_ld_json(self) -> List[dict]:
        return self._ld_json_blocks


class UrlConnector(BaseConnector):
    """Connector for user-submitted job URLs."""

    DEFAULT_USER_AGENT = "JobPilotAI/1.0 (job discovery connector; contact: admin@example.com)"
    REQUEST_TIMEOUT = 30

    def __init__(self, config: Optional[JobSourceConfigRead] = None):
        super().__init__(config)
        if not config:
            self.name = "url"
        self._session: Optional[aiohttp.ClientSession] = None
        self._session_loop: Optional[asyncio.AbstractEventLoop] = None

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
            timeout = aiohttp.ClientTimeout(total=self.REQUEST_TIMEOUT)
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                headers={
                    "User-Agent": self.DEFAULT_USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                },
            )
            self._session_loop = loop
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def is_healthy(self) -> bool:
        """URL connector has no persistent endpoint to check."""
        return True

    async def fetch_jobs(
        self,
        query: Optional[dict] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[JobListingNormalized]:
        """Fetch and normalize jobs from user-submitted URLs.

        The `query` dict may contain:
        - ``urls``: list of job URLs to fetch
        - ``url``: single job URL
        """
        query = query or {}
        urls: List[str] = []

        if query.get("urls"):
            urls = [str(u).strip() for u in query["urls"] if str(u).strip()]
        elif query.get("url"):
            urls = [str(query["url"]).strip()]

        if not urls:
            return []

        end = offset + max(0, int(limit))
        urls = urls[offset:end]

        jobs: List[JobListingNormalized] = []
        for url in urls:
            try:
                job = await self._fetch_single(url)
                if job:
                    jobs.append(job)
            except Exception as e:
                self.last_error = f"Failed to fetch {url}: {e}"
                continue

        self.last_error = None
        return jobs

    async def _fetch_single(self, url: str) -> Optional[JobListingNormalized]:
        """Fetch one job URL and normalize it."""
        if not url:
            return None

        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        try:
            session = await self._get_session()
            async with session.get(url) as response:
                if response.status != 200:
                    self.last_error = f"HTTP {response.status} for {url}"
                    return None
                content_type = response.headers.get("Content-Type", "")
                if "text/html" not in content_type:
                    self.last_error = f"Non-HTML content type: {content_type}"
                    return None
                html = await response.text()

            return self._parse_html(url, html)

        except asyncio.TimeoutError:
            self.last_error = f"Timeout fetching {url}"
            return None
        except aiohttp.ClientError as e:
            self.last_error = f"Client error for {url}: {e}"
            return None
        except Exception as e:
            self.last_error = f"Unexpected error for {url}: {e}"
            return None

    def _parse_html(self, url: str, html: str) -> Optional[JobListingNormalized]:
        """Parse HTML into a normalized job listing using heuristics."""
        parser = _JobHTMLParser()
        try:
            parser.feed(html)
        except Exception:
            pass

        title = parser.title or parser._meta_props.get("og:title")
        if not title:
            return None

        company = self._extract_company_from_ld(parser.get_ld_json())
        if not company:
            company = parser._meta_props.get("og:site_name") or parser._meta_props.get("application-name") or parser._meta_props.get("author")

        description = parser.get_description()
        if not description:
            description = parser._meta_props.get("description")

        location = self._extract_location_from_ld(parser.get_ld_json())

        # Extract skills from text
        text_content = f"{title} {company or ''} {description or ''}"
        skills = self._extract_skills(text_content)

        # Detect remote
        is_remote = self._detect_remote(text_content)

        # Posted date
        posted_at = None
        for key in ("article:published_time", "datepublished", "publish_date"):
            if key in parser._meta_props:
                posted_at = self._parse_date(parser._meta_props[key])
                break

        return JobListingNormalized(
            source_name=self.name,
            external_id=url,
            title=title.strip(),
            company_name=company.strip() if company else "Unknown",
            location=location,
            country=None,
            is_remote=is_remote,
            work_arrangement="remote" if is_remote else None,
            job_type=None,
            employment_type=None,
            experience_level=None,
            description=description,
            requirements=None,
            skills_required=skills,
            skills_preferred=[],
            salary_min=None,
            salary_max=None,
            salary_currency=None,
            url=url,
            application_url=url,
            posted_at=posted_at,
            source_metadata={
                "submitted_url": url,
                "html_length": len(html),
            },
        )

    def _extract_company_from_ld(self, ld_blocks: List[dict]) -> Optional[str]:
        for block in ld_blocks:
            if isinstance(block, dict):
                org = block.get("hiringOrganization")
                if isinstance(org, dict):
                    return org.get("name", "").strip()
                if isinstance(org, str):
                    return org.strip()
        return None

    def _extract_location_from_ld(self, ld_blocks: List[dict]) -> Optional[str]:
        for block in ld_blocks:
            if isinstance(block, dict):
                if block.get("@type") in ("JobPosting", "JobListing"):
                    loc = block.get("jobLocation")
                    if isinstance(loc, dict):
                        addr = loc.get("address", {})
                        if isinstance(addr, dict):
                            parts = [
                                addr.get("addressLocality"),
                                addr.get("addressRegion"),
                                addr.get("addressCountry"),
                            ]
                            parts = [p for p in parts if p]
                            if parts:
                                return ", ".join(parts)
        return None

    def _extract_skills(self, text: str) -> List[str]:
        text_lower = text.lower()
        common_skills = [
            "python", "java", "javascript", "typescript", "react", "angular",
            "vue", "nodejs", "aws", "azure", "gcp", "docker", "kubernetes",
            "sql", "postgresql", "mongodb", "redis", "git", "linux",
            "django", "flask", "fastapi", "spring", "express",
            "c++", "c#", "ruby", "php", "swift", "kotlin", "go", "rust",
        ]
        found = []
        for s in common_skills:
            if s in text_lower:
                found.append(s)
        return found

    def _detect_remote(self, text: str) -> bool:
        text_lower = text.lower()
        remote_keywords = ["remote", "work from home", "wfh", "anywhere", "distributed"]
        return any(k in text_lower for k in remote_keywords)

    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        if not date_str:
            return None
        try:
            return datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
        except Exception:
            return None
