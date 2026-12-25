#!/usr/bin/env python3
"""Complete diagnosis of Preferences issue"""

import sys
import os
import json
import uuid

sys.path.insert(0, os.getcwd())

from fastapi.testclient import TestClient
from sqlalchemy import text, create_engine
from backend.app.main import app
from backend.app.database import engine
from backend.app.models.models import UserProfile, JobPreferences

client = TestClient(app)

print("=" * 60)
print("PREFERENCES DEBUG - ROOT CAUSE ANALYSIS")
print("=" * 60)

# Step 1: Check what profiles exist in the database
print("\n1. Checking existing profiles in database...")
with engine.connect() as conn:
    result = conn.execute(text("SELECT id, full_name, email FROM user_profiles"))
    profiles = result.fetchall()
    if profiles:
        print(f"   Found {len(profiles)} profiles:")
        for row in profiles:
            print(f"   - ID: {row[0]}, Name: {row[1]}, Email: {row[2]}")
    else:
        print("   No profiles found!")

# Step 2: Check if the profile ID from the user exists
test_profile_id = "f63dbafe-ba73-4629-958f-05ea61384750"
print(f"\n2. Checking if profile {test_profile_id} exists...")
with engine.connect() as conn:
    result = conn.execute(text("SELECT id, full_name FROM user_profiles WHERE id = :id"), {"id": test_profile_id})
    profile = result.fetchone()
    if profile:
        print(f"   FOUND: {profile[1]} (ID: {profile[0]})")
    else:
        print(f"   NOT FOUND in database!")

# Step 3: Check if preferences exist for any profile
print("\n3. Checking existing preferences...")
with engine.connect() as conn:
    result = conn.execute(text("SELECT id, user_profile_id FROM job_preferences"))
    prefs = result.fetchall()
    if prefs:
        print(f"   Found {len(prefs)} preference records:")
        for row in prefs:
            print(f"   - ID: {row[0]}, user_profile_id: {row[1]}")
    else:
        print("   No preference records found!")

# Step 4: Test the actual API routes
print("\n4. Testing API routes...")

# Test GET preferences for existing profile
if profiles:
    existing_user_id = profiles[0][0]
    print(f"\n   Testing GET /preferences/{existing_user_id}...")
    get_r = client.get(f"/preferences/{existing_user_id}")
    print(f"   Status: {get_r.status_code}")
    if get_r.status_code == 200:
        print(f"   Response: {json.dumps(get_r.json(), indent=2)[:300]}")
    elif get_r.status_code == 404:
        print(f"   Response: {get_r.text}")

# Step 5: Test POST with existing user
if profiles:
    existing_user_id = profiles[0][0]
    print(f"\n   Testing POST /preferences/?user_id={existing_user_id}...")
    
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
    
    # Test the exact URL the frontend is using
    post_r = client.post(f"/preferences/?user_id={existing_user_id}", json=prefs_data)
    print(f"   Status: {post_r.status_code}")
    if post_r.status_code == 201:
        print(f"   SUCCESS! Created preferences")
        print(f"   Response: {json.dumps(post_r.json(), indent=2)[:400]}")
    else:
        print(f"   FAILED! Response: {post_r.text}")
        
        # Try with path parameter instead
        print(f"\n   Trying alternative: POST /preferences/{existing_user_id} with data in body...")
        post_r2 = client.post(f"/preferences/{existing_user_id}", json=prefs_data)
        print(f"   Status: {post_r2.status_code}")
        if post_r2.status_code == 201:
            print(f"   SUCCESS with path param!")
        else:
            print(f"   Also failed: {post_r2.text}")

# Step 6: Test with a fake user ID
print("\n6. Testing with fake user ID...")
fake_id = str(uuid.uuid4())
post_fake = client.post(f"/preferences/?user_id={fake_id}", json=prefs_data)
print(f"   POST /preferences/?user_id={fake_id}")
print(f"   Status: {post_fake.status_code}")
if post_fake.status_code == 201:
    print("   Created preferences for fake ID (unexpected!)")
else:
    print(f"   Response: {post_fake.text}")

# Step 7: Verify OpenAPI schema
print("\n7. Checking OpenAPI schema for /preferences routes...")
openapi_r = client.get("/api/v1/openapi.json")
if openapi_r.status_code == 200:
    spec = openapi_r.json()
    paths = spec.get("paths", {})
    for path in paths:
        if "preferences" in path:
            print(f"   Found: {path}")
            for method in paths[path]:
                if method != "parameters":
                    print(f"     {method.upper()}: {paths[path][method].get('summary', 'No summary')}")

print("\n" + "=" * 60)
print("DIAGNOSIS COMPLETE")
print("=" * 60)

