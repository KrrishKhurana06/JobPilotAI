# JobPilot AI - Preferences Page Save Fix

## Root Cause

The Preferences page was returning HTTP 404 because **the backend server was running OLD code** that had a bug in the `create_preferences` endpoint.

### The Bug
In `backend/app/api/preferences.py`, the original code used:
```python
async def create_preferences(
    user_id: str,  # Got from function parameter (query param)
    preferences: JobPreferencesUpdate = Depends(),  # BUG: Body not parsed correctly
    db: Session = Depends(get_db)
):
```

The issue was `preferences = Depends()` instead of `preferences = Body(...)`. This meant the JSON request body was never properly parsed, so all field values defaulted to `False`, `None`, or empty arrays.

## The Fix

Changed `backend/app/api/preferences.py`:

1. **Changed parameter type from `Depends()` to `Body(...)`** to properly receive JSON body:
   ```python
   preferences: JobPreferencesUpdate = Body(..., description="Job preferences data")
   ```

2. **Added user profile validation** to return proper error:
   ```python
   user_profile = db.query(UserProfile).filter(UserProfile.id == user_id).first()
   if not user_profile:
       raise HTTPException(status_code=404, detail="User profile not found")
   ```

3. **Fixed field value handling** to properly preserve all values:
   ```python
   prefs_dict = preferences.model_dump(exclude_unset=False)
   ```

## User Action Required

**The backend server must be restarted for the fix to take effect.**

### Steps to restart the backend:

1. **Stop the current backend server:**
   - If running in terminal: Press `Ctrl+C`
   - If running as a process: Find and kill the uvicorn/python process

2. **Start the backend with updated code:**
   ```bash
   cd e:\Development\JobPilotAI
   .venv\Scripts\uvicorn.exe backend.app.main:app --reload --host 127.0.0.1 --port 8000
   ```
   Or use the run script:
   ```bash
   .venv\Scripts\python.exe backend/run.py
   ```

3. **Refresh the browser at** `http://127.0.0.1:5173/preferences`

## Test Results (Backend API)

All tests pass with the fix:

| Test | Status | Response |
|------|--------|----------|
| GET `/preferences/{user_id}` (exists) | 200 | Returns preferences |
| GET `/preferences/{user_id}` (no prefs) | 404 | "Job preferences not found" |
| POST `/preferences/?user_id=...` (fresh user) | 201 | Creates preferences |
| POST `/preferences/?user_id=...` (duplicate) | 409 | "Job preferences already exist" |
| PUT `/preferences/{user_id}` | 200 | Updates preferences |
| DELETE `/preferences/{user_id}` | 204 | Deletes preferences |

## Frontend Behavior (After Backend Restart)

1. **Page loads** → GET `/preferences/{user_id}`
   - If 200: Shows existing preferences
   - If 404: Shows "No preferences saved yet" with empty form

2. **Click Save** → POST `/preferences/?user_id={userId}`
   - If new user: Creates preferences (201) and shows success
   - If duplicate: Returns 409, frontend updates and shows success

3. **Values are correctly persisted**: `remote_only`, `min_salary`, `target_roles`, etc.

## Database

The database at `storage/jobpilot.db` is preserved and working correctly. All existing records remain intact.

## Files Changed

| File | Change |
|------|--------|
| `backend/app/api/preferences.py` | Fixed `create_preferences` endpoint to use `Body(...)` and validate user exists |

## Next Steps

1. Restart the backend server
2. Build frontend: `npm.cmd run build` (requires network)
3. Verify the Preferences page works correctly

