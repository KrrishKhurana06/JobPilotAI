/**
 * Endpoint registry + typed API functions.
 *
 * Every backend route the frontend uses is declared once in `ENDPOINTS`.
 * The runtime capability check (ApiStatusContext) compares these declarations with the
 * backend's /openapi.json, so a feature is only offered when the connected backend
 * actually exposes it. Paths are an alignment point: update them here if the
 * backend's router differs, and nothing else in the UI needs to change.
 */
import { apiBlob, apiRequest, tokenStore, API_BASE_URL, ApiError, type HttpMethod, type QueryValue } from "./client";
import type {
  ActivityEvent,
  AgentWorkflow,
  AnswerEvaluation,
  Application,
  ApplicationNote,
  ApplicationStatus,
  ApprovalRequest,
  AutomationRun,
  AutomationTask,
  CareerProfile,
  Certification,
  CopilotMessage,
  Education,
  Experience,
  Id,
  Interview,
  InterviewSession,
  Job,
  JobMatch,
  JobSearchParams,
  AppNotification,
  NotificationPreferences,
  Paginated,
  PrepQuestion,
  Provider,
  Recommendation,
  Resume,
  ResumeAnalysis,
  ResumeOptimization,
  ResumeVersion,
  RoadmapStep,
  SavedSearch,
  SessionInfo,
  Skill,
  SkillGap,
  SyncRun,
  TimelineEvent,
  TokenResponse,
  User,
  UserPreferences,
  InterviewType,
  InterviewStatus,
} from "../../types/api";

export interface EndpointSpec {
  readonly method: HttpMethod;
  /** OpenAPI-style path. Path params use {name}. */
  readonly path: string;
}

const e = (method: HttpMethod, path: string): EndpointSpec => ({ method, path });

