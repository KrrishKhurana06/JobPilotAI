import { useEffect, useState, type FormEvent } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Activity, CirclePause, CirclePlay, Plus, ShieldCheck, Workflow, XCircle, History, ListChecks } from "lucide-react";
import { PageContainer, PageHeader } from "../components/layout/AppShell";
import { ApprovalCard, AutomationTaskCard } from "../components/domain/Cards";
import { Button, Card, EmptyState, FormField, Input, Select, Textarea, StatusBadge, UnavailableState, LoadingSkeleton, ErrorState } from "../components/ui/Primitives";
import { ConfirmationDialog, Drawer, Modal, Tabs, type TabItem } from "../components/ui/Overlays";
import { DataTable, StatCard, Timeline, type Column } from "../components/ui/DataDisplay";
import { QueryBody } from "../components/ui/QueryBody";
import { asList, useAction, useEndpointQuery } from "../hooks/useAsync";
import { useToast } from "../contexts/ToastContext";
import { useEndpointSupport } from "../contexts/ApiStatusContext";
import { api, ENDPOINTS } from "../services/api/endpoints";
import { ApiError } from "../services/api/client";
import type { ApprovalRequest, AutomationRun, AutomationStatus, AutomationTask } from "../types/api";
import { AUTOMATION_STATUS, formatDateTime, relativeTime } from "../utils/format";
import { cn } from "../utils/cn";

const TASK_TYPES = [
  { value: "job_search", label: "Job search refresh" },
  { value: "application_follow_up", label: "Application follow-up" },
  { value: "resume_tailoring", label: "Resume tailoring" },
  { value: "interview_reminder", label: "Interview reminder" },
];

const SCHEDULES = [
  { value: "once", label: "Run once, now" },
  { value: "daily", label: "Daily" },
  { value: "weekly", label: "Weekly" },
];

type Tab = "overview" | "history";

const TABS: TabItem[] = [
  { id: "overview", label: "Tasks & approvals", icon: <ListChecks className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "history", label: "Execution history", icon: <History className="h-3.5 w-3.5" aria-hidden="true" /> },
];

function listOf<T>(data: T[] | { items: T[] } | undefined): T[] {
  return asList(data);
}

/* ---------------- Create task ---------------- */

function CreateTaskDialog({ open, onClose, onCreated }: { open: boolean; onClose: () => void; onCreated: (t: AutomationTask) => void }) {
  const toast = useToast();
  const [form, setForm] = useState({ name: "", task_type: "job_search", description: "", priority: "normal" as "low" | "normal" | "high", schedule: "once", max_retries: "3" });
  const [touched, setTouched] = useState(false);
  const create = useAction((body: Parameters<typeof api.createAutomationTask>[0]) => api.createAutomationTask(body));
  useEffect(() => {
    if (open) {
      setForm({ name: "", task_type: "job_search", description: "", priority: "normal", schedule: "once", max_retries: "3" });
      setTouched(false);
      create.reset();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);
  const nameMissing = !form.name.trim();
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (nameMissing) return;
    try {
      const task = await create.run({
        name: form.name.trim(),
        task_type: form.task_type,
        description: form.description.trim() || undefined,
        priority: form.priority,
        schedule: form.schedule,
        max_retries: Math.max(0, Math.min(10, Number(form.max_retries) || 0)),
      });
      toast.success("Automation task created", task.name);
      onCreated(task);
      onClose();
    } catch {
      /* inline */
    }
  };
  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Create automation task"
      description="Tasks run only inside the limits you set. Anything that contacts an employer waits for your approval."
      size="lg"
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={create.pending}>Cancel</Button>
          <Button variant="primary" type="submit" form="automation-form" loading={create.pending}>Create task</Button>
        </>
      }
    >
      <form id="automation-form" onSubmit={submit} noValidate className="grid gap-5 sm:grid-cols-2">
        <FormField label="Task name" htmlFor="at-name" required error={touched && nameMissing ? "Give the task a name." : null} className="sm:col-span-2">
          <Input id="at-name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} data-autofocus placeholder="e.g. Weekly design roles sweep" />
        </FormField>
        <FormField label="Task type" htmlFor="at-type">
          <Select id="at-type" value={form.task_type} onChange={(e) => setForm({ ...form, task_type: e.target.value })}>
            {TASK_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
          </Select>
        </FormField>
        <FormField label="Priority" htmlFor="at-priority">
          <Select id="at-priority" value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value as "low" | "normal" | "high" })}>
            <option value="low">Low</option>
            <option value="normal">Normal</option>
            <option value="high">High</option>
          </Select>
        </FormField>
        <FormField label="Schedule" htmlFor="at-schedule">
          <Select id="at-schedule" value={form.schedule} onChange={(e) => setForm({ ...form, schedule: e.target.value })}>
            {SCHEDULES.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
          </Select>
        </FormField>
        <FormField label="Maximum retries" htmlFor="at-retries" hint="Failed runs retry up to this many times">
          <Input id="at-retries" type="number" min={0} max={10} value={form.max_retries} onChange={(e) => setForm({ ...form, max_retries: e.target.value })} />
        </FormField>
        <FormField label="Description" htmlFor="at-desc" className="sm:col-span-2">
          <Textarea id="at-desc" rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
        </FormField>
        {create.error ? <p role="alert" className="text-xs text-danger sm:col-span-2">{create.error instanceof ApiError ? create.error.message : "Could not create this task."}</p> : null}
      </form>
    </Modal>
  );
}

