#!/usr/bin/env python3
import subprocess
import sys

# Run the urllib test as a script
result = subprocess.run([
    sys.executable,
    r'e:\Development\JobPilotAI\backend\tests\urllib_test.py'
], capture_output=True, text=True, timeout=15)

print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr)

sys.exit(result.returncode)
