import { useEffect, useState, type FormEvent } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Download, KeyRound, Monitor, Shield, SlidersHorizontal, Trash2, UserRound, Bell, Lock, Server, RefreshCw } from "lucide-react";
import { PageContainer, PageHeader } from "../components/layout/AppShell";
import { Button, Card, CardHeader, EmptyState, FormField, Input, Select, StatusBadge, Switch, UnavailableState, Chip, Checkbox } from "../components/ui/Primitives";
import { ConfirmationDialog, Tabs, type TabItem } from "../components/ui/Overlays";
import { QueryBody } from "../components/ui/QueryBody";
import { useAction, useEndpointQuery, asList } from "../hooks/useAsync";
import { useAuth } from "../contexts/AuthContext";
import { useApiStatus, useEndpointSupport } from "../contexts/ApiStatusContext";
import { useToast } from "../contexts/ToastContext";
import { api, ENDPOINTS } from "../services/api/endpoints";
import { API_BASE_URL, ApiError, tokenStore } from "../services/api/client";
import type { JobType, NotificationPreferences, RemotePreference, SessionInfo, UserPreferences } from "../types/api";
import { JOB_TYPE_LABEL, formatDateTime, relativeTime } from "../utils/format";

const TABS: TabItem[] = [
  { id: "account", label: "Account", icon: <UserRound className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "security", label: "Security", icon: <Shield className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "notifications", label: "Notifications", icon: <Bell className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "preferences", label: "Application preferences", icon: <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "privacy", label: "Privacy & data", icon: <Lock className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "system", label: "System status", icon: <Server className="h-3.5 w-3.5" aria-hidden="true" /> },
];

const NOTIFICATION_ROWS: { key: keyof NotificationPreferences; label: string; description: string }[] = [
  { key: "job_alerts", label: "Job alerts", description: "New matches from your saved searches" },
  { key: "application_updates", label: "Application updates", description: "Status changes on tracked applications" },
  { key: "interview_reminders", label: "Interview reminders", description: "Before scheduled interviews" },
  { key: "automation_approvals", label: "Approval requests", description: "Actions waiting for your decision" },
  { key: "email_digest", label: "Email digest", description: "A summary of activity by email" },
  { key: "product_updates", label: "Product updates", description: "Occasional news about JobPilot AI" },
];

function AccountSection() {
  const { user, patchUser } = useAuth();
  const toast = useToast();
  const [name, setName] = useState(user?.full_name ?? "");
  const save = useAction((n: string) => api.updateMe({ full_name: n || null }));
  useEffect(() => setName(user?.full_name ?? ""), [user?.full_name]);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try {
      const updated = await save.run(name.trim());
      patchUser({ full_name: name.trim() || null, ...(updated ?? {}) });
      toast.success("Account updated");
    } catch (err) {
      toast.error("Could not update account", err instanceof Error ? err.message : undefined);
    }
  };
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader title="Profile" description="How your name appears across JobPilot AI" />
        <form onSubmit={submit} className="space-y-5">
          <FormField label="Full name" htmlFor="acc-name" hint="Optional">
            <Input id="acc-name" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />
          </FormField>
          <FormField label="Email" htmlFor="acc-email" hint="Your sign-in email. Changing it is handled by your administrator.">
            <Input id="acc-email" value={user?.email ?? ""} readOnly disabled />
          </FormField>
          <div className="flex justify-end">
            <Button type="submit" variant="primary" loading={save.pending}>Save changes</Button>
          </div>
        </form>
      </Card>
      <Card>
        <CardHeader title="Account" description="Information about this account" />
        <dl className="space-y-4 text-sm">
          <div className="flex justify-between gap-4"><dt className="text-mist">Member since</dt><dd className="text-ink">{user?.created_at ? formatDateTime(user.created_at) : "Not reported"}</dd></div>
          <div className="flex justify-between gap-4"><dt className="text-mist">Onboarding</dt><dd><StatusBadge tone={user?.onboarding_completed === false ? "warning" : "success"}>{user?.onboarding_completed === false ? "Incomplete" : "Complete"}</StatusBadge></dd></div>
        </dl>
      </Card>
    </div>
  );
}

