/**
 * Frontend contract types for the JobPilot AI REST API.
 *
 * These types describe the shapes the UI expects. They are the single place to
 * align with the backend's response schemas. Every field that the backend may
 * omit is optional, and the UI renders an explicit empty/unknown state for it.
 * Verify against the backend's /openapi.json (see JOBPILOT_AI_FRONTEND_API_MAPPING.md).
 */

export type Id = string;
export type IsoDate = string;

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

/* ---------- Auth & user ---------- */

export interface TokenResponse {
  access_token: string;
  token_type?: string;
}

export interface User {
  id: Id;
  email: string;
  full_name?: string | null;
  onboarding_completed?: boolean;
  created_at?: IsoDate;
}

export interface SessionInfo {
  id: Id;
  device?: string | null;
  browser?: string | null;
  location?: string | null;
  created_at?: IsoDate | null;
  last_seen_at?: IsoDate | null;
  current?: boolean;
}

export type RemotePreference = "remote" | "hybrid" | "onsite" | "any";
export type JobType = "full_time" | "part_time" | "contract" | "internship" | "temporary";

export interface UserPreferences {
  target_roles: string[];
  preferred_locations: string[];
  remote_preference: RemotePreference;
  job_types: JobType[];
  min_salary?: number | null;
  currency?: string | null;
}

/* ---------- Notifications & activity ---------- */

export type Severity = "info" | "success" | "warning" | "error";

export interface AppNotification {
  id: Id;
  title: string;
  message?: string | null;
  severity: Severity;
  category?: string | null;
  created_at: IsoDate;
  read_at?: IsoDate | null;
  link?: string | null;
}

export interface NotificationPreferences {
  email_digest: boolean;
  job_alerts: boolean;
  application_updates: boolean;
  interview_reminders: boolean;
  automation_approvals: boolean;
  product_updates: boolean;
}

export interface ActivityEvent {
  id: Id;
  kind: string;
  title: string;
  detail?: string | null;
  entity_type?: string | null;
  entity_id?: Id | null;
  created_at: IsoDate;
}

/* ---------- Resumes ---------- */

export type ResumeStatus = "uploaded" | "processing" | "parsed" | "failed";

export interface Resume {
  id: Id;
  title: string;
  file_name?: string | null;
  file_type?: string | null;
  size_bytes?: number | null;
  status: ResumeStatus;
  is_primary?: boolean;
  skills?: string[];
  summary?: string | null;
  error_message?: string | null;
  created_at: IsoDate;
  updated_at?: IsoDate | null;
}

export interface ResumeVersion {
  id: Id;
  version_number: number;
  source: "upload" | "edit" | "optimized" | "tailored";
  note?: string | null;
  created_at: IsoDate;
}

export interface ResumeSuggestion {
  title: string;
  detail: string;
  priority: "high" | "medium" | "low";
}

export interface ResumeAnalysis {
  resume_id: Id;
  overall_score?: number | null;
  ats_score?: number | null;
  strengths: string[];
  weaknesses: string[];
  keywords: string[];
  suggestions: ResumeSuggestion[];
  generated_at?: IsoDate | null;
}

export interface ResumeOptimization {
  resume_id: Id;
  job_id?: Id | null;
  tailored_text?: string | null;
  changes: { section: string; before?: string | null; after: string; reason?: string | null }[];
  cover_letter?: string | null;
  generated_at?: IsoDate | null;
}

/* ---------- Jobs ---------- */

export type WorkMode = "remote" | "hybrid" | "onsite";

export interface Job {
  id: Id;
  title: string;
  company: string;
  location?: string | null;
  work_mode?: WorkMode | null;
  job_type?: JobType | null;
  salary_min?: number | null;
  salary_max?: number | null;
  currency?: string | null;
  description?: string | null;
  skills?: string[];
  posted_at?: IsoDate | null;
  source_name?: string | null;
  source_url?: string | null;
  is_saved?: boolean;
  match_score?: number | null;
}

export interface JobMatch {
  job_id: Id;
  score: number;
  matched_skills: string[];
  missing_skills: string[];
  explanation?: string | null;
  factors?: { label: string; score: number; detail?: string | null }[];
}

export interface JobSearchParams {
  q?: string;
  location?: string;
  work_mode?: WorkMode | "";
  job_type?: JobType | "";
  salary_min?: number;
  sort?: "relevance" | "date" | "match" | "salary";
  page?: number;
  page_size?: number;
}

/* ---------- Applications & interviews ---------- */

export type ApplicationStatus =
  | "saved"
  | "applied"
  | "screening"
  | "interviewing"
  | "offer"
  | "rejected"
  | "withdrawn";

export interface Application {
  id: Id;
  job_id?: Id | null;
  company: string;
  role: string;
  status: ApplicationStatus;
  location?: string | null;
  source_url?: string | null;
  applied_at?: IsoDate | null;
  next_follow_up_at?: IsoDate | null;
  salary_note?: string | null;
  updated_at?: IsoDate | null;
  match_score?: number | null;
  notes?: string | null;
  company_website?: string | null;
  company_industry?: string | null;
  contact_name?: string | null;
  contact_email?: string | null;
}

export interface ApplicationNote {
  id: Id;
  body: string;
  created_at: IsoDate;
}

export interface TimelineEvent {
  id: Id;
  title: string;
  detail?: string | null;
  kind?: string | null;
  created_at: IsoDate;
}

export type InterviewType = "phone" | "video" | "onsite" | "panel" | "technical";
export type InterviewStatus = "scheduled" | "completed" | "cancelled";

