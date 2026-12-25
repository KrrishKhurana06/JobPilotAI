#!/usr/bin/env python3
"""Test root endpoint directly"""

import sys
import os
import time

sys.path.insert(0, os.getcwd())

print("=" * 60)
print("ROOT ENDPOINT TEST")
print("=" * 60)

from backend.app.main import app

# Simulate request
print("\n1. Testing app directly...")
from starlette.testclient import TestClient

client = TestClient(app)

print("\n2. GET /...")
try:
    response = client.get("/")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
    print("   PASS")
except Exception as e:
    print(f"   FAIL: {e}")

print("\n3. GET /api/v1/health...")
try:
    response = client.get("/api/v1/health")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
    print("   PASS")
except Exception as e:
    print(f"   FAIL: {e}")

print("\n4. GET /docs...")
try:
    response = client.get("/docs")
    print(f"   Status: {response.status_code}")
    print(f"   Content-Type: {response.headers.get('content-type', '')[:50]}")
    print("   PASS")
except Exception as e:
    print(f"   FAIL: {e}")

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
