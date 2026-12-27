import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { useSearchParams } from "react-router-dom";
import { Award, BookOpen, Briefcase, GraduationCap, Plus, Send, Sparkles, Trash2, Route as RouteIcon, Target, UserRound } from "lucide-react";
import { PageContainer, PageHeader } from "../../components/layout/AppShell";
import { Button, Card, CardHeader, Chip, EmptyState, FormField, Input, Select, Textarea, StatusBadge, UnavailableState, ErrorState, Avatar } from "../../components/ui/Primitives";
import { ConfirmationDialog, Modal, Tabs, type TabItem } from "../../components/ui/Overlays";
import { ProgressBar, Timeline } from "../../components/ui/DataDisplay";
import { QueryBody } from "../../components/ui/QueryBody";
import { useAction, useEndpointQuery } from "../../hooks/useAsync";
import { useToast } from "../../contexts/ToastContext";
import { useAuth } from "../../contexts/AuthContext";
import { useEndpointSupport } from "../../contexts/ApiStatusContext";
import { api, ENDPOINTS } from "../../services/api/endpoints";
import { ApiError } from "../../services/api/client";
import type { Certification, CareerProfile, CopilotMessage, Education, Experience, Recommendation, RoadmapStep, Skill, SkillGap } from "../../types/api";
import { formatDate, relativeTime } from "../../utils/format";
import { cn } from "../../utils/cn";

/* ---------------- Generic collection panel ---------------- */

interface FieldDef {
  name: string;
  label: string;
  type?: "text" | "number" | "date" | "url" | "textarea";
  required?: boolean;
  hint?: string;
  span?: boolean;
}

interface CollectionProps<T extends { id: string }> {
  title: string;
  description: string;
  addLabel: string;
  itemNoun: string;
  fields: FieldDef[];
  query: ReturnType<typeof useEndpointQuery<T[]>>;
  spec: typeof ENDPOINTS[keyof typeof ENDPOINTS];
  toPayload: (values: Record<string, string>) => Omit<T, "id">;
  initialValues?: Record<string, string>;
  render: (item: T) => ReactNode;
  onCreate: (payload: Omit<T, "id">) => Promise<T>;
  onDelete: (id: string) => Promise<void>;
  emptyDescription: string;
}

