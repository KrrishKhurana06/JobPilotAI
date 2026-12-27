import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Bell, Globe, Radio, RefreshCw, Search, Trash2, Settings2 } from "lucide-react";
import { PageContainer, PageHeader } from "../components/layout/AppShell";
import { Button, Card, CardHeader, EmptyState, StatusBadge, UnavailableState, Chip, Switch, ErrorState } from "../components/ui/Primitives";
import { ConfirmationDialog, Tabs, type TabItem } from "../components/ui/Overlays";
import { DataTable, StatCard, type Column } from "../components/ui/DataDisplay";
import { QueryBody } from "../components/ui/QueryBody";
import { asList, useAction, useEndpointQuery } from "../hooks/useAsync";
import { useToast } from "../contexts/ToastContext";
import { useApiStatus } from "../contexts/ApiStatusContext";
import { api, ENDPOINTS } from "../services/api/endpoints";
import type { NotificationPreferences, Provider, SavedSearch, SyncRun } from "../types/api";
import { PROVIDER_STATUS, WORK_MODE_LABEL, formatDateTime, relativeTime } from "../utils/format";
import { SaveSearchDialog } from "./jobs/JobsPages";

type Tab = "sources" | "syncs" | "alerts";

const TABS: TabItem[] = [
  { id: "sources", label: "Provider directory", icon: <Globe className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "syncs", label: "Sync history", icon: <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "alerts", label: "Saved searches & alerts", icon: <Bell className="h-3.5 w-3.5" aria-hidden="true" /> },
];

function listOf<T>(data: T[] | { items: T[] } | undefined): T[] {
  return asList(data);
}

