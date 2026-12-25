#!/usr/bin/env python3
"""Test exact URL patterns that frontend uses"""

import sys
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

USER_ID = "f63dbafe-ba73-4629-958f-05ea61384750"

print("=" * 60)
print("EXACT URL PATTERN TESTS")
print("=" * 60)

# Test 1: Exact URL from browser
print("\n1. POST /preferences/?user_id=f63dbafe...")
response = client.post(f"/preferences/?user_id={USER_ID}", json={
    "target_roles": ["Test"],
    "desired_locations": ["Remote"],
    "job_types": ["full-time"],
    "min_salary": 500000,
    "currency": "INR",
    "remote_only": True,
    "auto_apply_threshold": 0.75,
    "excluded_companies": []
})
print(f"   Status: {response.status_code}")
print(f"   Response: {response.json()}")

# Test 2: Check if the profile exists in the database
print("\n2. Verifying profile exists in database...")
from sqlalchemy import text
from backend.app.database import engine
with engine.connect() as conn:
    result = conn.execute(text("SELECT id, full_name FROM user_profiles WHERE id = :id"), {"id": USER_ID})
    profile = result.fetchone()
    if profile:
        print(f"   Profile found: {profile[1]}")
    else:
        print("   Profile NOT FOUND!")

# Test 3: Check if preferences exist
print("\n3. Verifying preferences in database...")
with engine.connect() as conn:
    result = conn.execute(text("SELECT id FROM job_preferences WHERE user_profile_id = :uid"), {"uid": USER_ID})
    prefs = result.fetchone()
    if prefs:
        print(f"   Preferences found: {prefs[0]}")
    else:
        print("   No preferences found")

# Test 4: Check what routes are registered
print("\n4. Checking registered routes...")
from backend.app.main import app
for route in app.routes:
    if hasattr(route, 'path'):
        methods = getattr(route, 'methods', set())
        if 'preferences' in route.path or 'preferences' in str(getattr(route, 'name', '')):
            print(f"   {route.path} -> {methods}")

print("\n" + "=" * 60)
print("DONE")
print("=" * 60)

