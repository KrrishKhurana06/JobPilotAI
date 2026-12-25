#!/usr/bin/env python3
"""Quick HTTP verification tests"""

import sys
import os
import json
import uuid

sys.path.insert(0, os.getcwd())

import httpx

BASE_URL = "http://127.0.0.1:8001"

print("=" * 60)
print("JOBPILOT AI - HTTP VERIFICATION")
print("=" * 60)

results = {"passed": 0, "failed": 0, "tests": []}

def test(name):
    def decorator(func):
        def wrapper():
            try:
                func()
                results["passed"] += 1
                results["tests"].append((name, "PASS", None))
                print(f"âœ“ {name}")
                return True
            except Exception as e:
                results["failed"] += 1
                results["tests"].append((name, "FAIL", str(e)))
                print(f"âœ— {name}: {e}")
                return False
        return wrapper
    return decorator

@test("Health endpoint")
def test_health():
    r = httpx.get(f"{BASE_URL}/api/v1/health", timeout=5.0)
    print(f"  Status: {r.status_code}")
    assert r.status_code == 200, f"Expected 200, got {r.status_code}"
    data = r.json()
    print(f"  Response: {json.dumps(data, indent=2)[:200]}...")
    assert data["status"] == "healthy"

@test("Root endpoint")
def test_root():
    r = httpx.get(f"{BASE_URL}/", timeout=5.0)
    print(f"  Status: {r.status_code}")
    assert r.status_code == 200
    data = r.json()
    assert "message" in data
    assert "JobPilot AI" in data["message"]

@test("OpenAPI spec")
def test_openapi():
    r = httpx.get(f"{BASE_URL}/api/v1/openapi.json", timeout=5.0)
    print(f"  Status: {r.status_code}")
    assert r.status_code == 200
    spec = r.json()
    assert "paths" in spec
    paths = list(spec["paths"].keys())
    print(f"  Paths count: {len(paths)}")
    print(f"  Sample paths: {paths[:8]}")
    assert "/profiles" in spec["paths"] or "/profiles/" in spec["paths"]

@test("Swagger docs")
def test_docs():
    r = httpx.get(f"{BASE_URL}/docs", timeout=5.0)
    print(f"  Status: {r.status_code}")
    assert r.status_code == 200
    assert "text/html" in r.headers.get("content-type", "")

@test("Profile creation")
def test_create_profile():
    data = {
        "full_name": "HTTP Test User",
        "email": f"http-{uuid.uuid4().hex}@example.com",
        "location": "Test Location",
        "skills": ["Python", "AI", "FastAPI"]
    }
    r = httpx.post(f"{BASE_URL}/profiles/", json=data, timeout=10.0)
    print(f"  Status: {r.status_code}")
    assert r.status_code == 201, f"Expected 201, got {r.status_code}: {r.text}"
    profile_id = r.json()["id"]
    print(f"  Created ID: {profile_id}")

@test("Profile retrieval")
def test_get_profile():
    data = {
        "full_name": "Retrieval Test User",
        "email": f"retrieve-{uuid.uuid4().hex}@example.com"
    }
    create_r = httpx.post(f"{BASE_URL}/profiles/", json=data, timeout=10.0)
    assert create_r.status_code == 201
    profile_id = create_r.json()["id"]

    r = httpx.get(f"{BASE_URL}/profiles/{profile_id}", timeout=5.0)
    print(f"  Status: {r.status_code}")
    assert r.status_code == 200
    profile = r.json()
    assert profile["id"] == profile_id
    assert profile["full_name"] == data["full_name"]

@test("Profile update")
def test_update_profile():
    data = {
        "full_name": "Update Test User",
        "email": f"update-{uuid.uuid4().hex}@example.com"
    }
    create_r = httpx.post(f"{BASE_URL}/profiles/", json=data, timeout=10.0)
    assert create_r.status_code == 201
    profile_id = create_r.json()["id"]

    update_data = {"location": "Updated Location"}
    r = httpx.put(f"{BASE_URL}/profiles/{profile_id}", json=update_data, timeout=10.0)
    print(f"  Status: {r.status_code}")
    assert r.status_code == 200
    updated = r.json()
    assert updated["location"] == "Updated Location"

@test("Profile listing")
def test_list_profiles():
    r = httpx.get(f"{BASE_URL}/profiles/", timeout=10.0)
    print(f"  Status: {r.status_code}")
    assert r.status_code == 200
    profiles = r.json()
    assert isinstance(profiles, list)
    print(f"  Count: {len(profiles)}")

# Run tests
print("\nRunning HTTP verification tests...")
print("-" * 40)
test_health()
test_root()
test_openapi()
test_docs()
test_create_profile()
test_get_profile()
test_update_profile()
test_list_profiles()

# Summary
print("\n" + "=" * 60)
print("HTTP VERIFICATION SUMMARY")
print("=" * 60)
passed = sum(1 for _, status, _ in results["tests"] if status == "PASS")
failed = sum(1 for _, status, _ in results["tests"] if status == "FAIL")

print(f"\nTotal: {passed} passed, {failed} failed")

if failed > 0:
    print("\nFailed tests:")
    for name, status, error in results["tests"]:
        if status == "FAIL":
            print(f"  - {name}: {error}")

sys.exit(0 if failed == 0 else 1)
