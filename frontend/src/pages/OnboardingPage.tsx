import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Check, FileText, Upload } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { useAction, useEndpointQuery } from "../hooks/useAsync";
import { useEndpointSupport } from "../contexts/ApiStatusContext";
import { api, ENDPOINTS } from "../services/api/endpoints";
import { Button, Card, Checkbox, FormField, Input, Select, UnavailableState, LoadingSkeleton } from "../components/ui/Primitives";
import { ProgressBar } from "../components/ui/DataDisplay";
import { ResumeUploadDialog } from "./resumes/ResumePages";
import type { JobType, RemotePreference, UserPreferences } from "../types/api";
import { JOB_TYPE_LABEL } from "../utils/format";
import { cn } from "../utils/cn";

export const ONBOARDING_SKIP_KEY = "jobpilot.onboarding.skipped";

const STEPS = ["Career focus", "Base resume", "Ready"] as const;

const REMOTE_OPTIONS: { value: RemotePreference; label: string }[] = [
  { value: "any", label: "No preference" },
  { value: "remote", label: "Remote only" },
  { value: "hybrid", label: "Hybrid" },
  { value: "onsite", label: "On-site" },
];

const JOB_TYPES = Object.keys(JOB_TYPE_LABEL) as JobType[];

export function OnboardingPage() {
  const { user, patchUser } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [step, setStep] = useState(0);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [resumeName, setResumeName] = useState<string | null>(null);
  const prefs = useEndpointQuery(ENDPOINTS.preferences, (s) => api.preferences(s), []);
  const savePrefs = useAction((body: UserPreferences) => api.updatePreferences(body));
  const finish = useAction(() => api.updateMe({ onboarding_completed: true }));
  const prefsSupport = useEndpointSupport(ENDPOINTS.updatePreferences);
  const [form, setForm] = useState<{ roles: string; locations: string; remote: RemotePreference; types: JobType[]; minSalary: string }>({ roles: "", locations: "", remote: "any", types: [], minSalary: "" });
  const [loadedKey, setLoadedKey] = useState<string | null>(null);
  const [touched, setTouched] = useState(false);

  if (prefs.data && loadedKey !== "ok") {
    setLoadedKey("ok");
    setForm({
      roles: prefs.data.target_roles.join(", "),
      locations: prefs.data.preferred_locations.join(", "),
      remote: prefs.data.remote_preference,
      types: prefs.data.job_types,
      minSalary: prefs.data.min_salary != null ? String(prefs.data.min_salary) : "",
    });
  }

  const rolesMissing = !form.roles.trim();

  const saveCareerFocus = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (rolesMissing) return;
    if (prefsSupport !== "unsupported") {
      try {
        await savePrefs.run({
          target_roles: form.roles.split(",").map((s) => s.trim()).filter(Boolean),
          preferred_locations: form.locations.split(",").map((s) => s.trim()).filter(Boolean),
          remote_preference: form.remote,
          job_types: form.types,
          min_salary: form.minSalary ? Number(form.minSalary) : null,
          currency: prefs.data?.currency ?? "USD",
        });
      } catch (err) {
        toast.error("Could not save your preferences", err instanceof Error ? err.message : undefined);
        return;
      }
    }
    setStep(1);
  };

  const complete = async () => {
    try {
      const updated = await finish.run();
      patchUser({ onboarding_completed: true, ...(updated ?? {}) });
      window.localStorage.removeItem(ONBOARDING_SKIP_KEY);
      toast.success("Your workspace is ready");
      navigate("/", { replace: true });
    } catch (err) {
      toast.error("Could not finish setup", err instanceof Error ? err.message : undefined);
    }
  };

  const skip = () => {
    window.localStorage.setItem(ONBOARDING_SKIP_KEY, "1");
    navigate("/", { replace: true });
  };

  return (
    <div className="min-h-screen bg-ivory px-4 py-10 sm:px-6">
      <div className="mx-auto w-full max-w-2xl">
        <div className="mb-10 flex items-center justify-between">
          <span className="font-serif text-lg text-ink">JobPilot AI</span>
          <button type="button" onClick={skip} className="text-xs text-mist underline-offset-4 hover:text-ink hover:underline">Skip for now</button>
        </div>
        <div className="mb-8">
          <ProgressBar label={`Step ${step + 1} of ${STEPS.length} · ${STEPS[step]}`} value={((step + 1) / STEPS.length) * 100} />
          <ol className="mt-4 flex gap-2" aria-label="Onboarding steps">
            {STEPS.map((label, i) => (
              <li key={label} className={cn("flex items-center gap-2 text-xs", i <= step ? "text-ink" : "text-mist")} aria-current={i === step ? "step" : undefined}>
                <span className={cn("flex h-5 w-5 items-center justify-center rounded-full border text-[10px]", i < step ? "border-success bg-success-soft text-success" : i === step ? "border-sage bg-sage-wash text-sage-strong" : "border-line text-mist")}>
                  {i < step ? <Check className="h-3 w-3" aria-hidden="true" /> : i + 1}
                </span>
                <span className="hidden sm:inline">{label}</span>
              </li>
            ))}
          </ol>
        </div>

        {step === 0 ? (
          <Card className="p-6 sm:p-8">
            <h1 className="font-serif text-2xl text-ink">What are you looking for?</h1>
            <p className="mt-2 text-sm leading-relaxed text-mist">These preferences shape job discovery and matching. You can change them at any time in Settings.</p>
            {prefs.status === "loading" || prefs.status === "checking" ? (
              <div className="mt-8"><LoadingSkeleton variant="lines" rows={4} label="Loading preferences" /></div>
            ) : (
              <form onSubmit={saveCareerFocus} noValidate className="mt-8 space-y-6">
                {prefsSupport === "unsupported" ? <UnavailableState feature="Saving preferences" spec={ENDPOINTS.updatePreferences} compact /> : null}
                <FormField label="Target roles" htmlFor="ob-roles" required error={touched && rolesMissing ? "Add at least one role." : null} hint="Separate roles with commas">
                  <Input id="ob-roles" value={form.roles} onChange={(e) => setForm({ ...form, roles: e.target.value })} placeholder="Product designer, UX researcher" data-autofocus aria-invalid={touched && rolesMissing ? true : undefined} />
                </FormField>
                <FormField label="Preferred locations" htmlFor="ob-loc" hint="Optional. Separate with commas.">
                  <Input id="ob-loc" value={form.locations} onChange={(e) => setForm({ ...form, locations: e.target.value })} placeholder="London, Berlin, Remote EU" />
                </FormField>
                <div className="grid gap-5 sm:grid-cols-2">
                  <FormField label="Work arrangement" htmlFor="ob-remote">
                    <Select id="ob-remote" value={form.remote} onChange={(e) => setForm({ ...form, remote: e.target.value as RemotePreference })}>
                      {REMOTE_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                    </Select>
                  </FormField>
                  <FormField label="Minimum salary" htmlFor="ob-salary" hint="Optional, in your currency">
                    <Input id="ob-salary" type="number" min={0} value={form.minSalary} onChange={(e) => setForm({ ...form, minSalary: e.target.value })} />
                  </FormField>
                </div>
                <fieldset>
                  <legend className="mb-3 text-xs font-medium text-charcoal">Job types</legend>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {JOB_TYPES.map((t) => (
                      <Checkbox key={t} label={JOB_TYPE_LABEL[t]} checked={form.types.includes(t)} onChange={(e) => setForm({ ...form, types: e.target.checked ? [...form.types, t] : form.types.filter((x) => x !== t) })} />
                    ))}
                  </div>
                </fieldset>
                <div className="flex justify-end pt-2">
                  <Button type="submit" variant="primary" loading={savePrefs.pending} icon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}>Continue</Button>
                </div>
              </form>
            )}
          </Card>
        ) : null}

        {step === 1 ? (
          <Card className="p-6 sm:p-8">
            <h1 className="font-serif text-2xl text-ink">Add your base resume</h1>
            <p className="mt-2 text-sm leading-relaxed text-mist">JobPilot AI uses your resume to analyse matches and tailor applications. You can skip this and upload later.</p>
            <div className="mt-8 flex flex-col items-center rounded-xl border border-dashed border-line bg-ivory/60 px-6 py-10 text-center">
              <span className="mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-paper text-charcoal shadow-soft"><FileText className="h-4 w-4" aria-hidden="true" /></span>
              {resumeName ? <p className="text-sm text-ink">Uploaded: <span className="font-medium">{resumeName}</span></p> : <p className="text-sm text-charcoal">No resume uploaded yet</p>}
              <Button className="mt-4" variant="secondary" size="sm" icon={<Upload className="h-3.5 w-3.5" aria-hidden="true" />} onClick={() => setUploadOpen(true)}>
                {resumeName ? "Upload another" : "Upload resume"}
              </Button>
            </div>
            <div className="mt-8 flex flex-wrap justify-between gap-3">
              <Button variant="ghost" onClick={() => setStep(0)}>Back</Button>
              <div className="flex gap-2">
                <Button variant="secondary" onClick={() => setStep(2)}>Skip</Button>
                <Button variant="primary" onClick={() => setStep(2)} disabled={!resumeName} icon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}>Continue</Button>
              </div>
            </div>
          </Card>
        ) : null}

        {step === 2 ? (
          <Card className="p-6 sm:p-8">
            <h1 className="font-serif text-2xl text-ink">You're ready{user?.full_name ? `, ${user.full_name.split(" ")[0]}` : ""}</h1>
            <p className="mt-2 text-sm leading-relaxed text-mist">Your workspace is set up. Discovery, matching and the personal agent will work from these choices. Nothing is submitted to an employer without your approval.</p>
            <ul className="mt-6 space-y-3 text-sm text-charcoal">
              <li className="flex items-center gap-2"><Check className="h-4 w-4 text-success" aria-hidden="true" /> Career focus {prefsSupport === "unsupported" ? "not saved (unavailable on this backend)" : "saved"}</li>
              <li className="flex items-center gap-2"><Check className="h-4 w-4 text-success" aria-hidden="true" /> {resumeName ? `Resume ${resumeName} uploaded` : "Resume to be added later"}</li>
            </ul>
            <div className="mt-8 flex flex-wrap justify-between gap-3">
              <Button variant="ghost" onClick={() => setStep(1)}>Back</Button>
              <Button variant="primary" onClick={complete} loading={finish.pending} icon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}>Open my workspace</Button>
            </div>
          </Card>
        ) : null}
      </div>
      <ResumeUploadDialog open={uploadOpen} onClose={() => setUploadOpen(false)} onUploaded={(r) => setResumeName(r.title)} />
    </div>
  );
}
