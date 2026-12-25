"""Fresh-database verification for normal application startup.

Simulates a brand-new environment: temp DATABASE_URL, no pre-existing DB
file, and plain `import backend.app.main` (the normal startup path). Asserts
that Base.metadata.create_all() - executed inside main.py at import - created
every expected table, including the three connector extension tables.
"""
import os
import sys
import tempfile

# Fresh environment: unique temp dir per run
TEST_DIR = tempfile.mkdtemp(prefix="jobpilot_fresh_verify_")
DB_PATH = os.path.join(TEST_DIR, "fresh_jobpilot.db")
assert not os.path.exists(DB_PATH), "fresh DB file must not pre-exist"

os.environ["DATABASE_URL"] = "sqlite:///" + DB_PATH
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Normal application startup - exactly what uvicorn does
import backend.app.main  # noqa: E402

from backend.app.database import engine  # noqa: E402
from sqlalchemy import inspect  # noqa: E402

inspector = inspect(engine)
tables = set(inspector.get_table_names())

REQUIRED = {
    # Core tables
    "user_profiles", "job_preferences", "master_resumes", "job_sources",
    "job_listings", "hr_contacts", "applications", "application_batches",
    "generated_resumes", "cover_letters", "email_messages", "follow_ups",
    "activity_logs",
    # Connector extension tables (the defect under test)
    "job_source_configs", "job_content_hashes", "connector_configs",
}

missing = REQUIRED - tables
print(f"DB file: {DB_PATH}")
print(f"Tables created: {len(tables)}")
print(f"Extension tables present: "
      f"job_source_configs={'job_source_configs' in tables}, "
      f"job_content_hashes={'job_content_hashes' in tables}, "
      f"connector_configs={'connector_configs' in tables}")

if missing:
    print(f"FAIL - missing tables: {missing}")
    sys.exit(1)

print("PASS - all 16 tables created by normal application startup")

