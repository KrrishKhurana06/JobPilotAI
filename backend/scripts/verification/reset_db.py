#!/usr/bin/env python3
"""Recreate database with correct schema"""

import sys
import os

sys.path.insert(0, os.getcwd())

print("=" * 60)
print("DATABASE RESET")
print("=" * 60)

# Remove existing database
db_path = os.path.join(os.getcwd(), "storage", "jobpilot.db")
if os.path.exists(db_path):
    os.remove(db_path)
    print(f"\n1. Removed existing database: {db_path}")
else:
    print(f"\n1. Database not found at: {db_path}")

# Recreate database
print("\n2. Creating new database...")
from backend.app.database import Base, engine
Base.metadata.create_all(bind=engine)
print("   Tables created successfully")

# Verify tables
print("\n3. Verifying tables...")
from sqlalchemy import inspect
inspector = inspect(engine)
tables = inspector.get_table_names()
print(f"   Tables: {tables}")

if 'user_profiles' in tables and 'master_resumes' in tables:
    print("\n   Database reset complete!")
else:
    print("\n   ERROR: Missing tables")

print("\n" + "=" * 60)