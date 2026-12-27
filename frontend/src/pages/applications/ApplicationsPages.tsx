import { useEffect, useState, type DragEvent, type FormEvent } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { CalendarClock, Building2, Globe, Kanban, List, MessageSquarePlus, Trash2, Mail, Plus, Clock, ExternalLink, Pencil } from "lucide-react";
import { PageContainer, PageHeader, Breadcrumbs } from "../../components/layout/AppShell";
import { ApplicationCard, InterviewCard } from "../../components/domain/Cards";
import { Button, Card, CardHeader, EmptyState, FormField, Input, Select, Textarea, StatusBadge, ScoreRing, UnavailableState, Chip } from "../../components/ui/Primitives";
import { ConfirmationDialog, Modal, Tabs, type TabItem } from "../../components/ui/Overlays";
import { DataTable, FilterBar, FilterSelect, SearchInput, Timeline, type Column, Pagination } from "../../components/ui/DataDisplay";
import { QueryBody } from "../../components/ui/QueryBody";
import { asList, useAction, useEndpointQuery, useDebouncedValue } from "../../hooks/useAsync";
import { useToast } from "../../contexts/ToastContext";
import { api, ENDPOINTS, APPLICATION_STATUS_ORDER } from "../../services/api/endpoints";
import { ApiError } from "../../services/api/client";
import type { Application, ApplicationNote, ApplicationStatus, Interview, InterviewType, Paginated, TimelineEvent } from "../../types/api";
import { APPLICATION_STATUS, INTERVIEW_TYPE_LABEL, formatDate, formatDateTime, relativeTime } from "../../utils/format";
import { cn } from "../../utils/cn";

type ViewMode = "board" | "list";

const STATUS_OPTIONS = [{ value: "", label: "All statuses" }, ...APPLICATION_STATUS_ORDER.map((s) => ({ value: s, label: APPLICATION_STATUS[s].label }))];
const SORT_OPTIONS = [
  { value: "updated", label: "Recently updated" },
  { value: "applied", label: "Applied date" },
  { value: "company", label: "Company A–Z" },
];

function listOf<T>(data: T[] | { items: T[] } | undefined): T[] {
  return asList(data);
}

function toIso(local: string): string {
  return new Date(local).toISOString();
}

function sortApplications(items: Application[], sort: string): Application[] {
  const copy = [...items];
  if (sort === "company") return copy.sort((a, b) => a.company.localeCompare(b.company));
  if (sort === "applied") return copy.sort((a, b) => new Date(b.applied_at ?? 0).getTime() - new Date(a.applied_at ?? 0).getTime());
  return copy.sort((a, b) => new Date(b.updated_at ?? 0).getTime() - new Date(a.updated_at ?? 0).getTime());
}

/* ---------------- Add / edit application ---------------- */

export function ApplicationFormDialog({ open, onClose, onSaved }: { open: boolean; onClose: () => void; onSaved: (app: Application) => void }) {
  const toast = useToast();
  const [form, setForm] = useState({ company: "", role: "", location: "", status: "applied" as ApplicationStatus, applied_at: "", source_url: "", notes: "" });
  const [touched, setTouched] = useState(false);
  const create = useAction((body: Partial<Application> & { company: string; role: string }) => api.createApplication(body));

  useEffect(() => {
    if (open) {
      setForm({ company: "", role: "", location: "", status: "applied", applied_at: new Date().toISOString().slice(0, 10), source_url: "", notes: "" });
      setTouched(false);
      create.reset();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  const errors = {
    company: form.company.trim() ? null : "Company is required.",
    role: form.role.trim() ? null : "Role title is required.",
    url: !form.source_url || /^https?:\/\//.test(form.source_url) ? null : "Use a full link starting with https://",
  };
  const invalid = Boolean(errors.company || errors.role || errors.url);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (invalid) return;
    try {
      const app = await create.run({
        company: form.company.trim(),
        role: form.role.trim(),
        location: form.location.trim() || null,
        status: form.status,
        applied_at: form.applied_at ? new Date(form.applied_at).toISOString() : null,
        source_url: form.source_url.trim() || null,
        notes: form.notes.trim() || null,
      });
      toast.success("Application added", `${app.role} at ${app.company}`);
      onSaved(app);
      onClose();
    } catch {
      /* inline */
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Add application"
      description="Track a role you have applied to, or one you are considering."
      size="lg"
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={create.pending}>
            Cancel
          </Button>
          <Button variant="primary" type="submit" form="application-form" loading={create.pending}>
            Add to pipeline
          </Button>
        </>
      }
    >
      <form id="application-form" onSubmit={submit} noValidate className="grid gap-5 sm:grid-cols-2">
        <FormField label="Company" htmlFor="app-company" required error={touched ? errors.company : null}>
          <Input id="app-company" value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} data-autofocus />
        </FormField>
        <FormField label="Role" htmlFor="app-role" required error={touched ? errors.role : null}>
          <Input id="app-role" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} />
        </FormField>
        <FormField label="Location" htmlFor="app-location">
          <Input id="app-location" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
        </FormField>
        <FormField label="Status" htmlFor="app-status">
          <Select id="app-status" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value as ApplicationStatus })}>
            {APPLICATION_STATUS_ORDER.map((s) => (
              <option key={s} value={s}>
                {APPLICATION_STATUS[s].label}
              </option>
            ))}
          </Select>
        </FormField>
        <FormField label="Applied on" htmlFor="app-applied">
          <Input id="app-applied" type="date" value={form.applied_at} onChange={(e) => setForm({ ...form, applied_at: e.target.value })} />
        </FormField>
        <FormField label="Posting link" htmlFor="app-url" error={touched ? errors.url : null} hint="Optional. Must start with https://">
          <Input id="app-url" type="url" value={form.source_url} onChange={(e) => setForm({ ...form, source_url: e.target.value })} aria-invalid={touched && errors.url ? true : undefined} />
        </FormField>
        <FormField label="Notes" htmlFor="app-notes" className="sm:col-span-2">
          <Textarea id="app-notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} rows={3} />
        </FormField>
        {create.error ? (
          <p role="alert" className="rounded-lg border border-danger/25 bg-danger-soft px-3 py-2 text-xs text-danger sm:col-span-2">
            {create.error instanceof ApiError ? create.error.message : "Could not add this application."}
          </p>
        ) : null}
      </form>
    </Modal>
  );
}

