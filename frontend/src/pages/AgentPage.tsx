import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Bot, Check, FileText, Play, Send, ShieldCheck, Sparkles, Target, Wand2, Workflow as WorkflowIcon, X } from "lucide-react";
import { PageContainer, PageHeader } from "../components/layout/AppShell";
import { AgentWorkflowCard, JobCard } from "../components/domain/Cards";
import { Button, Card, CardHeader, Chip, EmptyState, FormField, Select, ScoreRing, StatusBadge, UnavailableState, ErrorState, LoadingSkeleton } from "../components/ui/Primitives";
import { ConfirmationDialog } from "../components/ui/Overlays";
import { Stepper, type StepperItem, type StepState, ProgressBar } from "../components/ui/DataDisplay";
import { QueryBody } from "../components/ui/QueryBody";
import { asList, useAction, useEndpointQuery } from "../hooks/useAsync";
import { useToast } from "../contexts/ToastContext";
import { useEndpointSupport } from "../contexts/ApiStatusContext";
import { api, ENDPOINTS } from "../services/api/endpoints";
import type { AgentStep, AgentStepKey, AgentWorkflow, Job, JobMatch, Resume } from "../types/api";
import { formatDateTime, relativeTime } from "../utils/format";
import { cn } from "../utils/cn";

type StepKind = "ai" | "user" | "approval" | "auto";

interface StepDef {
  key: AgentStepKey;
  label: string;
  kind: StepKind;
  description: string;
}

/** The fixed sequence of the personal agent. Status and output always come from the backend workflow. */
const STEP_DEFS: StepDef[] = [
  { key: "match", label: "Match the role to your profile", kind: "ai", description: "Compare the posting with your resume and career profile. Produces a score and explanation." },
  { key: "skill_gap", label: "Review skill gaps", kind: "ai", description: "Identify requirements you do not yet evidence, and how strongly they matter for this role." },
  { key: "select_resume", label: "Confirm the base resume", kind: "user", description: "The agent uses the resume you selected when starting. Change it in Resume Studio if needed." },
  { key: "tailor_resume", label: "Draft a tailored resume", kind: "ai", description: "Proposes section-level edits. You review each change before using it." },
  { key: "cover_letter", label: "Draft a cover letter", kind: "ai", description: "A draft written from your experience and the posting. Verify every claim." },
  { key: "readiness", label: "Readiness checklist", kind: "ai", description: "Checks that the package covers the key requirements and contains no placeholders." },
  { key: "interview_prep", label: "Prepare interview talking points", kind: "ai", description: "Likely questions and suggested angles, based on the role and your gaps." },
  { key: "package_review", label: "Review the complete package", kind: "user", description: "Read the materials side by side. Nothing is sent from this step." },
  { key: "submit_approval", label: "Approve external submission", kind: "approval", description: "Submitting contacts the employer. This only happens after your explicit approval." },
  { key: "track", label: "Track application progress", kind: "auto", description: "After submission, the pipeline tracks follow-ups and interview scheduling." },
];

const KIND_LABEL: Record<StepKind, string> = {
  ai: "AI recommendation",
  user: "Your action",
  approval: "Requires approval",
  auto: "Automatic",
};

function findStep(wf: AgentWorkflow | undefined, key: AgentStepKey): AgentStep | undefined {
  return wf?.steps?.find((s) => s.key === key);
}

function isDone(status?: string): boolean {
  return status === "completed" || status === "approved";
}

