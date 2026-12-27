import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Bookmark, BriefcaseBusiness, Check, CircleAlert, ExternalLink, Compass, Sparkles, Wand2 } from "lucide-react";
import { PageContainer, PageHeader, BackLink, Breadcrumbs } from "../../components/layout/AppShell";
import { JobCard } from "../../components/domain/Cards";
import { Button, Card, CardHeader, EmptyState, FormField, Input, Select, ScoreRing, Chip, Switch, UnavailableState, LoadingSkeleton, ErrorState, StatusBadge } from "../../components/ui/Primitives";
import { Modal } from "../../components/ui/Overlays";
import { SearchInput, FilterBar, FilterSelect, Pagination, ProgressBar } from "../../components/ui/DataDisplay";
import { QueryBody } from "../../components/ui/QueryBody";
import { useEndpointQuery, useAction, useDebouncedValue } from "../../hooks/useAsync";
import { useToast } from "../../contexts/ToastContext";
import { useEndpointSupport } from "../../contexts/ApiStatusContext";
import { api, ENDPOINTS } from "../../services/api/endpoints";
import { ApiError } from "../../services/api/client";
import type { Job, JobSearchParams, Paginated, WorkMode, JobType, SavedSearch } from "../../types/api";
import { JOB_TYPE_LABEL, WORK_MODE_LABEL, formatSalaryRange, formatDate, relativeTime } from "../../utils/format";

const SALARY_OPTIONS = [
  { value: "", label: "Any salary" },
  { value: "50000", label: "From 50k" },
  { value: "80000", label: "From 80k" },
  { value: "100000", label: "From 100k" },
  { value: "150000", label: "From 150k" },
];

const SORT_OPTIONS = [
  { value: "relevance", label: "Most relevant" },
  { value: "match", label: "Best match" },
  { value: "date", label: "Newest" },
  { value: "salary", label: "Highest salary" },
];

const MODE_OPTIONS = [{ value: "", label: "Any work mode" }, ...(Object.keys(WORK_MODE_LABEL) as WorkMode[]).map((v) => ({ value: v, label: WORK_MODE_LABEL[v] }))];
const TYPE_OPTIONS = [{ value: "", label: "Any job type" }, ...(Object.keys(JOB_TYPE_LABEL) as JobType[]).map((v) => ({ value: v, label: JOB_TYPE_LABEL[v] }))];

function toPaginated(data: Paginated<Job> | Job[] | undefined): Paginated<Job> {
  if (!data) return { items: [], total: 0, page: 1, page_size: 20 };
  if (Array.isArray(data)) return { items: data, total: data.length, page: 1, page_size: data.length };
  return data;
}

/* ---------------- Save search dialog (shared with Job Sources) ---------------- */

