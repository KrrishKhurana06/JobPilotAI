# JobPilot AI — Frontend API Mapping

## Status legend

- **Source of truth:** the backend's `/openapi.json`. **It could not be inspected** in this environment. Every route below is an **assumption** and must be checked against the real backend.
- **Runtime check:** on startup the app fetches `${VITE_API_BASE_URL}/openapi.json`. For each route below it checks that the path and method are published. If the route is absent, the feature shows "not available" and no request is made.
- **Path parameters** use `{name}` placeholders matching FastAPI conventions. Comparison ignores parameter names.

All requests send `Authorization: Bearer <token>` except `register`, `login`, `forgot-password` and the OpenAPI document. Responses that may be either a bare array or a `{ items, total, page, page_size }` envelope are normalised in the UI.

## Configuration

| Setting | Source | Purpose |
|---|---|---|
| API base URL | `VITE_API_BASE_URL` (empty = same origin) | Prefix for every request |
| Token storage | `localStorage` key `jobpilot.session.token` | Bearer token |
| App version label | `VITE_APP_VERSION` | Shown in Settings → System status |

## Foundation & auth

| Frontend feature | Method & path (assumed) | Request | Response used | Status |
|---|---|---|---|---|
| Sign in | `POST /api/auth/login` | `{ email, password }` | `{ access_token }` | Assumed — verify |
| Current user | `GET /api/auth/me` | — | `{ id, email, full_name, onboarding_completed, created_at }` | Assumed — verify |
| Register | `POST /api/auth/register` | `{ email, password, full_name? }` | user or token | Assumed — verify |
| Sign out | `POST /api/auth/logout` | — | — (errors ignored; token cleared locally) | Assumed — verify |
| Forgot password | `POST /api/auth/forgot-password` | `{ email }` | `{ message? }` | Assumed — shown as unavailable if absent |
| Change password | `POST /api/auth/change-password` | `{ current_password, new_password }` | — | Assumed — verify |
| Sessions | `GET /api/auth/sessions` | — | `SessionInfo[]` or envelope | Assumed — verify |
| End session | `DELETE /api/auth/sessions/{session_id}` | — | — | Assumed — verify |
| Update profile name | `PATCH /api/users/me` | `{ full_name?, onboarding_completed? }` | user | Assumed — verify |
| Export data | `GET /api/users/me/export` | — | binary/JSON download | Assumed — verify |
| Delete account | `DELETE /api/users/me` | — | — | Assumed — verify |

## Preferences & notifications

| Feature | Method & path (assumed) | Notes |
|---|---|---|
| Read preferences | `GET /api/users/me/preferences` | `{ target_roles, preferred_locations, remote_preference, job_types, min_salary, currency }` |
| Save preferences | `PUT /api/users/me/preferences` | Same body |
| Notifications list | `GET /api/notifications?unread_only&page&page_size` | Used by topbar unread count and notification page |
| Mark one read | `POST /api/notifications/{notification_id}/read` | — |
| Mark all read | `POST /api/notifications/read-all` | — |
| Notification preferences | `GET` / `PUT /api/notifications/preferences` | Six boolean flags |
| Activity history | `GET /api/activity?page&page_size` | Used by Command Center and Activity page |

## Resumes (Mission 03)

| Feature | Method & path (assumed) | Notes |
|---|---|---|
| Library | `GET /api/resumes` | Array or envelope |
| Upload | `POST /api/resumes` (multipart: `file`, `title`) | Uses XHR so upload progress is real |
| Detail | `GET /api/resumes/{resume_id}` | — |
| Edit title / primary / summary | `PATCH /api/resumes/{resume_id}` | `{ title?, is_primary?, summary? }` |
| Delete | `DELETE /api/resumes/{resume_id}` | Confirmation required |
| Versions | `GET /api/resumes/{resume_id}/versions` | `{ id, version_number, source, note, created_at }[]` |
| Download / preview | `GET /api/resumes/{resume_id}/download` | Blob; preview loads on demand |
| Analyse | `POST /api/resumes/{resume_id}/analyze` | Returns scores, strengths, weaknesses, keywords, suggestions |
| Optimise | `POST /api/resumes/{resume_id}/optimize` | Body `{ job_id? }`; returns changes, tailored text, cover letter |

Client-side guards (UX only; the backend remains authoritative): accepted extensions PDF, DOC, DOCX, RTF, TXT, MD; 10 MB limit.

## Jobs (Mission 04)

| Feature | Method & path (assumed) | Query / body |
|---|---|---|
| Search | `GET /api/jobs` | `q`, `location`, `work_mode`, `job_type`, `salary_min`, `sort` (`relevance`, `match`, `date`, `salary`), `page`, `page_size` |
| Job detail | `GET /api/jobs/{job_id}` | — |
| Match analysis | `GET /api/jobs/{job_id}/match` | `{ score, matched_skills, missing_skills, explanation, factors[] }` |
| Save / unsave | `POST` / `DELETE /api/jobs/{job_id}/save` | — |
| Saved jobs | `GET /api/jobs/saved` | Paginated |

## Applications & interviews (Mission 05)

