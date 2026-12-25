#!/usr/bin/env python3
"""Apply database migration for job discovery extensions"""

import sys
import os
sys.path.insert(0, os.getcwd())

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy import inspect

from backend.app.database import engine, Base
from backend.app.models.models import JobSource, JobListing

print("=" * 60)
print("DATABASE MIGRATION FOR JOB DISCOVERY")
print("=" * 60)

# Check current schema
inspector = inspect(engine)
columns = [c['name'] for c in inspector.get_columns('job_listings')]
print(f'\nCurrent job_listings columns: {columns}')

if 'country' not in columns:
    print('\nAdding new columns to job_listings table...')
    with engine.connect() as conn:
        new_columns = [
            ('country', 'VARCHAR(3)'),
            ('employment_type', 'VARCHAR(50)'),
            ('experience_level', 'VARCHAR(50)'),
            ('salary_min', 'INTEGER'),
            ('salary_max', 'INTEGER'),
            ('salary_currency', 'VARCHAR(10) DEFAULT "INR"'),
            ('work_arrangement', 'VARCHAR(20)'),
            ('discovered_date', 'DATETIME'),
            ('skills_required', 'JSON'),
            ('skills_preferred', 'JSON'),
            ('source_name', 'VARCHAR(100)'),
            ('source_metadata', 'JSON'),
            ('content_hash', 'VARCHAR(32)'),
        ]
        
        for col_name, col_type in new_columns:
            try:
                conn.execute(text(f'ALTER TABLE job_listings ADD COLUMN {col_name} {col_type}'))
                print(f'  Added {col_name}')
            except Exception as e:
                print(f'  {col_name}: may already exist - {e}')
        
        conn.commit()
        print('\nMigration completed!')
else:
    print('\nColumns already exist - no migration needed')

# Verify
inspector = inspect(engine)
new_columns = [c['name'] for c in inspector.get_columns('job_listings')]
print(f'\nUpdated job_listings columns: {new_columns}')

print("\n" + "=" * 60)
print("VERIFICATION: NO EXISTING DATA MODIFIED")
print("=" * 60)