function ProviderDirectory() {
  const providers = useEndpointQuery(ENDPOINTS.providers, (s) => api.providers(s), []);
  const toast = useToast();
  const [syncing, setSyncing] = useState<string | null>(null);
  const items = listOf<Provider>(providers.data as Provider[] | { items: Provider[] } | undefined);

  const sync = async (p: Provider) => {
    setSyncing(p.id);
    try {
      const run = await api.syncProvider(p.id);
      providers.setData((prev) => listOf<Provider>(prev as Provider[] | { items: Provider[] } | undefined).map((x) => (x.id === p.id ? { ...x, status: run.status === "failed" ? "error" : "connected", last_error: run.error ?? null, last_successful_sync_at: run.status === "success" ? run.finished_at ?? new Date().toISOString() : x.last_successful_sync_at } : x)) as unknown as typeof prev);
      if (run.status === "failed") toast.error(`${p.name} sync failed`, run.error ?? undefined);
      else toast.success(`${p.name} synced`, run.jobs_found != null ? `${run.jobs_found} listings returned` : undefined);
    } catch (err) {
      toast.error(`Could not sync ${p.name}`, err instanceof Error ? err.message : undefined);
    } finally {
      setSyncing(null);
    }
  };

  return (
    <QueryBody query={providers} spec={ENDPOINTS.providers} feature="Provider directory" skeleton="cards" isEmpty={() => items.length === 0} empty={
      <Card><EmptyState icon={<Radio className="h-5 w-5" aria-hidden="true" />} title="No job sources reported" description="The backend has not listed any job sources. Sources appear here only when the backend reports them." /></Card>
    }>
      {() => (
        <div className="grid gap-4 md:grid-cols-2">
          {items.map((p) => {
            const meta = PROVIDER_STATUS[p.status] ?? { label: p.status, tone: "neutral" as const };
            const canSync = p.configured !== false && p.status !== "not_configured" && p.status !== "disconnected";
            return (
              <Card key={p.id} className="flex flex-col gap-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-ink">{p.name}</p>
                    <p className="mt-0.5 text-xs text-mist">{p.kind.replace("_", " ")}{p.supports_search ? " · supports search" : ""}</p>
                  </div>
                  <StatusBadge tone={meta.tone}>{meta.label}</StatusBadge>
                </div>
                {p.description ? <p className="text-xs leading-relaxed text-mist">{p.description}</p> : null}
                <dl className="grid grid-cols-2 gap-3 text-xs">
                  <div>
                    <dt className="text-mist">Last successful sync</dt>
                    <dd className="mt-0.5 text-charcoal">{p.last_successful_sync_at ? relativeTime(p.last_successful_sync_at) : "Never confirmed"}</dd>
                  </div>
                  <div>
                    <dt className="text-mist">Configuration</dt>
                    <dd className="mt-0.5 text-charcoal">{p.configured === false ? "Not configured" : p.configured ? "Configured" : "Reported by backend"}</dd>
                  </div>
                </dl>
                {p.last_error ? <p role="alert" className="rounded-lg border border-danger/20 bg-danger-soft px-3 py-2 text-xs leading-relaxed text-danger">{p.last_error}</p> : null}
                <div className="mt-auto flex flex-wrap gap-2 border-t border-line pt-4">
                  <Button size="sm" variant="secondary" disabled={!canSync} loading={syncing === p.id} onClick={() => sync(p)} icon={<RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />}>
                    Sync now
                  </Button>
                  {!canSync ? <span className="self-center text-[11px] text-mist">{p.status === "not_configured" ? "Configure this source on the backend first." : "Sync is unavailable until the source is connected."}</span> : null}
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </QueryBody>
  );
}

function SyncHistory() {
  const runs = useEndpointQuery(ENDPOINTS.syncRuns, (s) => api.syncRuns({}, s), []);
  const items = listOf<SyncRun>(runs.data as SyncRun[] | { items: SyncRun[] } | undefined);
  const last = items.find((r) => r.status === "success");
  const columns: Column<SyncRun>[] = [
    { id: "provider", header: "Source", cell: (r) => <span className="font-medium text-ink">{r.provider_name ?? r.provider_id}</span> },
    { id: "status", header: "Result", cell: (r) => <StatusBadge tone={r.status === "success" ? "success" : r.status === "partial" ? "warning" : r.status === "running" ? "sage" : "danger"}>{r.status}</StatusBadge> },
    { id: "started", header: "Started", priority: "low", cell: (r) => <span className="text-xs text-mist">{formatDateTime(r.started_at)}</span> },
    { id: "found", header: "Listings", align: "right", cell: (r) => <span className="tabular">{r.jobs_found ?? "—"}</span> },
    { id: "error", header: "Error", priority: "low", cell: (r) => (r.error ? <span className="line-clamp-1 text-xs text-danger">{r.error}</span> : <span className="text-xs text-mist">—</span>) },
  ];
  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2">
        <StatCard label="Last successful sync" value={last ? relativeTime(last.finished_at ?? last.started_at) : "None confirmed"} hint={last ? formatDateTime(last.finished_at ?? last.started_at) : "The backend has not reported a successful sync"} loading={runs.status === "loading"} />
        <StatCard label="Recorded runs" value={runs.status === "ready" ? items.length : "—"} hint="Most recent runs reported by the backend" loading={runs.status === "loading"} />
      </div>
      <QueryBody query={runs} spec={ENDPOINTS.syncRuns} feature="Sync history" skeleton="table" isEmpty={() => items.length === 0} empty={<Card><EmptyState icon={<RefreshCw className="h-5 w-5" aria-hidden="true" />} title="No sync runs yet" description="Sync runs appear here after a job source is synced." /></Card>}>
        {() => <DataTable caption="Sync history" columns={columns} rows={items} rowKey={(r) => r.id} />}
      </QueryBody>
    </div>
  );
}

function SavedSearches() {
  const searches = useEndpointQuery(ENDPOINTS.savedSearches, (s) => api.savedSearches(s), []);
  const toast = useToast();
  const navigate = useNavigate();
  const [createOpen, setCreateOpen] = useState(false);
  const [pending, setPending] = useState<SavedSearch | null>(null);
  const remove = useAction((id: string) => api.deleteSavedSearch(id));
  const toggle = useAction((s: SavedSearch) => api.updateSavedSearch(s.id, { alerts_enabled: !s.alerts_enabled }));
  const items = listOf<SavedSearch>(searches.data as SavedSearch[] | { items: SavedSearch[] } | undefined);

  const onToggle = async (s: SavedSearch) => {
    try {
      await toggle.run(s);
      searches.setData((prev) => listOf<SavedSearch>(prev as SavedSearch[] | { items: SavedSearch[] } | undefined).map((x) => (x.id === s.id ? { ...x, alerts_enabled: !x.alerts_enabled } : x)) as unknown as typeof prev);
    } catch (err) {
      toast.error("Could not update alerts", err instanceof Error ? err.message : undefined);
    }
  };

  const confirmDelete = async () => {
    if (!pending) return;
    try {
      await remove.run(pending.id);
      searches.setData((prev) => listOf<SavedSearch>(prev as SavedSearch[] | { items: SavedSearch[] } | undefined).filter((x) => x.id !== pending.id) as unknown as typeof prev);
      toast.success("Saved search removed");
      setPending(null);
    } catch (err) {
      toast.error("Could not remove saved search", err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)} icon={<Search className="h-3.5 w-3.5" aria-hidden="true" />} disabled={searches.status === "unsupported"}>New saved search</Button>
      </div>
      <QueryBody query={searches} spec={ENDPOINTS.savedSearches} feature="Saved searches" skeleton="cards" isEmpty={() => items.length === 0} empty={<Card><EmptyState icon={<Search className="h-5 w-5" aria-hidden="true" />} title="No saved searches" description="Save a search from Job Discovery, or create one here, to receive alerts for new matches." /></Card>}>
        {() => (
          <ul className="grid gap-4 md:grid-cols-2">
            {items.map((s) => (
              <li key={s.id}>
                <Card className="flex h-full flex-col gap-4">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-ink">{s.name}</p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {s.query ? <Chip>“{s.query}”</Chip> : null}
                      {s.location ? <Chip>{s.location}</Chip> : null}
                      {s.work_mode ? <Chip>{WORK_MODE_LABEL[s.work_mode]}</Chip> : null}
                      {!s.query && !s.location && !s.work_mode ? <Chip>All roles</Chip> : null}
                    </div>
                    <p className="mt-2 text-[11px] text-mist">Created {relativeTime(s.created_at)}{s.last_run_at ? ` · last run ${relativeTime(s.last_run_at)}` : ""}</p>
                  </div>
                  <Switch checked={s.alerts_enabled} onChange={() => onToggle(s)} label="Alerts" description={s.alerts_enabled ? `Delivering ${s.frequency ?? "as they appear"}` : "Alerts are paused"} disabled={toggle.pending} />
                  <div className="mt-auto flex flex-wrap gap-2 border-t border-line pt-4">
                    <Button size="sm" variant="secondary" onClick={() => navigate(`/jobs?${new URLSearchParams({ ...(s.query ? { q: s.query } : {}), ...(s.location ? { location: s.location } : {}), ...(s.work_mode ? { mode: s.work_mode } : {}), ...(s.job_type ? { type: s.job_type } : {}) }).toString()}`)}>Open results</Button>
                    <Button size="sm" variant="ghost" onClick={() => setPending(s)} icon={<Trash2 className="h-3.5 w-3.5" aria-hidden="true" />}>Delete</Button>
                  </div>
                </Card>
              </li>
            ))}
          </ul>
        )}
      </QueryBody>
      <SaveSearchDialog open={createOpen} onClose={() => setCreateOpen(false)} initial={{ query: null, location: null, work_mode: null, job_type: null }} onSaved={() => searches.refetch()} />
      <ConfirmationDialog open={Boolean(pending)} tone="danger" title="Delete this saved search?" description={`“${pending?.name ?? ""}” and its alerts will stop. Matching roles already in your shortlist are kept.`} confirmLabel="Delete search" pending={remove.pending} onCancel={() => setPending(null)} onConfirm={confirmDelete} />
    </div>
  );
}

function JobNotifications() {
  const prefs = useEndpointQuery(ENDPOINTS.notificationPreferences, (s) => api.notificationPreferences(s), []);
  const toast = useToast();
  const update = useAction((next: NotificationPreferences) => api.updateNotificationPreferences(next));
  const set = async (key: keyof NotificationPreferences, value: boolean) => {
    if (!prefs.data) return;
    const next = { ...prefs.data, [key]: value };
    prefs.setData(next);
    try {
      await update.run(next);
      toast.success("Notification preference saved");
    } catch (err) {
      prefs.setData(prefs.data);
      toast.error("Could not save preference", err instanceof Error ? err.message : undefined);
    }
  };
  return (
    <Card>
      <CardHeader title="Job notifications" description="Control which job-related alerts reach your notification centre" />
      <QueryBody query={prefs} spec={ENDPOINTS.notificationPreferences} feature="Job notifications" skeleton="lines" isEmpty={() => false}>
        {(p) => (
          <div className="space-y-5">
            <Switch checked={p.job_alerts} onChange={(v) => set("job_alerts", v)} label="New job matches" description="Alerts from your saved searches" disabled={update.pending} />
            <Switch checked={p.application_updates} onChange={(v) => set("application_updates", v)} label="Application updates" description="Status changes on tracked applications" disabled={update.pending} />
          </div>
        )}
      </QueryBody>
    </Card>
  );
}

export function JobSourcesPage() {
  const [params, setParams] = useSearchParams();
  const tab = (params.get("tab") ?? "sources") as Tab;
  const { phase } = useApiStatus();
  return (
    <PageContainer wide>
      <PageHeader
        title="Job Sources & Alerts"
        description="See which job sources the backend reports as connected, when they last synced successfully, and manage your saved searches and alerts."
        actions={<Link to="/settings/system" className="inline-flex h-9 items-center gap-2 rounded-lg border border-line bg-paper px-3.5 text-sm text-ink hover:bg-stone-soft"><Settings2 className="h-4 w-4 text-mist" aria-hidden="true" />System status</Link>}
      />
      {phase === "unreachable" ? <div className="mb-6"><Card><ErrorState error={new Error("The backend cannot be reached, so provider status cannot be verified.")} title="Provider status unavailable" compact /></Card></div> : null}
      <div className="mb-6 rounded-xl border border-line bg-paper px-5 py-4 text-xs leading-relaxed text-mist">
        A source is shown as connected only when the backend reports it. JobPilot AI does not mark a provider as working from its own assumptions.
      </div>
      <Tabs items={TABS} value={tab} onChange={(id) => setParams({ tab: id }, { replace: true })} label="Job source sections" className="mb-6" />
      {tab === "sources" ? <ProviderDirectory /> : null}
      {tab === "syncs" ? <SyncHistory /> : null}
      {tab === "alerts" ? (
        <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_340px]">
          <SavedSearches />
          <div className="space-y-6">
            <JobNotifications />
            <Card>
              <CardHeader title="Provider configuration" description="Credentials and source settings" />
              <UnavailableState feature="Provider configuration" compact />
              <p className="mt-2 text-center text-[11px] text-mist">Sources are configured on the backend. Keys are never displayed or stored in this interface.</p>
            </Card>
          </div>
        </div>
      ) : null}
      <p className="mt-10 text-xs text-mist">Looking for something specific? <Link to="/jobs" className="font-medium text-ink underline-offset-4 hover:underline">Search job discovery</Link>.</p>
    </PageContainer>
  );
}
