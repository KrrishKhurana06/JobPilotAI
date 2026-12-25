#!/usr/bin/env python3
"""Find and remove stale .d.ts declaration files causing TS6305 errors."""
import os
import glob

# Find all .d.ts files in frontend/src
pattern = "frontend/src/**/*.d.ts"
dts_files = glob.glob(pattern, recursive=True)

print(f"Stale .d.ts files found: {len(dts_files)}")
removed_count = 0

for f in dts_files:
    if os.path.exists(f):
        size = os.path.getsize(f)
        mtime = os.path.getmtime(f)
        print(f"  {f} ({size} bytes)")
        try:
            os.remove(f)
            print(f"    REMOVED")
            removed_count += 1
        except Exception as e:
            print(f"    ERROR: {e}")

print(f"\nDone. Removed {removed_count} stale declaration files.")
print("Run 'npx tsc --noEmit' to verify.")