export interface Interview {
  id: Id;
  application_id?: Id | null;
  company?: string | null;
  role?: string | null;
  interview_type: InterviewType;
  status: InterviewStatus;
  scheduled_at: IsoDate;
  duration_minutes?: number | null;
  location?: string | null;
  notes?: string | null;
}

/* ---------- Automation ---------- */

export type AutomationStatus =
  | "scheduled"
  | "queued"
  | "running"
  | "paused"
  | "awaiting_approval"
  | "completed"
  | "failed"
  | "cancelled";

export interface AutomationTask {
  id: Id;
  name: string;
  task_type: string;
  description?: string | null;
  status: AutomationStatus;
  priority: "low" | "normal" | "high";
  schedule?: string | null;
  next_run_at?: IsoDate | null;
  last_run_at?: IsoDate | null;
  retry_count: number;
  max_retries: number;
  last_error?: string | null;
  created_at: IsoDate;
}

export interface AutomationRun {
  id: Id;
  task_id: Id;
  status: AutomationStatus;
  started_at: IsoDate;
  finished_at?: IsoDate | null;
  error?: string | null;
  log?: string[];
}

export interface ApprovalRequest {
  id: Id;
  task_id?: Id | null;
  title: string;
  description?: string | null;
  action_type: string;
  status: "pending" | "approved" | "rejected";
  created_at: IsoDate;
}

/* ---------- Career ---------- */

export interface CareerProfile {
  headline?: string | null;
  summary?: string | null;
  location?: string | null;
  years_experience?: number | null;
  target_roles: string[];
  linkedin_url?: string | null;
  portfolio_url?: string | null;
}

export interface Education {
  id: Id;
  institution: string;
  degree?: string | null;
  field_of_study?: string | null;
  start_year?: number | null;
  end_year?: number | null;
}

export interface Experience {
  id: Id;
  company: string;
  title: string;
  location?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  is_current?: boolean;
  description?: string | null;
}

export interface Certification {
  id: Id;
  name: string;
  issuer?: string | null;
  issued_on?: string | null;
  expires_on?: string | null;
  credential_url?: string | null;
}

export interface Skill {
  id: Id;
  name: string;
  category?: string | null;
  proficiency?: number | null;
  years?: number | null;
}

export interface SkillGap {
  skill: string;
  demand: number;
  importance: "high" | "medium" | "low";
  status?: "missing" | "partial";
  note?: string | null;
}

export interface RoadmapStep {
  id: Id;
  title: string;
  description?: string | null;
  status: "completed" | "in_progress" | "pending";
  estimated_weeks?: number | null;
}

export interface CopilotMessage {
  id: Id;
  role: "user" | "assistant";
  content: string;
  created_at: IsoDate;
}

export interface Recommendation {
  id: Id;
  title: string;
  detail: string;
  category?: string | null;
  created_at?: IsoDate | null;
}

/* ---------- Interview intelligence ---------- */

export interface InterviewSession {
  id: Id;
  title: string;
  interview_type?: InterviewType | null;
  company?: string | null;
  role?: string | null;
  status: "preparing" | "in_progress" | "completed";
  score?: number | null;
  question_count?: number | null;
  created_at: IsoDate;
}

export interface PrepQuestion {
  id: Id;
  text: string;
  category?: string | null;
  difficulty?: "easy" | "medium" | "hard" | null;
  suggested_approach?: string | null;
}

export interface AnswerEvaluation {
  id: Id;
  question_id: Id;
  score: number;
  strengths: string[];
  improvements: string[];
  feedback?: string | null;
  created_at: IsoDate;
}

/* ---------- Integrations & job sources ---------- */

export type ProviderStatus = "connected" | "syncing" | "error" | "disconnected" | "not_configured";

export interface Provider {
  id: Id;
  name: string;
  kind: "job_board" | "calendar" | "email" | "ai" | "other";
  description?: string | null;
  status: ProviderStatus;
  configured?: boolean;
  last_successful_sync_at?: IsoDate | null;
  last_error?: string | null;
  supports_search?: boolean;
}

export interface SyncRun {
  id: Id;
  provider_id: Id;
  provider_name?: string | null;
  status: "success" | "failed" | "partial" | "running";
  started_at: IsoDate;
  finished_at?: IsoDate | null;
  jobs_found?: number | null;
  error?: string | null;
}

export interface SavedSearch {
  id: Id;
  name: string;
  query?: string | null;
  location?: string | null;
  work_mode?: WorkMode | null;
  job_type?: JobType | null;
  alerts_enabled: boolean;
  frequency?: "daily" | "weekly" | "instant" | null;
  created_at: IsoDate;
  last_run_at?: IsoDate | null;
}

/* ---------- Agent (Mission 12) ---------- */

export type AgentStepKey =
  | "match"
  | "skill_gap"
  | "select_resume"
  | "tailor_resume"
  | "cover_letter"
  | "readiness"
  | "interview_prep"
  | "package_review"
  | "submit_approval"
  | "track";

export type AgentStepStatus = "pending" | "running" | "completed" | "awaiting_approval" | "approved" | "rejected" | "failed";

export interface AgentStep {
  key: AgentStepKey;
  status: AgentStepStatus;
  output?: string | null;
  updated_at?: IsoDate | null;
}

export interface AgentWorkflow {
  id: Id;
  job_id: Id;
  job_title?: string | null;
  company?: string | null;
  resume_id?: Id | null;
  status: "active" | "paused" | "completed" | "cancelled";
  steps: AgentStep[];
  created_at: IsoDate;
}

/* ---------- Dashboard helper ---------- */

export interface ApiMessage {
  message?: string;
  detail?: string;
}