function CollectionPanel<T extends { id: string }>(props: CollectionProps<T>) {
  const { title, description, addLabel, itemNoun, fields, query, spec, toPayload, render, onCreate, onDelete, emptyDescription, initialValues } = props;
  const toast = useToast();
  const support = useEndpointSupport(spec);
  const [open, setOpen] = useState(false);
  const [values, setValues] = useState<Record<string, string>>({});
  const [touched, setTouched] = useState(false);
  const [pendingDelete, setPendingDelete] = useState<T | null>(null);
  const create = useAction((payload: Omit<T, "id">) => onCreate(payload));
  const remove = useAction((id: string) => onDelete(id));

  const openDialog = () => {
    setValues(initialValues ?? {});
    setTouched(false);
    create.reset();
    setOpen(true);
  };

  const missing = fields.filter((f) => f.required && !(values[f.name] ?? "").trim()).map((f) => f.name);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (missing.length) return;
    try {
      const item = await create.run(toPayload(values));
      query.setData((prev) => [item, ...(((prev as T[] | undefined) ?? []))] as unknown as typeof prev);
      toast.success(`${itemNoun} added`);
      setOpen(false);
    } catch {
      /* inline */
    }
  };

  const confirmDelete = async () => {
    if (!pendingDelete) return;
    try {
      await remove.run(pendingDelete.id);
      query.setData((prev) => ((prev as T[] | undefined) ?? []).filter((x) => x.id !== pendingDelete.id) as unknown as typeof prev);
      toast.success(`${itemNoun} removed`);
      setPendingDelete(null);
    } catch (err) {
      toast.error(`Could not remove ${itemNoun.toLowerCase()}`, err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <Card>
      <CardHeader
        title={title}
        description={description}
        action={
          <Button size="sm" variant="secondary" icon={<Plus className="h-3.5 w-3.5" aria-hidden="true" />} onClick={openDialog} disabled={support === "unsupported"}>
            {addLabel}
          </Button>
        }
      />
      <QueryBody query={query} spec={spec} feature={title} skeleton="lines" isEmpty={(d) => (d as T[]).length === 0} empty={<EmptyState compact title={`No ${title.toLowerCase()} recorded`} description={emptyDescription} />}>
        {(items) => (
          <ul className="divide-y divide-line">
            {(items as T[]).map((item) => (
              <li key={item.id} className="flex items-start gap-4 py-4 first:pt-0 last:pb-0">
                <div className="min-w-0 flex-1">{render(item)}</div>
                <Button size="sm" variant="ghost" aria-label={`Remove ${itemNoun.toLowerCase()}`} onClick={() => setPendingDelete(item)} icon={<Trash2 className="h-3.5 w-3.5" aria-hidden="true" />}>
                  <span className="sr-only sm:not-sr-only">Remove</span>
                </Button>
              </li>
            ))}
          </ul>
        )}
      </QueryBody>

      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title={addLabel}
        size="md"
        footer={
          <>
            <Button variant="secondary" onClick={() => setOpen(false)} disabled={create.pending}>Cancel</Button>
            <Button variant="primary" type="submit" form="collection-form" loading={create.pending}>Save</Button>
          </>
        }
      >
        <form id="collection-form" onSubmit={submit} noValidate className="grid gap-5 sm:grid-cols-2">
          {fields.map((f, idx) => {
            const invalid = touched && missing.includes(f.name);
            const id = `cf-${f.name}`;
            const control =
              f.type === "textarea" ? (
                <Textarea id={id} rows={3} value={values[f.name] ?? ""} onChange={(e) => setValues({ ...values, [f.name]: e.target.value })} aria-invalid={invalid || undefined} />
              ) : (
                <Input id={id} type={f.type ?? "text"} value={values[f.name] ?? ""} onChange={(e) => setValues({ ...values, [f.name]: e.target.value })} aria-invalid={invalid || undefined} data-autofocus={idx === 0 ? true : undefined} />
              );
            return (
              <FormField key={f.name} label={f.label} htmlFor={id} required={f.required} error={invalid ? `${f.label} is required.` : null} hint={f.hint} className={cn(f.span && "sm:col-span-2")}>
                {control}
              </FormField>
            );
          })}
          {create.error ? <p role="alert" className="text-xs text-danger sm:col-span-2">{create.error instanceof ApiError ? create.error.message : "Could not save this entry."}</p> : null}
        </form>
      </Modal>

      <ConfirmationDialog
        open={Boolean(pendingDelete)}
        tone="danger"
        title={`Remove this ${itemNoun.toLowerCase()}?`}
        description="It will be removed from your career profile. This does not change any applications that referenced it."
        confirmLabel="Remove"
        pending={remove.pending}
        onCancel={() => setPendingDelete(null)}
        onConfirm={confirmDelete}
      />
    </Card>
  );
}

/* ---------------- Career profile tab ---------------- */

function ProfileForm() {
  const { user } = useAuth();
  const toast = useToast();
  const profile = useEndpointQuery(ENDPOINTS.careerProfile, (s) => api.careerProfile(s), []);
  const [form, setForm] = useState({ headline: "", summary: "", location: "", years_experience: "", target_roles: "", linkedin_url: "", portfolio_url: "" });
  const [touched, setTouched] = useState(false);
  const save = useAction((body: CareerProfile) => api.updateCareerProfile(body));

  useEffect(() => {
    if (profile.data) {
      const p = profile.data;
      setForm({
        headline: p.headline ?? "",
        summary: p.summary ?? "",
        location: p.location ?? "",
        years_experience: p.years_experience != null ? String(p.years_experience) : "",
        target_roles: (p.target_roles ?? []).join(", "),
        linkedin_url: p.linkedin_url ?? "",
        portfolio_url: p.portfolio_url ?? "",
      });
    }
  }, [profile.data]);

  const urlOk = (v: string) => !v || /^https?:\/\//.test(v);
  const errors = { linkedin: urlOk(form.linkedin_url) ? null : "Use a full link starting with https://", portfolio: urlOk(form.portfolio_url) ? null : "Use a full link starting with https://" };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (errors.linkedin || errors.portfolio) return;
    try {
      const updated = await save.run({
        headline: form.headline.trim() || null,
        summary: form.summary.trim() || null,
        location: form.location.trim() || null,
        years_experience: form.years_experience ? Number(form.years_experience) : null,
        target_roles: form.target_roles.split(",").map((s) => s.trim()).filter(Boolean),
        linkedin_url: form.linkedin_url || null,
        portfolio_url: form.portfolio_url || null,
      } as CareerProfile);
      profile.setData(updated);
      toast.success("Career profile saved");
    } catch (err) {
      toast.error("Could not save profile", err instanceof Error ? err.message : undefined);
    }
  };

  const filled = [form.headline, form.summary, form.location, form.years_experience, form.target_roles].filter((v) => v.trim()).length;

  return (
    <div className="grid gap-6 xl:grid-cols-3">
      <Card className="xl:col-span-2">
        <CardHeader title="Profile" description="The narrative JobPilot AI uses when matching and writing for you" />
        <QueryBody query={profile} spec={ENDPOINTS.careerProfile} feature="Career profile" skeleton="lines">
          {() => (
            <form onSubmit={submit} noValidate className="grid gap-5 sm:grid-cols-2">
              <FormField label="Headline" htmlFor="cp-headline" className="sm:col-span-2" hint="One line that describes what you do, e.g. ‘Senior product designer for B2B SaaS’">
                <Input id="cp-headline" value={form.headline} onChange={(e) => setForm({ ...form, headline: e.target.value })} maxLength={160} />
              </FormField>
              <FormField label="Summary" htmlFor="cp-summary" className="sm:col-span-2">
                <Textarea id="cp-summary" rows={5} value={form.summary} onChange={(e) => setForm({ ...form, summary: e.target.value })} maxLength={3000} />
              </FormField>
              <FormField label="Location" htmlFor="cp-location">
                <Input id="cp-location" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
              </FormField>
              <FormField label="Years of experience" htmlFor="cp-years">
                <Input id="cp-years" type="number" min={0} max={60} value={form.years_experience} onChange={(e) => setForm({ ...form, years_experience: e.target.value })} />
              </FormField>
              <FormField label="Target roles" htmlFor="cp-roles" className="sm:col-span-2" hint="Separate roles with commas">
                <Input id="cp-roles" value={form.target_roles} onChange={(e) => setForm({ ...form, target_roles: e.target.value })} placeholder="Product designer, UX lead" />
              </FormField>
              <FormField label="LinkedIn" htmlFor="cp-linkedin" error={touched ? errors.linkedin : null}>
                <Input id="cp-linkedin" type="url" value={form.linkedin_url} onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })} placeholder="https://" aria-invalid={touched && errors.linkedin ? true : undefined} />
              </FormField>
              <FormField label="Portfolio" htmlFor="cp-portfolio" error={touched ? errors.portfolio : null}>
                <Input id="cp-portfolio" type="url" value={form.portfolio_url} onChange={(e) => setForm({ ...form, portfolio_url: e.target.value })} placeholder="https://" aria-invalid={touched && errors.portfolio ? true : undefined} />
              </FormField>
              <div className="flex justify-end sm:col-span-2">
                <Button type="submit" variant="primary" loading={save.pending}>Save profile</Button>
              </div>
            </form>
          )}
        </QueryBody>
      </Card>
      <Card>
        <CardHeader title="Profile strength" description="Complete fields improve match accuracy" />
        <div className="flex items-center gap-4">
          <Avatar name={user?.full_name || user?.email || "You"} size="lg" />
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-ink">{user?.full_name || "Add your name"}</p>
            <p className="truncate text-xs text-mist">{user?.email}</p>
          </div>
        </div>
        <div className="mt-6">
          <ProgressBar label="Completeness" value={Math.round((filled / 5) * 100)} />
        </div>
        <p className="mt-4 text-xs leading-relaxed text-mist">Education, experience and certifications are managed in their own sections and count towards matching.</p>
      </Card>
    </div>
  );
}

