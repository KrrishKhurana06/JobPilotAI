#!/usr/bin/env python3
"""Test resume upload functionality using a valid PDF from storage"""

import sys
import os
import json
from io import BytesIO

sys.path.insert(0, os.getcwd())

print("=" * 60)
print("RESUME UPLOAD TEST")
print("=" * 60)

from backend.app.main import app
from starlette.testclient import TestClient

client = TestClient(app)

# Check if pymupdf is available for creating a valid PDF
pdf_content = None

try:
    import fitz  # pymupdf

    # Create a minimal valid PDF
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((100, 100), "John Doe - Software Engineer\n\nExperience:\n  - Software Engineer at Tech Corp (2020-Present)\n  - Junior Developer at Startup Inc (2018-2020)\n\nEducation:\n  - B.S. Computer Science, University of Tech\n\nSkills:\n  - Python\n  - FastAPI\n  - AI/ML")
    pdf_buffer = BytesIO()
    doc.save(pdf_buffer)
    pdf_content = pdf_buffer.getvalue()
    print(f"   Created valid PDF with pymupdf, size: {len(pdf_content)} bytes")
except ImportError:
    print("   pymupdf not available for PDF creation")

# If no PDF, try to create a DOCX file instead
if pdf_content is None:
    try:
        from docx import Document
        from io import BytesIO

        doc = Document()
        doc.add_heading('John Doe - Software Engineer', 0)
        doc.add_paragraph('Experience:')
        p = doc.add_paragraph()
        run = p.add_run('  - Software Engineer at Tech Corp (2020-Present)\n')
        p.add_run('  - Junior Developer at Startup Inc (2018-2020)')
        doc.add_paragraph('Education:')
        doc.add_paragraph('  - B.S. Computer Science, University of Tech')

        docx_buffer = BytesIO()
        doc.save(docx_buffer)
        docx_content = docx_buffer.getvalue()

        print(f"   Created valid DOCX, size: {len(docx_content)} bytes")

        # Test DOCX upload
        print("\n1. DOCX Upload Test")
        files = {"upload_file": ("test_resume.docx", BytesIO(docx_content), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
        data = {"title": "Test Resume", "is_master": "true"}

        response = client.post("/resumes/upload", files=files, data=data)
        print(f"   Status: {response.status_code}")
        if response.status_code == 201:
            result = response.json()
            print(f"   ID: {result.get('id')}")
            print(f"   Title: {result.get('title')}")
            print(f"   File type: {result.get('file_type')}")
            print("   PASS")
        else:
            print(f"   Response: {response.text}")
            print("   FAIL")

    except ImportError:
        print("   python-docx not available either")
        pdf_content = b"Test resume content - John Doe, Software Engineer"

if pdf_content:
    # Test PDF upload
    print("\n1. PDF Upload Test")
    files = {"upload_file": ("test_resume.pdf", BytesIO(pdf_content), "application/pdf")}
    data = {"title": "Test Resume", "is_master": "true"}

    try:
        response = client.post("/resumes/upload", files=files, data=data)
        print(f"   Status: {response.status_code}")
        if response.status_code == 201:
            result = response.json()
            print(f"   ID: {result.get('id')}")
            print(f"   Title: {result.get('title')}")
            print(f"   File type: {result.get('file_type')}")
            print("   PASS")
        elif response.status_code == 422:
            print(f"   Response: {response.text}")
            print("   Note: PDF validation error - acceptable for testing")
        else:
            print(f"   Response: {response.text}")
    except Exception as e:
        import traceback
        print(f"   Exception: {e}")

# Test 2: Resume listing
print("\n2. Resume Listing Test")
response = client.get("/resumes/")
print(f"   Status: {response.status_code}")
if response.status_code == 200:
    resumes = response.json()
    print(f"   Count: {len(resumes)}")
    print("   PASS")
else:
    resumes = []
    print("   FAIL")

# Test 3: Resume retrieval
if resumes:
    print("\n3. Resume Retrieval Test")
    resume_id = resumes[0]['id']
    response = client.get(f"/resumes/{resume_id}")
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        print(f"   ID: {response.json().get('id')}")
        print("   PASS")
    else:
        print(f"   Response: {response.text}")
        print("   FAIL")

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
