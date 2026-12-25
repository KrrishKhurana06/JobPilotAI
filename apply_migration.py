#!/usr/bin/env python3
"""Apply database migration for job discovery extensions"""

import sys
import os
sys.path.insert(0, os.getcwd())

from alembic import command
from alembic.config import Config

print("=" * 60)
print("APPLYING DATABASE MIGRATION")
print("=" * 60)

# Create alembic config
config = Config("alembic.ini")

# Upgrade to latest
print("\nApplying migration: add_job_discovery_extensions...")
try:
    command.upgrade(config, "head")
    print("Migration applied successfully!")
except Exception as e:
    print(f"Migration error: {e}")
    sys.exit(1)

print("\nVerifying migration...")
import sqlite3
conn = sqlite3.connect('storage/jobpilot.db')
cursor = conn.cursor()

# Get table names
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]

# Check for new tables
for new_table in ['job_source_configs', 'job_content_hashes', 'connector_configs']:
    exists = new_table in tables
    print(f"  {new_table}: {'CREATED' if exists else 'MISSING'}")

# Check for new columns in job_listings
cursor.execute('PRAGMA table_info(job_listings)')
columns = [row[1] for row in cursor.fetchall()]
new_columns = ['country', 'employment_type', 'experience_level', 'salary_min', 'salary_max']
for col in new_columns:
    exists = col in columns
    print(f"  job_listings.{col}: {'ADDED' if exists else 'MISSING'}")

conn.close()
print("\nMigration verification complete!")