function CareerProfilePageInner({ tab }: { tab: string }) {
  const education = useEndpointQuery(ENDPOINTS.education, (s) => api.education(s), []);
  const experience = useEndpointQuery(ENDPOINTS.experience, (s) => api.experience(s), []);
  const certs = useEndpointQuery(ENDPOINTS.certifications, (s) => api.certifications(s), []);

  if (tab === "profile") return <ProfileForm />;

  if (tab === "education") {
    return (
      <CollectionPanel<Education>
        title="Education"
        description="Degrees, programmes and courses that support your profile"
        addLabel="Add education"
        itemNoun="Education"
        fields={[
          { name: "institution", label: "Institution", required: true },
          { name: "degree", label: "Degree" },
          { name: "field_of_study", label: "Field of study" },
          { name: "start_year", label: "Start year", type: "number" },
          { name: "end_year", label: "End year", type: "number", hint: "Leave blank if ongoing" },
        ]}
        query={education}
        spec={ENDPOINTS.education}
        toPayload={(v) => ({ institution: v.institution.trim(), degree: v.degree || null, field_of_study: v.field_of_study || null, start_year: v.start_year ? Number(v.start_year) : null, end_year: v.end_year ? Number(v.end_year) : null } as Omit<Education, "id">)}
        render={(e) => (
          <div>
            <p className="text-sm font-medium text-ink">{e.institution}</p>
            <p className="mt-0.5 text-xs text-mist">{[e.degree, e.field_of_study].filter(Boolean).join(" · ") || "Degree not specified"}{e.start_year ? ` · ${e.start_year}–${e.end_year ?? "present"}` : ""}</p>
          </div>
        )}
        onCreate={(p) => api.createEducation(p)}
        onDelete={(id) => api.deleteEducation(id)}
        emptyDescription="Add your education so JobPilot AI can match requirements for degrees and certifications."
      />
    );
  }

  if (tab === "experience") {
    return (
      <CollectionPanel<Experience>
        title="Work experience"
        description="Roles that show your scope and outcomes"
        addLabel="Add experience"
        itemNoun="Experience"
        fields={[
          { name: "title", label: "Job title", required: true },
          { name: "company", label: "Company", required: true },
          { name: "location", label: "Location" },
          { name: "start_date", label: "Start date", type: "date", required: true },
          { name: "end_date", label: "End date", type: "date", hint: "Leave blank if current" },
          { name: "description", label: "Summary of responsibilities and results", type: "textarea", span: true },
        ]}
        query={experience}
        spec={ENDPOINTS.experience}
        toPayload={(v) => ({ title: v.title.trim(), company: v.company.trim(), location: v.location || null, start_date: v.start_date || null, end_date: v.end_date || null, is_current: !v.end_date, description: v.description || null } as Omit<Experience, "id">)}
        render={(x) => (
          <div>
            <p className="text-sm font-medium text-ink">{x.title}</p>
            <p className="mt-0.5 text-xs text-mist">{x.company}{x.location ? ` · ${x.location}` : ""} · {formatDate(x.start_date)} – {x.is_current || !x.end_date ? "Present" : formatDate(x.end_date)}</p>
            {x.description ? <p className="mt-2 whitespace-pre-line text-xs leading-relaxed text-charcoal">{x.description}</p> : null}
          </div>
        )}
        onCreate={(p) => api.createExperience(p)}
        onDelete={(id) => api.deleteExperience(id)}
        emptyDescription="Add roles to build a skills and seniority profile for matching."
      />
    );
  }

  return (
    <CollectionPanel<Certification>
      title="Certifications"
      description="Licences and professional credentials"
      addLabel="Add certification"
      itemNoun="Certification"
      fields={[
        { name: "name", label: "Name", required: true, span: true },
        { name: "issuer", label: "Issuing organisation" },
        { name: "issued_on", label: "Issued on", type: "date" },
        { name: "expires_on", label: "Expires on", type: "date" },
        { name: "credential_url", label: "Credential link", type: "url", span: true },
      ]}
      query={certs}
      spec={ENDPOINTS.certifications}
      toPayload={(v) => ({ name: v.name.trim(), issuer: v.issuer || null, issued_on: v.issued_on || null, expires_on: v.expires_on || null, credential_url: v.credential_url || null } as Omit<Certification, "id">)}
      render={(c) => (
        <div>
          <p className="text-sm font-medium text-ink">{c.name}</p>
          <p className="mt-0.5 text-xs text-mist">{c.issuer ?? "Issuer not specified"}{c.issued_on ? ` · Issued ${formatDate(c.issued_on)}` : ""}{c.expires_on ? ` · Expires ${formatDate(c.expires_on)}` : ""}</p>
        </div>
      )}
      onCreate={(p) => api.createCertification(p)}
      onDelete={(id) => api.deleteCertification(id)}
      emptyDescription="Certifications add verifiable proof of skill to your profile."
    />
  );
}

