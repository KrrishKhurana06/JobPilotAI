# Verification & Utility Scripts

This directory contains standalone verification and utility scripts that are
**NOT** part of the pytest test suite. They execute HTTP requests, database
checks, or destructive operations at module import time, so they must never
be placed where pytest can collect them (e.g. `backend/tests/`).

## Contents

| Script | Purpose |
|--------|---------|
| `quick_http_test.py` | Quick HTTP smoke test against a running server (port 8001). NOTE: calls `sys.exit()` at import time. |
| `http_verification.py` | Full HTTP verification suite against a running server. |
| `simple_http_test.py` | Simple HTTP checks (health, root, docs). |
| `urllib_test.py` | HTTP verification using only `urllib` (no httpx dependency). Writes `http_results.txt`. |
| `run_urllib_test.py` | Runner wrapper for `urllib_test.py`. |
| `threaded_test.py` | Starts the server in a background thread and tests it. |
| `verification.py` | Milestone 1 final audit (DB tables, imports, config, routes). |
| `verify_setup.py` | Setup verification: DB tables and module imports. |
| `final_verification.py` | Comprehensive Milestone 1 verification via TestClient. |
| `db_test.py` | Database connection / settings diagnostics. |
| `root_test.py` | Root endpoint smoke test. |
| `resume_simple_test.py` | Resume upload API smoke test (TestClient). |
| `resume_upload_test.py` | Resume upload with generated PDF/DOCX fixtures. |
| `resume_valid_test.py` | Resume upload with valid PDF and DOCX content. |
| `reset_db.py` | **DESTRUCTIVE**: deletes and recreates `storage/jobpilot.db`. NEVER run casually; wipes all user data. |

## Usage

Run from the project root with the project virtual environment:

```powershell
.\.venv\Scripts\python.exe backend\scripts\verification\quick_http_test.py
```

The database server must be running for HTTP-based scripts (default port 8001).

## Pytest safety

`pytest.ini` at the repo root restricts collection to `backend/tests` with
`python_files = test_*.py`, so nothing in this directory is imported during
`pytest` runs.
