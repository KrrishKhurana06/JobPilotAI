# Mission 06 Automation Engine Continuation

## Phase 1: Database Integration

### Current State

- **Migration files exist:** 2 migrations in `alembic/versions/`
  - `add_job_discovery_extensions.py` (latest)
  - `cb0dfb34d65e_initial_database_schema.py` (baseline)
- **No automation migrations exist yet**
- **Current database:** SQLite at `storage/jobpilot.db`
- **Models recovered:** 12 classes in `backend/app/models/automation_models.py`

### Migration Requirements

**Need to create automation migrations:**
1. `automation_batches` table
2. `automation_tasks` table
3. `automation_queue` table
4. `application_automations` table
5. `email_integrations` table
6. `email_message_cache` table
7. `automation_logs` table
8. `form_templates` table

### Relationship Issues to Resolve

The original `automation_models.py` had relationship syntax issues:
- `foreigns=` parameter not valid in SQLAlchemy `relationship()`
- Fixed to use `foreign_keys=` and `backref=` properly

### Existing Migration Structure

**Baseline migration** (`cb0dfb34d65e_initial_database_schema.py`):
- Creates all original tables (user_profiles, job_listings, applications, etc.)

**Latest migration** (`add_job_discovery_extensions.py`):
- Adds job discovery extensions

**Need to create new migration** that adds all automation tables while preserving existing data.

### Migration Creation Plan

1. Generate migration using `alembic revision --autogenerate`
2. Verify the generated migration adds correct tables
3. Test upgrade: `alembic upgrade head`
4. Test downgrade: `alembic downgrade base`
5. Preserve existing database records

### Integration Checklist

- [ ] Verify all 12 model classes import correctly
- [ ] Confirm relationships are properly defined
- [ ] Ensure no conflicts with existing models
- [ ] Test migration upgrade/downgrade cycle
- [ ] Preserve existing SQLite database records

### Safe Migration Execution

```bash
# 1. Create new migration
alembic revision --autogenerate -m "automation engine models"

# 2. Review generated migration script
# 3. Test upgrade
alembic upgrade head
# 4. Test downgrade (if needed)
alembic downgrade base
# 5. Verify database integrity
```

### Phase 1 Complete When

- [ ] Migration script created and reviewed
- [ ] upgrade head succeeds without errors
- [ ] downgrade base preserves existing data
- [ ] All model classes import correctly
- [ ] Existing database records intact

---

## Phase 2: Automation Service

### AutomationService Requirements

Support these core features:
- Task creation with proper scheduling
- Priority queue management
- Retry policies with exponential backoff
- Duplicate application prevention
- User approval gates
- Task cancellation and recovery
- Activity and execution logging

### Service Interface

```python
class AutomationService:
    def create_task(self, action, job_id, resume_id, **kwargs) -> AutomationTask:
        ...
    
    def get_task(self, task_id) -> Optional[AutomationTask]:
        ...
    
    def list_tasks(self, status=None, action=None, batch_id=None) -> List[AutomationTask]:
        ...
    
    def update_task_status(self, task_id, status, **kwargs) -> AutomationTask:
        ...
    
    def approve_task(self, task_id, approved_by) -> AutomationTask:
        ...
    
    def cancel_task(self, task_id, cancelled_by) -> AutomationTask:
        ...
    
    def get_task_stats(self, status=None) -> Dict[str, int]:
        ...
```

### Retry Policy

- Exponential backoff: 60s, 120s, 240s, 480s, 960s
- Max attempts: 3
- Jitter to prevent thundering herd
- Log each retry attempt

### Duplicate Prevention

- Check for existing tasks for same job/resume combination
- Use task-level uniqueness constraints
- Prevent same user from submitting duplicate applications

---

## Phase 3: API Development

### Endpoints Needed

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/automation/tasks` | GET | List tasks with filtering |
| `/api/v1/automation/tasks` | POST | Create new task |
| `/api/v1/automation/tasks/{task_id}` | GET | Get task details |
| `/api/v1/automation/tasks/{task_id}/status` | PUT | Update task status |
| `/api/v1/automation/tasks/{task_id}/approve` | POST | Approve task |
| `/api/v1/automation/tasks/{task_id}/cancel` | POST | Cancel task |
| `/api/v1/automation/tasks/{task_id}/history` | GET | Get execution history |
| `/api/v1/automation/stats` | GET | Get statistics |

### API Conventions

- Follow existing FastAPI patterns
- Use Pydantic models for request/response
- Authentication via existing OAuth2 scheme
- Return consistent error responses
- Pagination for list endpoints
- Filter by status, action, batch_id

---

## Phase 4: Testing

### Test Categories

1. **Model tests:** Relationships, persistence, constraints
2. **Service tests:** Task creation, scheduling, retry, approval
3. **API tests:** Endpoints, authentication, filtering
4. **Integration tests:** End-to-end workflows
5. **Error handling:** Failure modes, edge cases

### Test Data

Use safe test fixtures, not real job applications or candidate data.

### Test Results Recording

Document exact test results:
- Number of tests passed/failed
- Any failures and their causes
- Performance measurements
- Coverage metrics

---

## Phase 5: Frontend Integration

### Dashboard Pages Needed

1. **Automation Overview** - High-level stats and status
2. **Task Queue** - Pending and running tasks
3. **Execution Status** - Detailed task status
4. **Approval Requests** - Pending user approvals
5. **Execution History** - Past automation runs
6. **Error and Retry Information** - Failure details

### Design System

- Follow existing React + TypeScript + Vite setup
- Use existing component library
- Consistent API integration patterns
- Real API data (not mocks)
- Proper loading, error, and empty states

### API Integration

- Use existing `useApi()` hook patterns
- Real API calls to `/api/v1/automation/`
- State management with React Query or similar
- Proper unsubscription cleanup

---

## Phase 6: Final Verification

### Verification Checklist

- [ ] Backend test suite runs successfully
- [ ] Migration upgrade verified
- [ ] Python import and syntax checks pass
- [ ] Frontend TypeScript verification (`npx tsc --noEmit`)
- [ ] Production build successful (`npm run build`)
- [ ] No security vulnerabilities introduced
- [ ] No existing functionality broken

### Final Report

Create `MISSION_06_AUTOMATION_ENGINE_COMPLETION_REPORT.md` including:

1. Mission-by-mission completion status for Mission 06
2. Verified features and architecture
3. Files created and modified
4. Database changes (migration scripts)
5. API inventory (all endpoints)
6. Security findings
7. Performance findings
8. Exact test results (pass/fail counts)
9. TypeScript results
10. Production build results
11. E2E verification results (if feasible)
12. Remaining blockers
13. Production readiness assessment

### Mission Complete When

- [ ] All 6 phases implemented or substantially complete
- [ ] All tests passing where feasible
- [ ] Migration verified upgrade/downgrade
- [ ] Frontend integration complete
- [ ] No critical bugs remaining
- [ ] Production build successful
- [ ] Documentation complete

---

## Execution Protocol

**Strict Rules:**

1. Work continuously without requesting permission for ordinary implementation decisions
2. If execution gets interrupted, recover the exact state and continue
3. If a command fails twice, diagnose and use another verification method
4. Never repeat failed tool calls indefinitely
5. Never fabricate test results
6. Never delete existing databases or migrations
7. Never overwrite working features unnecessarily
8. Do not commit or push anything
9. Complete every feasible phase before declaring the mission finished

**START IMPLEMENTATION NOW. Do not stop after planning, inspection, or model recovery.**

---