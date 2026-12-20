#!/usr/bin/env python3
"""Test suite for Job Preferences API"""

import sys
import os
import uuid

# Add project root to path
sys.path.insert(0, os.getcwd())

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.database import engine
from backend.app.models.models import UserProfile, JobPreferences

# Create test client
client = TestClient(app)


def test_preferences_crud():
    """Test job preferences CRUD operations"""
    print("\n=== TEST: Preferences CRUD ===")
    
    # Create a test profile first
    profile_data = {
        "full_name": "Preferences Test User",
        "email": f"prefs-test-{uuid.uuid4().hex}@example.com",
        "location": "Test Location",
    }
    response = client.post("/profiles/", json=profile_data)
    print(f"  CREATE PROFILE: {response.status_code}")
    assert response.status_code == 201, f"Failed to create profile: {response.json()}"
    profile_id = response.json()["id"]
    print(f"  Profile ID: {profile_id}")
    
    # Test 1: GET preferences when none exist (should return 404)
    print("\n  Test 1: GET /preferences/{user_id} when no preferences exist")
    response = client.get(f"/preferences/{profile_id}")
    print(f"    Status: {response.status_code}")
    assert response.status_code == 404, "Expected 404 when no preferences exist"
    print("    PASS - Returns 404 as expected")
    
    # Test 2: POST to create preferences
    print("\n  Test 2: POST /preferences/ to create preferences")
    prefs_data = {
        "target_roles": ["Software Engineer", "AI Engineer"],
        "desired_locations": ["Remote", "India"],
        "job_types": ["full-time", "internship"],
        "min_salary": 1000000,
        "currency": "INR",
        "remote_only": True,
        "auto_apply_threshold": 0.8,
        "excluded_companies": ["Competition Inc"]
    }
    response = client.post("/preferences/", params={"user_id": profile_id}, json=prefs_data)
    print(f"    Status: {response.status_code}")
    assert response.status_code == 201, f"Failed to create preferences: {response.json()}"
    created_prefs = response.json()
    print(f"    Created prefs: {created_prefs}")
    print(f"    remote_only value: {created_prefs.get('remote_only')}")
    print(f"    Created prefs ID: {created_prefs['id']}")
    assert created_prefs["target_roles"] == prefs_data["target_roles"]
    assert created_prefs.get("remote_only") == True, f"Expected remote_only=True, got {created_prefs.get('remote_only')}"
    print("    PASS - Preferences created successfully")
    
    # Test 3: GET preferences after creation
    print("\n  Test 3: GET /preferences/{user_id} after creation")
    response = client.get(f"/preferences/{profile_id}")
    print(f"    Status: {response.status_code}")
    assert response.status_code == 200
    loaded_prefs = response.json()
    assert loaded_prefs["target_roles"] == prefs_data["target_roles"]
    print("    PASS - Preferences loaded correctly")
    
    # Test 4: POST duplicate (should return 409)
    print("\n  Test 4: POST duplicate preferences (should return 409)")
    response = client.post("/preferences/", params={"user_id": profile_id}, json=prefs_data)
    print(f"    Status: {response.status_code}")
    assert response.status_code == 409, "Expected 409 Conflict for duplicate"
    print("    PASS - Returns 409 Conflict as expected")
    
    # Test 5: PUT to update preferences
    print("\n  Test 5: PUT /preferences/{user_id} to update")
    update_data = {
        "target_roles": ["Senior Software Engineer"],
        "min_salary": 1500000
    }
    response = client.put(f"/preferences/{profile_id}", json=update_data)
    print(f"    Status: {response.status_code}")
    assert response.status_code == 200
    updated_prefs = response.json()
    assert updated_prefs["target_roles"] == ["Senior Software Engineer"]
    assert updated_prefs["min_salary"] == 1500000
    print("    PASS - Preferences updated successfully")
    
    # Test 6: Verify update persisted
    print("\n  Test 6: Verify update persisted after reload")
    response = client.get(f"/preferences/{profile_id}")
    assert response.status_code == 200
    prefs = response.json()
    assert prefs["target_roles"] == ["Senior Software Engineer"]
    assert prefs["min_salary"] == 1500000
    print("    PASS - Update persisted correctly")
    
    # Test 7: POST with non-existent user (should return 404)
    print("\n  Test 7: POST with non-existent user_id (should return 404)")
    fake_user_id = str(uuid.uuid4())
    response = client.post("/preferences/", params={"user_id": fake_user_id}, json=prefs_data)
    print(f"    Status: {response.status_code}")
    assert response.status_code == 404, "Expected 404 for non-existent user"
    print("    PASS - Returns 404 for non-existent user")
    
    # Test 8: DELETE preferences
    print("\n  Test 8: DELETE /preferences/{user_id}")
    response = client.delete(f"/preferences/{profile_id}")
    print(f"    Status: {response.status_code}")
    assert response.status_code == 204
    print("    PASS - Preferences deleted")
    
    # Test 9: GET after delete (should return 404)
    print("\n  Test 9: GET after delete (should return 404)")
    response = client.get(f"/preferences/{profile_id}")
    print(f"    Status: {response.status_code}")
    assert response.status_code == 404
    print("    PASS - Returns 404 after deletion")
    
    # Test 10: POST again to create after delete
    print("\n  Test 10: POST again to create preferences after delete")
    response = client.post("/preferences/", params={"user_id": profile_id}, json=prefs_data)
    print(f"    Status: {response.status_code}")
    assert response.status_code == 201
    print("    PASS - Can create preferences again after delete")
    
    print("\n=== PREFERENCES CRUD TEST PASSED ===")


def test_preferences_validation():
    """Test preferences validation and edge cases"""
    print("\n=== TEST: Preferences Validation ===")
    
    # Create a test profile
    profile_data = {
        "full_name": "Validation Test User",
        "email": f"validation-{uuid.uuid4().hex}@example.com",
    }
    response = client.post("/profiles/", json=profile_data)
    profile_id = response.json()["id"]
    
    # Test with minimal data
    print("\n  Test: Create preferences with minimal data")
    minimal_prefs = {
        "target_roles": [],
        "desired_locations": ["Remote"],
        "job_types": ["full-time"],
        "min_salary": None,
        "currency": "USD",
        "remote_only": False,
        "auto_apply_threshold": 0.5,
        "excluded_companies": []
    }
    response = client.post("/preferences/", params={"user_id": profile_id}, json=minimal_prefs)
    print(f"    Status: {response.status_code}")
    assert response.status_code == 201
    print("    PASS - Minimal preferences created")
    
    print("\n=== VALIDATION TEST PASSED ===")


if __name__ == "__main__":
    tests = [test_preferences_crud, test_preferences_validation]
    
    results = {"passed": 0, "failed": 0, "errors": []}
    
    for test in tests:
        try:
            if test():
                results["passed"] += 1
            else:
                results["failed"] += 1
        except Exception as e:
            results["failed"] += 1
            results["errors"].append((test.__name__, str(e)))
            import traceback
            print(f"  FAIL: {e}")
            traceback.print_exc()
    
    print("\n" + "="*50)
    print("FINAL RESULTS")
    print("="*50)
    print(f"Passed: {results['passed']}/{len(tests)}")
    print(f"Failed: {results['failed']}/{len(tests)}")
    
    if results["errors"]:
        print("\nErrors:")
        for name, error in results["errors"]:
            print(f"  - {name}: {error}")
    
    print(f"\nCompletion: {(results['passed']/len(tests)*100):.0f}%")
    
    sys.exit(0 if results["failed"] == 0 else 1)