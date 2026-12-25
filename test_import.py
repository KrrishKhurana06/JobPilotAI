import sys
sys.path.insert(0, r'E:\Development\JobPilotAI\backend')

# Test the import
from app.main import app
print("FastAPI app import: OK")

from app.api import automation_router
print("Automation router import: OK")

from app.schemas.automation_schemas import (
    TaskCreate, TaskStatusUpdate, TaskApprove, TaskCancel,
    StartAutomation, PauseAutomation, ResumeAutomation, CancelAutomation,
    SubmissionRequest, FormTemplateCreate, FormTemplateResponse, FormFieldMapping
)
print("Automation schemas import: OK")

from app.services.automation_service import AutomationService
print("AutomationService import: OK")

# Test the app routes
from fastapi.testclient import TestClient
client = TestClient(app)
print("TestClient created: OK")

# List routes
routes = [route.path for route in app.routes if hasattr(route, 'path')]
automation_routes = [r for r in routes if '/automation' in r]
print(f"Automation routes registered: {len(automation_routes)}")
for r in automation_routes[:10]:
    print(f"  - {r}")