const CAREER_TABS: TabItem[] = [
  { id: "profile", label: "Profile", icon: <UserRound className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "education", label: "Education", icon: <GraduationCap className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "experience", label: "Experience", icon: <Briefcase className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "certifications", label: "Certifications", icon: <Award className="h-3.5 w-3.5" aria-hidden="true" /> },
];

export function CareerProfilePage() {
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") ?? "profile";
  return (
    <PageContainer wide>
      <PageHeader title="Career Profile" description="Your background in one place: the story, education, experience and credentials JobPilot AI uses for matching and tailoring." />
      <Tabs items={CAREER_TABS} value={tab} onChange={(id) => setParams({ tab: id }, { replace: true })} label="Career profile sections" className="mb-6" />
      <CareerProfilePageInner tab={tab} />
    </PageContainer>
  );
}

/* ---------------- Skills Intelligence ---------------- */

const SKILL_TABS: TabItem[] = [
  { id: "inventory", label: "Inventory", icon: <Target className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "gaps", label: "Skill gaps", icon: <Sparkles className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "roadmap", label: "Roadmap", icon: <RouteIcon className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "insights", label: "Recommendations", icon: <BookOpen className="h-3.5 w-3.5" aria-hidden="true" /> },
];

function SkillsInventory() {
  const skills = useEndpointQuery(ENDPOINTS.skills, (s) => api.skills(s), []);
  const toast = useToast();
  const [name, setName] = useState("");
  const [category, setCategory] = useState("");
  const [proficiency, setProficiency] = useState("3");
  const [touched, setTouched] = useState(false);
  const add = useAction((body: Omit<Skill, "id">) => api.createSkill(body));
  const remove = useAction((id: string) => api.deleteSkill(id));
  const [pendingDelete, setPendingDelete] = useState<Skill | null>(null);
  const support = useEndpointSupport(ENDPOINTS.createSkill);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (!name.trim()) return;
    try {
      const s = await add.run({ name: name.trim(), category: category.trim() || null, proficiency: Number(proficiency), years: null });
      skills.setData((prev) => [s, ...((prev as Skill[] | undefined) ?? [])] as unknown as typeof prev);
      setName("");
      setCategory("");
      setTouched(false);
      toast.success("Skill added", s.name);
    } catch (err) {
      toast.error("Could not add skill", err instanceof Error ? err.message : undefined);
    }
  };

  const confirmRemove = async () => {
    if (!pendingDelete) return;
    try {
      await remove.run(pendingDelete.id);
      skills.setData((prev) => ((prev as Skill[] | undefined) ?? []).filter((x) => x.id !== pendingDelete.id) as unknown as typeof prev);
      toast.success("Skill removed");
      setPendingDelete(null);
    } catch (err) {
      toast.error("Could not remove skill", err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <div className="grid gap-6 xl:grid-cols-3">
      <Card className="xl:col-span-2">
        <CardHeader title="Skills inventory" description="Skills used for matching. Proficiency is self-rated." />
        <QueryBody query={skills} spec={ENDPOINTS.skills} feature="Skills inventory" skeleton="lines" isEmpty={(d) => (d as Skill[]).length === 0} empty={<EmptyState compact title="No skills yet" description="Add the skills you use. Upload a resume to import them automatically." />}>
          {(list) => (
            <div className="flex flex-wrap gap-2">
              {(list as Skill[]).map((s) => (
                <span key={s.id} className="group inline-flex items-center gap-2 rounded-full border border-line bg-paper py-1 pl-3 pr-1.5 text-xs text-ink">
                  {s.name}
                  {s.proficiency ? <span className="text-mist tabular">{s.proficiency}/5</span> : null}
                  <button type="button" onClick={() => setPendingDelete(s)} aria-label={`Remove ${s.name}`} className="rounded-full p-1 text-mist hover:bg-stone-soft hover:text-danger">
                    <Trash2 className="h-3 w-3" aria-hidden="true" />
                  </button>
                </span>
              ))}
            </div>
          )}
        </QueryBody>
      </Card>
      <Card>
        <CardHeader title="Add a skill" />
        {support === "unsupported" ? (
          <UnavailableState feature="Adding skills" spec={ENDPOINTS.createSkill} compact />
        ) : (
          <form onSubmit={submit} noValidate className="space-y-4">
            <FormField label="Skill" htmlFor="sk-name" required error={touched && !name.trim() ? "Enter a skill name." : null}>
              <Input id="sk-name" value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Figma, SQL, stakeholder management" />
            </FormField>
            <FormField label="Category" htmlFor="sk-cat">
              <Input id="sk-cat" value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Design, engineering…" />
            </FormField>
            <FormField label="Proficiency" htmlFor="sk-prof">
              <Select id="sk-prof" value={proficiency} onChange={(e) => setProficiency(e.target.value)}>
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={n}>{n} of 5 · {["Learning", "Working knowledge", "Proficient", "Advanced", "Expert"][n - 1]}</option>
                ))}
              </Select>
            </FormField>
            <Button type="submit" variant="primary" block loading={add.pending}>Add skill</Button>
          </form>
        )}
      </Card>
      <ConfirmationDialog open={Boolean(pendingDelete)} tone="danger" title="Remove this skill?" description={`“${pendingDelete?.name ?? ""}” will be removed from your inventory and from future matching.`} confirmLabel="Remove" pending={remove.pending} onCancel={() => setPendingDelete(null)} onConfirm={confirmRemove} />
    </div>
  );
}

