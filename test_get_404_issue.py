#!/usr/bin/env python3
"""Test if GET /preferences/{user_id} returns 404"""

import sys
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

USER_ID = "f63dbafe-ba73-4629-958f-05ea61384750"

print("=" * 60)
print("GET /preferences/{user_id} TEST")
print("=" * 60)

print(f"\nGET /preferences/{USER_ID}")
response = client.get(f"/preferences/{USER_ID}")
print(f"Status: {response.status_code}")
if response.status_code == 200:
    print("SUCCESS: Preferences found")
    print(f"Data: {response.json()}")
elif response.status_code == 404:
    print("ERROR: 404 - Preferences not found!")
    print(f"Response: {response.json()}")
else:
    print(f"Unexpected status: {response.status_code}")

print("\n" + "=" * 60)

# Now test with a user that definitively has NO preferences
import uuid
from sqlalchemy import text
from backend.app.database import engine, SessionLocal
from backend.app.models.models import UserProfile

# Create a new user programmatically
db = SessionLocal()
new_user = UserProfile(
    full_name="Fresh Test User",
    email=f"fresh-{uuid.uuid4().hex}@example.com"
)
db.add(new_user)
db.commit()
new_user_id = new_user.id
db.close()

print(f"\nCreated new user with NO preferences: {new_user_id}")

print(f"\nGET /preferences/{new_user_id}")
response = client.get(f"/preferences/{new_user_id}")
print(f"Status: {response.status_code}")
if response.status_code == 404:
    print("CORRECT: 404 for user with no preferences")
    print(f"Response: {response.json()}")
else:
    print(f"Unexpected status: {response.status_code}")

# Now try to create preferences for this user
print(f"\nPOST /preferences/?user_id={new_user_id}")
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
response = client.post("/preferences/", params={"user_id": new_user_id}, json=prefs_data)
print(f"Status: {response.status_code}")
if response.status_code == 201:
    print("SUCCESS: Created preferences")
    prefs = response.json()
    print(f"remote_only: {prefs.get('remote_only')}")
else:
    print(f"ERROR: {response.json()}")

# Now GET should return 200
print(f"\nGET /preferences/{new_user_id}")
response = client.get(f"/preferences/{new_user_id}")
print(f"Status: {response.status_code}")
if response.status_code == 200:
    print("SUCCESS: Preferences found")
    prefs = response.json()
    print(f"remote_only: {prefs.get('remote_only')}")
else:
    print(f"ERROR: {response.json()}")

