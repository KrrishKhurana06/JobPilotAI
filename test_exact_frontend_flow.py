#!/usr/bin/env python3
"""Test that exactly mimics the frontend Preferences.tsx flow"""

import sys
import os
import json

sys.path.insert(0, os.getcwd())

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

print("=" * 60)
print("EXACT FRONTEND FLOW TEST")
print("=" * 60)

USER_ID = "f63dbafe-ba73-4629-958f-05ea61384750"

# Step 1: Frontend loads - GET /profiles/ to get user
print("\n1. Frontend: Load profiles (GET /profiles/)")
response = client.get("/profiles/")
profiles = response.json()
print(f"   Found {len(profiles)} profiles")

# Find our test user
test_profile = None
for p in profiles:
    if p.get("id") == USER_ID:
        test_profile = p
        break

if not test_profile:
    print("   ERROR: User not found!")
    sys.exit(1)

print(f"   Found user: {test_profile.get('full_name')}")

# Step 2: Frontend loads - GET /preferences/{user_id}
print(f"\n2. Frontend: Load preferences (GET /preferences/{USER_ID[:16]}...)")
response = client.get(f"/preferences/{USER_ID}")
print(f"   Status: {response.status_code}")

if response.status_code == 200:
    prefs = response.json()
    print(f"   Found existing preferences")
    print(f"   target_roles: {prefs.get('target_roles')}")
    print(f"   remote_only: {prefs.get('remote_only')}")
    preferences_exist = True
elif response.status_code == 404:
    print(f"   No preferences found (404)")
    preferences_exist = False
else:
    print(f"   ERROR: Unexpected status {response.status_code}")
    sys.exit(1)

# Step 3: Frontend Save button clicked
print("\n3. Frontend: Click Save button")

preferencesData = {
    "target_roles": ["Software Engineer", "AI Engineer"],
    "desired_locations": ["Remote", "India"],
    "job_types": ["full-time", "internship"],
    "min_salary": 1000000,
    "currency": "INR",
    "remote_only": True,
    "auto_apply_threshold": 0.8,
    "excluded_companies": []
}

print(f"   preferencesData to send: {json.dumps(preferencesData, indent=2)[:200]}...")

if preferences_exist:
    # Update existing - use PUT
    print(f"\n   Branch: Preferences exist, calling updatePreferences")
    print(f"   PUT /preferences/{USER_ID[:16]}...")
    response = client.put(f"/preferences/{USER_ID}", json=preferencesData)
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        print(f"   SUCCESS!")
    else:
        print(f"   ERROR: {response.json()}")
        sys.exit(1)
else:
    # Create new - use POST with query param
    print(f"\n   Branch: No preferences, calling createPreferences")
    print(f"   POST /preferences/?user_id={USER_ID[:16]}...")
    response = client.post("/preferences/", params={"user_id": USER_ID}, json=preferencesData)
    print(f"   Status: {response.status_code}")
    if response.status_code == 201:
        print(f"   SUCCESS! Created")
    elif response.status_code == 409:
        print(f"   CONFLICT (already exists, now using PUT)")
        response = client.put(f"/preferences/{USER_ID}", json=preferencesData)
        print(f"   PUT Status: {response.status_code}")
    else:
        print(f"   ERROR: {response.json()}")
        sys.exit(1)

# Step 4: Verify data persisted
print(f"\n4. Verify: GET /preferences/{USER_ID[:16]}...")
response = client.get(f"/preferences/{USER_ID}")
print(f"   Status: {response.status_code}")
if response.status_code == 200:
    prefs = response.json()
    print(f"   remote_only: {prefs.get('remote_only')}")
    print(f"   min_salary: {prefs.get('min_salary')}")
    print(f"   target_roles: {prefs.get('target_roles')}")
    
    if prefs.get('remote_only') == True and prefs.get('min_salary') == 1000000:
        print("\n" + "=" * 60)
        print("FRONTEND FLOW SUCCESS!")
        print("=" * 60)
    else:
        print("\n   ERROR: Values not correct!")
        sys.exit(1)
else:
    print(f"   ERROR: Could not retrieve preferences")
    sys.exit(1)

# Step 5: Test what happens with empty initial state
print("\n" + "=" * 60)
print("TESTING EMPTY INITIAL STATE")
print("=" * 60)

# Create a new test user without preferences
import uuid
new_user_data = {
    "full_name": "New Test User",
    "email": f"newtest-{uuid.uuid4().hex}@example.com"
}
response = client.post("/profiles/", json=new_user_data)
new_user_id = response.json()["id"]
print(f"\n1. Created new user: {new_user_id[:16]}...")

print(f"2. GET /preferences/{new_user_id[:16]}...")
response = client.get(f"/preferences/{new_user_id}")
print(f"   Status: {response.status_code}")
if response.status_code == 404:
    print("   CORRECT: 404 for user with no preferences")
else:
    print("   ERROR: Should be 404!")
    sys.exit(1)

# Now try to create preferences for this user
print(f"3. POST /preferences/?user_id={new_user_id[:16]}...")
response = client.post("/preferences/", params={"user_id": new_user_id}, json=preferencesData)
print(f"   Status: {response.status_code}")
if response.status_code == 201:
    print("   SUCCESS! Created preferences for new user")
    print(f"   remote_only: {response.json().get('remote_only')}")
else:
    print(f"   ERROR: {response.json()}")
    sys.exit(1)

print("\n" + "=" * 60)
print("ALL TESTS PASSED!")
print("=" * 60)