function SkillGaps() {
  const gaps = useEndpointQuery(ENDPOINTS.skillGaps, (s) => api.skillGaps(s), []);
  return (
    <Card>
      <CardHeader title="Skill-gap analysis" description="Skills that appear frequently in roles you are targeting, but are missing or thin in your profile" />
      <QueryBody query={gaps} spec={ENDPOINTS.skillGaps} feature="Skill-gap analysis" skeleton="lines" isEmpty={(d) => (d as SkillGap[]).length === 0} empty={<EmptyState compact title="No gaps identified" description="Gaps appear once you have saved roles or targeted job searches to compare against." />}>
        {(list) => (
          <ul className="divide-y divide-line">
            {(list as SkillGap[]).map((g) => (
              <li key={g.skill} className="grid gap-3 py-4 first:pt-0 last:pb-0 sm:grid-cols-[minmax(0,1fr)_180px] sm:items-center">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm font-medium text-ink">{g.skill}</p>
                    <StatusBadge tone={g.importance === "high" ? "warning" : g.importance === "medium" ? "sage" : "neutral"}>{g.importance} importance</StatusBadge>
                    {g.status ? <Chip>{g.status === "missing" ? "Missing" : "Partial"}</Chip> : null}
                  </div>
                  {g.note ? <p className="mt-1 text-xs leading-relaxed text-mist">{g.note}</p> : null}
                </div>
                <ProgressBar label="Demand" value={g.demand} />
              </li>
            ))}
          </ul>
        )}
      </QueryBody>
    </Card>
  );
}