function toStepper(wf: AgentWorkflow | undefined, canRun: boolean): { items: StepperItem[]; completed: number; currentLabel: string } {
  let currentAssigned = false;
  let completed = 0;
  const items = STEP_DEFS.map((def): StepperItem => {
    const s = findStep(wf, def.key);
    const status = s?.status ?? "pending";
    let state: StepState;
    if (isDone(status)) {
      state = "completed";
      completed += 1;
    } else if (status === "awaiting_approval") {
      state = "approval";
      currentAssigned = true;
    } else if (status === "running") {
      state = "current";
      currentAssigned = true;
    } else if (status === "rejected" || status === "failed") {
      state = "blocked";
    } else if (!currentAssigned) {
      state = "current";
      currentAssigned = true;
    } else {
      state = "pending";
    }
    return {
      id: def.key,
      label: def.label,
      kindLabel: KIND_LABEL[def.kind],
      description: def.description,
      state,
      children: wf && (def.kind === "ai" || def.kind === "approval") ? <StepActions def={def} step={s} canRun={canRun} state={state} /> : undefined,
    };
  });
  const current = items.find((i) => i.state === "current" || i.state === "approval");
  return { items, completed, currentLabel: current ? `Next: ${current.label}` : "Workflow complete" };
}

/* Context for step-level actions, kept in a module-scoped store to avoid prop drilling through the stepper. */
let actionContext: {
  workflow: AgentWorkflow | null;
  runStep: (def: StepDef) => void;
  decide: (def: StepDef, decision: "approve" | "reject") => void;
  running: string | null;
} = { workflow: null, runStep: () => undefined, decide: () => undefined, running: null };

function StepActions({ def, step, canRun, state }: { def: StepDef; step?: AgentStep; canRun: boolean; state: StepState }) {
  const ctx = actionContext;
  const running = ctx.running === def.key;
  const output = step?.output;
  return (
    <div className="space-y-3">
      {def.kind === "approval" && state === "approval" ? (
        <div className="rounded-lg border border-warning/30 bg-warning-soft/60 p-4">
          <p className="flex items-start gap-2 text-xs leading-relaxed text-charcoal">
            <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warning" aria-hidden="true" />
            The agent has prepared everything for submission and is waiting for you. Nothing is sent until you approve.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button size="sm" variant="primary" disabled={!canRun || running} onClick={() => ctx.decide(def, "approve")} icon={<Check className="h-3.5 w-3.5" aria-hidden="true" />}>Approve submission</Button>
            <Button size="sm" variant="secondary" disabled={!canRun || running} onClick={() => ctx.decide(def, "reject")} icon={<X className="h-3.5 w-3.5" aria-hidden="true" />}>Reject</Button>
          </div>
        </div>
      ) : null}
      {def.kind === "ai" && (state === "current" || state === "pending" || state === "blocked") && !isDone(step?.status) ? (
        <Button size="sm" variant={state === "current" ? "primary" : "secondary"} disabled={!canRun || running || state === "pending" || state === "blocked"} loading={running} onClick={() => ctx.runStep(def)} icon={<Play className="h-3.5 w-3.5" aria-hidden="true" />}>
          {state === "current" ? "Run this step" : "Run after earlier steps"}
        </Button>
      ) : null}
      {output ? (
        <div className="rounded-lg border border-line bg-ivory/70 p-4">
          <p className="mb-2 text-[10px] font-medium uppercase tracking-wide text-sage-strong">AI-generated output · review before use</p>
          <p className="whitespace-pre-line text-xs leading-relaxed text-charcoal">{output}</p>
        </div>
      ) : null}
      {step?.status === "failed" ? <p className="text-xs text-danger">This step failed on the backend. You can run it again.</p> : null}
    </div>
  );
}

