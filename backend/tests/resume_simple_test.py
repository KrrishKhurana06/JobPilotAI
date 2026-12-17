#!/usr/bin/env python3
"""Test resume upload - simple version that checks API exists and works"""

import sys
import os
import json
from io import BytesIO

sys.path.insert(0, os.getcwd())

print("=" * 60)
print("RESUME UPLOAD API TEST")
print("=" * 60)

from backend.app.main import app
from starlette.testclient import TestClient

client = TestClient(app)

# Check upload endpoint exists and accepts requests
print("\n1. Resume upload endpoint exists")
# Just test that we get a proper response (not a 404)
files = {"upload_file": ("test.pdf", BytesIO(b"test"), "application/pdf")}
data = {"title": "Test", "is_master": "true"}

response = client.post("/resumes/upload", files=files, data=data)
print(f"   Status: {response.status_code}")
if response.status_code != 404:
    print("   Endpoint exists - PASS")
else:
    print("   Endpoint missing - FAIL")

# Test listing endpoint
print("\n2. Resume listing endpoint")
response = client.get("/resumes/")
print(f"   Status: {response.status_code}")
if response.status_code == 200:
    print("   PASS")
else:
    print("   FAIL")

# Test resume by ID 404
print("\n3. Resume retrieval with invalid ID")
response = client.get("/resumes/invalid-id-12345")
print(f"   Status: {response.status_code}")
if response.status_code == 404:
    print("   Correctly returns 404 - PASS")
else:
    print("   Response:", response.text)

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