function Roadmap() {
  const roadmap = useEndpointQuery(ENDPOINTS.roadmap, (s) => api.roadmap(s), []);
  const steps = (roadmap.data as RoadmapStep[] | undefined) ?? [];
  const done = steps.filter((s) => s.status === "completed").length;
  return (
    <Card>
      <CardHeader title="Career roadmap" description="Sequenced steps toward your target role, as generated by the backend" />
      <QueryBody query={roadmap} spec={ENDPOINTS.roadmap} feature="Career roadmap" skeleton="lines" isEmpty={(d) => (d as RoadmapStep[]).length === 0} empty={<EmptyState compact icon={<RouteIcon className="h-4 w-4" aria-hidden="true" />} title="No roadmap yet" description="A roadmap is generated once your target roles and skills are known." />}>
        {() => (
          <>
            <div className="mb-6"><ProgressBar label={`${done} of ${steps.length} steps complete`} value={steps.length ? (done / steps.length) * 100 : 0} /></div>
            <ol className="space-y-5">
              {steps.map((s, i) => (
                <li key={s.id} className="flex gap-4">
                  <span className={cn("flex h-7 w-7 shrink-0 items-center justify-center rounded-full border text-xs tabular", s.status === "completed" ? "border-success bg-success-soft text-success" : s.status === "in_progress" ? "border-sage bg-sage-wash text-sage-strong" : "border-line bg-paper text-mist")} aria-hidden="true">
                    {i + 1}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="text-sm font-medium text-ink">{s.title}</p>
                      <StatusBadge tone={s.status === "completed" ? "success" : s.status === "in_progress" ? "sage" : "neutral"}>{s.status === "completed" ? "Completed" : s.status === "in_progress" ? "In progress" : "Pending"}</StatusBadge>
                      {s.estimated_weeks ? <span className="text-[11px] text-mist">~{s.estimated_weeks} wks</span> : null}
                    </div>
                    {s.description ? <p className="mt-1 text-xs leading-relaxed text-mist">{s.description}</p> : null}
                  </div>
                </li>
              ))}
            </ol>
          </>
        )}
      </QueryBody>
    </Card>
  );
}

