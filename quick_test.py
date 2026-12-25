#!/usr/bin/env python3
import sys
sys.path.insert(0, '.')
from fastapi.testclient import TestClient
from backend.app.main import app
import json

client = TestClient(app)
USER_ID = 'f63dbafe-ba73-4629-958f-05ea61384750'

# Test 1: GET preferences
print('Test 1: GET /preferences/{USER_ID}')
r = client.get(f'/preferences/{USER_ID}')
print(f'Status: {r.status_code}')
if r.status_code == 200:
    print('Found existing preferences')
    prefs = r.json()
    print(f'remote_only: {prefs.get("remote_only")}')
elif r.status_code == 404:
    print('No preferences (404)')
else:
    print(f'ERROR: {r.text}')

# Test 2: Try POST with query param
prefs_data = {'target_roles': ['Test'], 'desired_locations': ['Remote'], 'job_types': ['full-time'], 'min_salary': 500000, 'currency': 'INR', 'remote_only': True, 'auto_apply_threshold': 0.75, 'excluded_companies': []}
print('\nTest 2: POST /preferences/?user_id=...')
r = client.post('/preferences/', params={'user_id': USER_ID}, json=prefs_data)
print(f'Status: {r.status_code}')
print(f'Response: {r.text}')

# Test 3: PUT to update
print('\nTest 3: PUT /preferences/{USER_ID}')
update_data = {'min_salary': 1000000, 'remote_only': False}
r = client.put(f'/preferences/{USER_ID}', json=update_data)
print(f'Status: {r.status_code}')
print(f'Response: {r.text}')

# Test 4: GET again
print('\nTest 4: GET /preferences/{USER_ID}')
r = client.get(f'/preferences/{USER_ID}')
print(f'Status: {r.status_code}')
prefs = r.json()
print(f'min_salary: {prefs.get("min_salary")}')
print(f'remote_only: {prefs.get("remote_only")}')