export function SaveSearchDialog({ open, onClose, initial, onSaved }: { open: boolean; onClose: () => void; initial: Omit<SavedSearch, "id" | "created_at" | "last_run_at" | "name" | "alerts_enabled" | "frequency">; onSaved?: () => void }) {
  const toast = useToast();
  const support = useEndpointSupport(ENDPOINTS.createSavedSearch);
  const [name, setName] = useState("");
  const [alerts, setAlerts] = useState(true);
  const [frequency, setFrequency] = useState<"daily" | "weekly" | "instant">("daily");
  const [touched, setTouched] = useState(false);
  const save = useAction((body: Omit<SavedSearch, "id" | "created_at" | "last_run_at">) => api.createSavedSearch(body));

  useEffect(() => {
    if (open) {
      setName("");
      setTouched(false);
      save.reset();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (!name.trim()) return;
    try {
      await save.run({ ...initial, name: name.trim(), alerts_enabled: alerts, frequency: alerts ? frequency : null });
      toast.success("Saved search created", alerts ? `Alerts will run ${frequency}.` : undefined);
      onSaved?.();
      onClose();
    } catch {
      /* shown inline */
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Save this search"
      description="Keep these filters and get notified when new matching roles appear."
      footer={
        support === "unsupported" ? (
          <Button variant="secondary" onClick={onClose}>
            Close
          </Button>
        ) : (
          <>
            <Button variant="secondary" onClick={onClose} disabled={save.pending}>
              Cancel
            </Button>
            <Button variant="primary" type="submit" form="save-search-form" loading={save.pending}>
              Save search
            </Button>
          </>
        )
      }
    >
      {support === "unsupported" ? (
        <UnavailableState feature="Saved searches" spec={ENDPOINTS.createSavedSearch} compact />
      ) : (
        <form id="save-search-form" onSubmit={submit} noValidate className="space-y-5">
          <FormField label="Name" htmlFor="ss-name" required error={touched && !name.trim() ? "Give this search a name." : null}>
            <Input id="ss-name" value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Product design · Remote" data-autofocus aria-invalid={touched && !name.trim() ? true : undefined} />
          </FormField>
          <div className="rounded-lg bg-ivory p-4 text-xs leading-relaxed text-charcoal">
            <p className="font-medium text-ink">Filters saved with this search</p>
            <p className="mt-1 text-mist">
              {[initial.query && `Keywords: ${initial.query}`, initial.location && `Location: ${initial.location}`, initial.work_mode && `Mode: ${WORK_MODE_LABEL[initial.work_mode]}`, initial.job_type && `Type: ${JOB_TYPE_LABEL[initial.job_type]}`].filter(Boolean).join(" · ") || "No filters — all roles"}
            </p>
          </div>
          <Switch checked={alerts} onChange={setAlerts} label="Send job alerts" description="New matches are delivered through your notification centre." />
          {alerts ? (
            <FormField label="Alert frequency" htmlFor="ss-frequency">
              <Select id="ss-frequency" value={frequency} onChange={(e) => setFrequency(e.target.value as typeof frequency)}>
                <option value="instant">As they appear</option>
                <option value="daily">Daily digest</option>
                <option value="weekly">Weekly digest</option>
              </Select>
            </FormField>
          ) : null}
          {save.error ? (
            <p role="alert" className="rounded-lg border border-danger/25 bg-danger-soft px-3 py-2 text-xs text-danger">
              {save.error instanceof ApiError ? save.error.message : "Could not save this search."}
            </p>
          ) : null}
        </form>
      )}
    </Modal>
  );
}

/* ---------------- Job Discovery ---------------- */

export function JobDiscoveryPage() {
  const [params, setParams] = useSearchParams();
  const toast = useToast();
  const navigate = useNavigate();
  const [saveSearchOpen, setSaveSearchOpen] = useState(false);

  const q = params.get("q") ?? "";
  const location = params.get("location") ?? "";
  const workMode = (params.get("mode") ?? "") as WorkMode | "";
  const jobType = (params.get("type") ?? "") as JobType | "";
  const salary = params.get("salary") ?? "";
  const sort = (params.get("sort") ?? "relevance") as JobSearchParams["sort"];
  const page = Math.max(1, Number(params.get("page") ?? 1) || 1);
  const pageSize = Number(params.get("size") ?? 12) || 12;

  const debouncedQ = useDebouncedValue(q, 350);
  const debouncedLocation = useDebouncedValue(location, 350);

  const activeFilters = [q, location, workMode, jobType, salary].filter(Boolean).length;

  const setParam = (key: string, value: string, resetPage = true) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (resetPage) next.delete("page");
    setParams(next, { replace: true });
  };

  const query = useEndpointQuery(
    ENDPOINTS.jobs,
    (signal) =>
      api.jobs(
        {
          q: debouncedQ || undefined,
          location: debouncedLocation || undefined,
          work_mode: workMode || undefined,
          job_type: jobType || undefined,
          salary_min: salary ? Number(salary) : undefined,
          sort,
          page,
          page_size: pageSize,
        },
        signal,
      ),
    [debouncedQ, debouncedLocation, workMode, jobType, salary, sort, page, pageSize],
  );

  const saveAction = useAction((job: Job) => (job.is_saved ? api.unsaveJob(job.id) : api.saveJob(job.id)));
  const [savingId, setSavingId] = useState<string | null>(null);

  const toggleSave = async (job: Job) => {
    setSavingId(job.id);
    const nextSaved = !job.is_saved;
    try {
      await saveAction.run(job);
      query.setData((prev) => (prev ? { ...prev, items: (Array.isArray(prev) ? prev : prev.items).map((j) => (j.id === job.id ? { ...j, is_saved: nextSaved } : j)) } as Paginated<Job> : prev));
      toast.success(nextSaved ? "Saved to your shortlist" : "Removed from saved jobs");
    } catch (err) {
      toast.error("Could not update saved jobs", err instanceof Error ? err.message : undefined);
    } finally {
      setSavingId(null);
    }
  };

  const data = query.status === "ready" ? toPaginated(query.data) : null;
  const sortState = sort ?? "relevance";

  return (
    <PageContainer wide>
      <PageHeader
        title="Job Discovery"
        description="Search across connected job sources. Match scores explain how your resume and profile align with each role."
        actions={
          <>
            <Button variant="secondary" icon={<Bookmark className="h-4 w-4" aria-hidden="true" />} onClick={() => navigate("/jobs/saved")}>
              Saved jobs
            </Button>
            <Button variant="secondary" icon={<Sparkles className="h-4 w-4" aria-hidden="true" />} onClick={() => setSaveSearchOpen(true)} disabled={!activeFilters}>
              Save this search
            </Button>
          </>
        }
      />

      <Card className="mb-6 p-4 sm:p-5">
        <div className="flex flex-col gap-3">
          <div className="grid gap-3 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
            <SearchInput value={q} onChange={(v) => setParam("q", v)} placeholder="Role, skill or company" label="Search jobs" />
            <Input aria-label="Location" value={location} onChange={(e) => setParam("location", e.target.value)} placeholder="City, region or country" />
          </div>
          <FilterBar activeCount={activeFilters} onReset={() => setParams(new URLSearchParams(), { replace: true })}>
            <FilterSelect label="Work mode" value={workMode} onChange={(v) => setParam("mode", v)} options={MODE_OPTIONS} />
            <FilterSelect label="Job type" value={jobType} onChange={(v) => setParam("type", v)} options={TYPE_OPTIONS} />
            <FilterSelect label="Salary" value={salary} onChange={(v) => setParam("salary", v)} options={SALARY_OPTIONS} />
            <div className="md:ml-auto">
              <FilterSelect label="Sort results" value={sortState} onChange={(v) => setParam("sort", v === "relevance" ? "" : v)} options={SORT_OPTIONS} />
            </div>
          </FilterBar>
        </div>
      </Card>

      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-mist" aria-live="polite">
          {data ? `${data.total} ${data.total === 1 ? "role" : "roles"} found` : query.status === "unsupported" ? "Job search is not exposed by this backend" : "Searching…"}
          {query.refreshing ? " · updating" : ""}
        </p>
      </div>

      <QueryBody
        query={query}
        spec={ENDPOINTS.jobs}
        feature="Job search"
        skeleton="cards"
        skeletonRows={6}
        isEmpty={(d) => toPaginated(d).items.length === 0}
        empty={
          <Card>
            <EmptyState
              icon={<Compass className="h-5 w-5" aria-hidden="true" />}
              title={activeFilters ? "No roles match these filters" : "No roles are available yet"}
              description={activeFilters ? "Try broader keywords, a different location, or remove a filter." : "Once your job sources sync, matching roles will appear here."}
              action={
                activeFilters ? (
                  <Button size="sm" onClick={() => setParams(new URLSearchParams(), { replace: true })}>
                    Clear filters
                  </Button>
                ) : (
                  <Link to="/sources" className="text-sm font-medium text-ink underline-offset-4 hover:underline">
                    Check job sources
                  </Link>
                )
              }
            />
          </Card>
        }
      >
        {(raw) => {
          const result = toPaginated(raw);
          return (
            <>
              <div className="grid gap-4 xl:grid-cols-2">
                {result.items.map((job) => (
                  <JobCard key={job.id} job={job} onToggleSave={toggleSave} saving={savingId === job.id} />
                ))}
              </div>
              <Pagination
                page={page}
                pageSize={pageSize}
                total={result.total}
                onPageChange={(p) => setParam("page", String(p), false)}
                onPageSizeChange={(s) => setParam("size", String(s))}
                pageSizes={[12, 24, 48]}
              />
            </>
          );
        }}
      </QueryBody>

      <SaveSearchDialog
        open={saveSearchOpen}
        onClose={() => setSaveSearchOpen(false)}
        initial={{ query: q || null, location: location || null, work_mode: (workMode || null) as WorkMode | null, job_type: (jobType || null) as JobType | null }}
      />
    </PageContainer>
  );
}

/* ---------------- Saved Jobs ---------------- */

export function SavedJobsPage() {
  const [params, setParams] = useSearchParams();
  const toast = useToast();
  const page = Math.max(1, Number(params.get("page") ?? 1) || 1);
  const pageSize = 12;
  const [filter, setFilter] = useState(params.get("q") ?? "");
  const debounced = useDebouncedValue(filter, 250);
  const query = useEndpointQuery(ENDPOINTS.savedJobs, (s) => api.savedJobs({ page, page_size: pageSize }, s), [page]);
  const [pendingId, setPendingId] = useState<string | null>(null);

  const items = useMemo(() => toPaginated(query.data).items, [query.data]);
  const visible = useMemo(() => {
    const term = debounced.trim().toLowerCase();
    if (!term) return items;
    return items.filter((j) => `${j.title} ${j.company} ${j.location ?? ""}`.toLowerCase().includes(term));
  }, [items, debounced]);

  const unsave = async (job: Job) => {
    setPendingId(job.id);
    try {
      await api.unsaveJob(job.id);
      query.setData((prev) => (prev ? ({ ...prev, items: toPaginated(prev).items.filter((j) => j.id !== job.id), total: Math.max(0, toPaginated(prev).total - 1) } as Paginated<Job>) : prev));
      toast.success("Removed from saved jobs", job.title);
    } catch (err) {
      toast.error("Could not remove job", err instanceof Error ? err.message : undefined);
    } finally {
      setPendingId(null);
    }
  };

  const total = toPaginated(query.data).total;

  return (
    <PageContainer wide>
      <PageHeader title="Saved Jobs" description="Your shortlist. Review match scores, compare requirements and move promising roles into your pipeline." actions={<Button variant="secondary" onClick={() => setParams({}, { replace: true })}>All filters reset</Button>} />
      <div className="mb-5 grid gap-3 md:grid-cols-[minmax(0,1fr)_auto] md:items-center">
        <SearchInput value={filter} onChange={setFilter} placeholder="Filter saved roles" label="Filter saved jobs" />
        <p className="text-xs text-mist tabular">{query.status === "ready" ? `${total} saved` : ""}</p>
      </div>
      <QueryBody
        query={query}
        spec={ENDPOINTS.savedJobs}
        feature="Saved jobs"
        skeleton="cards"
        isEmpty={(d) => toPaginated(d).items.length === 0}
        empty={
          <Card>
            <EmptyState icon={<Bookmark className="h-5 w-5" aria-hidden="true" />} title="No saved jobs yet" description="Save roles from Job Discovery to compare them here." action={<Link to="/jobs" className="text-sm font-medium text-ink underline-offset-4 hover:underline">Browse jobs</Link>} />
          </Card>
        }
      >
        {() =>
          visible.length === 0 ? (
            <Card>
              <EmptyState compact title="No saved roles match this filter" description="Clear the filter to see everything on this page." />
            </Card>
          ) : (
            <div className="grid gap-4 xl:grid-cols-2">
              {visible.map((job) => (
                <JobCard key={job.id} job={job} onToggleSave={unsave} saving={pendingId === job.id} />
              ))}
            </div>
          )
        }
      </QueryBody>
      {query.status === "ready" && total > pageSize ? (
        <Pagination page={page} pageSize={pageSize} total={total} onPageChange={(p) => setParams({ page: String(p) })} />
      ) : null}
    </PageContainer>
  );
}

/* ---------------- Job Detail ---------------- */

export function JobDetailPage() {
  const { jobId = "" } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const job = useEndpointQuery(ENDPOINTS.job, (s) => api.job(jobId, s), [jobId]);
  const match = useEndpointQuery(ENDPOINTS.jobMatch, (s) => api.jobMatch(jobId, s), [jobId]);
  const [localSaved, setLocalSaved] = useState<boolean | null>(null);
  const track = useAction(() => {
    const j = job.data as Job;
    return api.createApplication({
      company: j.company,
      role: j.title,
      job_id: j.id,
      location: j.location ?? null,
      source_url: j.source_url ?? null,
      status: "saved",
    });
  });
  const saveAction = useAction((saved: boolean) => (saved ? api.unsaveJob(jobId) : api.saveJob(jobId)));

  if (job.status === "unsupported") {
    return (
      <PageContainer>
        <BackLink to="/jobs" label="Job Discovery" />
        <Card>
          <UnavailableState feature="Job details" spec={ENDPOINTS.job} />
        </Card>
      </PageContainer>
    );
  }

  const data = job.data as Job | undefined;
  const isSaved = localSaved ?? Boolean(data?.is_saved);

  const onSave = async () => {
    const was = isSaved;
    try {
      await saveAction.run(was);
      setLocalSaved(!was);
      toast.success(was ? "Removed from saved jobs" : "Saved to your shortlist");
    } catch (err) {
      toast.error("Could not update this job", err instanceof Error ? err.message : undefined);
    }
  };

  const onTrack = async () => {
    try {
      const app = await track.run();
      toast.success("Added to your pipeline", "Review the application and set a follow-up.");
      navigate(`/applications/${encodeURIComponent(app.id)}`);
    } catch (err) {
      toast.error("Could not add to pipeline", err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <PageContainer wide>
      <Breadcrumbs items={[{ label: "Job Discovery", to: "/jobs" }, { label: data?.title ?? "Job details" }]} className="mb-5" />
      <QueryBody query={job} spec={ENDPOINTS.job} feature="Job details" skeleton="detail" isEmpty={() => !data}>
        {(j) => (
          <div className="grid gap-6 xl:grid-cols-3">
            <div className="space-y-6 xl:col-span-2">
              <Card padded={false}>
                <div className="p-6 sm:p-7">
                  <p className="text-xs text-mist">{j.company}</p>
                  <h1 className="mt-1.5 font-serif text-2xl leading-tight text-ink sm:text-[28px]">{j.title}</h1>
                  <div className="mt-4 flex flex-wrap gap-2">
                    {j.location ? <Chip>{j.location}</Chip> : null}
                    {j.work_mode ? <Chip>{WORK_MODE_LABEL[j.work_mode]}</Chip> : null}
                    {j.job_type ? <Chip>{JOB_TYPE_LABEL[j.job_type]}</Chip> : null}
                    <Chip>{formatSalaryRange(j.salary_min, j.salary_max, j.currency)}</Chip>
                  </div>
                  <div className="mt-6 flex flex-wrap gap-2">
                    <Button variant="primary" onClick={onTrack} loading={track.pending} icon={<BriefcaseBusiness className="h-4 w-4" aria-hidden="true" />}>
                      Add to pipeline
                    </Button>
                    <Button variant="secondary" onClick={onSave} loading={saveAction.pending} icon={isSaved ? <Check className="h-4 w-4 text-sage" aria-hidden="true" /> : <Bookmark className="h-4 w-4" aria-hidden="true" />}>
                      {isSaved ? "Saved" : "Save job"}
                    </Button>
                    {j.source_url ? (
                      <a href={j.source_url} target="_blank" rel="noopener noreferrer" className="inline-flex h-9 items-center gap-2 rounded-lg border border-line bg-paper px-3.5 text-sm font-medium text-ink hover:bg-stone-soft">
                        View original posting
                        <ExternalLink className="h-3.5 w-3.5 text-mist" aria-hidden="true" />
                        <span className="sr-only">(opens in a new tab)</span>
                      </a>
                    ) : null}
                  </div>
                  {track.error ? <p role="alert" className="mt-3 text-xs text-danger">{track.error instanceof Error ? track.error.message : "Could not add to pipeline."}</p> : null}
                </div>
              </Card>
              <Card>
                <CardHeader title="About this role" description={j.posted_at ? `Posted ${formatDate(j.posted_at)} (${relativeTime(j.posted_at)})` : undefined} />
                {j.description ? <div className="whitespace-pre-line text-sm leading-relaxed text-charcoal">{j.description}</div> : <p className="text-sm text-mist">The source did not provide a description for this role.</p>}
              </Card>
              {(j.skills?.length ?? 0) > 0 ? (
                <Card>
                  <CardHeader title="Requirements mentioned" description="Skills named in the posting" />
                  <div className="flex flex-wrap gap-2">
                    {j.skills!.map((s) => (
                      <Chip key={s} className="py-1">{s}</Chip>
                    ))}
                  </div>
                </Card>
              ) : null}
            </div>

            <div className="space-y-6">
              <Card>
                <CardHeader title="Match analysis" description="How your profile and resume align with this role" />
                <MatchPanel status={match.status} data={match.data} error={match.error} onRetry={match.refetch} />
              </Card>
              <Card>
                <CardHeader title="Source attribution" />
                <dl className="space-y-3 text-sm">
                  <div className="flex justify-between gap-4">
                    <dt className="text-mist">Source</dt>
                    <dd className="text-right text-ink">{j.source_name ?? "Not provided"}</dd>
                  </div>
                  <div className="flex justify-between gap-4">
                    <dt className="text-mist">Posted</dt>
                    <dd className="text-right text-ink">{formatDate(j.posted_at)}</dd>
                  </div>
                </dl>
                <p className="mt-4 text-xs leading-relaxed text-mist">Listings are provided by the connected job source. JobPilot AI never applies on your behalf from this page.</p>
              </Card>
              <Card className="bg-sage-wash/50">
                <p className="text-sm font-medium text-ink">Let the personal agent prepare this application</p>
                <p className="mt-1.5 text-xs leading-relaxed text-charcoal">The agent drafts a tailored resume and cover letter, checks readiness and waits for your approval at each external step.</p>
                <Button className="mt-4" size="sm" variant="secondary" onClick={() => navigate(`/agent?job=${encodeURIComponent(jobId)}`)} icon={<Wand2 className="h-3.5 w-3.5" aria-hidden="true" />}>
                  Open in Personal Agent
                </Button>
              </Card>
            </div>
          </div>
        )}
      </QueryBody>
    </PageContainer>
  );
}

function MatchPanel({ status, data, error, onRetry }: { status: string; data: import("../../types/api").JobMatch | undefined; error: unknown; onRetry: () => void }) {
  if (status === "unsupported") return <UnavailableState feature="Match analysis" spec={ENDPOINTS.jobMatch} compact />;
  if (status === "checking" || status === "loading") return <LoadingSkeleton variant="lines" rows={4} label="Loading match analysis" />;
  if (status === "error") return <ErrorState error={error} onRetry={onRetry} compact title="Match analysis unavailable" />;
  if (!data) return <EmptyState compact icon={<Sparkles className="h-4 w-4" aria-hidden="true" />} title="No match yet" description="Upload a resume so JobPilot AI can compare it with this role." />;
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <ScoreRing score={data.score} size={64} />
        <div>
          <p className="text-sm font-medium text-ink">{data.score >= 75 ? "Strong alignment" : data.score >= 50 ? "Partial alignment" : "Limited alignment"}</p>
          <p className="mt-0.5 text-xs text-mist">Score reflects skills, experience and role requirements.</p>
        </div>
      </div>
      {data.explanation ? <p className="text-sm leading-relaxed text-charcoal">{data.explanation}</p> : null}
      {data.factors?.length ? (
        <div className="space-y-4">
          {data.factors.map((f) => (
            <ProgressBar key={f.label} label={f.label} value={f.score} />
          ))}
        </div>
      ) : null}
      <div>
        <p className="mb-2 flex items-center gap-1.5 text-xs font-medium text-ink">
          <Check className="h-3.5 w-3.5 text-success" aria-hidden="true" /> Matched skills
        </p>
        {data.matched_skills.length ? (
          <div className="flex flex-wrap gap-1.5">
            {data.matched_skills.map((s) => (
              <StatusBadge key={s} tone="success">{s}</StatusBadge>
            ))}
          </div>
        ) : (
          <p className="text-xs text-mist">No matched skills were identified.</p>
        )}
      </div>
      <div>
        <p className="mb-2 flex items-center gap-1.5 text-xs font-medium text-ink">
          <CircleAlert className="h-3.5 w-3.5 text-warning" aria-hidden="true" /> Missing skills
        </p>
        {data.missing_skills.length ? (
          <div className="flex flex-wrap gap-1.5">
            {data.missing_skills.map((s) => (
              <StatusBadge key={s} tone="warning">{s}</StatusBadge>
            ))}
          </div>
        ) : (
          <p className="text-xs text-mist">No gaps identified against this posting.</p>
        )}
      </div>
    </div>
  );
}

