#!/usr/bin/env python3
"""Complete test of Preferences API routes matching frontend behavior"""

import sys
import os
import json
import uuid

sys.path.insert(0, os.getcwd())

from fastapi.testclient import TestClient
from sqlalchemy import text
from backend.app.main import app
from backend.app.database import engine
from backend.app.models.models import UserProfile, JobPreferences

client = TestClient(app)

print("=" * 60)
print("PREFERENCES API ROUTES VERIFICATION")
print("=" * 60)

# Get the database path from the app
db_path = None
with engine.connect() as conn:
    # Check if profile f63dbafe-ba73-4629-958f-05ea61384750 exists
    result = conn.execute(text("SELECT id, full_name, email FROM user_profiles WHERE id = 'f63dbafe-ba73-4629-958f-05ea61384750'"))
    profile = result.fetchone()
    if profile:
        print(f"\n1. Profile f63dbafe-ba73-4629-958f-05ea61384750 EXISTS in database")
        print(f"   Name: {profile[1]}, Email: {profile[2]}")
    else:
        print(f"\n1. Profile f63dbafe-ba73-4629-958f-05ea61384750 NOT FOUND in database!")

# Check if preferences exist for this profile
with engine.connect() as conn:
    result = conn.execute(text("SELECT * FROM job_preferences WHERE user_profile_id = 'f63dbafe-ba73-4629-958f-05ea61384750'"))
    prefs = result.fetchone()
    if prefs:
        print(f"   Preferences EXIST for this profile")
    else:
        print(f"   No preferences for this profile yet")

# Test the exact URLs that the frontend uses
USER_ID = "f63dbafe-ba73-4629-958f-05ea61384750"

print("\n2. Testing GET /preferences/{user_id}")
response = client.get(f"/preferences/{USER_ID}")
print(f"   URL: GET /preferences/{USER_ID}")
print(f"   Status: {response.status_code}")
if response.status_code == 200:
    print(f"   Response: {json.dumps(response.json(), indent=2)[:200]}...")
elif response.status_code == 404:
    print(f"   Response: {response.json()}")

print("\n3. Testing POST /preferences/ with user_id as query param")
prefs_data = {
    "target_roles": ["Software Engineer"],
    "desired_locations": ["Remote"],
    "job_types": ["full-time"],
    "min_salary": 500000,
    "currency": "INR",
    "remote_only": True,
    "auto_apply_threshold": 0.75,
    "excluded_companies": []
}
response = client.post("/preferences/", params={"user_id": USER_ID}, json=prefs_data)
print(f"   URL: POST /preferences/?user_id={USER_ID[:16]}...")
print(f"   Status: {response.status_code}")
if response.status_code in [201, 409]:
    print(f"   Response: {json.dumps(response.json(), indent=2)[:200] if response.status_code == 201 else response.json()}")
else:
    print(f"   Response: {response.text}")

print("\n4. Testing GET /preferences/{user_id} again")
response = client.get(f"/preferences/{USER_ID}")
print(f"   URL: GET /preferences/{USER_ID}")
print(f"   Status: {response.status_code}")
if response.status_code == 200:
    print(f"   Response: {json.dumps(response.json(), indent=2)[:300]}...")

print("\n5. Testing PUT /preferences/{user_id}")
update_data = {
    "min_salary": 1000000,
    "remote_only": False
}
response = client.put(f"/preferences/{USER_ID}", json=update_data)
print(f"   URL: PUT /preferences/{USER_ID}")
print(f"   Status: {response.status_code}")
if response.status_code == 200:
    print(f"   Response: {json.dumps(response.json(), indent=2)[:200]}...")

print("\n6. Testing GET /preferences/{user_id} after update")
response = client.get(f"/preferences/{USER_ID}")
print(f"   URL: GET /preferences/{USER_ID}")
print(f"   Status: {response.status_code}")
if response.status_code == 200:
    prefs = response.json()
    print(f"   min_salary: {prefs.get('min_salary')}")
    print(f"   remote_only: {prefs.get('remote_only')}")
    print(f"   Full: {json.dumps(prefs, indent=2)[:400]}...")

print("\n7. Verifying database persistence directly")
with engine.connect() as conn:
    result = conn.execute(text("SELECT min_salary, remote_only FROM job_preferences WHERE user_profile_id = :uid"), {"uid": USER_ID})
    row = result.fetchone()
    if row:
        print(f"   min_salary in DB: {row[0]}")
        print(f"   remote_only in DB: {row[1]}")
    else:
        print("   No record found!")

print("\n" + "=" * 60)
print("DATABASE PATH:")
print(f"   {settings.DATABASE_URL if 'settings' in dir() else 'Check config'}")
print("=" * 60)

# Get database path from config
from backend.app.core.config import settings
print(f"\n   Database URL: {settings.DATABASE_URL}")