export const ENDPOINTS = {
  // Foundation / auth
  // Using Option A convention: base URL http://127.0.0.1:8000, paths with /api/v1 prefix
  register: e("POST", "/api/v1/auth/register"),
  login: e("POST", "/api/v1/auth/login"),
  logout: e("POST", "/api/v1/auth/logout"),
  me: e("GET", "/api/v1/auth/me"),
  forgotPassword: e("POST", "/api/v1/auth/forgot-password"),
  changePassword: e("POST", "/api/v1/auth/change-password"),
  sessions: e("GET", "/api/v1/auth/sessions"),
  revokeSession: e("DELETE", "/api/v1/auth/sessions/{session_id}"),
  updateMe: e("PATCH", "/api/v1/users/me"),
  preferences: e("GET", "/api/v1/users/me/preferences"),
  updatePreferences: e("PUT", "/api/v1/users/me/preferences"),
  exportData: e("GET", "/api/v1/users/me/export"),
  deleteAccount: e("DELETE", "/api/v1/users/me"),

  // Notifications & activity
  notifications: e("GET", "/api/v1/notifications"),
  markNotificationRead: e("POST", "/api/v1/notifications/{notification_id}/read"),
  markAllNotificationsRead: e("POST", "/api/v1/notifications/read-all"),
  notificationPreferences: e("GET", "/api/v1/notifications/preferences"),
  updateNotificationPreferences: e("PUT", "/api/v1/notifications/preferences"),
  activity: e("GET", "/api/v1/activity"),

  // Resumes
  resumes: e("GET", "/api/v1/resumes"),
  uploadResume: e("POST", "/api/v1/resumes/upload"),
  resume: e("GET", "/api/v1/resumes/{resume_id}"),
  updateResume: e("PATCH", "/api/v1/resumes/{resume_id}"),
  deleteResume: e("DELETE", "/api/v1/resumes/{resume_id}"),
  resumeVersions: e("GET", "/api/v1/resumes/{resume_id}/versions"),
  downloadResume: e("GET", "/api/v1/resumes/{resume_id}/download"),
  analyzeResume: e("POST", "/api/v1/resumes/{resume_id}/analyze"),
  optimizeResume: e("POST", "/api/v1/resumes/{resume_id}/optimize"),

  // Jobs
  jobs: e("GET", "/api/v1/jobs"),
  job: e("GET", "/api/v1/jobs/{job_id}"),
  jobMatch: e("GET", "/api/v1/jobs/{job_id}/match"),
  saveJob: e("POST", "/api/v1/jobs/{job_id}/save"),
  unsaveJob: e("DELETE", "/api/v1/jobs/{job_id}/save"),
  savedJobs: e("GET", "/api/v1/jobs/saved"),

  // Applications & interviews
  applications: e("GET", "/api/v1/applications"),
  createApplication: e("POST", "/api/v1/applications"),
  application: e("GET", "/api/v1/applications/{application_id}"),
  updateApplication: e("PATCH", "/api/v1/applications/{application_id}"),
  deleteApplication: e("DELETE", "/api/v1/applications/{application_id}"),
  applicationNotes: e("GET", "/api/v1/applications/{application_id}/notes"),
  addApplicationNote: e("POST", "/api/v1/applications/{application_id}/notes"),
  applicationTimeline: e("GET", "/api/v1/applications/{application_id}/timeline"),
  interviews: e("GET", "/api/v1/interviews"),
  createInterview: e("POST", "/api/v1/interviews"),
  updateInterview: e("PATCH", "/api/v1/interviews/{interview_id}"),
  deleteInterview: e("DELETE", "/api/v1/interviews/{interview_id}"),

  // Automation
  automationTasks: e("GET", "/api/v1/automation/tasks"),
  createAutomationTask: e("POST", "/api/v1/automation/tasks"),
  automationTaskRuns: e("GET", "/api/v1/automation/tasks/{task_id}/runs"),
  pauseAutomationTask: e("POST", "/api/v1/automation/tasks/{task_id}/pause"),
  resumeAutomationTask: e("POST", "/api/v1/automation/tasks/{task_id}/resume"),
  cancelAutomationTask: e("POST", "/api/v1/automation/tasks/{task_id}/cancel"),
  approvals: e("GET", "/api/v1/automation/approvals"),
  decideApproval: e("POST", "/api/v1/automation/approvals/{approval_id}/decision"),

  // Career
  careerProfile: e("GET", "/api/v1/career/profile"),
  updateCareerProfile: e("PUT", "/api/v1/career/profile"),
  education: e("GET", "/api/v1/career/education"),
  createEducation: e("POST", "/api/v1/career/education"),
  deleteEducation: e("DELETE", "/api/v1/career/education/{item_id}"),
  experience: e("GET", "/api/v1/career/experience"),
  createExperience: e("POST", "/api/v1/career/experience"),
  deleteExperience: e("DELETE", "/api/v1/career/experience/{item_id}"),
  certifications: e("GET", "/api/v1/career/certifications"),
  createCertification: e("POST", "/api/v1/career/certifications"),
  deleteCertification: e("DELETE", "/api/v1/career/certifications/{item_id}"),
  skills: e("GET", "/api/v1/career/skills"),
  createSkill: e("POST", "/api/v1/career/skills"),
  deleteSkill: e("DELETE", "/api/v1/career/skills/{item_id}"),
  skillGaps: e("GET", "/api/v1/career/skill-gaps"),
  roadmap: e("GET", "/api/v1/career/roadmap"),
  recommendations: e("GET", "/api/v1/career/recommendations"),
  copilotMessages: e("GET", "/api/v1/career/copilot/messages"),
  sendCopilotMessage: e("POST", "/api/v1/career/copilot/messages"),

  // Interview intelligence
  interviewSessions: e("GET", "/api/v1/interview/sessions/"),
  createInterviewSession: e("POST", "/api/v1/interview/sessions/"),
  interviewSession: e("GET", "/api/v1/interview/sessions/{session_id}"),
  generateQuestions: e("POST", "/api/v1/interview/sessions/{session_id}/questions"),
  generateQuestionsForSession: e("POST", "/api/v1/interview/sessions/{session_id}/generate-questions"),
  sessionQuestions: e("GET", "/api/v1/interview/sessions/{session_id}/questions"),
  evaluateAnswer: e("POST", "/api/v1/interview/sessions/{session_id}/answers"),
  sessionEvaluations: e("GET", "/api/v1/interview/sessions/{session_id}/answers"),
  companyResearch: e("GET", "/api/v1/interview/sessions/company-research"),

  // Integrations & job sources
  providers: e("GET", "/api/v1/integrations/providers"),
  syncProvider: e("POST", "/api/v1/integrations/providers/{provider_id}/sync"),
  syncRuns: e("GET", "/api/v1/integrations/sync-runs"),
  savedSearches: e("GET", "/api/v1/saved-searches"),
  createSavedSearch: e("POST", "/api/v1/saved-searches"),
  updateSavedSearch: e("PATCH", "/api/v1/saved-searches/{search_id}"),
  deleteSavedSearch: e("DELETE", "/api/v1/saved-searches/{search_id}"),

  // Personal agent (Mission 12)
  agentWorkflows: e("GET", "/api/v1/agent/workflows"),
  createAgentWorkflow: e("POST", "/api/v1/agent/workflows"),
  agentWorkflow: e("GET", "/api/v1/agent/workflows/{workflow_id}"),
  decideAgentStep: e("POST", "/api/v1/agent/workflows/{workflow_id}/steps/{step_key}/decision"),
  runAgentStep: e("POST", "/api/v1/agent/workflows/{workflow_id}/steps/{step_key}/run"),
} as const satisfies Record<string, EndpointSpec>;

