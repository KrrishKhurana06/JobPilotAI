#!/usr/bin/env python3
"""Start server, test, and report results - all in one process"""

import sys
import os
import json
import uuid
import threading
import time
import urllib.request
import urllib.error

# Add to path
sys.path.insert(0, os.getcwd())

# Start server in background thread
def run_server():
    import uvicorn
    from backend.app.main import app
    uvicorn.run(app, host="127.0.0.1", port=8003, log_level="error")

# Start server thread
server_thread = threading.Thread(target=run_server, daemon=True)
server_thread.start()

# Wait for server to start
time.sleep(2)

BASE_URL = "http://127.0.0.1:8003"

print("=" * 60)
print("JOBPILOT AI - HTTP VERIFICATION (threaded server)")
print("=" * 60)

results = []

def make_request(path, data=None, method='GET'):
    """Make HTTP request and return status code and response"""
    url = f"{BASE_URL}{path}"
    try:
        if data:
            json_data = json.dumps(data).encode('utf-8')
            req = urllib.request.Request(url, data=json_data, method=method)
            req.add_header('Content-Type', 'application/json')
        else:
            req = urllib.request.Request(url, method=method)

        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status, json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode('utf-8'))
        except:
            return e.code, e.read().decode('utf-8')
    except Exception as e:
        return None, str(e)

# Test 1: Root endpoint
print("\n1. Root endpoint (/)")
status, resp = make_request('/')
print(f"   Status: {status}")
if status == 200:
    print(f"   Response: {resp}")
    print("   PASS")
    results.append(('Root endpoint', True))
else:
    print(f"   FAIL")
    results.append(('Root endpoint', False))

# Test 2: Health endpoint
print("\n2. Health endpoint (/api/v1/health)")
status, resp = make_request('/api/v1/health')
print(f"   Status: {status}")
if status == 200:
    print(f"   Response: {json.dumps(resp, indent=2)[:200]}...")
    if resp.get('status') == 'healthy':
        print("   PASS")
        results.append(('Health endpoint', True))
    else:
        print("   FAIL: Not healthy")
        results.append(('Health endpoint', False))
else:
    print(f"   FAIL: Got {status}")
    results.append(('Health endpoint', False))

# Test 3: OpenAPI spec
print("\n3. OpenAPI spec (/api/v1/openapi.json)")
status, resp = make_request('/api/v1/openapi.json')
print(f"   Status: {status}")
if status == 200:
    paths = list(resp.get('paths', {}).keys())
    print(f"   Paths count: {len(paths)}")
    print(f"   Sample: {paths[:8]}")
    if '/profiles' in resp.get('paths', {}) or '/profiles/' in resp.get('paths', {}):
        print("   PASS")
        results.append(('OpenAPI spec', True))
    else:
        print("   FAIL: /profiles not in paths")
        results.append(('OpenAPI spec', False))
else:
    print(f"   FAIL: Got {status}")
    results.append(('OpenAPI spec', False))

# Test 4: Profile creation
print("\n4. Profile creation (/profiles/)")
data = {
    "full_name": "HTTP Test User",
    "email": f"http-{uuid.uuid4().hex}@example.com",
    "location": "Test Location",
    "skills": ["Python", "AI", "FastAPI"]
}
status, resp = make_request('/profiles/', data, 'POST')
print(f"   Status: {status}")
if status == 201:
    profile_id = resp.get('id')
    print(f"   Created profile ID: {profile_id}")
    print("   PASS")
    results.append(('Profile creation', True))
else:
    print(f"   Response: {resp}")
    print("   FAIL")
    results.append(('Profile creation', False))

# Test 5: Profile retrieval
print("\n5. Profile retrieval (/profiles/{id})")
# First create a profile
data = {
    "full_name": "Retrieval Test User",
    "email": f"retrieve-{uuid.uuid4().hex}@example.com"
}
status, create_resp = make_request('/profiles/', data, 'POST')
if status == 201:
    profile_id = create_resp.get('id')
    status, resp = make_request(f'/profiles/{profile_id}')
    print(f"   Status: {status}")
    if status == 200:
        print(f"   Retrieved: {resp}")
        print("   PASS")
        results.append(('Profile retrieval', True))
    else:
        print(f"   FAIL: {resp}")
        results.append(('Profile retrieval', False))
else:
    print(f"   FAIL: Could not create profile - {create_resp}")
    results.append(('Profile retrieval', False))

# Test 6: Profile listing
print("\n6. Profile listing (/profiles/)")
status, resp = make_request('/profiles/')
print(f"   Status: {status}")
if status == 200:
    print(f"   Count: {len(resp)} profiles")
    print("   PASS")
    results.append(('Profile listing', True))
else:
    print(f"   FAIL: {resp}")
    results.append(('Profile listing', False))

# Test 7: Swagger docs
print("\n7. Swagger docs (/docs)")
url = f"{BASE_URL}/docs"
try:
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=5) as response:
        status = response.status
        content_type = response.headers.get('Content-Type', '')
        print(f"   Status: {status}")
        print(f"   Content-Type: {content_type[:50]}")
        if status == 200 and 'text/html' in content_type:
            print("   PASS")
            results.append(('Swagger docs', True))
        else:
            print("   FAIL")
            results.append(('Swagger docs', False))
except Exception as e:
    print(f"   FAIL: {e}")
    results.append(('Swagger docs', False))

# Summary
print("\n" + "=" * 60)
print("VERIFICATION SUMMARY")
print("=" * 60)
passed = sum(1 for _, status in results if status)
failed = sum(1 for _, status in results if not status)
print(f"\nTotal: {passed} passed, {failed} failed")

if failed > 0:
    print("\nFailed tests:")
    for name, status in results:
        if not status:
            print(f"  - {name}")

sys.exit(0 if failed == 0 else 1)