function StartPanel({ jobId, resumeId, setParams, onStart }: { jobId: string; resumeId: string; setParams: (next: Record<string, string>) => void; onStart: (wf: AgentWorkflow) => void }) {
  const jobs = useEndpointQuery(ENDPOINTS.jobs, (s) => api.jobs({ sort: "match", page_size: 6 }, s), []);
  const resumes = useEndpointQuery(ENDPOINTS.resumes, (s) => api.resumes(s), []);
  const selectedJob = useEndpointQuery(ENDPOINTS.job, jobId ? (s) => api.job(jobId, s) : null, [jobId]);
  const match = useEndpointQuery(ENDPOINTS.jobMatch, jobId ? (s) => api.jobMatch(jobId, s) : null, [jobId]);
  const start = useAction((body: { job_id: string; resume_id?: string }) => api.createAgentWorkflow(body));
  const support = useEndpointSupport(ENDPOINTS.createAgentWorkflow);
  const toast = useToast();
  const resumeList = asList<Resume>(resumes.data as Resume[] | { items: Resume[] } | undefined);
  const jobList = asList<Job>(jobs.data as Job[] | { items: Job[] } | undefined);
  const primary = resumeList.find((r) => r.is_primary)?.id ?? resumeList[0]?.id ?? "";
  const effectiveResume = resumeId || primary;

  const begin = async () => {
    try {
      const wf = await start.run({ job_id: jobId, resume_id: effectiveResume || undefined });
      toast.success("Agent workflow started", "Each step will wait for you where approval is needed.");
      onStart(wf);
    } catch (err) {
      toast.error("Could not start the workflow", err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_380px]">
      <section aria-label="Discover relevant jobs" className="space-y-4">
        <div>
          <h2 className="text-sm font-semibold text-ink">1 · Choose a role</h2>
          <p className="mt-0.5 text-xs text-mist">Top matches from your discovery results. Open Job Discovery for the full search.</p>
        </div>
        <QueryBody query={jobs} spec={ENDPOINTS.jobs} feature="Relevant jobs" skeleton="cards" isEmpty={() => jobList.length === 0} empty={<Card><EmptyState icon={<Target className="h-5 w-5" aria-hidden="true" />} title="No roles to work from yet" description="Once job sources return listings, the best matches appear here for the agent to work on." action={<Link to="/jobs" className="text-sm font-medium text-ink underline-offset-4 hover:underline">Open Job Discovery</Link>} /></Card>}>
          {() => (
            <div className="grid gap-4">
              {jobList.map((j) => (
                <div key={j.id} className={cn("rounded-xl", jobId === j.id && "ring-2 ring-sage/30")}>
                  <JobCard job={j} to={`/agent?job=${encodeURIComponent(j.id)}`} compact />
                </div>
              ))}
            </div>
          )}
        </QueryBody>
      </section>

      <aside className="space-y-6" aria-label="Workflow setup">
        <Card>
          <CardHeader title="2 · Review the match" description="Why this role matches, and what is missing" />
          {!jobId ? (
            <EmptyState compact icon={<Sparkles className="h-4 w-4" aria-hidden="true" />} title="Select a role" description="Choose a role on the left to see its match analysis." />
          ) : (
            <MatchBrief job={selectedJob.data} jobStatus={selectedJob.status} match={match.data} matchStatus={match.status} matchError={match.error} onRetry={match.refetch} />
          )}
        </Card>
        <Card>
          <CardHeader title="3 · Select a resume" description="The base document the agent tailors" />
          <QueryBody query={resumes} spec={ENDPOINTS.resumes} feature="Resumes" skeleton="lines" isEmpty={() => resumeList.length === 0} empty={<EmptyState compact icon={<FileText className="h-4 w-4" aria-hidden="true" />} title="Upload a resume first" description="The agent needs a base resume to tailor." action={<Link to="/resumes?action=upload" className="text-sm font-medium text-ink underline-offset-4 hover:underline">Upload resume</Link>} />}>
            {() => (
              <FormField label="Base resume" htmlFor="agent-resume">
                <Select id="agent-resume" value={effectiveResume} onChange={(e) => setParams({ resume: e.target.value })}>
                  {resumeList.map((r) => <option key={r.id} value={r.id}>{r.title}{r.is_primary ? " (primary)" : ""}</option>)}
                </Select>
              </FormField>
            )}
          </QueryBody>
        </Card>
        <Card className="bg-sage-wash/40">
          <p className="flex items-start gap-2.5 text-sm font-medium text-ink"><ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-sage-strong" aria-hidden="true" />Approval gates</p>
          <p className="mt-2 text-xs leading-relaxed text-charcoal">The agent drafts and checks materials on its own. It never submits an application, contacts an employer or sends a message without your explicit approval.</p>
          <Button className="mt-4" variant="primary" block disabled={!jobId || !effectiveResume || support === "unsupported" || start.pending} loading={start.pending} onClick={begin} icon={<Bot className="h-4 w-4" aria-hidden="true" />}>
            Start agent workflow
          </Button>
          {support === "unsupported" ? <div className="mt-4"><UnavailableState feature="The personal agent" spec={ENDPOINTS.createAgentWorkflow} compact /></div> : null}
        </Card>
      </aside>
    </div>
  );
}

function MatchBrief({ job, jobStatus, match, matchStatus, matchError, onRetry }: { job: Job | undefined; jobStatus: string; match: JobMatch | undefined; matchStatus: string; matchError: unknown; onRetry: () => void }) {
  if (jobStatus === "loading" || jobStatus === "checking") return <LoadingSkeleton variant="lines" rows={4} label="Loading role" />;
  if (!job) return <p className="text-sm text-mist">Role details are not available.</p>;
  return (
    <div className="space-y-5">
      <div className="flex items-start gap-4">
        <ScoreRing score={match?.score ?? job.match_score ?? null} size={56} />
        <div className="min-w-0">
          <p className="text-sm font-medium text-ink">{job.title}</p>
          <p className="text-xs text-mist">{job.company}</p>
        </div>
      </div>
      {matchStatus === "unsupported" ? <UnavailableState feature="Match analysis" spec={ENDPOINTS.jobMatch} compact /> : null}
      {matchStatus === "error" ? <ErrorState error={matchError} compact title="Match analysis unavailable" onRetry={onRetry} /> : null}
      {match ? (
        <>
          {match.explanation ? <p className="text-xs leading-relaxed text-charcoal">{match.explanation}</p> : null}
          <div>
            <p className="mb-2 text-xs font-medium text-ink">Matched</p>
            <div className="flex flex-wrap gap-1.5">{match.matched_skills.length ? match.matched_skills.map((s) => <StatusBadge key={s} tone="success">{s}</StatusBadge>) : <span className="text-xs text-mist">None identified</span>}</div>
          </div>
          <div>
            <p className="mb-2 text-xs font-medium text-ink">Gaps</p>
            <div className="flex flex-wrap gap-1.5">{match.missing_skills.length ? match.missing_skills.map((s) => <StatusBadge key={s} tone="warning">{s}</StatusBadge>) : <span className="text-xs text-mist">None identified</span>}</div>
          </div>
        </>
      ) : null}
    </div>
  );
}

function WorkflowView({ workflow, onRefresh, setWorkflow }: { workflow: AgentWorkflow; onRefresh: () => void; setWorkflow: (wf: AgentWorkflow) => void }) {
  const toast = useToast();
  const navigate = useNavigate();
  const [running, setRunning] = useState<string | null>(null);
  const [pendingDecision, setPendingDecision] = useState<{ def: StepDef; decision: "approve" | "reject" } | null>(null);
  const runStepAction = useAction((key: string) => api.runAgentStep(workflow.id, key));
  const decideAction = useAction((key: string, decision: "approve" | "reject") => api.decideAgentStep(workflow.id, key, decision));
  const support = useEndpointSupport(ENDPOINTS.runAgentStep);
  const canRun = support !== "unsupported";

  const runStep = async (def: StepDef) => {
    setRunning(def.key);
    try {
      const updated = await runStepAction.run(def.key);
      setWorkflow(updated ?? workflow);
      toast.success(`${def.label} complete`, "Review the output before using it.");
    } catch (err) {
      toast.error(`${def.label} did not complete`, err instanceof Error ? err.message : undefined);
    } finally {
      setRunning(null);
    }
  };

  const decide = async () => {
    if (!pendingDecision) return;
    const { def, decision } = pendingDecision;
    setRunning(def.key);
    try {
      const updated = await decideAction.run(def.key, decision);
      setWorkflow(updated ?? workflow);
      toast.success(decision === "approve" ? "Submission approved" : "Submission rejected", decision === "approve" ? "The approved action is now handled by the backend." : "Nothing was sent.");
      setPendingDecision(null);
    } catch (err) {
      toast.error("Decision was not recorded", err instanceof Error ? err.message : undefined);
    } finally {
      setRunning(null);
    }
  };

  actionContext = {
    workflow,
    runStep,
    decide: (def, decision) => setPendingDecision({ def, decision }),
    running,
  };

  const { items, completed, currentLabel } = toStepper(workflow, canRun);
  const total = STEP_DEFS.length;
  const approvals = STEP_DEFS.filter((d) => d.kind === "approval" && findStep(workflow, d.key)?.status === "awaiting_approval");
  const approved = STEP_DEFS.filter((d) => findStep(workflow, d.key)?.status === "approved");
  const aiSteps = STEP_DEFS.filter((d) => d.kind === "ai");
  const outputs = (key: AgentStepKey) => findStep(workflow, key)?.output;
  const sections: { title: string; key: AgentStepKey; help: string }[] = [
    { title: "Cover letter", key: "cover_letter", help: "Draft from your experience" },
    { title: "Tailored resume notes", key: "tailor_resume", help: "Proposed edits to review" },
    { title: "Readiness checklist", key: "readiness", help: "What is complete and what is not" },
    { title: "Interview talking points", key: "interview_prep", help: "Angles to prepare" },
  ];

  return (
    <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_400px]">
      <section aria-label="Workflow sequence" className="min-w-0 space-y-6">
        <Card>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div className="min-w-0">
              <p className="text-xs text-mist">{workflow.company ?? "Company"} · started {relativeTime(workflow.created_at)}</p>
              <h2 className="mt-1 font-serif text-xl leading-tight text-ink">{workflow.job_title ?? "Untitled role"}</h2>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <StatusBadge tone={workflow.status === "completed" ? "success" : workflow.status === "paused" ? "neutral" : "sage"}>{workflow.status === "completed" ? "Completed" : workflow.status === "paused" ? "Paused" : "Active"}</StatusBadge>
                <span className="text-xs text-mist">{currentLabel}</span>
              </div>
            </div>
            <div className="w-full sm:w-56">
              <ProgressBar label={`${completed} of ${total} steps`} value={(completed / total) * 100} />
            </div>
          </div>
          <div className="mt-5 flex flex-wrap gap-2 border-t border-line pt-5">
            <Chip>AI recommendation</Chip>
            <Chip>Your action</Chip>
            <Chip>Requires approval</Chip>
            <Chip>Automatic</Chip>
          </div>
        </Card>
        <Card>
          <CardHeader title="Workflow sequence" description="Steps run in order. The agent waits at any step that needs you." />
          <Stepper steps={items} />
        </Card>
        <p className="text-xs text-mist">{aiSteps.length} AI steps · outputs are drafts. Verify facts, dates and claims before use.</p>
      </section>

      <aside className="space-y-6" aria-label="Package review">
        <Card>
          <CardHeader title="Pending your decision" description="Actions the agent will not take without you" />
          {approvals.length ? (
            <ul className="space-y-3">
              {approvals.map((d) => (
                <li key={d.key} className="rounded-lg border border-warning/30 bg-warning-soft/50 p-4">
                  <p className="text-sm font-medium text-ink">{d.label}</p>
                  <p className="mt-1 text-xs text-charcoal">Submitting this application contacts the employer. You can approve or reject it.</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-mist">Nothing needs your approval right now.</p>
          )}
        </Card>
        <Card>
          <CardHeader title="Approved actions" description="Actions you have explicitly approved" />
          {approved.length ? (
            <ul className="space-y-2">{approved.map((d) => <li key={d.key} className="flex items-center gap-2 text-sm text-charcoal"><Check className="h-3.5 w-3.5 text-success" aria-hidden="true" />{d.label}</li>)}</ul>
          ) : (
            <p className="text-sm text-mist">No actions have been approved yet.</p>
          )}
          <p className="mt-4 text-[11px] leading-relaxed text-mist">Approved submissions are carried out by the backend and recorded in Activity History.</p>
        </Card>
        <Card>
          <CardHeader title="Application package" description="Generated materials gathered in one place" />
          <div className="space-y-4">
            {sections.map((s) => (
              <div key={s.key} className="rounded-lg border border-line p-4">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-medium text-ink">{s.title}</p>
                  <StatusBadge tone={outputs(s.key) ? "success" : "neutral"}>{outputs(s.key) ? "Ready" : "Not generated"}</StatusBadge>
                </div>
                <p className="mt-1 text-[11px] text-mist">{s.help}</p>
                {outputs(s.key) ? <p className="mt-3 line-clamp-4 whitespace-pre-line text-xs leading-relaxed text-charcoal">{outputs(s.key)}</p> : null}
              </div>
            ))}
          </div>
          <div className="mt-5 flex flex-wrap gap-2">
            <Button size="sm" variant="secondary" onClick={() => navigate("/resumes/optimization")} icon={<Wand2 className="h-3.5 w-3.5" aria-hidden="true" />}>Open resume optimisation</Button>
            <Button size="sm" variant="ghost" onClick={() => navigate("/interviews")} icon={<Send className="h-3.5 w-3.5" aria-hidden="true" />}>Interview studio</Button>
          </div>
        </Card>
        <div className="flex items-center justify-between text-xs text-mist">
          <span>Last updated {workflow.created_at ? formatDateTime(workflow.created_at) : "—"}</span>
          <button type="button" onClick={onRefresh} className="font-medium text-charcoal underline-offset-4 hover:underline">Refresh status</button>
        </div>
      </aside>

      <ConfirmationDialog
        open={Boolean(pendingDecision)}
        tone={pendingDecision?.decision === "approve" ? "default" : "danger"}
        title={pendingDecision?.decision === "approve" ? "Approve external submission?" : "Reject this submission?"}
        description={pendingDecision?.decision === "approve" ? `Approving lets the backend submit this application to ${workflow.company ?? "the employer"} with the package shown above. This cannot be undone from JobPilot AI.` : "The application will not be submitted. You can run the workflow again later."}
        confirmLabel={pendingDecision?.decision === "approve" ? "Approve submission" : "Reject submission"}
        pending={running === pendingDecision?.def.key}
        onCancel={() => setPendingDecision(null)}
        onConfirm={decide}
      />
    </div>
  );
}

export function AgentPage() {
  const [params, setParams] = useSearchParams();
  const jobId = params.get("job") ?? "";
  const resumeId = params.get("resume") ?? "";
  const workflowId = params.get("workflow") ?? "";
  const workflows = useEndpointQuery(ENDPOINTS.agentWorkflows, (s) => api.agentWorkflows(s), []);
  const active = useEndpointQuery(ENDPOINTS.agentWorkflow, workflowId ? (s) => api.agentWorkflow(workflowId, s) : null, [workflowId]);
  const list = asList<AgentWorkflow>(workflows.data as AgentWorkflow[] | { items: AgentWorkflow[] } | undefined);
  const update = (next: Record<string, string>) => {
    const merged = new URLSearchParams(params);
    for (const [k, v] of Object.entries(next)) {
      if (v) merged.set(k, v);
      else merged.delete(k);
    }
    setParams(merged, { replace: true });
  };

  const setWorkflow = (wf: AgentWorkflow) => {
    active.setData(wf);
    workflows.setData((prev) => [wf, ...asList<AgentWorkflow>(prev as AgentWorkflow[] | { items: AgentWorkflow[] } | undefined).filter((x) => x.id !== wf.id)] as unknown as typeof prev);
  };

  const showWorkflow = Boolean(workflowId);

  return (
    <PageContainer wide>
      <PageHeader
        eyebrow="Mission 12 · Personal AI agent"
        title="Personal Agent"
        description="Discover a role, understand the match, prepare a tailored package and work through each step with your approval. You stay in control of everything that leaves your account."
        actions={showWorkflow ? <Button variant="secondary" onClick={() => update({ workflow: "" })}>Start another workflow</Button> : null}
      />

      {workflows.status === "unsupported" && !showWorkflow ? (
        <Card><UnavailableState feature="The personal agent" spec={ENDPOINTS.agentWorkflows} /></Card>
      ) : null}

      {showWorkflow ? (
        active.status === "ready" && active.data ? (
          <WorkflowView key={active.data.id} workflow={active.data} setWorkflow={setWorkflow} onRefresh={() => active.refetch()} />
        ) : (
          <QueryBody query={active} spec={ENDPOINTS.agentWorkflow} feature="Agent workflow" skeleton="detail" isEmpty={() => false}>
            {() => null}
          </QueryBody>
        )
      ) : (
        <div className="space-y-10">
          <Card>
            <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_auto] lg:items-center">
              <div>
                <p className="flex items-center gap-2 text-sm font-medium text-ink"><WorkflowIcon className="h-4 w-4 text-sage-strong" aria-hidden="true" />How the agent works</p>
                <ol className="mt-4 grid gap-3 text-xs leading-relaxed text-charcoal sm:grid-cols-3">
                  <li className="rounded-lg bg-ivory p-3"><span className="font-medium text-ink">1 · Analyse</span><br />Match the role and identify gaps, with explanations.</li>
                  <li className="rounded-lg bg-ivory p-3"><span className="font-medium text-ink">2 · Prepare</span><br />Draft a tailored resume, cover letter and talking points.</li>
                  <li className="rounded-lg bg-ivory p-3"><span className="font-medium text-ink">3 · Approve</span><br />You review the package and approve or reject submission.</li>
                </ol>
              </div>
              <span className="inline-flex items-center gap-2 rounded-full bg-paper px-3 py-1.5 text-xs text-charcoal ring-1 ring-line"><ShieldCheck className="h-3.5 w-3.5 text-sage-strong" aria-hidden="true" />No external action without approval</span>
            </div>
          </Card>

          {list.length ? (
            <section aria-label="Your workflows" className="space-y-4">
              <h2 className="text-sm font-semibold text-ink">Your workflows</h2>
              <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                {list.map((wf) => {
                  const done = wf.steps?.filter((s) => isDone(s.status)).length ?? 0;
                  const current = toStepper(wf, false).currentLabel;
                  return <AgentWorkflowCard key={wf.id} workflow={wf} completed={done} total={STEP_DEFS.length} currentLabel={current} onOpen={() => update({ workflow: wf.id })} />;
                })}
              </div>
            </section>
          ) : null}

          <StartPanel jobId={jobId} resumeId={resumeId} setParams={(next) => update(next)} onStart={(wf) => { setWorkflow(wf); update({ workflow: wf.id }); }} />
          {workflows.status === "error" ? <Card><ErrorState error={workflows.error} onRetry={workflows.refetch} compact title="Workflows could not be loaded" /></Card> : null}
        </div>
      )}
      <p className="mt-10 text-xs text-mist">Outputs are AI-generated drafts. JobPilot AI does not verify employment history, certifications or dates on your behalf.</p>
    </PageContainer>
  );
}