function SecuritySection() {
  const toast = useToast();
  const sessions = useEndpointQuery(ENDPOINTS.sessions, (s) => api.sessions(s), []);
  const change = useAction((cur: string, next: string) => api.changePassword(cur, next));
  const revoke = useAction((id: string) => api.revokeSession(id));
  const [form, setForm] = useState({ current: "", next: "", confirm: "" });
  const [touched, setTouched] = useState(false);
  const [pendingRevoke, setPendingRevoke] = useState<SessionInfo | null>(null);
  const errors = { next: form.next.length >= 8 ? null : "Use at least 8 characters.", confirm: form.confirm === form.next && form.confirm ? null : "Passwords must match." };
  const list = asList<SessionInfo>(sessions.data as SessionInfo[] | { items: SessionInfo[] } | undefined);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (!form.current || errors.next || errors.confirm) return;
    try {
      await change.run(form.current, form.next);
      toast.success("Password changed");
      setForm({ current: "", next: "", confirm: "" });
      setTouched(false);
    } catch (err) {
      toast.error("Password not changed", err instanceof ApiError && err.status === 401 ? "The current password is incorrect." : err instanceof Error ? err.message : undefined);
    }
  };

  const doRevoke = async () => {
    if (!pendingRevoke) return;
    try {
      await revoke.run(pendingRevoke.id);
      sessions.setData((prev) => asList<SessionInfo>(prev as SessionInfo[] | { items: SessionInfo[] } | undefined).filter((s) => s.id !== pendingRevoke.id) as unknown as typeof prev);
      toast.success("Session ended");
      setPendingRevoke(null);
    } catch (err) {
      toast.error("Could not end session", err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <Card>
        <CardHeader title="Change password" description="Use a unique passphrase of at least 8 characters" />
        {sessions.status === "unsupported" && false ? null : (
          <form onSubmit={submit} noValidate className="space-y-5">
            <FormField label="Current password" htmlFor="sec-cur" required><Input id="sec-cur" type="password" autoComplete="current-password" value={form.current} onChange={(e) => setForm({ ...form, current: e.target.value })} /></FormField>
            <FormField label="New password" htmlFor="sec-new" required error={touched ? errors.next : null}><Input id="sec-new" type="password" autoComplete="new-password" value={form.next} onChange={(e) => setForm({ ...form, next: e.target.value })} aria-invalid={touched && errors.next ? true : undefined} /></FormField>
            <FormField label="Confirm new password" htmlFor="sec-conf" required error={touched ? errors.confirm : null}><Input id="sec-conf" type="password" autoComplete="new-password" value={form.confirm} onChange={(e) => setForm({ ...form, confirm: e.target.value })} aria-invalid={touched && errors.confirm ? true : undefined} /></FormField>
            <div className="flex justify-end"><Button type="submit" variant="primary" loading={change.pending} icon={<KeyRound className="h-3.5 w-3.5" aria-hidden="true" />}>Update password</Button></div>
          </form>
        )}
      </Card>
      <Card>
        <CardHeader title="Active sessions" description="Devices currently signed in to your account" />
        <QueryBody query={sessions} spec={ENDPOINTS.sessions} feature="Session management" skeleton="lines" isEmpty={() => list.length === 0} empty={<EmptyState compact icon={<Monitor className="h-4 w-4" aria-hidden="true" />} title="No other sessions reported" description="The backend did not list any active sessions for this account." />}>
          {() => (
            <ul className="divide-y divide-line">
              {list.map((s) => (
                <li key={s.id} className="flex items-center justify-between gap-4 py-3.5 first:pt-0 last:pb-0">
                  <div className="min-w-0">
                    <p className="flex items-center gap-2 text-sm text-ink">{s.device ?? "Unknown device"}{s.current ? <Chip>This device</Chip> : null}</p>
                    <p className="mt-0.5 truncate text-xs text-mist">{[s.browser, s.location].filter(Boolean).join(" · ") || "Details not reported"}{s.last_seen_at ? ` · active ${relativeTime(s.last_seen_at)}` : ""}</p>
                  </div>
                  {!s.current ? <Button size="sm" variant="ghost" onClick={() => setPendingRevoke(s)}>End session</Button> : null}
                </li>
              ))}
            </ul>
          )}
        </QueryBody>
      </Card>
      <ConfirmationDialog open={Boolean(pendingRevoke)} tone="danger" title="End this session?" description="That device will be signed out immediately." confirmLabel="End session" pending={revoke.pending} onCancel={() => setPendingRevoke(null)} onConfirm={doRevoke} />
    </div>
  );
}

function NotificationsSection() {
  const prefs = useEndpointQuery(ENDPOINTS.notificationPreferences, (s) => api.notificationPreferences(s), []);
  const update = useAction((next: NotificationPreferences) => api.updateNotificationPreferences(next));
  const toast = useToast();
  const set = async (key: keyof NotificationPreferences, value: boolean) => {
    if (!prefs.data) return;
    const previous = prefs.data;
    const next = { ...previous, [key]: value };
    prefs.setData(next);
    try {
      await update.run(next);
    } catch (err) {
      prefs.setData(previous);
      toast.error("Preference not saved", err instanceof Error ? err.message : undefined);
    }
  };
  return (
    <Card>
      <CardHeader title="Notification preferences" description="Choose what reaches you, and when. Changes save immediately." />
      <QueryBody query={prefs} spec={ENDPOINTS.notificationPreferences} feature="Notification preferences" skeleton="lines">
        {(p) => (
          <div className="grid gap-6 md:grid-cols-2">
            {NOTIFICATION_ROWS.map((row) => (
              <Switch key={row.key} label={row.label} description={row.description} checked={Boolean(p[row.key])} onChange={(v) => set(row.key, v)} disabled={update.pending} />
            ))}
          </div>
        )}
      </QueryBody>
    </Card>
  );
}

function PreferencesSection() {
  const prefs = useEndpointQuery(ENDPOINTS.preferences, (s) => api.preferences(s), []);
  const save = useAction((body: UserPreferences) => api.updatePreferences(body));
  const toast = useToast();
  const [form, setForm] = useState<{ roles: string; locations: string; remote: RemotePreference; types: JobType[]; minSalary: string }>({ roles: "", locations: "", remote: "any", types: [], minSalary: "" });
  const [loaded, setLoaded] = useState(false);
  if (prefs.data && !loaded) {
    setLoaded(true);
    setForm({ roles: prefs.data.target_roles.join(", "), locations: prefs.data.preferred_locations.join(", "), remote: prefs.data.remote_preference, types: prefs.data.job_types, minSalary: prefs.data.min_salary != null ? String(prefs.data.min_salary) : "" });
  }
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await save.run({ target_roles: form.roles.split(",").map((s) => s.trim()).filter(Boolean), preferred_locations: form.locations.split(",").map((s) => s.trim()).filter(Boolean), remote_preference: form.remote, job_types: form.types, min_salary: form.minSalary ? Number(form.minSalary) : null, currency: prefs.data?.currency ?? "USD" });
      toast.success("Application preferences saved");
    } catch (err) {
      toast.error("Could not save preferences", err instanceof Error ? err.message : undefined);
    }
  };
  return (
    <Card>
      <CardHeader title="Application preferences" description="Defaults for discovery, matching and the personal agent" />
      <QueryBody query={prefs} spec={ENDPOINTS.preferences} feature="Application preferences" skeleton="lines">
        {() => (
          <form onSubmit={submit} className="grid gap-5 md:grid-cols-2">
            <FormField label="Target roles" htmlFor="pr-roles" className="md:col-span-2"><Input id="pr-roles" value={form.roles} onChange={(e) => setForm({ ...form, roles: e.target.value })} placeholder="Separate with commas" /></FormField>
            <FormField label="Preferred locations" htmlFor="pr-loc" className="md:col-span-2"><Input id="pr-loc" value={form.locations} onChange={(e) => setForm({ ...form, locations: e.target.value })} placeholder="Separate with commas" /></FormField>
            <FormField label="Work arrangement" htmlFor="pr-remote">
              <Select id="pr-remote" value={form.remote} onChange={(e) => setForm({ ...form, remote: e.target.value as RemotePreference })}>
                <option value="any">No preference</option><option value="remote">Remote only</option><option value="hybrid">Hybrid</option><option value="onsite">On-site</option>
              </Select>
            </FormField>
            <FormField label="Minimum salary" htmlFor="pr-salary"><Input id="pr-salary" type="number" min={0} value={form.minSalary} onChange={(e) => setForm({ ...form, minSalary: e.target.value })} /></FormField>
            <fieldset className="md:col-span-2">
              <legend className="mb-3 text-xs font-medium text-charcoal">Job types</legend>
              <div className="grid gap-3 sm:grid-cols-2">
                {(Object.keys(JOB_TYPE_LABEL) as JobType[]).map((t) => (
                  <Checkbox key={t} label={JOB_TYPE_LABEL[t]} checked={form.types.includes(t)} onChange={(e) => setForm({ ...form, types: e.target.checked ? [...form.types, t] : form.types.filter((x) => x !== t) })} />
                ))}
              </div>
            </fieldset>
            <div className="flex justify-end md:col-span-2"><Button type="submit" variant="primary" loading={save.pending}>Save preferences</Button></div>
          </form>
        )}
      </QueryBody>
    </Card>
  );
}