function Recommendations() {
  const recs = useEndpointQuery(ENDPOINTS.recommendations, (s) => api.recommendations(s), []);
  return (
    <Card>
      <CardHeader title="Personalised recommendations" description="Suggestions generated from your profile, pipeline and skill gaps. Review before acting." />
      <QueryBody query={recs} spec={ENDPOINTS.recommendations} feature="Recommendations" skeleton="lines" isEmpty={(d) => (d as Recommendation[]).length === 0} empty={<EmptyState compact title="No recommendations yet" description="Recommendations appear as your profile and pipeline grow." />}>
        {(list) => (
          <ul className="grid gap-4 md:grid-cols-2">
            {(list as Recommendation[]).map((r) => (
              <li key={r.id} className="rounded-lg border border-line bg-ivory/50 p-4">
                <p className="text-sm font-medium text-ink">{r.title}</p>
                <p className="mt-1.5 text-xs leading-relaxed text-charcoal">{r.detail}</p>
                <p className="mt-3 text-[11px] text-mist">{r.category ? `${r.category} · ` : ""}AI suggestion{r.created_at ? ` · ${relativeTime(r.created_at)}` : ""}</p>
              </li>
            ))}
          </ul>
        )}
      </QueryBody>
    </Card>
  );
}

export function SkillsIntelligencePage() {
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") ?? "inventory";
  return (
    <PageContainer wide>
      <PageHeader title="Skills Intelligence" description="Understand the skills you hold, where the market is asking for more, and the steps that close the gap." />
      <Tabs items={SKILL_TABS} value={tab} onChange={(id) => setParams({ tab: id }, { replace: true })} label="Skills sections" className="mb-6" />
      {tab === "inventory" ? <SkillsInventory /> : null}
      {tab === "gaps" ? <SkillGaps /> : null}
      {tab === "roadmap" ? <Roadmap /> : null}
      {tab === "insights" ? <Recommendations /> : null}
    </PageContainer>
  );
}

/* ---------------- Career Copilot ---------------- */

const STARTERS = [
  "What should I prioritise in my job search this week?",
  "Which skills would most improve my match rate?",
  "How should I position my experience for a senior role?",
];