export type EndpointKey = keyof typeof ENDPOINTS;

/** Replaces {param} placeholders with URL-encoded values. */
export function fillPath(spec: EndpointSpec, params: Record<string, string | number> = {}): string {
  return spec.path.replace(/\{(\w+)\}/g, (_, key: string) => {
    const value = params[key];
    if (value === undefined) throw new Error(`Missing path parameter "${key}" for ${spec.path}`);
    return encodeURIComponent(String(value));
  });
}

/** Builds a query object without undefined values, typed for the client. */
function q(obj: Record<string, unknown>): Record<string, QueryValue> {
  const out: Record<string, QueryValue> = {};
  for (const [k, v] of Object.entries(obj)) {
    if (v === undefined || v === null || v === "") continue;
    out[k] = v as QueryValue;
  }
  return out;
}

const call = <T>(spec: EndpointSpec, params?: Record<string, string | number>, body?: unknown, signal?: AbortSignal, query?: Record<string, QueryValue>) =>
  apiRequest<T>(fillPath(spec, params), { method: spec.method, body, signal, query });

export const api = {
  /* ---------- Auth ---------- */
  login: (email: string, password: string) =>
    call<TokenResponse>(ENDPOINTS.login, undefined, { email, password }).then((res) => {
      if (!res?.access_token) throw new ApiError(500, "The backend did not return an access token.");
      tokenStore.set(res.access_token);
      return res;
    }),
  register: (input: { email: string; password: string; full_name?: string }) =>
    apiRequest<User | TokenResponse>(ENDPOINTS.register.path, { method: "POST", body: input, auth: false }),
  logout: () => call<void>(ENDPOINTS.logout).catch(() => undefined),
  me: (signal?: AbortSignal) => call<User>(ENDPOINTS.me, undefined, undefined, signal),
  forgotPassword: (email: string) => apiRequest<{ message?: string }>(ENDPOINTS.forgotPassword.path, { method: "POST", body: { email }, auth: false }),
  changePassword: (current_password: string, new_password: string) => call<void>(ENDPOINTS.changePassword, undefined, { current_password, new_password }),
  sessions: (signal?: AbortSignal) => call<SessionInfo[] | Paginated<SessionInfo>>(ENDPOINTS.sessions, undefined, undefined, signal),
  revokeSession: (id: Id) => call<void>(ENDPOINTS.revokeSession, { session_id: id }),
  updateMe: (body: Partial<Pick<User, "full_name" | "onboarding_completed">>) => call<User>(ENDPOINTS.updateMe, undefined, body),
  preferences: (signal?: AbortSignal) => call<UserPreferences>(ENDPOINTS.preferences, undefined, undefined, signal),
  updatePreferences: (body: UserPreferences) => call<UserPreferences>(ENDPOINTS.updatePreferences, undefined, body),
  exportData: () => apiBlob(fillPath(ENDPOINTS.exportData)),
  deleteAccount: () => call<void>(ENDPOINTS.deleteAccount),

  /* ---------- Notifications & activity ---------- */
  notifications: (params: { unread_only?: boolean; page?: number; page_size?: number }, signal?: AbortSignal) =>
    apiRequest<Paginated<AppNotification> | AppNotification[]>(ENDPOINTS.notifications.path, { query: q(params), signal }),
  markNotificationRead: (id: Id) => call<void>(ENDPOINTS.markNotificationRead, { notification_id: id }),
  markAllNotificationsRead: () => call<void>(ENDPOINTS.markAllNotificationsRead),
  notificationPreferences: (signal?: AbortSignal) => call<NotificationPreferences>(ENDPOINTS.notificationPreferences, undefined, undefined, signal),
  updateNotificationPreferences: (body: NotificationPreferences) => call<NotificationPreferences>(ENDPOINTS.updateNotificationPreferences, undefined, body),
  activity: (params: { page?: number; page_size?: number }, signal?: AbortSignal) =>
    apiRequest<Paginated<ActivityEvent> | ActivityEvent[]>(ENDPOINTS.activity.path, { query: q(params), signal }),

  /* ---------- Resumes ---------- */
  resumes: (signal?: AbortSignal) => apiRequest<Paginated<Resume> | Resume[]>(ENDPOINTS.resumes.path, { signal }),
  resume: (id: Id, signal?: AbortSignal) => call<Resume>(ENDPOINTS.resume, { resume_id: id }, undefined, signal),
  updateResume: (id: Id, body: Partial<Pick<Resume, "title" | "is_primary" | "summary">>) => call<Resume>(ENDPOINTS.updateResume, { resume_id: id }, body),
  deleteResume: (id: Id) => call<void>(ENDPOINTS.deleteResume, { resume_id: id }),
  resumeVersions: (id: Id, signal?: AbortSignal) => call<ResumeVersion[]>(ENDPOINTS.resumeVersions, { resume_id: id }, undefined, signal),
  downloadResume: (id: Id) => apiBlob(fillPath(ENDPOINTS.downloadResume, { resume_id: id })),
  analyzeResume: (id: Id) => call<ResumeAnalysis>(ENDPOINTS.analyzeResume, { resume_id: id }),
  optimizeResume: (id: Id, job_id?: Id) => call<ResumeOptimization>(ENDPOINTS.optimizeResume, { resume_id: id }, { job_id }),

  /* ---------- Jobs ---------- */
  jobs: (params: JobSearchParams, signal?: AbortSignal) =>
    apiRequest<Paginated<Job>>(ENDPOINTS.jobs.path, { query: q({ ...params }), signal }),
  job: (id: Id, signal?: AbortSignal) => call<Job>(ENDPOINTS.job, { job_id: id }, undefined, signal),
  jobMatch: (id: Id, signal?: AbortSignal) => call<JobMatch>(ENDPOINTS.jobMatch, { job_id: id }, undefined, signal),
  saveJob: (id: Id) => call<void>(ENDPOINTS.saveJob, { job_id: id }),
  unsaveJob: (id: Id) => call<void>(ENDPOINTS.unsaveJob, { job_id: id }),
  savedJobs: (params: { page?: number; page_size?: number }, signal?: AbortSignal) =>
    apiRequest<Paginated<Job>>(ENDPOINTS.savedJobs.path, { query: q(params), signal }),

  /* ---------- Applications ---------- */
  applications: (params: { status?: ApplicationStatus | ""; q?: string; page?: number; page_size?: number }, signal?: AbortSignal) =>
    apiRequest<Paginated<Application>>(ENDPOINTS.applications.path, { query: q(params), signal }),
  createApplication: (body: Partial<Application> & { company: string; role: string }) => call<Application>(ENDPOINTS.createApplication, undefined, body),
  application: (id: Id, signal?: AbortSignal) => call<Application>(ENDPOINTS.application, { application_id: id }, undefined, signal),
  updateApplication: (id: Id, body: Partial<Application>) => call<Application>(ENDPOINTS.updateApplication, { application_id: id }, body),
  deleteApplication: (id: Id) => call<void>(ENDPOINTS.deleteApplication, { application_id: id }),
  applicationNotes: (id: Id, signal?: AbortSignal) => call<ApplicationNote[]>(ENDPOINTS.applicationNotes, { application_id: id }, undefined, signal),
  addApplicationNote: (id: Id, body: string) => call<ApplicationNote>(ENDPOINTS.addApplicationNote, { application_id: id }, { body }),
  applicationTimeline: (id: Id, signal?: AbortSignal) => call<TimelineEvent[]>(ENDPOINTS.applicationTimeline, { application_id: id }, undefined, signal),
  interviews: (params: { status?: InterviewStatus | ""; application_id?: Id } = {}, signal?: AbortSignal) =>
    apiRequest<Paginated<Interview> | Interview[]>(ENDPOINTS.interviews.path, { query: q(params), signal }),
  createInterview: (body: { application_id?: Id | null; interview_type: InterviewType; scheduled_at: string; duration_minutes?: number; location?: string; notes?: string }) =>
    call<Interview>(ENDPOINTS.createInterview, undefined, body),
  updateInterview: (id: Id, body: Partial<Interview>) => call<Interview>(ENDPOINTS.updateInterview, { interview_id: id }, body),
  deleteInterview: (id: Id) => call<void>(ENDPOINTS.deleteInterview, { interview_id: id }),

  /* ---------- Automation ---------- */
  automationTasks: (signal?: AbortSignal) => apiRequest<Paginated<AutomationTask> | AutomationTask[]>(ENDPOINTS.automationTasks.path, { signal }),
  createAutomationTask: (body: { name: string; task_type: string; description?: string; priority: "low" | "normal" | "high"; schedule?: string; max_retries?: number }) =>
    call<AutomationTask>(ENDPOINTS.createAutomationTask, undefined, body),
  automationTaskRuns: (id: Id, signal?: AbortSignal) => call<AutomationRun[]>(ENDPOINTS.automationTaskRuns, { task_id: id }, undefined, signal),
  pauseAutomationTask: (id: Id) => call<AutomationTask>(ENDPOINTS.pauseAutomationTask, { task_id: id }),
  resumeAutomationTask: (id: Id) => call<AutomationTask>(ENDPOINTS.resumeAutomationTask, { task_id: id }),
  cancelAutomationTask: (id: Id) => call<AutomationTask>(ENDPOINTS.cancelAutomationTask, { task_id: id }),
  approvals: (signal?: AbortSignal) => apiRequest<Paginated<ApprovalRequest> | ApprovalRequest[]>(ENDPOINTS.approvals.path, { signal }),
  decideApproval: (id: Id, decision: "approve" | "reject") => call<ApprovalRequest>(ENDPOINTS.decideApproval, { approval_id: id }, { decision }),

  /* ---------- Career ---------- */
  careerProfile: (signal?: AbortSignal) => call<CareerProfile>(ENDPOINTS.careerProfile, undefined, undefined, signal),
  updateCareerProfile: (body: CareerProfile) => call<CareerProfile>(ENDPOINTS.updateCareerProfile, undefined, body),
  education: (signal?: AbortSignal) => call<Education[]>(ENDPOINTS.education, undefined, undefined, signal),
  createEducation: (body: Omit<Education, "id">) => call<Education>(ENDPOINTS.createEducation, undefined, body),
  deleteEducation: (id: Id) => call<void>(ENDPOINTS.deleteEducation, { item_id: id }),
  experience: (signal?: AbortSignal) => call<Experience[]>(ENDPOINTS.experience, undefined, undefined, signal),
  createExperience: (body: Omit<Experience, "id">) => call<Experience>(ENDPOINTS.createExperience, undefined, body),
  deleteExperience: (id: Id) => call<void>(ENDPOINTS.deleteExperience, { item_id: id }),
  certifications: (signal?: AbortSignal) => call<Certification[]>(ENDPOINTS.certifications, undefined, undefined, signal),
  createCertification: (body: Omit<Certification, "id">) => call<Certification>(ENDPOINTS.createCertification, undefined, body),
  deleteCertification: (id: Id) => call<void>(ENDPOINTS.deleteCertification, { item_id: id }),
  skills: (signal?: AbortSignal) => call<Skill[]>(ENDPOINTS.skills, undefined, undefined, signal),
  createSkill: (body: Omit<Skill, "id">) => call<Skill>(ENDPOINTS.createSkill, undefined, body),
  deleteSkill: (id: Id) => call<void>(ENDPOINTS.deleteSkill, { item_id: id }),
  skillGaps: (signal?: AbortSignal) => call<SkillGap[]>(ENDPOINTS.skillGaps, undefined, undefined, signal),
  roadmap: (signal?: AbortSignal) => call<RoadmapStep[]>(ENDPOINTS.roadmap, undefined, undefined, signal),
  recommendations: (signal?: AbortSignal) => call<Recommendation[]>(ENDPOINTS.recommendations, undefined, undefined, signal),
  copilotMessages: (signal?: AbortSignal) => call<CopilotMessage[]>(ENDPOINTS.copilotMessages, undefined, undefined, signal),
  sendCopilotMessage: (content: string) => call<CopilotMessage>(ENDPOINTS.sendCopilotMessage, undefined, { content }),

  /* ---------- Interview intelligence ---------- */
  interviewSessions: (signal?: AbortSignal) => apiRequest<Paginated<InterviewSession> | InterviewSession[]>(ENDPOINTS.interviewSessions.path, { signal }),
  createInterviewSession: (body: { title: string; interview_type?: InterviewType; company?: string; role?: string; application_id?: Id }) =>
    call<InterviewSession>(ENDPOINTS.createInterviewSession, undefined, body),
  interviewSession: (id: Id, signal?: AbortSignal) => call<InterviewSession>(ENDPOINTS.interviewSession, { session_id: id }, undefined, signal),
  /**
   * Generate questions for a session.
   * Backend contract: POST /sessions/{session_id}/questions returns a single next question
   * (or null if session not in progress, or {question: null, ...} shape).
   * This wrapper maps the response to PrepQuestion[] (0 or 1 items) for UI consistency.
   */
  generateQuestions: (id: Id) => call<PrepQuestion[]>(ENDPOINTS.generateQuestions, { session_id: id }),
  /**
   * Generate multiple questions for a session at once.
   * Backend contract: POST /sessions/{session_id}/generate-questions returns
   * { generated_count, questions: PrepQuestion[], session_id, interview_type, difficulty }.
   * Requires session to be in-progress and user to be the owner.
   */
  generateQuestionsForSession: (id: Id) => call<{
    generated_count: number;
    questions: PrepQuestion[];
    session_id: string;
    interview_type: string;
    difficulty: string;
    new_count: number;
    duplicate_count: number;
  }>(ENDPOINTS.generateQuestionsForSession, { session_id: id }),
  sessionQuestions: (id: Id, signal?: AbortSignal) => call<PrepQuestion[]>(ENDPOINTS.sessionQuestions, { session_id: id }, undefined, signal),
  /**
   * Submit an answer and evaluate it.
   * Backend contract: POST /answers (question_id query + answer_text string body)
   *                 then POST /evaluate (answer_id query), returns AnswerEvaluation.
   * This wrapper combines both steps into a single call for UI convenience.
   */
  evaluateAnswer: (sessionId: Id, questionId: Id, answerText: string) =>
    call<AnswerEvaluation>(
      ENDPOINTS.evaluateAnswer,
      { session_id: sessionId, question_id: questionId },
      answerText,
    ),
  sessionEvaluations: (id: Id, signal?: AbortSignal) => call<AnswerEvaluation[]>(ENDPOINTS.sessionEvaluations, { session_id: id }, undefined, signal),
  companyResearch: (company: string, signal?: AbortSignal) => call<{ summary: string; sources?: string[] }>(ENDPOINTS.companyResearch, undefined, undefined, signal, { company }),

  /* ---------- Integrations & job sources ---------- */
  providers: (signal?: AbortSignal) => apiRequest<Paginated<Provider> | Provider[]>(ENDPOINTS.providers.path, { signal }),
  syncProvider: (id: Id) => call<SyncRun>(ENDPOINTS.syncProvider, { provider_id: id }),
  syncRuns: (params: { provider_id?: Id } = {}, signal?: AbortSignal) => apiRequest<Paginated<SyncRun> | SyncRun[]>(ENDPOINTS.syncRuns.path, { query: q(params), signal }),
  savedSearches: (signal?: AbortSignal) => apiRequest<Paginated<SavedSearch> | SavedSearch[]>(ENDPOINTS.savedSearches.path, { signal }),
  createSavedSearch: (body: Omit<SavedSearch, "id" | "created_at" | "last_run_at">) => call<SavedSearch>(ENDPOINTS.createSavedSearch, undefined, body),
  updateSavedSearch: (id: Id, body: Partial<SavedSearch>) => call<SavedSearch>(ENDPOINTS.updateSavedSearch, { search_id: id }, body),
  deleteSavedSearch: (id: Id) => call<void>(ENDPOINTS.deleteSavedSearch, { search_id: id }),

  /* ---------- Personal agent ---------- */
  agentWorkflows: (signal?: AbortSignal) => apiRequest<Paginated<AgentWorkflow> | AgentWorkflow[]>(ENDPOINTS.agentWorkflows.path, { signal }),
  createAgentWorkflow: (body: { job_id: Id; resume_id?: Id }) => call<AgentWorkflow>(ENDPOINTS.createAgentWorkflow, undefined, body),
  agentWorkflow: (id: Id, signal?: AbortSignal) => call<AgentWorkflow>(ENDPOINTS.agentWorkflow, { workflow_id: id }, undefined, signal),
  runAgentStep: (workflowId: Id, stepKey: string) => call<AgentWorkflow>(ENDPOINTS.runAgentStep, { workflow_id: workflowId, step_key: stepKey }),
  decideAgentStep: (workflowId: Id, stepKey: string, decision: "approve" | "reject") =>
    call<AgentWorkflow>(ENDPOINTS.decideAgentStep, { workflow_id: workflowId, step_key: stepKey }, { decision }),
};

