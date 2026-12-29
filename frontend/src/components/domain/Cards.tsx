import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { Bookmark, BookmarkCheck, Building2, CalendarClock, Check, FileText, Globe, MapPin, ShieldAlert, X, Clock, RotateCcw, ArrowUpRight } from "lucide-react";
import type { AgentWorkflow, Application, ApprovalRequest, AutomationTask, Interview, Job, Resume } from "../../types/api";
import { Chip, IconButton, ScoreRing, StatusBadge, Button, type Tone } from "../ui/Primitives";
import { cn } from "../../utils/cn";
import {
  AUTOMATION_STATUS,
  APPLICATION_STATUS,
  INTERVIEW_TYPE_LABEL,
  JOB_TYPE_LABEL,
  WORK_MODE_LABEL,
  formatBytes,
  formatDate,
  formatDateTime,
  formatSalaryRange,
  relativeTime,
} from "../../utils/format";

/* ---------------- JobCard ---------------- */

export function JobCard({
  job,
  onToggleSave,
  saving,
  selected,
  compact,
  to,
}: {
  job: Job;
  onToggleSave?: (job: Job) => void;
  saving?: boolean;
  selected?: boolean;
  compact?: boolean;
  to?: string;
}) {
  const skills = job.skills ?? [];
  const meta = [job.location, job.work_mode ? WORK_MODE_LABEL[job.work_mode] : null, job.job_type ? JOB_TYPE_LABEL[job.job_type] : null].filter(Boolean);
  const href = to ?? `/jobs/${encodeURIComponent(job.id)}`;
  return (
    <article
      aria-labelledby={`job-${job.id}-title`}
      className={cn(
        "group relative flex gap-4 rounded-xl border bg-paper p-5 transition-colors duration-150 hover:border-sage-soft",
        selected ? "border-sage/60 ring-1 ring-sage/20" : "border-line",
      )}
    >
      <div className="min-w-0 flex-1">
        <p className="flex items-center gap-1.5 text-xs text-mist">
          <Building2 className="h-3.5 w-3.5" aria-hidden="true" />
          <span className="truncate">{job.company}</span>
        </p>
        <h3 id={`job-${job.id}-title`} className="mt-1 text-[15px] font-medium leading-snug text-ink">
          <Link to={href} className="after:absolute after:inset-0 after:content-[''] rounded-sm outline-none focus-visible:ring-2 focus-visible:ring-sage/40">
            {job.title}
          </Link>
        </h3>
        {meta.length ? (
          <p className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-mist">
            {job.location ? (
              <span className="inline-flex items-center gap-1">
                <MapPin className="h-3 w-3" aria-hidden="true" />
                {job.location}
              </span>
            ) : null}
            {meta.slice(1).map((m) => (
              <span key={m}>{m}</span>
            ))}
            {job.salary_min != null || job.salary_max != null ? <span className="text-charcoal">{formatSalaryRange(job.salary_min, job.salary_max, job.currency)}</span> : null}
          </p>
        ) : null}
        {!compact && skills.length ? (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {skills.slice(0, 4).map((s) => (
              <Chip key={s}>{s}</Chip>
            ))}
            {skills.length > 4 ? <Chip className="text-mist">+{skills.length - 4}</Chip> : null}
          </div>
        ) : null}
        <p className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-mist">
          {job.posted_at ? <span>Posted {relativeTime(job.posted_at)}</span> : null}
          {job.source_name ? (
            <span className="inline-flex items-center gap-1">
              <Globe className="h-3 w-3" aria-hidden="true" />
              Source: {job.source_name}
            </span>
          ) : null}
        </p>
      </div>
      <div className="flex shrink-0 flex-col items-end justify-between gap-3">
        <ScoreRing score={job.match_score} size={compact ? 38 : 44} />
        {onToggleSave ? (
          <div className="relative z-10">
            <IconButton
              label={job.is_saved ? "Remove from saved jobs" : "Save job"}
              size="sm"
              variant="secondary"
              disabled={saving}
              onClick={() => onToggleSave(job)}
              aria-pressed={Boolean(job.is_saved)}
            >
              {job.is_saved ? <BookmarkCheck className="h-3.5 w-3.5 text-sage" aria-hidden="true" /> : <Bookmark className="h-3.5 w-3.5" aria-hidden="true" />}
            </IconButton>
          </div>
        ) : null}
      </div>
    </article>
  );
}

/* ---------------- ResumeCard ---------------- */

const RESUME_STATUS: Record<Resume["status"], { label: string; tone: Tone }> = {
  uploaded: { label: "Uploaded", tone: "neutral" },
  processing: { label: "Processing", tone: "sage" },
  parsed: { label: "Ready", tone: "success" },
  failed: { label: "Parse failed", tone: "danger" },
};

