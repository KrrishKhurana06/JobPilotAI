#!/usr/bin/env python3
"""Test database connection"""

import sys
import os

sys.path.insert(0, os.getcwd())

print("=" * 60)
print("DATABASE CONNECTION TEST")
print("=" * 60)

# Test 1: Check if database file exists
print("\n1. Checking database file...")
db_path = os.path.join(os.getcwd(), "storage", "jobpilot.db")
print(f"   Expected path: {db_path}")
print(f"   Exists: {os.path.exists(db_path)}")

# Test 2: Check settings
print("\n2. Checking settings...")
from backend.app.core.config import settings
print(f"   DATABASE_URL: {settings.DATABASE_URL}")

# Test 3: Check engine
print("\n3. Testing database engine...")
from backend.app.database import engine
print(f"   Engine: {engine}")

# Test 4: Connect to database
print("\n4. Testing database connection...")
try:
    with engine.connect() as conn:
        result = conn.execute("SELECT 1")
        print(f"   Connection: OK")
        print(f"   Query result: {result.fetchone()}")
except Exception as e:
    print(f"   Connection: FAILED - {e}")

# Test 5: Check tables
print("\n5. Checking tables...")
from backend.app.database import Base
from sqlalchemy import inspect
inspector = inspect(engine)
tables = inspector.get_table_names()
print(f"   Tables: {tables}")

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
