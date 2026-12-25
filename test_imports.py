#!/usr/bin/env python
# This script tests imports for the automation module

import os
import sys

# Get the project root
project_root = r"E:\Development\JobPilotAI"
backend_dir = os.path.join(project_root, "backend")

# Add backend to path
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Change working directory to backend
os.chdir(backend_dir)

# Now try the imports
print(f"Working directory: {os.getcwd()}")
print(f"Python path includes: {backend_dir}")

try:
    from app.main import app
    print("✓ FastAPI app import: OK")
except Exception as e:
    print(f"✗ FastAPI app import failed: {e}")

try:
    from app.api import automation_router
    print("✓ Automation router import: OK")
except Exception as e:
    print(f"✗ Automation router import failed: {e}")

try:
    from app.schemas.automation_schemas import (
        TaskCreate, TaskStatusUpdate, TaskApprove, TaskCancel,
        StartAutomation, PauseAutomation, ResumeAutomation, CancelAutomation,
        SubmissionRequest, FormTemplateCreate, FormTemplateResponse, FormFieldMapping
    )
    print("✓ Automation schemas import: OK")
except Exception as e:
    print(f"✗ Automation schemas import failed: {e}")

try:
    from app.services.automation_service import AutomationService
    print("✓ AutomationService import: OK")
except Exception as e:
    print(f"✗ AutomationService import failed: {e}")

# Check if automation module file exists
automation_file = os.path.join(backend_dir, "app", "api", "automation_router.py")
if os.path.exists(automation_file):
    print(f"✓ Automation router file exists: {automation_file}")
else:
    print(f"✗ Automation router file NOT found: {automation_file}")

# List the api directory
api_dir = os.path.join(backend_dir, "app", "api")
if os.path.isdir(api_dir):
    files = os.listdir(api_dir)
    print(f"✓ API directory contents: {files}")