#!/usr/bin/env python3
"""Verify database schema - no modifications"""

import sqlite3
import os

db_path = 'storage/jobpilot.db'
if not os.path.exists(db_path):
    print(f"Database not found: {db_path}")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get table names
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
print('All tables:', tables)

# Check if new columns exist in job_listings
cursor.execute('PRAGMA table_info(job_listings)')
columns = [row[1] for row in cursor.fetchall()]
print('\njob_listings columns:')
for col in columns:
    print(f'  {col}')

# Check if new tables exist
for new_table in ['job_source_configs', 'job_content_hashes', 'connector_configs']:
    exists = new_table in tables
    print(f'\n{new_table} exists: {exists}')

conn.close()
print('\nDatabase verification complete - NO MODIFICATIONS MADE')

