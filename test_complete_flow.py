#!/usr/bin/env python3
"""Complete end-to-end test simulating fresh user flow"""

import sys
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from backend.app.main import app
import uuid

client = TestClient(app)

print("=" * 60)
print("COMPLETE END-TO-END FLOW TEST")
print("Simulating a FRESH user with NO preferences")
print("=" * 60)

# Step 1: Create a NEW user (simulating first-time user)
print("\n1. Create NEW user profile")
user_data = {
    "full_name": "Fresh User",
    "email": f"fresh-{uuid.uuid4().hex}@example.com",
    "location": "Test Location"
}
response = client.post("/profiles/", json=user_data)
user_id = response.json()["id"]
print(f"   Created profile: {user_id}")

# Step 2: Try GET preferences (should be 404 - no preferences yet)
print("\n2. GET /preferences/{user_id} (no preferences yet)")
response = client.get(f"/preferences/{user_id}")
print(f"   Status: {response.status_code}")
if response.status_code == 404:
    print("   CORRECT: 404 - No preferences exist")
    print(f"   Frontend would show: 'No preferences saved yet.'")
elif response.status_code == 200:
    print("   UNEXPECTED: Preferences already exist!")
    sys.exit(1)

# Step 3: POST to create preferences (simulating Save button click)
print("\n3. POST /preferences/?user_id={user_id} (Save button)")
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
response = client.post("/preferences/", params={"user_id": user_id}, json=prefs_data)
print(f"   Status: {response.status_code}")

if response.status_code == 201:
    print("   SUCCESS! Preferences created via POST")
    created = response.json()
    print(f"   remote_only: {created.get('remote_only')}")
    print(f"   min_salary: {created.get('min_salary')}")
elif response.status_code == 409:
    print("   CONFLICT - already exists, should use PUT")
elif response.status_code == 404:
    print("   ERROR 404 - User doesn't exist? Something is wrong!")
    print(f"   Response: {response.json()}")
    sys.exit(1)
else:
    print(f"   ERROR: Unexpected status {response.status_code}")
    print(f"   Response: {response.text}")
    sys.exit(1)

# Step 4: GET to verify persistence
print("\n4. GET /preferences/{user_id} (verify persistence)")
response = client.get(f"/preferences/{user_id}")
print(f"   Status: {response.status_code}")
if response.status_code == 200:
    prefs = response.json()
    print(f"   remote_only: {prefs.get('remote_only')}")
    print(f"   min_salary: {prefs.get('min_salary')}")
    print(f"   target_roles: {prefs.get('target_roles')}")
elif response.status_code == 404:
    print("   ERROR: Data not persisted!")
    sys.exit(1)

# Step 5: PUT to update (simulating Update preferences)
print("\n5. PUT /preferences/{user_id} (update preferences)")
update_data = {
    "min_salary": 1000000,
    "remote_only": False
}
response = client.put(f"/preferences/{user_id}", json=update_data)
print(f"   Status: {response.status_code}")
if response.status_code == 200:
    print("   SUCCESS! Preferences updated")
else:
    print(f"   ERROR: {response.json()}")
    sys.exit(1)

# Step 6: GET to verify update
print("\n6. GET /preferences/{user_id} (verify update)")
response = client.get(f"/preferences/{user_id}")
prefs = response.json()
print(f"   min_salary: {prefs.get('min_salary')}")
print(f"   remote_only: {prefs.get('remote_only')}")

if prefs.get('min_salary') == 1000000 and prefs.get('remote_only') == False:
    print("\n" + "=" * 60)
    print("FRONTEND FLOW TEST PASSED!")
    print("=" * 60)
    print("\nSUMMARY:")
    print("- GET when no prefs = 404 (frontend shows empty form)")
    print("- POST when no prefs = 201 (creates preferences)")
    print("- GET after POST = 200 (loads preferences)")
    print("- PUT to update = 200 (updates preferences)")
    print("- GET after PUT = 200 (verifies persistence)")
else:
    print("\nERROR: Update not persisted correctly!")
    sys.exit(1)

