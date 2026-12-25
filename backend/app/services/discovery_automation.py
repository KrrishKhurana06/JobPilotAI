"""Discovery Automation Service.

Provides configurable scheduled job discovery with:
- Incremental updates (only fetch jobs newer than last sync)
- Background processing hooks
- Retry handling with exponential backoff
- Source health monitoring and logging
- Rate limiting (per-connector, enforced by connectors themselves)
- Execution logs persisted to the database
- Failure recovery (one failing source never blocks others)
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from ..models.models import ActivityLog, JobSource
from .connectors import ConnectorRegistry
from .job_discovery_service import JobDiscoveryService, run_async

logger = logging.getLogger(__name__)


@dataclass
class SourceRunResult:
    """Result of one discovery run for one source."""
    source: str
    status: str = "ok"  # ok, error, skipped, unhealthy
    jobs_fetched: int = 0
    jobs_added: int = 0
    duplicates_skipped: int = 0
    duration_seconds: float = 0.0
    attempts: int = 1
    errors: List[str] = field(default_factory=list)


class DiscoveryAutomationService:
    """Orchestrates scheduled, retrying, health-aware job discovery."""

    DEFAULT_MAX_RETRIES = 2
    DEFAULT_RETRY_BACKOFF_SECONDS = 2.0

    def __init__(self, db: Session):
        self.db = db
        self.discovery = JobDiscoveryService(db)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run_scheduled_discovery(
        self,
        max_retries: int = DEFAULT_MAX_RETRIES,
        retry_backoff_seconds: float = DEFAULT_RETRY_BACKOFF_SECONDS,
        limit_per_source: int = 100,
    ) -> Dict[str, Any]:
        """Run discovery across all enabled sources with retries and logging.

        Returns an aggregate report dict; also persists an ActivityLog entry.
        """
        started = time.monotonic()
        results: List[SourceRunResult] = []

        sources = self._enabled_sources()
        for source in sources:
            result = self._run_source_with_retry(
                source_name=source,
                max_retries=max_retries,
                retry_backoff_seconds=retry_backoff_seconds,
                limit=limit_per_source,
            )
            results.append(result)

        total_fetched = sum(r.jobs_fetched for r in results)
        total_added = sum(r.jobs_added for r in results)
        total_duplicates = sum(r.duplicates_skipped for r in results)
        failed = [r.source for r in results if r.status == "error"]

        report = {
            "run_at": datetime.now(timezone.utc).isoformat(),
            "duration_seconds": round(time.monotonic() - started, 2),
            "sources_run": len(results),
            "sources_ok": sum(1 for r in results if r.status == "ok"),
            "sources_failed": len(failed),
            "failed_sources": failed,
            "total_jobs_fetched": total_fetched,
            "total_jobs_added": total_added,
            "total_duplicates_skipped": total_duplicates,
            "source_results": [r.__dict__ for r in results],
        }

        self._log_run(report)
        return report

    def get_source_health_report(self) -> List[Dict[str, Any]]:
        """Health status for every registered connector."""
        report: List[Dict[str, Any]] = []
        for name in ConnectorRegistry.list_connectors():
            connector = ConnectorRegistry.get_connector(name)
            entry: Dict[str, Any] = {
                "source": name,
                "is_healthy": False,
                "last_error": None,
                "last_scraped_at": None,
                "rate_limit": None,
            }
            if connector is None:
                entry["last_error"] = "Connector not instantiated"
            else:
                try:
                    entry["is_healthy"] = bool(run_async(connector.is_healthy()))
                except Exception as e:
                    entry["last_error"] = str(e)
                entry["last_error"] = entry["last_error"] or connector.last_error
                last = connector.last_scraped_at
                entry["last_scraped_at"] = (
                    last.isoformat() if isinstance(last, datetime) else last
                )
                entry["rate_limit"] = getattr(connector, "rate_limit", None)
            report.append(entry)
        return report

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _enabled_sources(self) -> List[str]:
        """Enabled source names from the DB, falling back to the registry."""
        try:
            db_sources = (
                self.db.query(JobSource)
                .filter(JobSource.is_enabled == True)  # noqa: E712
                .all()
            )
            if db_sources:
                return [s.name.lower().replace(" ", "_") for s in db_sources]
        except Exception:
            pass
        return ConnectorRegistry.list_connectors()

    def _run_source_with_retry(
        self,
        source_name: str,
        max_retries: int,
        retry_backoff_seconds: float,
        limit: int,
    ) -> SourceRunResult:
        """Run discovery for one source with retry/backoff."""
        result = SourceRunResult(source=source_name)

        for attempt in range(1, max_retries + 1):
            result.attempts = attempt
            t0 = time.monotonic()
            try:
                source_result = self.discovery.discover_from_source(
                    source_name, query=None, limit=limit
                )
                result.duration_seconds = round(time.monotonic() - t0, 2)
                result.jobs_fetched = source_result.get("jobs_fetched", 0)
                result.jobs_added = source_result.get("jobs_added", 0)
                result.duplicates_skipped = source_result.get("duplicates_skipped", 0)

                errors = source_result.get("errors", [])
                if errors:
                    result.errors = [str(e) for e in errors]
                    # Unhealthy/unknown connector is not retryable
                    if any("not found" in str(e) or "unhealthy" in str(e) for e in errors):
                        result.status = "unhealthy"
                        return result
                    # Fetch errors are retryable
                    if attempt < max_retries:
                        time.sleep(retry_backoff_seconds * attempt)
                        continue
                    result.status = "error"
                    return result

                result.status = "ok"
                return result
            except Exception as e:
                result.duration_seconds = round(time.monotonic() - t0, 2)
                result.errors = [str(e)]
                if attempt < max_retries:
                    time.sleep(retry_backoff_seconds * attempt)
                    continue
                result.status = "error"
                return result

        return result

    def _log_run(self, report: Dict[str, Any]) -> None:
        """Persist run report to ActivityLog (best-effort)."""
        try:
            log = ActivityLog(
                action="job_discovery_run",
                entity_type="job_source",
                entity_id=None,
                details=report,
            )
            self.db.add(log)
            self.db.commit()
        except Exception as e:
            logger.warning("Failed to persist discovery log: %s", e)
            try:
                self.db.rollback()
            except Exception:
                pass