/* ---------------- Applications list / board ---------------- */

export function ApplicationsPage() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const toast = useToast();
  const [view, setView] = useState<ViewMode>("board");
  const [addOpen, setAddOpen] = useState(false);
  const q = params.get("q") ?? "";
  const status = (params.get("status") ?? "") as ApplicationStatus | "";
  const sort = params.get("sort") ?? "updated";
  const debouncedQ = useDebouncedValue(q, 300);
  const [page, setPage] = useState(1);
  const pageSize = 25;

  useEffect(() => {
    if (params.get("action") === "new") {
      setAddOpen(true);
      const next = new URLSearchParams(params);
      next.delete("action");
      setParams(next, { replace: true });
    }
  }, [params, setParams]);

  const setParam = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true });
  };

  const query = useEndpointQuery(ENDPOINTS.applications, (s) => api.applications({ q: debouncedQ || undefined, status: status || undefined, page_size: 100 }, s), [debouncedQ, status]);
  const all: Application[] = sortApplications(listOf<Application>(query.data as Application[] | { items: Application[] } | undefined), sort);
  const [moving, setMoving] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState<ApplicationStatus | null>(null);

  const changeStatus = async (app: Application, next: ApplicationStatus) => {
    if (app.status === next) return;
    setMoving(app.id);
    try {
      const updated = await api.updateApplication(app.id, { status: next });
      query.setData((prev) => {
        const list = listOf<Application>(prev as Application[] | { items: Application[] } | undefined).map((a) => (a.id === app.id ? { ...a, ...updated, status: next } : a));
        return { items: list, total: list.length, page: 1, page_size: list.length } as Paginated<Application>;
      });
      toast.success(`Moved to ${APPLICATION_STATUS[next].label}`, `${app.role} · ${app.company}`);
    } catch (err) {
      toast.error("Status not updated", err instanceof Error ? err.message : undefined);
    } finally {
      setMoving(null);
    }
  };

  const onDrop = (e: DragEvent, target: ApplicationStatus) => {
    e.preventDefault();
    setDragOver(null);
    const id = e.dataTransfer.getData("text/application-id");
    const app = all.find((a) => a.id === id);
    if (app) void changeStatus(app, target);
  };

  const filtered = all;
  const pageItems = filtered.slice((page - 1) * pageSize, page * pageSize);
  const activeFilters = [q, status].filter(Boolean).length;

  const columns: Column<Application>[] = [
    { id: "role", header: "Role", cell: (a) => (
      <div className="min-w-0">
        <p className="truncate font-medium text-ink">{a.role}</p>
        <p className="truncate text-xs text-mist">{a.company}</p>
      </div>
    ) },
    { id: "status", header: "Status", sortKey: "status", cell: (a) => <StatusBadge tone={APPLICATION_STATUS[a.status].tone}>{APPLICATION_STATUS[a.status].label}</StatusBadge> },
    { id: "applied", header: "Applied", priority: "low", cell: (a) => <span className="text-xs text-mist tabular">{formatDate(a.applied_at)}</span> },
    { id: "followup", header: "Follow-up", priority: "low", cell: (a) => (a.next_follow_up_at ? <span className="text-xs text-warning tabular">{formatDate(a.next_follow_up_at)}</span> : <span className="text-xs text-mist">—</span>) },
    { id: "updated", header: "Updated", cell: (a) => <span className="text-xs text-mist">{relativeTime(a.updated_at)}</span>, align: "right" },
  ];

  return (
    <PageContainer wide>
      <PageHeader
        title="Applications"
        description="Every role you are pursuing, from first save to offer. Move cards between stages, keep notes and never miss a follow-up."
        actions={
          <>
            <div role="group" aria-label="View" className="inline-flex rounded-lg border border-line bg-paper p-0.5">
              {(["board", "list"] as ViewMode[]).map((v) => (
                <button
                  key={v}
                  type="button"
                  aria-pressed={view === v}
                  onClick={() => setView(v)}
                  className={cn("inline-flex h-8 items-center gap-1.5 rounded-md px-3 text-xs font-medium transition-colors", view === v ? "bg-stone text-ink" : "text-mist hover:text-ink")}
                >
                  {v === "board" ? <Kanban className="h-3.5 w-3.5" aria-hidden="true" /> : <List className="h-3.5 w-3.5" aria-hidden="true" />}
                  {v === "board" ? "Board" : "List"}
                </button>
              ))}
            </div>
            <Button variant="primary" icon={<Plus className="h-4 w-4" aria-hidden="true" />} onClick={() => setAddOpen(true)} disabled={query.status === "unsupported"}>
              Add application
            </Button>
          </>
        }
      />

      <div className="mb-6">
        <FilterBar activeCount={activeFilters} onReset={() => setParams(new URLSearchParams(), { replace: true })}>
          <SearchInput value={q} onChange={(v) => setParam("q", v)} placeholder="Search company or role" label="Search applications" className="md:w-72" />
          <FilterSelect label="Filter by status" value={status} onChange={(v) => setParam("status", v)} options={STATUS_OPTIONS} />
          <FilterSelect label="Sort applications" value={sort} onChange={(v) => setParam("sort", v === "updated" ? "" : v)} options={SORT_OPTIONS} />
        </FilterBar>
      </div>

      <QueryBody
        query={query}
        spec={ENDPOINTS.applications}
        feature="Applications"
        skeleton={view === "board" ? "cards" : "table"}
        isEmpty={(d) => listOf<Application>(d as Application[] | { items: Application[] }).length === 0 && !activeFilters}
        empty={
          <Card>
            <EmptyState
              icon={<Kanban className="h-5 w-5" aria-hidden="true" />}
              title="Your pipeline is empty"
              description="Add a role you have applied to, or save one from Job Discovery to start tracking it here."
              action={
                <div className="flex flex-wrap justify-center gap-2">
                  <Button variant="primary" size="sm" onClick={() => setAddOpen(true)}>Add application</Button>
                  <Button size="sm" variant="secondary" onClick={() => navigate("/jobs")}>Discover jobs</Button>
                </div>
              }
            />
          </Card>
        }
      >
        {() => {
          if (filtered.length === 0) {
            return (
              <Card>
                <EmptyState compact title="No applications match these filters" description="Adjust the search or status filter." action={<Button size="sm" onClick={() => setParams(new URLSearchParams(), { replace: true })}>Clear filters</Button>} />
              </Card>
            );
          }
          if (view === "list") {
            return (
              <>
                <DataTable
                  caption="Applications"
                  columns={columns}
                  rows={pageItems}
                  rowKey={(a) => a.id}
                  onRowClick={(a) => navigate(`/applications/${encodeURIComponent(a.id)}`)}
                />
                <Pagination page={page} pageSize={pageSize} total={filtered.length} onPageChange={setPage} />
              </>
            );
          }
          return (
            <div className="-mx-4 overflow-x-auto px-4 pb-2 sm:mx-0 sm:px-0">
              <div className="flex min-w-max gap-4">
                {APPLICATION_STATUS_ORDER.map((s) => {
                  const column = filtered.filter((a) => a.status === s);
                  return (
                    <section
                      key={s}
                      aria-label={`${APPLICATION_STATUS[s].label} column, ${column.length} applications`}
                      onDragOver={(e) => {
                        e.preventDefault();
                        setDragOver(s);
                      }}
                      onDragLeave={() => setDragOver((cur) => (cur === s ? null : cur))}
                      onDrop={(e) => onDrop(e, s)}
                      className={cn("flex w-[272px] shrink-0 flex-col rounded-xl border border-line bg-ivory/60 p-3 transition-colors", dragOver === s && "border-sage bg-sage-wash/50")}
                    >
                      <header className="mb-3 flex items-center justify-between px-1">
                        <h2 className="flex items-center gap-2 text-xs font-medium text-charcoal">
                          {APPLICATION_STATUS[s].label}
                        </h2>
                        <span className="rounded-full bg-paper px-2 py-0.5 text-[11px] text-mist tabular">{column.length}</span>
                      </header>
                      <ul className="flex flex-1 flex-col gap-2.5">
                        {column.map((app) => (
                          <li
                            key={app.id}
                            draggable
                            onDragStart={(e) => {
                              e.dataTransfer.setData("text/application-id", app.id);
                              e.dataTransfer.effectAllowed = "move";
                            }}
                            className={cn("cursor-grab active:cursor-grabbing", moving === app.id && "opacity-60")}
                          >
                            <ApplicationCard
                              application={app}
                              footer={
                                <label className="relative z-10">
                                  <span className="sr-only">Change status for {app.role}</span>
                                  <Select
                                    value={app.status}
                                    disabled={moving === app.id}
                                    onChange={(e) => changeStatus(app, e.target.value as ApplicationStatus)}
                                    className="h-7 w-[118px] py-0 text-[11px]"
                                  >
                                    {APPLICATION_STATUS_ORDER.map((opt) => (
                                      <option key={opt} value={opt}>
                                        {APPLICATION_STATUS[opt].label}
                                      </option>
                                    ))}
                                  </Select>
                                </label>
                              }
                            />
                          </li>
                        ))}
                        {column.length === 0 ? <li className="rounded-lg border border-dashed border-line px-3 py-6 text-center text-[11px] text-mist">Drop applications here</li> : null}
                      </ul>
                    </section>
                  );
                })}
              </div>
            </div>
          );
        }}
      </QueryBody>
      <p className="mt-4 text-xs text-mist">Tip: drag a card to another column, or use the status menu on each card. Both update the same record.</p>
      <ApplicationFormDialog
        open={addOpen}
        onClose={() => setAddOpen(false)}
        onSaved={(app) => {
          query.setData((prev) => {
            const list = listOf<Application>(prev as Application[] | { items: Application[] } | undefined);
            return { items: [app, ...list], total: list.length + 1, page: 1, page_size: list.length + 1 } as Paginated<Application>;
          });
        }}
      />
    </PageContainer>
  );
}

