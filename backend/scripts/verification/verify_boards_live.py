#!/usr/bin/env python3
"""Manual live verification: Greenhouse + Lever discovery (Phase 1).

Runs against a COPY of the real database. Verifies live fetch,
normalization, persistence and dedup for both new connectors.

Usage: .venv/Scripts/python.exe backend/scripts/verification/verify_boards_live.py
"""

import asyncio
import os
import shutil
import sys
import tempfile

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
sys.path.insert(0, PROJECT_ROOT)

REAL_DB = os.path.join(PROJECT_ROOT, "storage", "jobpilot.db")


def main() -> int:
    tmp_dir = tempfile.mkdtemp(prefix="boards_verify_")
    tmp_db = os.path.join(tmp_dir, "verify.db")
    shutil.copy2(REAL_DB, tmp_db)
    os.environ["DATABASE_URL"] = "sqlite:///" + tmp_db.replace("\\", "/")

    from backend.app.database import SessionLocal
    from backend.app.services.connectors.greenhouse_connector import GreenhouseConnector
    from backend.app.services.connectors.lever_connector import LeverConnector
    from backend.app.services.job_discovery_service import JobDiscoveryService

    print("=" * 70)
    print("PHASE 1 - LIVE GREENHOUSE + LEVER DISCOVERY VERIFICATION")
    print("=" * 70)
    print(f"DB copy: {tmp_db}")

    overall_ok = True

    for connector_cls, fetch_key in [
        (GreenhouseConnector, "boards"),
        (LeverConnector, "companies"),
    ]:
        name = connector_cls.__name__
        print(f"\n----- {name} -----")
        connector = connector_cls()

        healthy = asyncio.run(connector.is_healthy())
        print(f"[1] is_healthy: {healthy}" + (f" ({connector.last_error})" if not healthy else ""))
        if not healthy:
            overall_ok = False
            continue

        # Live fetch limited to the default configured boards
        jobs = asyncio.run(connector.fetch_jobs(limit=30))
        print(f"[2] fetch_jobs(limit=30) -> {len(jobs)} normalized jobs")
        for j in jobs[:3]:
            salary = f"{j.salary_min}-{j.salary_max} {j.salary_currency}" if j.salary_min else "n/a"
            posted = j.posted_at.date().isoformat() if j.posted_at else "n/a"
            print(f"    - {j.title[:40]:40} | {j.company_name[:18]:18} | "
                  f"{(j.location or 'n/a')[:24]:24} | {j.job_type or 'n/a':10} | {salary}")
        print(f"    fetch_log: {connector.fetch_log}")
        if not jobs:
            overall_ok = False
            continue

        session = SessionLocal()
        try:
            service = JobDiscoveryService(session)
            result = service.discover_from_source(connector.name, limit=30)
            print(f"[3] discover_from_source -> fetched={result['jobs_fetched']}, "
                  f"added={result['jobs_added']}, errors={result['errors']}")

            result2 = service.discover_from_source(connector.name, limit=30)
            dedup_ok = result2["jobs_added"] == 0 and result2["duplicates_skipped"] > 0
            print(f"[4] repeated sync -> added={result2['jobs_added']}, "
                  f"duplicates_skipped={result2['duplicates_skipped']} "
                  f"({'VERIFIED' if dedup_ok else 'FAILED'})")
            if not dedup_ok:
                overall_ok = False
        finally:
            session.close()

    print("\nRESULT: " + ("PASS" if overall_ok else "CHECK OUTPUT"))
    return 0 if overall_ok else 2


if __name__ == "__main__":
    sys.exit(main())
