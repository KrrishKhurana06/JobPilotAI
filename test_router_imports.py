#!/usr/bin/env python
import os
import sys

backend_dir = os.path.join(os.getcwd(), "..", "backend") if "backend" not in sys.path else os.getcwd()
if "backend" not in sys.path:
    sys.path.insert(0, r"E:\Development\JobPilotAI\backend")

os.chdir(r"E:\Development\JobPilotAI\backend")

# Test importing different routers
tests = [
    ("jobs_router", "from app.api import jobs_router"),
    ("automation_router", "from app.api import automation_router"),
    ("health_router", "from app.api import health_router"),
]

for name, import_stmt in tests:
    try:
        exec(import_stmt)
        print(f"✓ {name}: OK")
    except Exception as e:
        print(f"✗ {name}: {e}")