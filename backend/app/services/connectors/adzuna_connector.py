"""Adzuna API Connector for job discovery"""

import hashlib
from datetime import datetime
from typing import List, Optional
import aiohttp
import asyncio

from .base_connector import BaseConnector
from ...schemas.connector_schemas import JobListingNormalized, JobSourceConfigRead


class AdzunaConnector(BaseConnector):
    """
    Connector for Adzuna Job API.

    Supports both global (.com) and regional (.in) endpoints.
    Free tier: 5,000 requests/day
    """

    BASE_URLS = {
        'global': 'https://api.adzuna.com/v1',
        'in': 'https://api.adzuna.in/v1',
        'za': 'https://api.adzuna.co.za/v1',
        'us': 'https://api.adzuna.com/v1',
        'au': 'https://api.adzuna.com.au/v1',
        'ca': 'https://api.adzuna.ca/v1',
        'gb': 'https://api.adzuna.co.uk/v1',
        'nz': 'https://api.adzuna.co.nz/v1'
    }

    DEFAULT_COUNTRY = 'in'

    def __init__(self, config: Optional[JobSourceConfigRead] = None):
        super().__init__(config)
        self.app_id = config.app_id if config else None
        self.app_key = config.api_key if config else None
        self._extract_country(config.base_url if config else None)
        self._session: Optional[aiohttp.ClientSession] = None
        self._session_loop: Optional[asyncio.AbstractEventLoop] = None

    def _extract_country(self, base_url: Optional[str]) -> None:
        """Extract country code from Adzuna base URL"""
        if not base_url:
            self.country = self.DEFAULT_COUNTRY
            return

        # Adzuna URLs are like: https://api.adzuna.in/v1 or https://api.adzuna.com/v1
        # We need to extract 'in', 'ca', 'uk', 'za' etc from adzuna.{country}
        import re
        match = re.search(r'adzuna\.([a-z]+)', base_url)
        if match:
            self.country = match.group(1)
        else:
            self.country = self.DEFAULT_COUNTRY

    @property
    def base_url(self) -> str:
        """Get the base URL for this connector's country"""
        return self.BASE_URLS.get(self.country, self.BASE_URLS['in'])

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session bound to the running loop.

        aiohttp sessions are bound to the event loop that created them;
        the connector may be invoked from different loops (health check vs
        fetch run in separate ``asyncio.run`` calls / worker threads), so a
        cached session from another loop must be discarded and recreated.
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
            self._session = aiohttp.ClientSession(timeout=timeout)
            self._session_loop = loop
        return self._session

    async def close(self) -> None:
        """Close the aiohttp session"""
        if self._session and not self._session.closed:
            await self._session.close()

    async def is_healthy(self) -> bool:
        """Check if Adzuna API is accessible"""
        try:
            session = await self._get_session()
            async with session.get(
                f"{self.base_url}/jobs/{self.country}/search/1",
                params={
                    'app_id': self.app_id,
                    'app_key': self.app_key,
                    'results_per_page': 1,
                    'what': 'test'
                }
            ) as response:
                return response.status == 200
        except Exception as e:
            self.last_error = str(e)
            return False

    async def fetch_jobs(
        self,
        query: Optional[dict] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[JobListingNormalized]:
        """Fetch jobs from Adzuna API"""
        if not self.app_id or not self.app_key:
            raise ValueError("Adzuna requires app_id and app_key configuration")

        query = query or {}
        jobs: List[JobListingNormalized] = []

        params = {
            'app_id': self.app_id,
            'app_key': self.app_key,
            'results_per_page': min(limit, 50),  # Adzuna max per request
            'page': offset // 50 + 1
        }

        # Build query parameters
        if query.get('q'):
            params['what'] = query['q']
        if query.get('location'):
            params['where'] = query['location']
        if query.get('country'):
            params['country'] = query['country']
        if query.get('remote_only'):
            params['remote'] = True

        try:
            session = await self._get_session()
            async with session.get(
                f"{self.base_url}/jobs/{self.country}/search/1",
                params=params
            ) as response:
                if response.status != 200:
                    self.last_error = f"API error: {response.status}"
                    return jobs

                data = await response.json()
                results = data.get('results', [])

                for raw_job in results:
                    normalized = self.parse_adzuna_job(raw_job)
                    if normalized:
                        jobs.append(normalized)

                self.last_scraped_at = datetime.utcnow()
                self.last_error = None

        except asyncio.TimeoutError:
            self.last_error = "Request timeout"
        except aiohttp.ClientError as e:
            self.last_error = f"Client error: {e}"
        except Exception as e:
            self.last_error = f"Unexpected error: {e}"

        return jobs

    def parse_adzuna_job(self, raw_job: dict) -> Optional[JobListingNormalized]:
        """Parse Adzuna job format to normalized schema"""
        try:
            # Extract salary info
            salary_min = None
            salary_max = None
            if 'salary_min' in raw_job and 'salary_max' in raw_job:
                salary_min = raw_job.get('salary_min')
                salary_max = raw_job.get('salary_max')
            elif 'description' in raw_job:
                # Try to extract from description if available
                import re
                desc = raw_job.get('description', '')
                salary_match = re.search(r'₹?\s?([\d,]+)\s?-?\s?₹?\s?([\d,]+)?', desc)
                if salary_match:
                    salary_min = int(salary_match.group(1).replace(',', ''))
                    if salary_match.group(2):
                        salary_max = int(salary_match.group(2).replace(',', ''))

            return JobListingNormalized(
                source_name=self.name,
                external_id=str(raw_job.get('id')),
                title=raw_job.get('title', ''),
                company_name=raw_job.get('company', {}).get('display_name', ''),
                location=raw_job.get('location', {}).get('display_location', ''),
                country=self.country.upper(),
                is_remote=raw_job.get('remote', False),
                work_arrangement='remote' if raw_job.get('remote') else 'onsite',
                job_type=raw_job.get('contract_type', ''),
                employment_type=raw_job.get('type', ''),
                description=raw_job.get('description', ''),
                url=raw_job.get('redirect_url', '') or raw_job.get('url', ''),
                salary_min=salary_min,
                salary_max=salary_max,
                salary_currency='INR' if self.country == 'in' else 'USD',
                skills_required=self.extract_skills(raw_job.get('description', '')),
                posted_at=raw_job.get('created'),
                source_metadata=raw_job
            )
        except Exception as e:
            self.last_error = f"Parse error: {e}"
            return None