function PrivacySection() {
  const toast = useToast();
  const navigate = useNavigate();
  const { signOut } = useAuth();
  const [confirmText, setConfirmText] = useState("");
  const [deleteOpen, setDeleteOpen] = useState(false);
  const exportAction = useAction(() => api.exportData());
  const remove = useAction(() => api.deleteAccount());
  const exportData = async () => {
    try {
      const blob = await exportAction.run();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `jobpilot-export-${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 2000);
      toast.success("Export downloaded");
    } catch (err) {
      toast.error("Export unavailable", err instanceof Error ? err.message : undefined);
    }
  };
  const doDelete = async () => {
    try {
      await remove.run();
      tokenStore.clear();
      await signOut().catch(() => undefined);
      toast.success("Account deleted");
      navigate("/login", { replace: true });
    } catch (err) {
      toast.error("Account not deleted", err instanceof Error ? err.message : undefined);
    }
  };
  const exportSupport = useEndpointSupport(ENDPOINTS.exportData);
  const deleteSupport = useEndpointSupport(ENDPOINTS.deleteAccount);
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader title="Export your data" description="Download everything JobPilot AI holds for your account as a JSON file." />
        {exportSupport === "unsupported" ? <UnavailableState feature="Data export" spec={ENDPOINTS.exportData} compact /> : (
          <Button variant="secondary" onClick={exportData} loading={exportAction.pending} icon={<Download className="h-3.5 w-3.5" aria-hidden="true" />}>Download export</Button>
        )}
      </Card>
      <Card className="border-danger/25">
        <CardHeader title="Delete account" description="Permanently remove your account and associated data. This cannot be undone." />
        {deleteSupport === "unsupported" ? <UnavailableState feature="Account deletion" spec={ENDPOINTS.deleteAccount} compact /> : (
          <Button variant="danger" onClick={() => setDeleteOpen(true)} icon={<Trash2 className="h-3.5 w-3.5" aria-hidden="true" />}>Delete my account</Button>
        )}
      </Card>
      <ConfirmationDialog
        open={deleteOpen}
        tone="danger"
        title="Delete your account?"
        description={
          <div className="space-y-4">
            <p>All resumes, applications, interviews, automation tasks and history will be removed. Type <span className="font-medium text-ink">DELETE</span> to confirm.</p>
            <Input aria-label="Type DELETE to confirm" value={confirmText} onChange={(e) => setConfirmText(e.target.value)} placeholder="DELETE" />
          </div>
        }
        confirmLabel="Delete account"
        pending={remove.pending}
        onCancel={() => { setDeleteOpen(false); setConfirmText(""); }}
        onConfirm={() => { if (confirmText === "DELETE") void doDelete(); }}
      />
    </div>
  );
}

function SystemSection() {
  const status = useApiStatus();
  const phaseLabel: Record<string, { label: string; tone: "success" | "warning" | "danger" | "neutral" | "sage" }> = {
    checking: { label: "Checking", tone: "sage" },
    online: { label: "Reachable · schema published", tone: "success" },
    undocumented: { label: "Reachable · schema not published", tone: "warning" },
    unreachable: { label: "Unreachable", tone: "danger" },
  };
  const meta = phaseLabel[status.phase];
  const host = (() => {
    try {
      return new URL(status.baseUrl).host;
    } catch {
      return status.baseUrl;
    }
  })();
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader title="Backend connection" description="Live status of the JobPilot AI API this interface talks to" action={<Button size="sm" variant="secondary" onClick={status.recheck} icon={<RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />}>Check again</Button>} />
        <dl className="space-y-4 text-sm">
          <div className="flex items-center justify-between gap-4"><dt className="text-mist">Status</dt><dd><StatusBadge tone={meta.tone}>{meta.label}</StatusBadge></dd></div>
          <div className="flex justify-between gap-4"><dt className="text-mist">API host</dt><dd className="font-mono text-xs text-ink">{host || "same origin"}</dd></div>
          <div className="flex justify-between gap-4"><dt className="text-mist">Last checked</dt><dd className="text-ink">{status.lastChecked ? formatDateTime(status.lastChecked.toISOString()) : "—"}</dd></div>
          <div className="flex justify-between gap-4"><dt className="text-mist">Routes advertised</dt><dd className="text-ink tabular">{status.index ? status.index.size : "Not published"}</dd></div>
          <div className="flex justify-between gap-4"><dt className="text-mist">Interface version</dt><dd className="text-ink">{import.meta.env.VITE_APP_VERSION ?? "dev"}</dd></div>
        </dl>
      </Card>
      <Card>
        <CardHeader title="What this means" description="Features only appear as working when the backend confirms them" />
        <ul className="space-y-3 text-xs leading-relaxed text-charcoal">
          <li>Routes are read from the backend's published API schema. A feature whose route is missing is shown as unavailable.</li>
          <li>When the backend is unreachable, live data pauses and no success state is shown.</li>
          <li>Credentials, keys and internal infrastructure details are never displayed in this interface.</li>
        </ul>
        {!status.index && status.phase !== "checking" ? <p className="mt-4 text-xs text-mist">Without a published schema, each feature still attempts its own request and reports its own result.</p> : null}
      </Card>
    </div>
  );
}

export function SettingsPage() {
  const { tab = "account" } = useParams();
  const navigate = useNavigate();
  const active = TABS.some((t) => t.id === tab) ? tab : "account";
  return (
    <PageContainer>
      <PageHeader title="Settings" description="Your account, security, notifications, application defaults, privacy and system status." />
      <Tabs items={TABS} value={active} onChange={(id) => navigate(`/settings/${id}`, { replace: true })} label="Settings sections" className="mb-8" />
      <div className="space-y-6">
        {active === "account" ? <AccountSection /> : null}
        {active === "security" ? <SecuritySection /> : null}
        {active === "notifications" ? <NotificationsSection /> : null}
        {active === "preferences" ? <PreferencesSection /> : null}
        {active === "privacy" ? <PrivacySection /> : null}
        {active === "system" ? <SystemSection /> : null}
      </div>
      <p className="mt-10 text-xs text-mist">Changes apply immediately to the connected backend. {API_BASE_URL ? "" : "No API base URL is configured, so requests go to the current origin."}</p>
    </PageContainer>
  );
}