export function CareerCopilotPage() {
  const history = useEndpointQuery(ENDPOINTS.copilotMessages, (s) => api.copilotMessages(s), []);
  const recs = useEndpointQuery(ENDPOINTS.recommendations, (s) => api.recommendations(s), []);
  const toast = useToast();
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState<{ text: string } | null>(null);
  const [localMessages, setLocalMessages] = useState<CopilotMessage[]>([]);
  const send = useAction((content: string) => api.sendCopilotMessage(content));
  const support = useEndpointSupport(ENDPOINTS.sendCopilotMessage);
  const listRef = useRef<HTMLDivElement>(null);

  const serverMessages = (history.data as CopilotMessage[] | undefined) ?? [];
  const messages = [...serverMessages, ...localMessages];

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [messages.length, pending]);

  const submit = async (text: string) => {
    const content = text.trim();
    if (!content || send.pending) return;
    setDraft("");
    setPending({ text: content });
    try {
      const reply = await send.run(content);
      const userMsg: CopilotMessage = { id: `local-u-${Date.now()}`, role: "user", content, created_at: new Date().toISOString() };
      setLocalMessages((prev) => [...prev, userMsg, reply]);
    } catch (err) {
      toast.error("Copilot could not respond", err instanceof Error ? err.message : undefined);
      setDraft(content);
    } finally {
      setPending(null);
    }
  };

  const onKey = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void submit(draft);
    }
  };

  return (
    <PageContainer wide>
      <PageHeader title="Career Copilot" description="Ask questions about your career, your pipeline and your next move. Responses are AI-generated suggestions; verify before acting on them." />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_340px]">
        <Card padded={false} className="flex min-h-[560px] flex-col overflow-hidden">
          <div className="flex items-center justify-between gap-3 border-b border-line px-5 py-3.5">
            <div className="flex items-center gap-2.5">
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-sage-wash text-sage-strong" aria-hidden="true"><Sparkles className="h-3.5 w-3.5" /></span>
              <div>
                <p className="text-sm font-medium text-ink">Copilot</p>
                <p className="text-[11px] text-mist">AI-generated · review before acting</p>
              </div>
            </div>
          </div>
          <div ref={listRef} className="scroll-quiet flex-1 space-y-5 overflow-y-auto px-5 py-6" role="log" aria-live="polite" aria-label="Conversation">
            {history.status === "unsupported" ? (
              <UnavailableState feature="Career Copilot chat" spec={ENDPOINTS.copilotMessages} />
            ) : history.status === "loading" || history.status === "checking" ? (
              <div className="space-y-4"><div className="skeleton-shimmer h-10 w-2/3 rounded-xl" /><div className="ml-auto skeleton-shimmer h-10 w-1/2 rounded-xl" /></div>
            ) : history.status === "error" ? (
              <ErrorState error={history.error} onRetry={history.refetch} compact title="Conversation could not be loaded" />
            ) : messages.length === 0 && !pending ? (
              <div className="flex h-full flex-col items-center justify-center text-center">
                <EmptyState icon={<Sparkles className="h-4 w-4" aria-hidden="true" />} title="Start a conversation" description="Ask about priorities, skills, positioning or interview strategy." />
                <div className="mt-2 flex flex-wrap justify-center gap-2">
                  {STARTERS.map((s) => (
                    <button key={s} type="button" onClick={() => setDraft(s)} className="rounded-full border border-line bg-paper px-3 py-1.5 text-xs text-charcoal hover:bg-stone-soft">
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div key={m.id} className={cn("flex", m.role === "user" ? "justify-end" : "justify-start")}>
                  <div className={cn("max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed", m.role === "user" ? "rounded-br-md bg-charcoal text-paper" : "rounded-bl-md border border-line bg-ivory text-ink")}>
                    {m.role === "assistant" ? <p className="mb-1 text-[10px] font-medium uppercase tracking-wide text-sage-strong">AI-generated</p> : null}
                    <p className="whitespace-pre-line">{m.content}</p>
                    <p className={cn("mt-1.5 text-[10px]", m.role === "user" ? "text-stone" : "text-mist")}>{relativeTime(m.created_at)}</p>
                  </div>
                </div>
              ))
            )}
            {pending ? (
              <>
                <div className="flex justify-end">
                  <div className="max-w-[85%] whitespace-pre-line rounded-2xl rounded-br-md bg-charcoal px-4 py-3 text-sm text-paper">{pending.text}</div>
                </div>
                <div className="flex justify-start">
                  <div className="flex items-center gap-2 rounded-2xl rounded-bl-md border border-line bg-ivory px-4 py-3 text-xs text-mist">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-sage" aria-hidden="true" />
                    Copilot is composing a response…
                  </div>
                </div>
              </>
            ) : null}
          </div>
          <form
            className="border-t border-line p-4"
            onSubmit={(e) => {
              e.preventDefault();
              void submit(draft);
            }}
          >
            <label htmlFor="copilot-input" className="sr-only">Message Career Copilot</label>
            <div className="flex items-end gap-2">
              <Textarea id="copilot-input" rows={2} value={draft} onChange={(e) => setDraft(e.target.value)} onKeyDown={onKey} disabled={support === "unsupported" || send.pending} placeholder={support === "unsupported" ? "Copilot is not available on this backend" : "Ask about your career… (Enter to send, Shift+Enter for a new line)"} className="min-h-12 resize-none" maxLength={4000} />
              <Button type="submit" variant="primary" disabled={!draft.trim() || support === "unsupported"} loading={send.pending} icon={<Send className="h-4 w-4" aria-hidden="true" />} aria-label="Send message">
                <span className="sr-only">Send</span>
              </Button>
            </div>
          </form>
        </Card>

        <aside className="space-y-6" aria-label="Copilot context">
          <Card>
            <CardHeader title="Recommendations" description="Current suggestions from your profile" />
            <QueryBody query={recs} spec={ENDPOINTS.recommendations} feature="Recommendations" skeleton="lines" isEmpty={(d) => (d as Recommendation[]).length === 0} empty={<p className="text-sm text-mist">No recommendations yet.</p>}>
              {(list) => (
                <ul className="space-y-4">
                  {(list as Recommendation[]).slice(0, 4).map((r) => (
                    <li key={r.id}>
                      <p className="text-sm font-medium text-ink">{r.title}</p>
                      <p className="mt-1 text-xs leading-relaxed text-mist">{r.detail}</p>
                      <button type="button" onClick={() => setDraft(`Help me act on this: ${r.title}`)} className="mt-2 text-xs font-medium text-charcoal underline-offset-4 hover:underline">
                        Ask the copilot about this
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </QueryBody>
          </Card>
          <Card>
            <CardHeader title="Suggested prompts" />
            <div className="grid gap-2">
              {STARTERS.map((s) => (
                <button key={s} type="button" onClick={() => setDraft(s)} className="rounded-lg border border-line px-3 py-2 text-left text-xs text-charcoal hover:bg-stone-soft">
                  {s}
                </button>
              ))}
            </div>
          </Card>
          {support === "unsupported" ? <Card><UnavailableState feature="Sending messages" spec={ENDPOINTS.sendCopilotMessage} compact /></Card> : null}
          <Timeline items={[]} emptyLabel="" />
        </aside>
      </div>
    </PageContainer>
  );
}

