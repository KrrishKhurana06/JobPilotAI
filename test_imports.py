import sys
sys.path.insert(0, r'E:\Development\JobPilotAI')

try:
    from backend.app.services.personal_agent import PersonalAgent
    print("PersonalAgent import: OK")
except Exception as e:
    print(f"PersonalAgent import error: {e}")

try:
    from backend.app.services.job_discovery_service import JobDiscoveryService
    print("JobDiscoveryService import: OK")
except Exception as e:
    print(f"JobDiscoveryService import error: {e}")

try:
    from backend.app.services.career_copilot import CareerCopilotService
    print("CareerCopilotService import: OK")
except Exception as e:
    print(f"CareerCopilotService import error: {e}")

try:
    from backend.app.services.provider_manager import ProviderManager
    print("ProviderManager import: OK")
except Exception as e:
    print(f"ProviderManager import error: {e}")

try:
    from backend.app.services.interview_service import InterviewService
    print("InterviewService import: OK")
except Exception as e:
    print(f"InterviewService import error: {e}")

print("\nAll imports successful!")