#!/usr/bin/env python3
"""Inspect actual SQLite database schema and contents"""

import sys
sys.path.insert(0, '.')

import sqlite3
import json

DB_PATH = "storage/jobpilot.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

print("=" * 60)
print("DATABASE SCHEMA INSPECTION")
print("=" * 60)

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
print(f"\nTables: {tables}")

# Inspect job_sources table
print("\n" + "=" * 60)
print("JOB_SOURCES TABLE")
print("=" * 60)

cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='job_sources'")
schema = cursor.fetchone()
if schema:
    print(schema[0])

cursor.execute("SELECT * FROM job_sources")
sources = cursor.fetchall()
print(f"\nRecords: {len(sources)}")
for row in sources:
    print(f"  {row}")

# Inspect job_listings table
print("\n" + "=" * 60)
print("JOB_LISTINGS TABLE")
print("=" * 60)

cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='job_listings'")
schema = cursor.fetchone()
if schema:
    print(schema[0])

cursor.execute("SELECT * FROM job_listings LIMIT 5")
listings = cursor.fetchall()
print(f"\nFirst 5 records:")
for row in listings:
    print(f"  ID: {row[0][:16]}...")
    print(f"    title: {row[4] if len(row) > 4 else 'N/A'}")
    print(f"    company_name: {row[5] if len(row) > 5 else 'N/A'}")
    print(f"    location: {row[6] if len(row) > 6 else 'N/A'}")
    print(f"    is_remote: {row[7] if len(row) > 7 else 'N/A'}")
    print(f"    status: {row[13] if len(row) > 13 else 'N/A'}")
    if len(row) > 13:
        print(f"    url: {row[13]}")

# Count total job listings
cursor.execute("SELECT COUNT(*) FROM job_listings")
total = cursor.fetchone()
print(f"\nTotal job listings: {total[0]}")

# Check indexes
print("\n" + "=" * 60)
print("INDEXES")
print("=" * 60)
cursor.execute("SELECT name, sql FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")
indexes = cursor.fetchall()
for row in indexes:
    print(f"  {row[0]}: {row[1]}")

conn.close()

print("\n" + "=" * 60)
print("DONE")
print("=" * 60)

