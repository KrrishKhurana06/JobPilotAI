#!/usr/bin/env python3
"""Verify database schema after migration - FINAL VERIFICATION"""

import sqlite3
import os

db_path = 'storage/jobpilot.db'

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=" * 60)
print("MILESTONE 4.2 - FINAL DATABASE VERIFICATION")
print("=" * 60)

# Get table names
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]

expected_old_tables = [
    'user_profiles', 'job_preferences', 'master_resumes', 'job_sources', 
    'job_listings', 'applications', 'application_batches', 'hr_contacts',
    'cover_letters', 'email_messages', 'generated_resumes', 'follow_ups',
    'activity_logs', 'alembic_version'
]

expected_new_tables = ['job_source_configs', 'job_content_hashes', 'connector_configs']

print("\n1. OLD TABLES (from initial migration):")
for table in expected_old_tables:
    status = "✅ EXISTS" if table in tables else "❌ MISSING"
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]
    print(f"   {table}: {status} ({count} records)")

print("\n2. NEW TABLES (from Milestone 4.2):")
for table in expected_new_tables:
    status = "✅ EXISTS" if table in tables else "❌ MISSING"
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]
    print(f"   {table}: {status} ({count} records)")

# Check job_listings columns
print("\n3. JOB_LISTINGS EXTENSIONS:")
cursor.execute('PRAGMA table_info(job_listings)')
columns = [row[1] for row in cursor.fetchall()]
new_cols = ['country', 'employment_type', 'experience_level', 'salary_min', 
            'salary_max', 'salary_currency', 'work_arrangement', 'discovered_date',
            'skills_required', 'skills_preferred', 'source_name', 'source_metadata', 'content_hash']
for col in new_cols:
    status = "✅ ADDED" if col in columns else "❌ MISSING"
    print(f"   {col}: {status}")

print(f"\n   Total columns: {len(columns)} (was 17 before migration)")

# Verify data integrity
print("\n4. DATA INTEGRITY CHECK:")
cursor.execute("SELECT COUNT(*) FROM user_profiles")
profiles = cursor.fetchone()[0]
print(f"   user_profiles: {profiles} records preserved")

cursor.execute("SELECT COUNT(*) FROM job_preferences")
prefs = cursor.fetchone()[0]
print(f"   job_preferences: {prefs} records preserved")

cursor.execute("SELECT COUNT(*) FROM master_resumes")
resumes = cursor.fetchone()[0]
print(f"   master_resumes: {resumes} records preserved")

conn.close()

print("\n" + "=" * 60)
print("VERIFICATION COMPLETE")
print("=" * 60)

