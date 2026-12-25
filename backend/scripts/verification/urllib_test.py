#!/usr/bin/env python3
"""Simple HTTP test using urllib to avoid httpx issues"""

import urllib.request
import urllib.error
import json
import uuid
import sys
import os

BASE_URL = "http://127.0.0.1:8001"

output = []
output.append("=" * 60)
output.append("JOBPILOT AI - HTTP VERIFICATION (urllib)")
output.append("=" * 60)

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
        try:
            return e.code, json.loads(e.read().decode('utf-8'))
        except:
            return e.code, e.read().decode('utf-8')
    except Exception as e:
        return None, str(e)

# Test 1: Root endpoint
output.append("\n1. Root endpoint (/)")
status, resp = make_request('/')
output.append(f"   Status: {status}")
if status == 200:
    output.append(f"   Response: {resp}")
    output.append("   PASS")
else:
    output.append("   FAIL")

# Test 2: Health endpoint
output.append("\n2. Health endpoint (/api/v1/health)")
status, resp = make_request('/api/v1/health')
output.append(f"   Status: {status}")
if status == 200:
    output.append(f"   Response: {json.dumps(resp, indent=2)[:200]}...")
    if resp.get('status') == 'healthy':
        output.append("   PASS")
    else:
        output.append("   FAIL: Not healthy")
else:
    output.append(f"   FAIL: Got {status}")

# Test 3: OpenAPI spec
output.append("\n3. OpenAPI spec (/api/v1/openapi.json)")
status, resp = make_request('/api/v1/openapi.json')
output.append(f"   Status: {status}")
if status == 200:
    paths = list(resp.get('paths', {}).keys())
    output.append(f"   Paths count: {len(paths)}")
    output.append(f"   Sample: {paths[:8]}")
    if '/profiles' in resp.get('paths', {}):
        output.append("   PASS")
    else:
        output.append("   FAIL: /profiles not in paths")
else:
    output.append(f"   FAIL: Got {status}")

# Test 4: Profile creation
output.append("\n4. Profile creation (/profiles/)")
data = {
    "full_name": "HTTP Test User",
    "email": f"http-{uuid.uuid4().hex}@example.com",
    "location": "Test Location",
    "skills": ["Python", "AI", "FastAPI"]
}
status, resp = make_request('/profiles/', data, 'POST')
output.append(f"   Status: {status}")
if status == 201:
    profile_id = resp.get('id')
    output.append(f"   Created profile ID: {profile_id}")
    output.append("   PASS")
else:
    output.append(f"   Response: {resp}")
    output.append("   FAIL")

# Test 5: Profile retrieval
output.append("\n5. Profile retrieval (/profiles/{id})")
# First create a profile
data = {
    "full_name": "Retrieval Test User",
    "email": f"retrieve-{uuid.uuid4().hex}@example.com"
}
status, create_resp = make_request('/profiles/', data, 'POST')
if status == 201:
    profile_id = create_resp.get('id')
    status, resp = make_request(f'/profiles/{profile_id}')
    output.append(f"   Status: {status}")
    if status == 200:
        output.append(f"   Retrieved: {resp}")
        output.append("   PASS")
    else:
        output.append(f"   FAIL: {resp}")
else:
    output.append(f"   FAIL: Could not create profile - {create_resp}")

# Test 6: Profile listing
output.append("\n6. Profile listing (/profiles/)")
status, resp = make_request('/profiles/')
output.append(f"   Status: {status}")
if status == 200:
    output.append(f"   Count: {len(resp)} profiles")
    output.append("   PASS")
else:
    output.append(f"   FAIL: {resp}")

# Test 7: Swagger docs
output.append("\n7. Swagger docs (/docs)")
url = f"{BASE_URL}/docs"
try:
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=10) as response:
        status = response.status
        content_type = response.headers.get('Content-Type', '')
        output.append(f"   Status: {status}")
        output.append(f"   Content-Type: {content_type[:50]}")
        if status == 200 and 'text/html' in content_type:
            output.append("   PASS")
        else:
            output.append("   FAIL")
except Exception as e:
    output.append(f"   FAIL: {e}")

output.append("\n" + "=" * 60)
output.append("VERIFICATION COMPLETE")
output.append("=" * 60)

# Write output
result = "\n".join(output)
print(result)

_results_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'http_results.txt')
with open(_results_path, 'w') as f:
    f.write(result)

print(f"\nResults written to: {_results_path}")
