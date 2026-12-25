#!/usr/bin/env python3
"""Apply missing database tables for job discovery"""

import sqlite3
import os

db_path = 'storage/jobpilot.db'

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=" * 60)
print("CREATING MISSING DATABASE TABLES")
print("=" * 60)

# Create job_source_configs table
print("\nCreating job_source_configs...")
cursor.execute('''
CREATE TABLE IF NOT EXISTS job_source_configs (
    id VARCHAR(36) PRIMARY KEY,
    job_source_id VARCHAR(36) UNIQUE,
    api_key_hash VARCHAR(255),
    api_secret_hash VARCHAR(255),
    app_id VARCHAR(100),
    rate_limit INTEGER DEFAULT 60,
    last_request_at DATETIME,
    schedule VARCHAR(100),
    last_scraped_at DATETIME,
    is_healthy BOOLEAN DEFAULT 1,
    health_check_message TEXT,
    created_at DATETIME,
    updated_at DATETIME,
    FOREIGN KEY (job_source_id) REFERENCES job_sources(id)
)
''')

# Create job_content_hashes table
print("Creating job_content_hashes...")
cursor.execute('''
CREATE TABLE IF NOT EXISTS job_content_hashes (
    id VARCHAR(36) PRIMARY KEY,
    content_hash VARCHAR(32) UNIQUE,
    job_listing_id VARCHAR(36),
    source_name VARCHAR(100),
    created_at DATETIME,
    FOREIGN KEY (job_listing_id) REFERENCES job_listings(id)
)
''')
cursor.execute('CREATE INDEX IF NOT EXISTS ix_job_content_hashes_hash ON job_content_hashes (content_hash)')
cursor.execute('CREATE INDEX IF NOT EXISTS ix_job_content_hashes_created ON job_content_hashes (created_at)')

# Create connector_configs table
print("Creating connector_configs...")
cursor.execute('''
CREATE TABLE IF NOT EXISTS connector_configs (
    id VARCHAR(36) PRIMARY KEY,
    source_name VARCHAR(100) UNIQUE,
    config JSON,
    is_enabled BOOLEAN DEFAULT 1,
    last_sync_at DATETIME,
    last_error TEXT,
    created_at DATETIME,
    updated_at DATETIME
)
''')

conn.commit()

print("\nVerifying tables created...")
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]

for t in ['job_source_configs', 'job_content_hashes', 'connector_configs']:
    print(f"  {t}: {'✅ CREATED' if t in tables else '❌ FAILED'}")

conn.close()

print("\nDone!")

