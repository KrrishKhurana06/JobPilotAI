#!/usr/bin/env python3
"""Test PDF and DOCX upload with valid content"""

import sys
import os
import json
from io import BytesIO

sys.path.insert(0, os.getcwd())

print("=" * 60)
print("RESUME UPLOAD WITH VALID CONTENT TEST")
print("=" * 60)

from backend.app.main import app
from starlette.testclient import TestClient

client = TestClient(app)

# First, create a user profile
import uuid

profile_data = {
    "full_name": "John Doe",
    "email": f"resume-{uuid.uuid4().hex[:8]}@example.com",
    "skills": ["Python", "AI", "FastAPI"]
}

response = client.post("/profiles/", json=profile_data)
if response.status_code == 201:
    user_id = response.json()["id"]
    print(f"\n1. Created user profile: {user_id}")
else:
    # Get existing profile
    response = client.get("/profiles/")
    profiles = response.json()
    user_id = profiles[0]["id"] if profiles else None
    print(f"\n1. Using existing profile: {user_id}")

# Test 1: Create valid PDF using pymupdf
print("\n2. Creating valid PDF with pymupdf...")
pdf_content = None
try:
    import pymupdf
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((100, 100), "John Doe - Software Engineer\n\nExperience:\n  - Software Engineer at Tech Corp (2020-Present)\n  - Junior Developer at Startup Inc (2018-2020)\n\nEducation:\n  - B.S. Computer Science, University of Tech\n\nSkills:\n  - Python\n  - FastAPI\n  - AI/ML")
    pdf_buffer = BytesIO()
    doc.save(pdf_buffer)
    pdf_content = pdf_buffer.getvalue()
    print(f"   Created valid PDF: {len(pdf_content)} bytes")
except ImportError:
    print("   pymupdf not available, skipping PDF test")

if pdf_content:
    files = {"upload_file": ("john_doe_resume.pdf", BytesIO(pdf_content), "application/pdf")}
    data = {"title": "John Doe Resume", "is_master": "true"}
    if user_id:
        data["user_id"] = user_id

    print("\n3. Uploading PDF resume...")
    response = client.post("/resumes/upload", files=files, data=data)
    print(f"   Status: {response.status_code}")
    if response.status_code == 201:
        result = response.json()
        print(f"   âœ“ PDF uploaded successfully")
        print(f"   ID: {result.get('id')}")
        print(f"   Title: {result.get('title')}")
        print(f"   File type: {result.get('file_type')}")
    else:
        print(f"   Response: {response.text}")

# Test 2: Create valid DOCX using python-docx
print("\n4. Creating valid DOCX...")
try:
    from docx import Document
    doc = Document()
    doc.add_heading('John Doe - Software Engineer', 0)
    doc.add_paragraph('Experience:')
    doc.add_paragraph('  - Software Engineer at Tech Corp (2020-Present)')
    doc.add_paragraph('  - Junior Developer at Startup Inc (2018-2020)')
    doc.add_paragraph('Education:')
    doc.add_paragraph('  - B.S. Computer Science, University of Tech')

    docx_buffer = BytesIO()
    doc.save(docx_buffer)
    docx_content = docx_buffer.getvalue()
    print(f"   Created valid DOCX: {len(docx_content)} bytes")

    files = {"upload_file": ("john_doe_resume.docx", BytesIO(docx_content), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    data = {"title": "John Doe Resume DOCX", "is_master": "true"}
    if user_id:
        data["user_id"] = user_id

    print("\n5. Uploading DOCX resume...")
    response = client.post("/resumes/upload", files=files, data=data)
    print(f"   Status: {response.status_code}")
    if response.status_code == 201:
        result = response.json()
        print(f"   âœ“ DOCX uploaded successfully")
        print(f"   ID: {result.get('id')}")
    else:
        print(f"   Response: {response.text}")
except ImportError:
    print("   python-docx not available, skipping DOCX test")

# Test 3: List resumes
print("\n6. Listing all resumes...")
response = client.get("/resumes/")
if response.status_code == 200:
    resumes = response.json()
    print(f"   Total resumes: {len(resumes)}")
    for r in resumes[:3]:  # Show first 3
        print(f"   - {r.get('title')} (type: {r.get('file_type')}, ID: {r.get('id')[:8]}...)")
    print("   âœ“ PASS")
else:
    print("   FAIL")

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
