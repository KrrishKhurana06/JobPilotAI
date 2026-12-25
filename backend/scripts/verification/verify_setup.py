#!/usr/bin/env python3
"""Backend verification script for JobPilot AI Milestone 1"""

import sys
import os
import sqlite3

# Add project root to path
sys.path.insert(0, os.getcwd())

def verify_database():
    """Verify database tables exist"""
    print("\n=== DATABASE VERIFICATION ===")
    conn = sqlite3.connect('storage/jobpilot.db')
    cursor = conn.cursor()
    cursor.execute('SELECT name FROM sqlite_master WHERE type="table"')
    tables = cursor.fetchall()
    table_names = [t[0] for t in tables]
    expected = [
        'activity_logs', 'application_batches', 'applications',
        'cover_letters', 'email_messages', 'follow_ups',
        'generated_resumes', 'hr_contacts', 'job_listings',
        'job_sources', 'master_resumes', 'user_profiles', 'job_preferences'
    ]

    print(f"Found tables: {table_names}")
    print(f"Expected tables: {expected}")

    missing = set(expected) - set(table_names)
    extra = set(table_names) - set(expected)

    if missing:
        print(f"MISSING TABLES: {missing}")
    if extra:
        print(f"EXTRA TABLES: {extra}")

    conn.close()
    return len(missing) == 0

def verify_imports():
    """Verify all key modules import correctly"""
    print("\n=== IMPORT VERIFICATION ===")
    imports = [
        ("backend.app.main", "app.main"),
        ("backend.app.core.config", "config"),
        ("backend.app.database", "database"),
        ("backend.app.models.models", "models"),
        ("backend.app.schemas.schemas", "schemas"),
        ("backend.app.services.resume_service", "resume_service"),
        ("ai_engine.providers", "ai_engine"),
    ]

    errors = []
    for module_name, display_name in imports:
        try:
            __import__(module_name)
            print(f"  âœ“ {display_name}")
        except Exception as e:
            print(f"  âœ— {display_name}: {e}")
            errors.append((module_name, str(e)))

    return len(errors) == 0, errors

if __name__ == "__main__":
    success, import_errors = verify_imports()
    db_ok = verify_database()

    print("\n=== SUMMARY ===")
    print(f"Imports: {'PASS' if success else 'FAIL'}")
    print(f"Database: {'PASS' if db_ok else 'FAIL'}")

    if import_errors:
        print("\nImport Errors:")
        for mod, err in import_errors:
            print(f"  - {mod}: {err}")

    sys.exit(0 if (success and db_ok) else 1)