/* ---------------- Application detail ---------------- */

const DETAIL_TABS: TabItem[] = [
  { id: "overview", label: "Overview" },
  { id: "notes", label: "Notes" },
  { id: "followups", label: "Follow-ups" },
  { id: "interviews", label: "Interviews" },
  { id: "timeline", label: "Timeline" },
];

export function ApplicationDetailPage() {
  const { applicationId = "" } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const [tab, setTab] = useState("overview");
  const app = useEndpointQuery(ENDPOINTS.application, (s) => api.application(applicationId, s), [applicationId]);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const remove = useAction(() => api.deleteApplication(applicationId));
  const update = useAction((body: Partial<Application>) => api.updateApplication(applicationId, body));

  if (app.status === "unsupported") {
    return (
      <PageContainer>
        <Breadcrumbs items={[{ label: "Applications", to: "/applications" }, { label: "Application" }]} className="mb-5" />
        <Card><UnavailableState feature="Application details" spec={ENDPOINTS.application} /></Card>
      </PageContainer>
    );
  }

  const data = app.data;

  const changeStatus = async (next: ApplicationStatus) => {
    try {
      const updated = await update.run({ status: next });
      app.setData((prev) => (prev ? { ...prev, ...updated, status: next } : prev));
      toast.success(`Status set to ${APPLICATION_STATUS[next].label}`);
    } catch (err) {
      toast.error("Status not updated", err instanceof Error ? err.message : undefined);
    }
  };

  const doDelete = async () => {
    try {
      await remove.run();
      toast.success("Application removed");
      navigate("/applications", { replace: true });
    } catch (err) {
      toast.error("Could not delete application", err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <PageContainer wide>
      <Breadcrumbs items={[{ label: "Applications", to: "/applications" }, { label: data ? `${data.role} · ${data.company}` : "Application" }]} className="mb-5" />
      <QueryBody query={app} spec={ENDPOINTS.application} feature="Application" skeleton="detail" isEmpty={() => !data}>
        {(a) => (
          <>
            <div className="mb-6 flex flex-col gap-5 border-b border-line pb-6 lg:flex-row lg:items-end lg:justify-between">
              <div className="min-w-0">
                <p className="flex items-center gap-1.5 text-xs text-mist"><Building2 className="h-3.5 w-3.5" aria-hidden="true" />{a.company}</p>
                <h1 className="mt-1.5 font-serif text-2xl leading-tight text-ink sm:text-[28px]">{a.role}</h1>
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <StatusBadge tone={APPLICATION_STATUS[a.status].tone}>{APPLICATION_STATUS[a.status].label}</StatusBadge>
                  {a.location ? <Chip>{a.location}</Chip> : null}
                  {a.applied_at ? <span className="text-xs text-mist">Applied {formatDate(a.applied_at)}</span> : null}
                </div>
              </div>
              <div className="flex flex-wrap items-end gap-2">
                <FormField label="Stage" htmlFor="detail-status" className="min-w-44">
                  <Select id="detail-status" value={a.status} onChange={(e) => changeStatus(e.target.value as ApplicationStatus)} disabled={update.pending}>
                    {APPLICATION_STATUS_ORDER.map((s) => (
                      <option key={s} value={s}>
                        {APPLICATION_STATUS[s].label}
                      </option>
                    ))}
                  </Select>
                </FormField>
                {a.source_url ? (
                  <a href={a.source_url} target="_blank" rel="noopener noreferrer" className="inline-flex h-10 items-center gap-2 rounded-lg border border-line bg-paper px-3.5 text-sm text-ink hover:bg-stone-soft">
                    Posting <ExternalLink className="h-3.5 w-3.5 text-mist" aria-hidden="true" /><span className="sr-only">(opens in a new tab)</span>
                  </a>
                ) : null}
                <Button variant="danger" className="h-10" icon={<Trash2 className="h-3.5 w-3.5" aria-hidden="true" />} onClick={() => setConfirmDelete(true)}>
                  Remove
                </Button>
              </div>
            </div>

            <Tabs items={DETAIL_TABS} value={tab} onChange={setTab} label="Application sections" className="mb-6" />
            <div role="tabpanel" aria-label={DETAIL_TABS.find((t) => t.id === tab)?.label}>
              {tab === "overview" ? <OverviewTab app={a} onSaved={(next) => app.setData((prev) => (prev ? { ...prev, ...next } : prev))} /> : null}
              {tab === "notes" ? <NotesTab applicationId={a.id} /> : null}
              {tab === "followups" ? <FollowUpTab app={a} onSaved={(next) => app.setData((prev) => (prev ? { ...prev, ...next } : prev))} /> : null}
              {tab === "interviews" ? <InterviewsTab applicationId={a.id} company={a.company} role={a.role} /> : null}
              {tab === "timeline" ? <TimelineTab applicationId={a.id} /> : null}
            </div>
          </>
        )}
      </QueryBody>
      <ConfirmationDialog
        open={confirmDelete}
        tone="danger"
        title="Remove this application?"
        description="The application, its notes and its timeline will be removed from your pipeline. Scheduled interviews may need to be cancelled separately."
        confirmLabel="Remove application"
        pending={remove.pending}
        onCancel={() => setConfirmDelete(false)}
        onConfirm={doDelete}
      />
    </PageContainer>
  );
}

function OverviewTab({ app, onSaved }: { app: Application; onSaved: (next: Partial<Application>) => void }) {
  const toast = useToast();
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({
    company_website: app.company_website ?? "",
    company_industry: app.company_industry ?? "",
    contact_name: app.contact_name ?? "",
    contact_email: app.contact_email ?? "",
    salary_note: app.salary_note ?? "",
    location: app.location ?? "",
  });
  const save = useAction((body: Partial<Application>) => api.updateApplication(app.id, body));
  useEffect(() => {
    setForm({
      company_website: app.company_website ?? "",
      company_industry: app.company_industry ?? "",
      contact_name: app.contact_name ?? "",
      contact_email: app.contact_email ?? "",
      salary_note: app.salary_note ?? "",
      location: app.location ?? "",
    });
  }, [app]);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (form.company_website && !/^https?:\/\//.test(form.company_website)) {
      toast.error("Check the company website", "Use a full link starting with https://");
      return;
    }
    try {
      const body = { ...form, company_website: form.company_website || null, contact_email: form.contact_email || null, contact_name: form.contact_name || null, company_industry: form.company_industry || null, salary_note: form.salary_note || null, location: form.location || null };
      const updated = await save.run(body as Partial<Application>);
      onSaved({ ...body, ...updated } as Partial<Application>);
      toast.success("Company details saved");
      setEditing(false);
    } catch (err) {
      toast.error("Could not save details", err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <Card className="lg:col-span-2">
        <CardHeader
          title="Company & role"
          description="Details used across the pipeline and in tailored materials"
          action={
            editing ? null : (
              <Button size="sm" variant="ghost" icon={<Pencil className="h-3.5 w-3.5" aria-hidden="true" />} onClick={() => setEditing(true)}>
                Edit
              </Button>
            )
          }
        />
        {editing ? (
          <form onSubmit={onSubmit} className="grid gap-5 sm:grid-cols-2">
            <FormField label="Company website" htmlFor="ov-web"><Input id="ov-web" type="url" value={form.company_website} onChange={(e) => setForm({ ...form, company_website: e.target.value })} placeholder="https://" /></FormField>
            <FormField label="Industry" htmlFor="ov-ind"><Input id="ov-ind" value={form.company_industry} onChange={(e) => setForm({ ...form, company_industry: e.target.value })} /></FormField>
            <FormField label="Location" htmlFor="ov-loc"><Input id="ov-loc" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></FormField>
            <FormField label="Compensation note" htmlFor="ov-sal"><Input id="ov-sal" value={form.salary_note} onChange={(e) => setForm({ ...form, salary_note: e.target.value })} /></FormField>
            <FormField label="Recruiter or contact" htmlFor="ov-cn"><Input id="ov-cn" value={form.contact_name} onChange={(e) => setForm({ ...form, contact_name: e.target.value })} /></FormField>
            <FormField label="Contact email" htmlFor="ov-ce"><Input id="ov-ce" type="email" value={form.contact_email} onChange={(e) => setForm({ ...form, contact_email: e.target.value })} /></FormField>
            <div className="flex justify-end gap-2 sm:col-span-2">
              <Button variant="secondary" onClick={() => setEditing(false)} disabled={save.pending}>Cancel</Button>
              <Button type="submit" variant="primary" loading={save.pending}>Save details</Button>
            </div>
          </form>
        ) : (
          <dl className="grid gap-5 sm:grid-cols-2">
            {[
              { label: "Company website", value: app.company_website ? <a className="inline-flex items-center gap-1 text-ink underline-offset-4 hover:underline" href={app.company_website} target="_blank" rel="noopener noreferrer"><Globe className="h-3.5 w-3.5" aria-hidden="true" />{app.company_website}<span className="sr-only">(opens in a new tab)</span></a> : null },
              { label: "Industry", value: app.company_industry },
              { label: "Location", value: app.location },
              { label: "Compensation", value: app.salary_note },
              { label: "Recruiter or contact", value: app.contact_name },
              { label: "Contact email", value: app.contact_email ? <a className="inline-flex items-center gap-1 underline-offset-4 hover:underline" href={`mailto:${app.contact_email}`}><Mail className="h-3.5 w-3.5" aria-hidden="true" />{app.contact_email}</a> : null },
            ].map((row) => (
              <div key={row.label}>
                <dt className="text-xs text-mist">{row.label}</dt>
                <dd className="mt-1 text-sm text-ink">{row.value ?? <span className="text-mist">Not recorded</span>}</dd>
              </div>
            ))}
          </dl>
        )}
      </Card>
      <Card>
        <CardHeader title="Dates" />
        <dl className="space-y-4 text-sm">
          <div className="flex justify-between gap-4"><dt className="text-mist">Applied</dt><dd className="text-ink tabular">{formatDate(app.applied_at)}</dd></div>
          <div className="flex justify-between gap-4"><dt className="text-mist">Last updated</dt><dd className="text-ink">{relativeTime(app.updated_at)}</dd></div>
          <div className="flex justify-between gap-4"><dt className="text-mist">Next follow-up</dt><dd className="text-ink tabular">{formatDate(app.next_follow_up_at)}</dd></div>
          {app.match_score != null ? (
            <div className="flex items-center justify-between gap-4 pt-2">
              <dt className="text-mist">Match</dt>
              <dd><ScoreRing score={app.match_score} size={40} /></dd>
            </div>
          ) : null}
        </dl>
      </Card>
    </div>
  );
}

function NotesTab({ applicationId }: { applicationId: string }) {
  const notes = useEndpointQuery(ENDPOINTS.applicationNotes, (s) => api.applicationNotes(applicationId, s), [applicationId]);
  const [body, setBody] = useState("");
  const toast = useToast();
  const add = useAction((text: string) => api.addApplicationNote(applicationId, text));

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!body.trim()) return;
    try {
      const note = await add.run(body.trim());
      notes.setData((prev) => [note, ...((prev as ApplicationNote[] | undefined) ?? [])]);
      setBody("");
      toast.success("Note added");
    } catch (err) {
      toast.error("Could not add note", err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <Card className="lg:col-span-1">
        <CardHeader title="Add a note" description="Interview impressions, questions to ask, follow-up ideas" />
        <form onSubmit={submit} className="space-y-3">
          <FormField label="Note" htmlFor="note-body" required error={null}>
            <Textarea id="note-body" value={body} onChange={(e) => setBody(e.target.value)} rows={5} maxLength={4000} placeholder="Write a note…" />
          </FormField>
          <Button type="submit" variant="primary" size="sm" loading={add.pending} disabled={!body.trim()} icon={<MessageSquarePlus className="h-3.5 w-3.5" aria-hidden="true" />}>
            Save note
          </Button>
        </form>
      </Card>
      <Card className="lg:col-span-2">
        <CardHeader title="Notes" />
        <QueryBody query={notes} spec={ENDPOINTS.applicationNotes} feature="Notes" skeleton="lines" isEmpty={(n) => (n as ApplicationNote[]).length === 0} empty={<EmptyState compact title="No notes yet" description="Notes you add here stay with this application." />}>
          {(list) => (
            <ul className="space-y-4">
              {(list as ApplicationNote[]).map((n) => (
                <li key={n.id} className="rounded-lg bg-ivory p-4">
                  <p className="whitespace-pre-line text-sm leading-relaxed text-charcoal">{n.body}</p>
                  <p className="mt-2 text-[11px] text-mist">{formatDateTime(n.created_at)}</p>
                </li>
              ))}
            </ul>
          )}
        </QueryBody>
      </Card>
    </div>
  );
}

function FollowUpTab({ app, onSaved }: { app: Application; onSaved: (next: Partial<Application>) => void }) {
  const toast = useToast();
  const [date, setDate] = useState(app.next_follow_up_at ? app.next_follow_up_at.slice(0, 10) : "");
  const save = useAction((next: string | null) => api.updateApplication(app.id, { next_follow_up_at: next }));
  const overdue = app.next_follow_up_at ? new Date(app.next_follow_up_at).getTime() < Date.now() : false;

  const apply = async (value: string | null) => {
    try {
      await save.run(value);
      onSaved({ next_follow_up_at: value });
      toast.success(value ? "Follow-up scheduled" : "Follow-up cleared");
    } catch (err) {
      toast.error("Could not update follow-up", err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader title="Next follow-up" description="Choose a date to remind yourself to follow up." />
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end">
          <FormField label="Follow-up date" htmlFor="followup-date" className="sm:max-w-xs">
            <Input id="followup-date" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          </FormField>
          <div className="flex gap-2">
            <Button variant="primary" disabled={!date} loading={save.pending} onClick={() => apply(new Date(date).toISOString())} icon={<Clock className="h-3.5 w-3.5" aria-hidden="true" />}>
              Schedule
            </Button>
            {app.next_follow_up_at ? (
              <Button variant="secondary" disabled={save.pending} onClick={() => { setDate(""); void apply(null); }}>
                Clear
              </Button>
            ) : null}
          </div>
        </div>
        {app.next_follow_up_at ? (
          <p className={cn("mt-5 text-sm", overdue ? "text-danger" : "text-charcoal")}>
            {overdue ? "Overdue since" : "Scheduled for"} {formatDate(app.next_follow_up_at)}
          </p>
        ) : (
          <p className="mt-5 text-sm text-mist">No follow-up is scheduled.</p>
        )}
      </Card>
      <Card>
        <CardHeader title="Follow-up guidance" description="Good practice for most roles" />
        <ul className="space-y-3 text-sm text-charcoal">
          <li>Wait about a week after applying before a polite check-in.</li>
          <li>After an interview, send a short thank-you note within 24 hours.</li>
          <li>Record each contact as a note so the next follow-up has context.</li>
        </ul>
      </Card>
    </div>
  );
}

function InterviewsTab({ applicationId, company, role }: { applicationId: string; company: string; role: string }) {
  const interviews = useEndpointQuery(ENDPOINTS.interviews, (s) => api.interviews({ application_id: applicationId }, s), [applicationId]);
  const [open, setOpen] = useState(false);
  const toast = useToast();
  const [pendingId, setPendingId] = useState<string | null>(null);
  const cancelInterview = async (i: Interview) => {
    setPendingId(i.id);
    try {
      const updated = await api.updateInterview(i.id, { status: "cancelled" });
      interviews.setData((prev) => asList(prev as Interview[] | { items: Interview[] } | undefined).map((x) => (x.id === i.id ? { ...x, ...updated, status: "cancelled" } : x)) as unknown as typeof prev);
      toast.success("Interview cancelled");
    } catch (err) {
      toast.error("Could not cancel interview", err instanceof Error ? err.message : undefined);
    } finally {
      setPendingId(null);
    }
  };
  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button variant="primary" size="sm" icon={<CalendarClock className="h-3.5 w-3.5" aria-hidden="true" />} onClick={() => setOpen(true)} disabled={interviews.status === "unsupported"}>
          Schedule interview
        </Button>
      </div>
      <QueryBody query={interviews} spec={ENDPOINTS.interviews} feature="Interviews" skeleton="cards" isEmpty={(d) => asList(d as Interview[] | { items: Interview[] }).length === 0} empty={<Card><EmptyState compact icon={<CalendarClock className="h-4 w-4" aria-hidden="true" />} title="No interviews scheduled" description="Schedule an interview to add it to your calendar and interview preparation." /></Card>}>
        {(d) => (
          <div className="space-y-3">
            {asList(d as Interview[] | { items: Interview[] }).map((i) => (
              <InterviewCard
                key={i.id}
                interview={i}
                actions={i.status === "scheduled" ? <Button size="sm" variant="secondary" loading={pendingId === i.id} onClick={() => cancelInterview(i)}>Cancel</Button> : undefined}
              />
            ))}
          </div>
        )}
      </QueryBody>
      <ScheduleInterviewDialog open={open} onClose={() => setOpen(false)} applicationId={applicationId} company={company} role={role} onCreated={(i) => interviews.setData((prev) => [i, ...asList(prev as Interview[] | { items: Interview[] } | undefined)] as unknown as typeof prev)} />
    </div>
  );
}

export function ScheduleInterviewDialog({ open, onClose, applicationId, company, role, onCreated }: { open: boolean; onClose: () => void; applicationId?: string; company?: string; role?: string; onCreated: (i: Interview) => void }) {
  const toast = useToast();
  const [form, setForm] = useState({ interview_type: "video" as InterviewType, when: "", duration: "45", location: "", notes: "" });
  const [touched, setTouched] = useState(false);
  const create = useAction((body: Parameters<typeof api.createInterview>[0]) => api.createInterview(body));
  useEffect(() => {
    if (open) {
      setForm({ interview_type: "video", when: "", duration: "45", location: "", notes: "" });
      setTouched(false);
      create.reset();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);
  const invalid = !form.when;
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (invalid) return;
    try {
      const i = await create.run({
        application_id: applicationId ?? null,
        interview_type: form.interview_type,
        scheduled_at: toIso(form.when),
        duration_minutes: Number(form.duration) || undefined,
        location: form.location.trim() || undefined,
        notes: form.notes.trim() || undefined,
      });
      toast.success("Interview scheduled", company ? `${company}${role ? ` · ${role}` : ""}` : undefined);
      onCreated({ ...i, company: i.company ?? company ?? null, role: i.role ?? role ?? null });
      onClose();
    } catch {
      /* inline */
    }
  };
  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Schedule interview"
      description={company ? `${company}${role ? ` · ${role}` : ""}` : "Add an interview to your calendar."}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={create.pending}>Cancel</Button>
          <Button variant="primary" type="submit" form="schedule-interview-form" loading={create.pending}>Schedule</Button>
        </>
      }
    >
      <form id="schedule-interview-form" onSubmit={submit} noValidate className="grid gap-5 sm:grid-cols-2">
        <FormField label="Format" htmlFor="si-type">
          <Select id="si-type" value={form.interview_type} onChange={(e) => setForm({ ...form, interview_type: e.target.value as InterviewType })}>
            {(Object.keys(INTERVIEW_TYPE_LABEL) as InterviewType[]).map((t) => (
              <option key={t} value={t}>{INTERVIEW_TYPE_LABEL[t]}</option>
            ))}
          </Select>
        </FormField>
        <FormField label="Date and time" htmlFor="si-when" required error={touched && invalid ? "Choose a date and time." : null}>
          <Input id="si-when" type="datetime-local" value={form.when} onChange={(e) => setForm({ ...form, when: e.target.value })} aria-invalid={touched && invalid ? true : undefined} />
        </FormField>
        <FormField label="Duration (minutes)" htmlFor="si-duration">
          <Input id="si-duration" type="number" min={5} max={480} value={form.duration} onChange={(e) => setForm({ ...form, duration: e.target.value })} />
        </FormField>
        <FormField label="Location or link" htmlFor="si-loc">
          <Input id="si-loc" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="Video link, office address…" />
        </FormField>
        <FormField label="Notes" htmlFor="si-notes" className="sm:col-span-2">
          <Textarea id="si-notes" rows={3} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
        </FormField>
        {create.error ? <p role="alert" className="text-xs text-danger sm:col-span-2">{create.error instanceof ApiError ? create.error.message : "Could not schedule this interview."}</p> : null}
      </form>
    </Modal>
  );
}

function TimelineTab({ applicationId }: { applicationId: string }) {
  const timeline = useEndpointQuery(ENDPOINTS.applicationTimeline, (s) => api.applicationTimeline(applicationId, s), [applicationId]);
  return (
    <Card>
      <CardHeader title="Application timeline" description="Status changes, notes, interviews and follow-ups in order" />
      <QueryBody query={timeline} spec={ENDPOINTS.applicationTimeline} feature="Timeline" skeleton="lines" isEmpty={(t) => (t as TimelineEvent[]).length === 0} empty={<EmptyState compact title="No events yet" description="Changes to this application will appear here." />}>
        {(events) => (
          <Timeline
            items={(events as TimelineEvent[]).map((ev) => ({ id: ev.id, title: ev.title, detail: ev.detail, time: formatDateTime(ev.created_at) }))}
          />
        )}
      </QueryBody>
    </Card>
  );
}

