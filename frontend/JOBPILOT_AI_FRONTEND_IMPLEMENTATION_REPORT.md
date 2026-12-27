# JobPilot AI — Frontend Implementation Report

## 1. Summary

This report covers the React + TypeScript frontend for JobPilot AI, implemented in the working project at `/home/user/sandbox` (Vite + React 19 + TypeScript + Tailwind).

**Important constraint discovered during the work:** the FastAPI backend, its OpenAPI specification, its router registrations and its SQLite database were **not accessible** from this environment. The only project present was the bare Vite template (`E:\Development\JobPilotAI` is not mounted here). As a result:

- No backend code, database or API response was inspected, changed or invented.
- Endpoint paths were **declared as assumptions** in one registry (`src/services/api/endpoints.ts`) and must be aligned with the real backend.
- The frontend checks the backend's `/openapi.json` at runtime. A feature whose route is not published is shown as **unavailable**, never as working.

Build status: `npx tsc --noEmit` passes with zero errors, and `npm run build` produces `dist/index.html` successfully. Runtime behaviour against a live backend has **not** been verified (see the verification document).

## 2. What was built

All twelve mission areas have screens, routes, navigation entries and UI state handling. Their connection to a real backend depends on the endpoint assumptions in the API mapping document.

| Mission | Area | Frontend delivered |
|---|---|---|
| 01 | Foundation | Login, registration, forgot password (shown as unavailable unless the route exists), protected routes, session restore, expired-session handling, onboarding (3 steps), application shell, global navigation, profile menu |
| 02 | Core / account dashboard | Command Center home, account & preferences in Settings, data export, connected-service status (System status tab) |
| 03 | Resume management | Resume Studio: upload with real byte-level progress, library, detail, version history, preview (on demand), download, rename, primary selection, inline summary editing, delete with confirmation; Resume Analysis; Resume Optimization with before/after changes |
| 04 | Job discovery & matching | Job Discovery with URL-synced search, location, work mode, job type, salary, sort and pagination; save/unsave; job detail with match score, matched and missing skills, factor breakdown and source attribution; saved searches |
| 05 | Application management | Pipeline board (drag-and-drop + per-card status menu), list view with sorting and filtering, add application, detail with status, company info, notes, follow-ups, interviews, timeline; interview scheduling |
| 06 | Automation engine | Automation Center: stats, task cards, create task, pause/resume/cancel (confirmed), retry information, error details, run history drawer, approval queue with confirmation |
| 07 | Career copilot | Career profile (profile, education, experience, certifications with add/remove), Skills Intelligence (inventory, gap analysis, roadmap, recommendations), Career Copilot chat |
| 08 | Interview intelligence | Interview Studio: sessions, question generation, typed practice with evaluation, sequential mock mode, company research, history; answer recording shown as unavailable |
| 09 | Command center | Greeting, key figures, pipeline distribution, upcoming events, recent activity, AI recommendations (labelled), notifications, progress, quick actions |
| 10 | Production readiness | Settings: account, security (password change, sessions), notification preferences, application preferences, privacy (export, account deletion with typed confirmation), system status (no secrets shown) |
| 11 | Job acquisition & integrations | Job Sources & Alerts: provider directory (status shown only as reported), sync-now, sync history, last successful sync, saved searches with alert toggles, job notification preferences |
| 12 | Personal AI agent | Personal Agent: role selection from matches, match explanation, resume selection, workflow sequence with progress, step labels (AI recommendation / your action / requires approval / automatic), run-step actions, approval gate for submission, package review (completed, pending, approved, outputs) |

## 3. Architecture

```
src/
  app/navigation.ts            Navigation groups, route ownership, quick actions
  App.tsx                      Route tree, RequireAuth, RequireOnboarding, not-found
  main.tsx                     Provider stack (ApiStatus > Toast > Auth > HashRouter)
  types/api.ts                 Typed frontend contracts for every entity
  services/api/
    client.ts                  Central HTTP client: base URL, JWT, 401 handling, ApiError
    capabilities.ts            /openapi.json discovery and route-support check
    endpoints.ts               Endpoint registry + typed API functions + XHR upload with progress
  contexts/
    AuthContext.tsx            Session state (loading / authenticated / anonymous / offline)
    ApiStatusContext.tsx       Backend phase and per-endpoint support state
    ToastContext.tsx           Notifications
  hooks/useAsync.ts            useEndpointQuery (support-aware), useAction, useDebouncedValue
  components/
    layout/AppShell.tsx        AppShell, Sidebar (collapsible, tooltips), Topbar, Breadcrumbs,
                               PageHeader, PageContainer, global search, mobile drawer
    ui/Primitives.tsx          Button, IconButton, Card, CardHeader, StatusBadge, Chip, Avatar,
                               ScoreRing, Input, Textarea, Select, Checkbox, Switch, FormField,
                               Skeleton, LoadingSkeleton, EmptyState, ErrorState, UnavailableState
    ui/Overlays.tsx            Modal, ConfirmationDialog, Drawer, Dropdown, Tabs
    ui/DataDisplay.tsx         StatCard, SearchInput, FilterBar, FilterSelect, DataTable,
                               Pagination, Timeline, ActivityFeed, ProgressBar, Stepper
    ui/QueryBody.tsx           Single rendering contract for loading / unsupported / error / empty / ready
    domain/Cards.tsx           JobCard, ResumeCard, ApplicationCard, InterviewCard,
                               AutomationTaskCard, AgentWorkflowCard, ApprovalCard
  pages/                       One folder/file per module (auth, jobs, resumes, applications,
                               career, plus top-level pages)
  utils/format.ts              Dates, money, status-to-tone maps, labels
```

