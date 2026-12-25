#!/usr/bin/env python3
"""Test script that simulates the exact frontend flow for Preferences"""

import sys
import os
import json
import uuid

sys.path.insert(0, os.getcwd())

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

print("=" * 60)
print("PREFERENCES FRONTEND FLOW TEST")
print("=" * 60)

# Step 1: Get first profile (like frontend does)
print("\n1. Loading profiles (GET /profiles/)...")
response = client.get("/profiles/")
profiles = response.json()
print(f"   Found {len(profiles)} profiles")

if not profiles:
    print("   ERROR: No profiles found!")
    sys.exit(1)

user_id = profiles[0]["id"]
print(f"   Using user ID: {user_id}")

# Step 2: Get preferences for this user (like frontend does)
print(f"\n2. Loading preferences (GET /preferences/{user_id})...")
response = client.get(f"/preferences/{user_id}")
print(f"   Status: {response.status_code}")

if response.status_code == 404:
    print("   No preferences found - showing empty form (expected)")
    preferences_exist = False
elif response.status_code == 200:
    print("   Loaded existing preferences")
    preferences_exist = True
else:
    print(f"   ERROR: Unexpected status code")
    sys.exit(1)

# Step 3: Try to save preferences (like frontend Save button)
print("\n3. Saving preferences (POST /preferences/?user_id=...)...")

prefs_data = {
    "target_roles": ["Software Engineer", "AI Engineer"],
    "desired_locations": ["Remote", "India"],
    "job_types": ["full-time", "internship"],
    "min_salary": 1000000,
    "currency": "INR",
    "remote_only": True,
    "auto_apply_threshold": 0.8,
    "excluded_companies": []
}

if not preferences_exist:
    # Create new - use query param approach from frontend
    response = client.post("/preferences/", params={"user_id": user_id}, json=prefs_data)
    print(f"   POST /preferences/?user_id={user_id}")
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 201:
        print("   SUCCESS! Preferences created")
        created = response.json()
        print(f"   remote_only: {created.get('remote_only')}")
        print(f"   min_salary: {created.get('min_salary')}")
        print(f"   target_roles: {created.get('target_roles')}")
    else:
        print(f"   FAILED! Response: {response.json()}")
        sys.exit(1)
else:
    # Update existing
    response = client.put(f"/preferences/{user_id}", json=prefs_data)
    print(f"   PUT /preferences/{user_id}")
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        print("   SUCCESS! Preferences updated")
    else:
        print(f"   FAILED! Response: {response.json()}")
        sys.exit(1)

# Step 4: Verify persistence (reload)
print("\n4. Verifying persistence (GET /preferences/{user_id})...")
response = client.get(f"/preferences/{user_id}")
print(f"   Status: {response.status_code}")
prefs = response.json()
print(f"   remote_only: {prefs.get('remote_only')}")
print(f"   min_salary: {prefs.get('min_salary')}")
print(f"   target_roles: {prefs.get('target_roles')}")

if prefs.get("remote_only") == True and prefs.get("min_salary") == 1000000:
    print("\n" + "=" * 60)
    print("FRONTEND FLOW TEST PASSED!")
    print("=" * 60)
else:
    print("\n   ERROR: Values not persisted correctly!")
    sys.exit(1)

# Step 5: Test with non-existent user (edge case)
print("\n5. Testing with non-existent user ID...")
fake_id = str(uuid.uuid4())
response = client.post("/preferences/", params={"user_id": fake_id}, json=prefs_data)
print(f"   POST /preferences/?user_id={fake_id[:8]}...")
print(f"   Status: {response.status_code}")
if response.status_code == 404:
    print("   CORRECT: Returns 404 for non-existent user")
else:
    print(f"   ERROR: Should return 404 for non-existent user!")
    sys.exit(1)

print("\n" + "=" * 60)
print("ALL TESTS PASSED!")
print("=" * 60)

