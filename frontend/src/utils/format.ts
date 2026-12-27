import type { ApplicationStatus, AutomationStatus, InterviewType, JobType, WorkMode, ProviderStatus, Severity } from "../types/api";
import type { Tone } from "../components/ui/Primitives";

const dateFormatter = new Intl.DateTimeFormat(undefined, { day: "numeric", month: "short", year: "numeric" });
const dateTimeFormatter = new Intl.DateTimeFormat(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const timeFormatter = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit" });

export function formatDate(value?: string | null): string {
  if (!value) return "—";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? "—" : dateFormatter.format(d);
}

export function formatDateTime(value?: string | null): string {
  if (!value) return "—";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? "—" : dateTimeFormatter.format(d);
}

export function formatTime(value?: string | null): string {
  if (!value) return "—";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? "—" : timeFormatter.format(d);
}

/** "3 hours ago", "in 2 days" — falls back to a date for anything older than a month. */
export function relativeTime(value?: string | null): string {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "—";
  const diffSec = Math.round((d.getTime() - Date.now()) / 1000);
  const abs = Math.abs(diffSec);
  const rtf = new Intl.RelativeTimeFormat(undefined, { numeric: "auto" });
  if (abs < 60) return rtf.format(Math.round(diffSec), "second");
  if (abs < 3600) return rtf.format(Math.round(diffSec / 60), "minute");
  if (abs < 86400) return rtf.format(Math.round(diffSec / 3600), "hour");
  if (abs < 86400 * 30) return rtf.format(Math.round(diffSec / 86400), "day");
  return formatDate(value);
}

export function isSameDay(a: Date, b: Date): boolean {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
}

export function formatMoney(amount?: number | null, currency?: string | null): string {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return "—";
  try {
    return new Intl.NumberFormat(undefined, { style: "currency", currency: currency || "USD", maximumFractionDigits: 0 }).format(amount);
  } catch {
    return String(amount);
  }
}

export function formatSalaryRange(min?: number | null, max?: number | null, currency?: string | null): string {
  if (min == null && max == null) return "Salary not disclosed";
  if (min != null && max != null) return `${formatMoney(min, currency)} – ${formatMoney(max, currency)}`;
  return formatMoney(min ?? max, currency);
}

export function formatBytes(bytes?: number | null): string {
  if (!bytes && bytes !== 0) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function titleCase(value: string): string {
  return value.replace(/[_-]+/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

/* ---------- Domain labels & tones ---------- */

export const APPLICATION_STATUS: Record<ApplicationStatus, { label: string; tone: Tone }> = {
  saved: { label: "Saved", tone: "neutral" },
  applied: { label: "Applied", tone: "sage" },
  screening: { label: "Screening", tone: "info" },
  interviewing: { label: "Interviewing", tone: "warning" },
  offer: { label: "Offer", tone: "success" },
  rejected: { label: "Rejected", tone: "danger" },
  withdrawn: { label: "Withdrawn", tone: "neutral" },
};

export const AUTOMATION_STATUS: Record<AutomationStatus, { label: string; tone: Tone }> = {
  scheduled: { label: "Scheduled", tone: "sage" },
  queued: { label: "Queued", tone: "info" },
  running: { label: "Running", tone: "sage" },
  paused: { label: "Paused", tone: "neutral" },
  awaiting_approval: { label: "Awaiting approval", tone: "warning" },
  completed: { label: "Completed", tone: "success" },
  failed: { label: "Failed", tone: "danger" },
  cancelled: { label: "Cancelled", tone: "neutral" },
};

export const PROVIDER_STATUS: Record<ProviderStatus, { label: string; tone: Tone }> = {
  connected: { label: "Connected", tone: "success" },
  syncing: { label: "Syncing", tone: "sage" },
  error: { label: "Error", tone: "danger" },
  disconnected: { label: "Disconnected", tone: "neutral" },
  not_configured: { label: "Not configured", tone: "warning" },
};

export const SEVERITY_TONE: Record<Severity, Tone> = {
  info: "sage",
  success: "success",
  warning: "warning",
  error: "danger",
};

export const INTERVIEW_TYPE_LABEL: Record<InterviewType, string> = {
  phone: "Phone screen",
  video: "Video call",
  onsite: "On-site",
  panel: "Panel",
  technical: "Technical",
};

export const WORK_MODE_LABEL: Record<WorkMode, string> = {
  remote: "Remote",
  hybrid: "Hybrid",
  onsite: "On-site",
};

export const JOB_TYPE_LABEL: Record<JobType, string> = {
  full_time: "Full-time",
  part_time: "Part-time",
  contract: "Contract",
  internship: "Internship",
  temporary: "Temporary",
};

export function scoreTone(score?: number | null): Tone {
  if (score === null || score === undefined) return "neutral";
  if (score >= 75) return "success";
  if (score >= 50) return "warning";
  return "danger";
}
