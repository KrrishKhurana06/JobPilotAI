#!/usr/bin/env python3
"""Simple HTTP test using urllib to avoid httpx issues"""

import urllib.request
import urllib.error
import json
import uuid

BASE_URL = "http://127.0.0.1:8001"

print("=" * 60)
print("JOBPILOT AI - HTTP VERIFICATION (urllib)")
print("=" * 60)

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

        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8')
    except Exception as e:
        return None, str(e)

# Test 1: Root endpoint
print("\n1. Root endpoint (/)")
status, resp = make_request('/')
print(f"   Status: {status}")
if status == 200:
    print(f"   Response: {resp}")
    print("   âœ“ PASS")
else:
    print(f"   âœ— FAIL")

# Test 2: Health endpoint
print("\n2. Health endpoint (/api/v1/health)")
status, resp = make_request('/api/v1/health')
print(f"   Status: {status}")
if status == 200:
    print(f"   Response: {json.dumps(resp, indent=2)[:200]}...")
    if resp.get('status') == 'healthy':
        print("   âœ“ PASS")
    else:
        print("   âœ— FAIL: Not healthy")
else:
    print(f"   âœ— FAIL: Got {status}")

# Test 3: OpenAPI spec
print("\n3. OpenAPI spec (/api/v1/openapi.json)")
status, resp = make_request('/api/v1/openapi.json')
print(f"   Status: {status}")
if status == 200:
    paths = list(resp.get('paths', {}).keys())
    print(f"   Paths count: {len(paths)}")
    print(f"   Sample: {paths[:8]}")
    if '/profiles' in resp.get('paths', {}):
        print("   âœ“ PASS")
    else:
        print("   âœ— FAIL: /profiles not in paths")
else:
    print(f"   âœ— FAIL: Got {status}")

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
    print("   âœ“ PASS")
else:
    print(f"   Response: {resp}")
    print("   âœ— FAIL")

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
        print("   âœ“ PASS")
    else:
        print(f"   âœ— FAIL")
else:
    print("   âœ— FAIL: Could not create profile")

# Test 6: Profile listing
print("\n6. Profile listing (/profiles/)")
status, resp = make_request('/profiles/')
print(f"   Status: {status}")
if status == 200:
    print(f"   Count: {len(resp)} profiles")
    print("   âœ“ PASS")
else:
    print(f"   âœ— FAIL")

# Test 7: Swagger docs
print("\n7. Swagger docs (/docs)")
url = f"{BASE_URL}/docs"
try:
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=10) as response:
        status = response.status
        content_type = response.headers.get('Content-Type', '')
        print(f"   Status: {status}")
        print(f"   Content-Type: {content_type[:50]}")
        if status == 200 and 'text/html' in content_type:
            print("   âœ“ PASS")
        else:
            print("   âœ— FAIL")
except Exception as e:
    print(f"   âœ— FAIL: {e}")

print("\n" + "=" * 60)
print("VERIFICATION COMPLETE")
print("=" * 60)