### Key design decisions

1. **Capability-first UI.** `useEndpointQuery` checks each endpoint against the backend's published schema before calling it. If the route is missing, the page shows `UnavailableState` with the exact method and path. No placeholder data is rendered.
2. **No fabricated data.** Every list, metric and status comes from a response. Missing fields render as "Not recorded", "—" or an explicit empty state.
3. **Approval gates are structural.** Submission in the Personal Agent is a separate `approval` step. It cannot be run as an AI step, and approving it requires a confirmation dialog. Automation approvals and cancellations use the same confirmation pattern.
4. **Session safety.** The JWT is kept in `localStorage` under one key. Any 401 on an authenticated request clears it and returns the user to sign-in with a notice. Offline backends show an explicit "Workspace unavailable" state rather than a false signed-out or signed-in state.
5. **Responsive.** Sidebar becomes an off-canvas drawer below `lg`. Tables scroll inside their container and hide low-priority columns below `lg`. Forms use single-column layouts on mobile. No page-level horizontal overflow is intended (`body { overflow-x: hidden }` is set as a safeguard).
6. **Accessibility.** Labelled controls, `aria-current` on steps, `aria-sort` on sortable headers, keyboard-operable tabs (arrow keys), focus-trapped dialogs with Escape, skip link, live regions for toasts and results, `aria-pressed` on toggles.

## 4. Design system

- Palette: ivory `#F5F3EE`, paper `#FCFBF8`, stone `#E8E5DE`, muted sage `#B5B8A8` and deep sage `#747C6B` (sparingly, for selection and positive emphasis), charcoal `#343A35`, ink `#20221F`, mist `#898A83`, border `#E4E1D9`. Semantic: muted green, warm amber, muted terracotta. No purple, violet, electric blue, neon, pink, gradients for decoration or glassmorphism.
- Typography: Inter for interface text; DM Serif Display for page titles and a few editorial headings only.
- Surfaces: 1px borders, very light shadows, rounded-xl cards, rounded-lg controls.

## 5. Known limitations and deliberate gaps

- **Backend endpoints are assumptions** until aligned with the real OpenAPI document. See the API mapping document.
- **Tailwind version.** The project's `vite.config.ts` uses `@tailwindcss/vite` and the template declares Tailwind 4.1.17. The brief asks for Tailwind 3. Switching requires editing `vite.config.ts` and PostCSS configuration, which this environment does not allow. The UI uses plain utility classes and `@theme` tokens, so the migration is mechanical once the config is changed. **This was not changed.**
- **Dependency versions.** `react-router-dom@^7.18.8` and `lucide-react@^1.96.0` were added with npm. Existing declared versions (React 19.2.6, Vite 7.3.7, Tailwind 4.1.17, etc.) were kept because the build and lockfile resolved them; they were not re-validated against the npm registry for "invalid" versions.
- **Answer recording** (Interview Studio) and **provider configuration editing** (Job Sources) have no confirmed backend route and are shown as unavailable.
- **Forgot password** is shown as unavailable unless `/api/auth/forgot-password` is published.
- **Preview data:** no mock or demo data is included, by design.
- **Agent step state** is passed to step actions through a small module-level variable during render (`actionContext` in `AgentPage.tsx`). It works, but a context provider would be cleaner. Recommended refactor.
- **Global search** navigates to job search and matching pages; it does not query a unified search endpoint.
- **Calendar** is derived from interviews and application follow-up dates. External calendar sync is not implemented.

## 6. How to run

```bash
cp .env.example .env.local      # set VITE_API_BASE_URL to the FastAPI base URL
npm install
npm run dev                     # local development
npm run build                   # produces dist/index.html
```

The app uses hash routing (`/#/jobs`), so it works when served as a static single file.

## 7. Git checkpoint

A baseline commit of the template was created before any change (`baseline template checkpoint`). The repository has no separate feature branch because the working tree is the only project available here.
