"""RSS Feed Connector for job discovery.

Fetches jobs from public RSS/Atom job feeds. No authentication is required.
Respects source terms and rate limits via configurable request intervals.

Uses only Python standard library for XML parsing (no external dependencies).
"""

import asyncio
import html as html_lib
import re
import urllib.parse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import List, Optional
import xml.etree.ElementTree as ET

import aiohttp

from .base_connector import BaseConnector
from ...schemas.connector_schemas import JobListingNormalized, JobSourceConfigRead


class RssConnector(BaseConnector):
    """Connector for public RSS/Atom job feeds."""

    DEFAULT_USER_AGENT = "JobPilotAI/1.0 (job discovery connector; contact: admin@example.com)"
    REQUEST_TIMEOUT = 30

    # RSS namespaces
    _NS = {
        "atom": "http://www.w3.org/2005/Atom",
        "content": "http://purl.org/rss/1.0/modules/content/",
    }

    def __init__(self, config: Optional[JobSourceConfigRead] = None):
        super().__init__(config)
        if not config:
            self.name = "rss"
        self.feed_url = config.base_url if config and config.base_url else None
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
                    "Accept": "application/rss+xml, application/atom+xml, text/xml, */*",
                },
            )
            self._session_loop = loop
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def is_healthy(self) -> bool:
        """Check that the RSS feed is reachable and parseable."""
        if not self.feed_url:
            self.last_error = "No feed URL configured"
            return False
        try:
            session = await self._get_session()
            async with session.get(self.feed_url) as response:
                if response.status != 200:
                    self.last_error = f"HTTP {response.status}"
                    return False
                text = await response.text()
                # Try parsing to confirm it's a valid feed
                try:
                    ET.fromstring(text.encode("utf-8"))
                except ET.ParseError:
                    self.last_error = "Feed could not be parsed as XML"
                    return False
                self.last_error = None
                return True
        except Exception as e:
            self.last_error = str(e)
            return False

    async def fetch_jobs(
        self,
        query: Optional[dict] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[JobListingNormalized]:
        """Fetch and normalize jobs from an RSS feed."""
        if not self.feed_url:
            self.last_error = "No feed URL configured"
            return []

        query = query or {}
        jobs: List[JobListingNormalized] = []

        try:
            session = await self._get_session()
            async with session.get(self.feed_url) as response:
                if response.status != 200:
                    self.last_error = f"HTTP {response.status}"
                    return jobs
                text = await response.text()

            entries = self._parse_feed(text)

            # Client-side search filtering
            search_term = str(query.get("q") or "").strip().lower()
            if search_term:
                entries = [
                    e
                    for e in entries
                    if search_term in (e.get("title", "") or "").lower()
                    or search_term in (e.get("summary", "") or "").lower()
                    or search_term in (e.get("description", "") or "").lower()
                ]

            # Client-side pagination
            end = offset + max(0, int(limit))
            entries = entries[offset:end]

            for entry in entries:
                normalized = self._parse_entry(entry)
                if normalized:
                    jobs.append(normalized)

            self.last_scraped_at = datetime.now(timezone.utc)
            self.last_error = None

        except asyncio.TimeoutError:
            self.last_error = "Request timeout"
        except aiohttp.ClientError as e:
            self.last_error = f"Client error: {e}"
        except Exception as e:
            self.last_error = f"Unexpected error: {e}"

        return jobs

    def _parse_feed(self, xml_text: str) -> List[dict]:
        """Parse RSS or Atom XML into a list of entry dicts."""
        entries: List[dict] = []

        try:
            root = ET.fromstring(xml_text.encode("utf-8"))
        except ET.ParseError:
            return entries

        tag = root.tag.lower()
        if tag.endswith("rss"):
            channel = root.find("channel")
            if channel is None:
                return entries
            for item in channel.findall("item"):
                entry = self._rss_item_to_dict(item)
                if entry:
                    entries.append(entry)
        elif tag.endswith("feed") or "atom" in tag:
            for entry_el in root.findall(f"{{{self._NS['atom']}}}entry"):
                entry = self._atom_entry_to_dict(entry_el)
                if entry:
                    entries.append(entry)

        return entries

    def _rss_item_to_dict(self, item: ET.Element) -> Optional[dict]:
        def get_text(path: str) -> str:
            el = item.find(path)
            return el.text.strip() if el is not None and el.text else ""

        title = get_text("title")
        link = get_text("link")
        if not title or not link:
            return None

        # content:encoded or description
        content_el = item.find(f"{{{self._NS['content']}}}encoded")
        description = (
            content_el.text.strip()
            if content_el is not None and content_el.text
            else get_text("description")
        )
        description = html_lib.unescape(re.sub(r"<[^>]+>", " ", description)).strip()

        author = get_text("author") or get_text("dc:creator") or ""
        location = get_text("location") or None

        pub_date = get_text("pubDate")
        published = self._parse_date(pub_date) if pub_date else None

        category_els = item.findall("category")
        tags = [c.text.strip() for c in category_els if c.text]

        return {
            "title": title.strip(),
            "link": link.strip(),
            "description": description,
            "author": author.strip(),
            "location": location,
            "published": published,
            "tags": tags,
            "id": item.findtext("guid") or link,
        }

    def _atom_entry_to_dict(self, entry: ET.Element) -> Optional[dict]:
        def get_text(path: str) -> str:
            el = entry.find(path)
            return el.text.strip() if el is not None and el.text else ""

        title = get_text(f"{{{self._NS['atom']}}}title")
        link_el = entry.find(f"{{{self._NS['atom']}}}link")
        link = link_el.get("href") if link_el is not None else ""
        if not title or not link:
            return None

        content_el = entry.find(f"{{{self._NS['atom']}}}content")
        summary_el = entry.find(f"{{{self._NS['atom']}}}summary")
        description = (
            content_el.text.strip()
            if content_el is not None and content_el.text
            else (summary_el.text.strip() if summary_el is not None and summary_el.text else "")
        )
        description = html_lib.unescape(re.sub(r"<[^>]+>", " ", description)).strip()

        author_el = entry.find(f"{{{self._NS['atom']}}}author")
        author = ""
        if author_el is not None:
            name_el = author_el.find(f"{{{self._NS['atom']}}}name")
            if name_el is not None and name_el.text:
                author = name_el.text.strip()

        updated = get_text(f"{{{self._NS['atom']}}}updated")
        published = self._parse_date(updated) if updated else None

        category_els = entry.findall(f"{{{self._NS['atom']}}}category")
        tags = [c.get("term", "").strip() for c in category_els if c.get("term")]

        return {
            "title": title.strip(),
            "link": link.strip(),
            "description": description,
            "author": author,
            "location": None,
            "published": published,
            "tags": tags,
            "id": entry.findtext(f"{{{self._NS['atom']}}}id") or link,
        }

    def _parse_entry(self, entry: dict) -> Optional[JobListingNormalized]:
        """Parse a single feed entry into a normalized job listing."""
        try:
            title = (entry.get("title") or "").strip()
            link = (entry.get("link") or "").strip()

            if not title or not link:
                return None

            description = entry.get("description") or ""
            company = entry.get("author") or "Unknown"
            location = entry.get("location")
            published = entry.get("published")

            tags = entry.get("tags") or []
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]

            skills = self._extract_skills(title, description)

            return JobListingNormalized(
                source_name=self.name,
                external_id=entry.get("id") or link,
                title=title,
                company_name=company,
                location=location,
                country=None,
                is_remote=self._detect_remote(title, description),
                work_arrangement="remote" if self._detect_remote(title, description) else None,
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
                url=link,
                application_url=link,
                posted_at=published,
                source_metadata={
                    "feed_url": self.feed_url,
                    "entry_id": entry.get("id"),
                    "author": entry.get("author"),
                    "tags": tags,
                },
            )
        except Exception as e:
            self.last_error = f"Parse error: {e}"
            return None

    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        if not date_str:
            return None
        try:
            return parsedate_to_datetime(str(date_str))
        except Exception:
            try:
                return datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
            except Exception:
                return None

    def _detect_remote(self, title: str, description: str) -> bool:
        text = f"{title} {description}".lower()
        remote_keywords = ["remote", "work from home", "wfh", "anywhere", "distributed"]
        return any(k in text for k in remote_keywords)

    def _extract_skills(self, title: str, description: str) -> List[str]:
        text = f"{title} {description}".lower()
        common_skills = [
            "python", "java", "javascript", "typescript", "react", "angular",
            "vue", "nodejs", "aws", "azure", "gcp", "docker", "kubernetes",
            "sql", "postgresql", "mongodb", "redis", "git", "linux",
            "django", "flask", "fastapi", "spring", "express",
        ]
        return [s for s in common_skills if s in text]