export function ResumeCard({ resume, selected, onSelect, actions }: { resume: Resume; selected?: boolean; onSelect?: () => void; actions?: ReactNode }) {
  const status = RESUME_STATUS[resume.status] ?? RESUME_STATUS.uploaded;
  return (
    <article className={cn("rounded-xl border bg-paper p-4 transition-colors", selected ? "border-sage/60 ring-1 ring-sage/20" : "border-line hover:border-sage-soft")}>
      <div className="flex items-start gap-3">
        <button
          type="button"
          onClick={onSelect}
          aria-pressed={selected}
          className="flex min-w-0 flex-1 items-start gap-3 rounded-md text-left outline-none"
        >
          <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-ivory text-charcoal" aria-hidden="true">
            <FileText className="h-4 w-4" />
          </span>
          <span className="min-w-0 flex-1">
            <span className="flex flex-wrap items-center gap-2">
              <span className="truncate text-sm font-medium text-ink">{resume.title}</span>
              {resume.is_primary ? <StatusBadge tone="sage" dot={false}>Primary</StatusBadge> : null}
            </span>
            <span className="mt-0.5 block truncate text-xs text-mist">{resume.file_name ?? "Resume"} · {formatBytes(resume.size_bytes)}</span>
            <span className="mt-2 flex flex-wrap items-center gap-2">
              <StatusBadge tone={status.tone}>{status.label}</StatusBadge>
              <span className="text-[11px] text-mist">Updated {relativeTime(resume.updated_at ?? resume.created_at)}</span>
            </span>
          </span>
        </button>
      </div>
      {resume.status === "failed" && resume.error_message ? <p className="mt-3 text-xs text-danger">{resume.error_message}</p> : null}
      {actions ? <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-line pt-3">{actions}</div> : null}
    </article>
  );
}

/* ---------------- ApplicationCard ---------------- */

export function ApplicationCard({ application, to, footer }: { application: Application; to?: string; footer?: ReactNode }) {
  const status = APPLICATION_STATUS[application.status];
  const href = to ?? `/applications/${encodeURIComponent(application.id)}`;
  return (
    <article className="group relative rounded-lg border border-line bg-paper p-4 shadow-soft transition-colors hover:border-sage-soft">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="truncate text-sm font-medium text-ink">
            <Link to={href} className="after:absolute after:inset-0 after:content-[''] rounded-sm outline-none focus-visible:ring-2 focus-visible:ring-sage/40">
              {application.role}
            </Link>
          </h3>
          <p className="mt-0.5 flex items-center gap-1 truncate text-xs text-mist">
            <Building2 className="h-3 w-3 shrink-0" aria-hidden="true" />
            {application.company}
          </p>
        </div>
        {application.match_score != null ? <ScoreRing score={application.match_score} size={34} /> : null}
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px] text-mist">
        {application.applied_at ? <span>Applied {formatDate(application.applied_at)}</span> : <span>Not applied yet</span>}
        {application.next_follow_up_at ? (
          <span className="inline-flex items-center gap-1 text-warning">
            <Clock className="h-3 w-3" aria-hidden="true" />
            Follow up {formatDate(application.next_follow_up_at)}
          </span>
        ) : null}
      </div>
      <div className="mt-3 flex items-center justify-between gap-2">
        <StatusBadge tone={status.tone}>{status.label}</StatusBadge>
        {footer}
      </div>
    </article>
  );
}

/* ---------------- InterviewCard ---------------- */

export function InterviewCard({ interview, actions }: { interview: Interview; actions?: ReactNode }) {
  const done = interview.status === "completed";
  const cancelled = interview.status === "cancelled";
  return (
    <article className="flex flex-col gap-4 rounded-xl border border-line bg-paper p-5 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex min-w-0 items-start gap-4">
        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg border border-line bg-ivory text-charcoal" aria-hidden="true">
          <CalendarClock className="h-4 w-4" />
        </span>
        <div className="min-w-0">
          <p className="truncate text-sm font-medium text-ink">
            {interview.company ?? "Interview"}
            {interview.role ? <span className="font-normal text-mist"> · {interview.role}</span> : null}
          </p>
          <p className="mt-1 text-xs text-mist">
            {INTERVIEW_TYPE_LABEL[interview.interview_type]} · {formatDateTime(interview.scheduled_at)}
            {interview.duration_minutes ? ` · ${interview.duration_minutes} min` : ""}
          </p>
          {interview.location ? <p className="mt-1 truncate text-xs text-mist">{interview.location}</p> : null}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2 sm:justify-end">
        <StatusBadge tone={done ? "success" : cancelled ? "neutral" : "sage"}>{done ? "Completed" : cancelled ? "Cancelled" : "Scheduled"}</StatusBadge>
        {actions}
      </div>
    </article>
  );
}

/* ---------------- AutomationTaskCard ---------------- */

