#!/usr/bin/env python3
"""Manual live verification: Remotive discovery end-to-end (Milestone 4.3).

Runs against a COPY of the real database so no live job rows are written
to storage/jobpilot.db without the user's choice. Verifies:
  1. Live API reachability (is_healthy)
  2. Real jobs fetched and normalized
  3. Persistence into job_listings
  4. Deduplication on a repeated sync (content_hash)

Usage: .venv/Scripts/python.exe backend/scripts/verification/verify_remotive_live.py
"""

import asyncio
import os
import shutil
import sqlite3
import sys
import tempfile

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
sys.path.insert(0, PROJECT_ROOT)

REAL_DB = os.path.join(PROJECT_ROOT, "storage", "jobpilot.db")


def main() -> int:
    # Isolated copy of the real DB so the real one stays untouched
    tmp_dir = tempfile.mkdtemp(prefix="remotive_verify_")
    tmp_db = os.path.join(tmp_dir, "verify.db")
    shutil.copy2(REAL_DB, tmp_db)
    os.environ["DATABASE_URL"] = "sqlite:///" + tmp_db.replace("\\", "/")

    # Import app AFTER env var set (same pattern as tests/conftest.py)
    from backend.app.database import SessionLocal
    from backend.app.services.connectors import ConnectorRegistry
    from backend.app.services.connectors.remotive_connector import RemotiveConnector
    from backend.app.services.job_discovery_service import JobDiscoveryService

    print("=" * 70)
    print("MILESTONE 4.3 - LIVE REMOTIVE DISCOVERY VERIFICATION")
    print("=" * 70)
    print(f"DB copy: {tmp_db}")

    connector = RemotiveConnector()

    # --- 1. Health -----------------------------------------------------
    healthy = asyncio.run(connector.is_healthy())
    print(f"\n[1] is_healthy: {healthy}")
    if not healthy:
        print(f"    last_error: {connector.last_error}")
        return 1

    # --- 2. Live fetch ---------------------------------------------------
    jobs = asyncio.run(connector.fetch_jobs(limit=50))
    print(f"[2] fetch_jobs(limit=50) -> {len(jobs)} normalized jobs")
    for j in jobs[:3]:
        salary = f"{j.salary_min}-{j.salary_max} {j.salary_currency}" if j.salary_min else "n/a"
        posted = j.posted_at.date().isoformat() if j.posted_at else "n/a"
        print(f"    - {j.title[:45]:45} | {j.company_name[:15]:15} | "
              f"{j.location or 'Remote':10} | {j.job_type or 'n/a':12} | {salary:20} | {posted}")

    # --- 3. Persist via service ------------------------------------------
    session = SessionLocal()
    try:
        service = JobDiscoveryService(session)
        result = service.discover_from_source("remotive", limit=50)
        print(f"[3] discover_from_source('remotive') -> {result}")

        from backend.app.models.models import JobListing
        count = session.query(JobListing).count()
        remotive_count = (
            session.query(JobListing).filter(JobListing.source_name == "remotive").count()
        )
        print(f"    job_listings rows: {count} (remotive: {remotive_count})")

        sample = (
            session.query(JobListing)
            .filter(JobListing.source_name == "remotive")
            .order_by(JobListing.posted_at.desc())
            .first()
        )
        if sample:
            print(f"    newest stored: '{sample.title}' @ {sample.company_name} "
                  f"(posted {sample.posted_at.date() if sample.posted_at else 'n/a'}, "
                  f"remote={sample.is_remote}, work={sample.work_arrangement})")
            print(f"    apply url: {sample.url[:80]}")
    finally:
        session.close()

    # --- 4. Re-run discovery: duplicates must be skipped ------------------
    session = SessionLocal()
    try:
        service = JobDiscoveryService(session)
        result2 = service.discover_from_source("remotive", limit=50)
        print(f"[4] repeated sync -> fetched={result2['jobs_fetched']}, "
              f"added={result2['jobs_added']}, duplicates_skipped={result2['duplicates_skipped']}")
        dedup_ok = result2["jobs_added"] == 0 and result2["duplicates_skipped"] > 0
        print(f"    DEDUPLICATION {'VERIFIED' if dedup_ok else 'FAILED'}")
    finally:
        session.close()

    print("\nRESULT: " + ("PASS" if (healthy and jobs and dedup_ok) else "CHECK OUTPUT"))
    return 0 if (healthy and jobs and dedup_ok) else 2


if __name__ == "__main__":
    sys.exit(main())