/* ---------- Upload with real progress (XHR, because fetch cannot report upload progress) ---------- */

export function uploadResume(file: File, title: string, onProgress: (percent: number) => void, signal?: AbortSignal): Promise<Resume> {
  return new Promise<Resume>((resolve, reject) => {
    const form = new FormData();
    form.append("upload_file", file);
    form.append("title", title);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE_URL}${ENDPOINTS.uploadResume.path}`);
    xhr.setRequestHeader("Accept", "application/json");
    const token = tokenStore.get();
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);

    xhr.upload.onprogress = (evt) => {
      if (evt.lengthComputable) onProgress(Math.round((evt.loaded / evt.total) * 100));
    };
    xhr.onload = () => {
      let payload: unknown = null;
      try {
        payload = xhr.responseText ? JSON.parse(xhr.responseText) : null;
      } catch {
        payload = xhr.responseText || null;
      }
      if (xhr.status >= 200 && xhr.status < 300) {
        onProgress(100);
        resolve(payload as Resume);
        return;
      }
      if (xhr.status === 401) {
        tokenStore.clear();
        window.dispatchEvent(new Event("jobpilot:auth-expired"));
      }
      let detail: string | null = null;
      if (payload && typeof payload === "object" && "detail" in payload) {
        const d = payload.detail;
        if (typeof d === "string") {
          detail = d;
        } else if (Array.isArray(d)) {
          // FastAPI returns detail as array of error objects: [{msg: "...", ...}, ...]
          const firstError = d.find((e: any) => e && typeof e === "object" && "msg" in e);
          detail = firstError ? firstError.msg : null;
        } else if (typeof d === "object") {
          // detail is an object, not string or array
          detail = null;
        }
      }
      reject(new ApiError(xhr.status, detail ?? (xhr.status === 404 ? "Resume upload is not exposed by this backend." : `Upload failed (HTTP ${xhr.status}).`), payload));
    };
    xhr.onerror = () => reject(new ApiError(0, "Upload failed: the backend could not be reached."));
    xhr.onabort = () => reject(new DOMException("Upload cancelled", "AbortError"));
    signal?.addEventListener("abort", () => xhr.abort(), { once: true });
    xhr.send(form);
  });
}

/** Maps application status to a display label (kept here so every module agrees). */
export const APPLICATION_STATUS_ORDER: ApplicationStatus[] = ["saved", "applied", "screening", "interviewing", "offer", "rejected", "withdrawn"];