/* ---------------- Execution history aggregate ---------------- */

interface RunRow extends AutomationRun {
  taskName: string;
}

function useRunHistory(tasks: AutomationTask[] | undefined) {
  const [state, setState] = useState<{ runs: RunRow[]; failed: number; loading: boolean }>({ runs: [], failed: 0, loading: false });
  const key = (tasks ?? []).map((t) => t.id).join("|");
  useEffect(() => {
    if (!tasks || tasks.length === 0) {
      setState({ runs: [], failed: 0, loading: false });
      return;
    }
    let cancelled = false;
    setState((s) => ({ ...s, loading: true }));
    Promise.allSettled(tasks.slice(0, 12).map((t) => api.automationTaskRuns(t.id).then((runs) => runs.map((r) => ({ ...r, taskName: t.name })))))
      .then((results) => {
        if (cancelled) return;
        const runs: RunRow[] = [];
        let failed = 0;
        for (const r of results) {
          if (r.status === "fulfilled") runs.push(...r.value);
          else failed += 1;
        }
        runs.sort((a, b) => new Date(b.started_at).getTime() - new Date(a.started_at).getTime());
        setState({ runs, failed, loading: false });
      })
      .catch(() => !cancelled && setState({ runs: [], failed: tasks.length, loading: false }));
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return state;
}

/* ---------------- Page ---------------- */

export function AutomationPage() {
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const toast = useToast();
  const tab = (params.get("tab") ?? "overview") as Tab;
  const [createOpen, setCreateOpen] = useState(false);
  const [drawerTask, setDrawerTask] = useState<AutomationTask | null>(null);
  const [drawerRuns, setDrawerRuns] = useState<{ loading: boolean; error: unknown; runs: AutomationRun[] }>({ loading: false, error: null, runs: [] });
  const [cancelTarget, setCancelTarget] = useState<AutomationTask | null>(null);
  const [approvalTarget, setApprovalTarget] = useState<{ item: ApprovalRequest; decision: "approve" | "reject" } | null>(null);
  const [pendingTaskId, setPendingTaskId] = useState<string | null>(null);
  const tasksQ = useEndpointQuery(ENDPOINTS.automationTasks, (s) => api.automationTasks(s), []);
  const approvalsQ = useEndpointQuery(ENDPOINTS.approvals, (s) => api.approvals(s), []);
  const decide = useAction((id: string, decision: "approve" | "reject") => api.decideApproval(id, decision));
  const createSupport = useEndpointSupport(ENDPOINTS.createAutomationTask);
  const tasks = listOf<AutomationTask>(tasksQ.data as AutomationTask[] | { items: AutomationTask[] } | undefined);
  const approvals = listOf<ApprovalRequest>(approvalsQ.data as ApprovalRequest[] | { items: ApprovalRequest[] } | undefined);
  const pendingApprovals = approvals.filter((a) => a.status === "pending");
  const history = useRunHistory(tasksQ.status === "ready" ? tasks : undefined);

  const count = (s: AutomationStatus) => tasks.filter((t) => t.status === s).length;

  const applyTask = (updated: AutomationTask) => {
    tasksQ.setData((prev) => listOf<AutomationTask>(prev as AutomationTask[] | { items: AutomationTask[] } | undefined).map((t) => (t.id === updated.id ? { ...t, ...updated } : t)) as unknown as typeof prev);
  };

  const runAction = async (task: AutomationTask, action: "pause" | "resume" | "cancel") => {
    setPendingTaskId(task.id);
    try {
      const updated = action === "pause" ? await api.pauseAutomationTask(task.id) : action === "resume" ? await api.resumeAutomationTask(task.id) : await api.cancelAutomationTask(task.id);
      applyTask({ ...task, ...(updated ?? {}), status: updated?.status ?? (action === "pause" ? "paused" : action === "cancel" ? "cancelled" : "scheduled") });
      toast.success(action === "pause" ? "Task paused" : action === "resume" ? "Task resumed" : "Task cancelled", task.name);
    } catch (err) {
      toast.error(`Could not ${action} task`, err instanceof Error ? err.message : undefined);
    } finally {
      setPendingTaskId(null);
      setCancelTarget(null);
    }
  };

  const openRuns = async (task: AutomationTask) => {
    setDrawerTask(task);
    setDrawerRuns({ loading: true, error: null, runs: [] });
    try {
      const runs = await api.automationTaskRuns(task.id);
      setDrawerRuns({ loading: false, error: null, runs });
    } catch (err) {
      setDrawerRuns({ loading: false, error: err, runs: [] });
    }
  };

  const decideApproval = async () => {
    if (!approvalTarget) return;
    const { item, decision } = approvalTarget;
    try {
      const updated = await decide.run(item.id, decision);
      approvalsQ.setData((prev) => listOf<ApprovalRequest>(prev as ApprovalRequest[] | { items: ApprovalRequest[] } | undefined).map((a) => (a.id === item.id ? { ...a, ...updated, status: decision === "approve" ? "approved" : "rejected" } : a)) as unknown as typeof prev);
      toast.success(decision === "approve" ? "Action approved" : "Action rejected", item.title);
      setApprovalTarget(null);
    } catch (err) {
      toast.error("Decision was not recorded", err instanceof Error ? err.message : undefined);
    }
  };

  const columns: Column<RunRow>[] = [
    { id: "task", header: "Task", cell: (r) => <span className="font-medium text-ink">{r.taskName}</span> },
    { id: "status", header: "Result", cell: (r) => <StatusBadge tone={AUTOMATION_STATUS[r.status]?.tone ?? "neutral"}>{AUTOMATION_STATUS[r.status]?.label ?? r.status}</StatusBadge> },
    { id: "started", header: "Started", priority: "low", cell: (r) => <span className="text-xs text-mist">{formatDateTime(r.started_at)}</span> },
    { id: "duration", header: "Finished", priority: "low", cell: (r) => <span className="text-xs text-mist">{r.finished_at ? relativeTime(r.finished_at) : "In progress"}</span> },
    { id: "error", header: "Error", cell: (r) => (r.error ? <span className="line-clamp-1 max-w-xs text-xs text-danger">{r.error}</span> : <span className="text-xs text-mist">None</span>) },
  ];

  return (
    <PageContainer wide>
      <PageHeader
        title="Automation Center"
        description="Scheduled and background work, with clear status, retry information and a queue of actions waiting for your approval."
        actions={
          <Button variant="primary" icon={<Plus className="h-4 w-4" aria-hidden="true" />} onClick={() => setCreateOpen(true)} disabled={createSupport === "unsupported" || tasksQ.status === "unsupported"}>
            Create task
          </Button>
        }
      />

      <section aria-label="Automation overview" className="mb-8 grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard label="Active tasks" value={tasksQ.status === "ready" ? tasks.filter((t) => ["scheduled", "queued", "running"].includes(t.status)).length : "—"} loading={tasksQ.status === "loading"} icon={<Workflow className="h-4 w-4" aria-hidden="true" />} hint={tasksQ.status === "unsupported" ? "Not exposed by backend" : `${count("paused")} paused`} />
        <StatCard label="Awaiting approval" value={approvalsQ.status === "ready" ? pendingApprovals.length : "—"} loading={approvalsQ.status === "loading"} tone="warning" icon={<ShieldCheck className="h-4 w-4" aria-hidden="true" />} hint="Nothing external happens until approved" />
        <StatCard label="Failed tasks" value={tasksQ.status === "ready" ? count("failed") : "—"} loading={tasksQ.status === "loading"} tone="danger" icon={<XCircle className="h-4 w-4" aria-hidden="true" />} hint="Review errors and retry details" />
        <StatCard label="Completed" value={tasksQ.status === "ready" ? count("completed") : "—"} loading={tasksQ.status === "loading"} icon={<Activity className="h-4 w-4" aria-hidden="true" />} hint="Finished without errors" />
      </section>

      <Tabs items={TABS} value={tab} onChange={(id) => setParams({ tab: id }, { replace: true })} label="Automation sections" className="mb-6" />

      {tab === "overview" ? (
        <div className="grid gap-8 xl:grid-cols-[minmax(0,1fr)_380px]">
          <section aria-label="Tasks" className="space-y-4">
            <h2 className="text-sm font-semibold text-ink">Tasks</h2>
            <QueryBody query={tasksQ} spec={ENDPOINTS.automationTasks} feature="Automation tasks" skeleton="cards" isEmpty={() => tasks.length === 0} empty={
              <Card>
                <EmptyState icon={<Workflow className="h-5 w-5" aria-hidden="true" />} title="No automation tasks yet" description="Create a task to run searches, follow-ups or tailoring on a schedule. Each task shows its status, retries and errors." action={<Button variant="primary" size="sm" onClick={() => setCreateOpen(true)} disabled={createSupport === "unsupported"}>Create first task</Button>} />
              </Card>
            }>
              {() => (
                <div className="grid gap-4 md:grid-cols-2">
                  {tasks.map((task) => {
                    const busy = pendingTaskId === task.id;
                    const canPause = ["scheduled", "queued", "running"].includes(task.status);
                    const canResume = task.status === "paused";
                    const canCancel = !["completed", "cancelled"].includes(task.status);
                    return (
                      <AutomationTaskCard
                        key={task.id}
                        task={task}
                        onOpen={() => openRuns(task)}
                        actions={
                          <>
                            {canPause ? <Button size="sm" variant="secondary" loading={busy} onClick={() => runAction(task, "pause")} icon={<CirclePause className="h-3.5 w-3.5" aria-hidden="true" />}>Pause</Button> : null}
                            {canResume ? <Button size="sm" variant="secondary" loading={busy} onClick={() => runAction(task, "resume")} icon={<CirclePlay className="h-3.5 w-3.5" aria-hidden="true" />}>Resume</Button> : null}
                            {canCancel ? <Button size="sm" variant="ghost" disabled={busy} onClick={() => setCancelTarget(task)}>Cancel task</Button> : null}
                            <Button size="sm" variant="ghost" onClick={() => openRuns(task)}>Execution details</Button>
                          </>
                        }
                      />
                    );
                  })}
                </div>
              )}
            </QueryBody>
          </section>

          <section aria-label="Approval queue" className="space-y-4">
            <div>
              <h2 className="text-sm font-semibold text-ink">Approval queue</h2>
              <p className="mt-0.5 text-xs text-mist">Actions that would contact an employer or change external data.</p>
            </div>
            <QueryBody query={approvalsQ} spec={ENDPOINTS.approvals} feature="Approval queue" skeleton="lines" isEmpty={() => approvals.length === 0} empty={<Card><EmptyState compact icon={<ShieldCheck className="h-4 w-4" aria-hidden="true" />} title="Nothing waiting for you" description="When a task wants to take an external action, it will wait here for your decision." /></Card>}>
              {() => (
                <div className="space-y-4">
                  {approvals.map((a) => (
                    <ApprovalCard key={a.id} approval={a} onApprove={a.status === "pending" ? () => setApprovalTarget({ item: a, decision: "approve" }) : undefined} onReject={a.status === "pending" ? () => setApprovalTarget({ item: a, decision: "reject" }) : undefined} pending={decide.pending && approvalTarget?.item.id === a.id} />
                  ))}
                </div>
              )}
            </QueryBody>
          </section>
        </div>
      ) : (
        <section aria-label="Execution history" className="space-y-4">
          <p className="text-xs text-mist">Most recent runs across your first 12 tasks.{history.failed ? ` ${history.failed} task histories could not be loaded.` : ""}</p>
          {tasksQ.status === "unsupported" ? (
            <Card><UnavailableState feature="Execution history" spec={ENDPOINTS.automationTasks} /></Card>
          ) : tasksQ.status === "error" ? (
            <Card><ErrorState error={tasksQ.error} onRetry={tasksQ.refetch} title="Execution history could not be loaded" /></Card>
          ) : tasksQ.status !== "ready" || history.loading ? (
            <LoadingSkeleton variant="table" label="Loading execution history" />
          ) : history.runs.length === 0 ? (
            <Card><EmptyState icon={<History className="h-5 w-5" aria-hidden="true" />} title="No executions recorded" description="Runs appear here once tasks start executing." /></Card>
          ) : (
            <DataTable caption="Automation execution history" columns={columns} rows={history.runs} rowKey={(r) => r.id} />
          )}
        </section>
      )}

      <CreateTaskDialog open={createOpen} onClose={() => setCreateOpen(false)} onCreated={(t) => tasksQ.setData((prev) => [t, ...listOf<AutomationTask>(prev as AutomationTask[] | { items: AutomationTask[] } | undefined)] as unknown as typeof prev)} />

      <Drawer open={Boolean(drawerTask)} onClose={() => setDrawerTask(null)} title={drawerTask?.name ?? "Task"} subtitle={drawerTask ? `${drawerTask.task_type.replace(/_/g, " ")} · ${drawerTask.priority} priority` : undefined}>
        {drawerTask ? (
          <div className="space-y-8">
            <dl className="grid grid-cols-2 gap-4 text-sm">
              <div><dt className="text-xs text-mist">Status</dt><dd className="mt-1"><StatusBadge tone={AUTOMATION_STATUS[drawerTask.status].tone}>{AUTOMATION_STATUS[drawerTask.status].label}</StatusBadge></dd></div>
              <div><dt className="text-xs text-mist">Schedule</dt><dd className="mt-1 text-ink">{drawerTask.schedule ?? "Manual"}</dd></div>
              <div><dt className="text-xs text-mist">Next run</dt><dd className="mt-1 text-ink">{formatDateTime(drawerTask.next_run_at)}</dd></div>
              <div><dt className="text-xs text-mist">Retries</dt><dd className="mt-1 text-ink tabular">{drawerTask.retry_count} of {drawerTask.max_retries} used</dd></div>
            </dl>
            {drawerTask.last_error ? <div className="rounded-lg border border-danger/25 bg-danger-soft px-4 py-3 text-xs leading-relaxed text-danger"><span className="font-medium">Last error:</span> {drawerTask.last_error}</div> : null}
            <div>
              <h3 className="mb-4 text-sm font-semibold text-ink">Run history</h3>
              {drawerRuns.loading ? <LoadingSkeleton variant="lines" rows={3} label="Loading runs" /> : drawerRuns.error ? <ErrorState error={drawerRuns.error} compact title="Run history unavailable" onRetry={() => openRuns(drawerTask)} /> : drawerRuns.runs.length === 0 ? <p className="text-sm text-mist">This task has not run yet.</p> : (
                <Timeline items={drawerRuns.runs.map((r) => ({ id: r.id, title: `${AUTOMATION_STATUS[r.status]?.label ?? r.status} · started ${formatDateTime(r.started_at)}`, detail: r.error ?? (r.log && r.log.length ? r.log[r.log.length - 1] : null), time: r.finished_at ? relativeTime(r.finished_at) : "Running", tone: r.status === "completed" ? "success" : r.status === "failed" ? "danger" : "sage" }))} />
              )}
            </div>
            <div className="flex flex-wrap gap-2 border-t border-line pt-6">
              <Button size="sm" variant="secondary" onClick={() => { setDrawerTask(null); setParams({ tab: "history" }); }}>View all execution history</Button>
              <Button size="sm" variant="ghost" onClick={() => navigate("/activity")}>Open activity history</Button>
            </div>
          </div>
        ) : null}
      </Drawer>

      <ConfirmationDialog
        open={Boolean(cancelTarget)}
        tone="danger"
        title="Cancel this task?"
        description={`“${cancelTarget?.name ?? ""}” will stop and will not run again. Runs already completed are kept in history.`}
        confirmLabel="Cancel task"
        cancelLabel="Keep task"
        pending={pendingTaskId === cancelTarget?.id}
        onCancel={() => setCancelTarget(null)}
        onConfirm={() => cancelTarget && runAction(cancelTarget, "cancel")}
      />
      <ConfirmationDialog
        open={Boolean(approvalTarget)}
        tone={approvalTarget?.decision === "approve" ? "default" : "danger"}
        title={approvalTarget?.decision === "approve" ? "Approve this action?" : "Reject this action?"}
        description={approvalTarget?.decision === "approve" ? `Approving lets JobPilot AI carry out “${approvalTarget.item.title}”. This may contact an external party. You can review the task history afterwards.` : `The action “${approvalTarget?.item.title ?? ""}” will not be carried out.`}
        confirmLabel={approvalTarget?.decision === "approve" ? "Approve action" : "Reject action"}
        pending={decide.pending}
        onCancel={() => setApprovalTarget(null)}
        onConfirm={decideApproval}
      />
      {tasksQ.status === "unsupported" ? <div className="mt-6"><Card><UnavailableState feature="Automation tasks" spec={ENDPOINTS.automationTasks} /></Card></div> : null}
      <p className={cn("mt-8 text-xs text-mist", tasksQ.status === "unsupported" && "hidden")}>Automation actions are recorded in Activity History. Pausing stops future runs; a run that is already in progress completes or fails on its own.</p>
    </PageContainer>
  );
}