export function AutomationTaskCard({ task, actions, onOpen }: { task: AutomationTask; actions?: ReactNode; onOpen?: () => void }) {
  const status = AUTOMATION_STATUS[task.status];
  return (
    <article className="rounded-xl border border-line bg-paper p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <button type="button" onClick={onOpen} className="min-w-0 text-left outline-none" disabled={!onOpen}>
          <h3 className="text-sm font-medium text-ink">{task.name}</h3>
          <p className="mt-0.5 text-xs text-mist">
            {task.task_type.replace(/_/g, " ")} · {task.priority} priority
          </p>
        </button>
        <StatusBadge tone={status.tone}>{status.label}</StatusBadge>
      </div>
      {task.description ? <p className="mt-3 text-xs leading-relaxed text-mist">{task.description}</p> : null}
      <dl className="mt-4 grid grid-cols-2 gap-3 text-xs sm:grid-cols-3">
        <div>
          <dt className="text-mist">Next run</dt>
          <dd className="mt-0.5 text-charcoal">{task.next_run_at ? formatDateTime(task.next_run_at) : task.status === "paused" ? "Paused" : "—"}</dd>
        </div>
        <div>
          <dt className="text-mist">Last run</dt>
          <dd className="mt-0.5 text-charcoal">{task.last_run_at ? relativeTime(task.last_run_at) : "Never"}</dd>
        </div>
        <div>
          <dt className="text-mist">Retries</dt>
          <dd className="mt-0.5 inline-flex items-center gap-1 text-charcoal tabular">
            <RotateCcw className="h-3 w-3 text-mist" aria-hidden="true" />
            {task.retry_count} of {task.max_retries}
          </dd>
        </div>
      </dl>
      {task.last_error ? (
        <p className="mt-4 rounded-lg border border-danger/20 bg-danger-soft px-3 py-2 text-xs leading-relaxed text-danger">
          <span className="font-medium">Last error:</span> {task.last_error}
        </p>
      ) : null}
      {actions ? <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-line pt-4">{actions}</div> : null}
    </article>
  );
}

/* ---------------- AgentWorkflowCard ---------------- */

export function AgentWorkflowCard({ workflow, completed, total, currentLabel, onOpen }: { workflow: AgentWorkflow; completed: number; total: number; currentLabel?: string; onOpen?: () => void }) {
  const pct = total ? Math.round((completed / total) * 100) : 0;
  return (
    <article className="flex flex-col gap-4 rounded-xl border border-line bg-paper p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="truncate text-sm font-medium text-ink">{workflow.job_title ?? "Untitled role"}</p>
          <p className="mt-0.5 truncate text-xs text-mist">{workflow.company ?? "Company not provided"}</p>
        </div>
        <StatusBadge tone={workflow.status === "completed" ? "success" : workflow.status === "paused" ? "neutral" : "sage"}>
          {workflow.status === "completed" ? "Completed" : workflow.status === "paused" ? "Paused" : workflow.status === "cancelled" ? "Cancelled" : "Active"}
        </StatusBadge>
      </div>
      <div>
        <div className="mb-1.5 flex items-center justify-between text-[11px] text-mist">
          <span>{currentLabel ?? "Workflow progress"}</span>
          <span className="tabular">
            {completed}/{total}
          </span>
        </div>
        <div className="h-1 w-full overflow-hidden rounded-full bg-stone" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} aria-label="Workflow progress">
          <div className="h-full rounded-full bg-sage transition-[width] duration-500" style={{ width: `${pct}%` }} />
        </div>
      </div>
      {onOpen ? (
        <Button size="sm" variant="secondary" className="self-start" onClick={onOpen} icon={<ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />}>
          Open workflow
        </Button>
      ) : null}
    </article>
  );
}

/* ---------------- ApprovalCard ---------------- */

export function ApprovalCard({ approval, onApprove, onReject, pending }: { approval: ApprovalRequest; onApprove?: () => void; onReject?: () => void; pending?: boolean }) {
  const decided = approval.status !== "pending";
  return (
    <article className="rounded-xl border border-warning/30 bg-paper p-5">
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-warning-soft text-warning" aria-hidden="true">
          <ShieldAlert className="h-4 w-4" />
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-sm font-medium text-ink">{approval.title}</h3>
            <StatusBadge tone={approval.status === "approved" ? "success" : approval.status === "rejected" ? "danger" : "warning"}>
              {approval.status === "pending" ? "Awaiting approval" : approval.status === "approved" ? "Approved" : "Rejected"}
            </StatusBadge>
          </div>
          {approval.description ? <p className="mt-1.5 text-xs leading-relaxed text-charcoal">{approval.description}</p> : null}
          <p className="mt-2 text-[11px] text-mist">Action: {approval.action_type.replace(/_/g, " ")} · requested {relativeTime(approval.created_at)}</p>
          {!decided ? <p className="mt-2 text-[11px] text-mist">Nothing is sent or submitted until you approve this action.</p> : null}
        </div>
      </div>
      {!decided && (onApprove || onReject) ? (
        <div className="mt-4 flex flex-wrap items-center justify-end gap-2 border-t border-line pt-4">
          {onReject ? (
            <Button size="sm" variant="secondary" onClick={onReject} disabled={pending} icon={<X className="h-3.5 w-3.5" aria-hidden="true" />}>
              Reject
            </Button>
          ) : null}
          {onApprove ? (
            <Button size="sm" variant="primary" onClick={onApprove} loading={pending} icon={<Check className="h-3.5 w-3.5" aria-hidden="true" />}>
              Approve
            </Button>
          ) : null}
        </div>
      ) : null}
    </article>
  );
}