| Feature | Method & path (assumed) | Notes |
|---|---|---|
| List | `GET /api/applications?q&status&page_size` | Board and list views |
| Create | `POST /api/applications` | `company`, `role`, `job_id?`, `status`, `applied_at?`, `source_url?`, `notes?` |
| Detail | `GET /api/applications/{application_id}` | — |
| Update (status, company info, follow-up) | `PATCH /api/applications/{application_id}` | `status`, `company_website`, `company_industry`, `contact_name`, `contact_email`, `salary_note`, `location`, `next_follow_up_at` |
| Delete | `DELETE /api/applications/{application_id}` | Confirmation required |
| Notes | `GET` / `POST /api/applications/{application_id}/notes` | `{ body }` |
| Timeline | `GET /api/applications/{application_id}/timeline` | — |
| Interviews | `GET /api/interviews?status&application_id` | — |
| Schedule | `POST /api/interviews` | `application_id?`, `interview_type`, `scheduled_at`, `duration_minutes?`, `location?`, `notes?` |
| Update / cancel | `PATCH /api/interviews/{interview_id}` | `{ status }` |

## Automation (Mission 06)

| Feature | Method & path (assumed) | Notes |
|---|---|---|
| Tasks | `GET /api/automation/tasks` | Status, priority, retries, last error |
| Create | `POST /api/automation/tasks` | `name`, `task_type`, `description?`, `priority`, `schedule?`, `max_retries?`. `task_type` values in the UI (`job_search`, `application_follow_up`, `resume_tailoring`, `interview_reminder`) are placeholders to align with the backend's enum |
| Pause / resume / cancel | `POST /api/automation/tasks/{task_id}/pause` (`resume`, `cancel`) | Cancel requires confirmation |
| Run history | `GET /api/automation/tasks/{task_id}/runs` | Aggregated across the first 12 tasks for the history tab |
| Approval queue | `GET /api/automation/approvals` | — |
| Decide | `POST /api/automation/approvals/{approval_id}/decision` | `{ decision: "approve" \| "reject" }`; confirmation required |

## Career & skills (Mission 07)

| Feature | Method & path (assumed) |
|---|---|
| Profile | `GET` / `PUT /api/career/profile` |
| Education | `GET /api/career/education`, `POST`, `DELETE /api/career/education/{item_id}` |
| Experience | `GET /api/career/experience`, `POST`, `DELETE /api/career/experience/{item_id}` |
| Certifications | `GET /api/career/certifications`, `POST`, `DELETE /api/career/certifications/{item_id}` |
| Skills inventory | `GET /api/career/skills`, `POST`, `DELETE /api/career/skills/{item_id}` |
| Skill gaps | `GET /api/career/skill-gaps` |
| Roadmap | `GET /api/career/roadmap` |
| Recommendations | `GET /api/career/recommendations` (also used on Command Center) |
| Copilot history | `GET /api/career/copilot/messages` |
| Copilot send | `POST /api/career/copilot/messages` with `{ content }`, returns the assistant message |

## Interview intelligence (Mission 08)

| Feature | Method & path (assumed) |
|---|---|
| Sessions | `GET` / `POST /api/interview-sessions` |
| Session detail | `GET /api/interview-sessions/{session_id}` |
| Generate questions | `POST /api/interview-sessions/{session_id}/questions` |
| List questions | `GET /api/interview-sessions/{session_id}/questions` |
| Evaluate answer | `POST /api/interview-sessions/{session_id}/answers` with `{ question_id, answer }` |
| Company research | `GET /api/interview-sessions/company-research?company=` |

Answer recording (audio/video) has **no** route in this mapping and is shown as unavailable.

## Job sources & alerts (Mission 11)

| Feature | Method & path (assumed) | Notes |
|---|---|---|
| Provider directory | `GET /api/integrations/providers` | Status is displayed only as reported |
| Sync now | `POST /api/integrations/providers/{provider_id}/sync` | Result updates the row |
| Sync history | `GET /api/integrations/sync-runs` | `status`, `jobs_found`, `error` |
| Saved searches | `GET` / `POST /api/saved-searches`, `PATCH` / `DELETE /api/saved-searches/{search_id}` | Alerts toggle via PATCH |
| Provider configuration | — | No route mapped. Shown as unavailable |

## Personal agent (Mission 12)

| Feature | Method & path (assumed) | Notes |
|---|---|---|
| Workflows | `GET /api/agent/workflows` | Used for "Your workflows" |
| Create | `POST /api/agent/workflows` | `{ job_id, resume_id? }` |
| Detail | `GET /api/agent/workflows/{workflow_id}` | `steps[]` with `key`, `status`, `output` |
| Run step | `POST /api/agent/workflows/{workflow_id}/steps/{step_key}/run` | Only for AI steps |
| Approve / reject step | `POST /api/agent/workflows/{workflow_id}/steps/{step_key}/decision` | `{ decision }`; used for `submit_approval` only |

Step keys used by the UI: `match`, `skill_gap`, `select_resume`, `tailor_resume`, `cover_letter`, `readiness`, `interview_prep`, `package_review`, `submit_approval`, `track`.

## Command Center (Mission 09)

Composed from existing list endpoints (applications, interviews, saved jobs, resumes, recommendations, notifications, activity). Each section fails independently. There is no dedicated dashboard aggregate endpoint.

## Error handling contract

| Backend response | Frontend behaviour |
|---|---|
| Network failure (`status 0`) | "Backend unreachable"; topbar warning; workspace shows retry state |
| `401` on an authenticated call | Token cleared; user returned to sign-in with notice |
| `404` / `405` / `501` | Feature shown as "not available"; message names the route |
| `409` | Conflict message suggests refresh |
| `422` | Uses FastAPI `detail` messages when present |
| `5xx` | Generic backend error message with retry |

## Change checklist for the real backend

1. Compare each path above with the backend's `/openapi.json`.
2. Update paths in `src/services/api/endpoints.ts` (`ENDPOINTS` map). Nothing else needs to change for path-only differences.
3. Align response fields in `src/types/api.ts`. Unknown fields are ignored; missing ones render as "Not recorded".
4. Align automation `task_type` values and agent step keys with the backend enums.
