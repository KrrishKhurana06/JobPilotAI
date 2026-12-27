import { useEffect, useMemo, useRef, useState, type DragEvent, type FormEvent } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Copy, Download, Eye, FileSearch, FileText, Pencil, Star, Trash2, Upload, Wand2, CircleCheck, CircleAlert, Lightbulb } from "lucide-react";
import { PageContainer, PageHeader } from "../../components/layout/AppShell";
import { ResumeCard } from "../../components/domain/Cards";
import { Button, Card, CardHeader, EmptyState, FormField, Input, Select, Textarea, ScoreRing, StatusBadge, Chip, LoadingSkeleton, ErrorState, UnavailableState, Tone } from "../../components/ui/Primitives";
import { ConfirmationDialog, Modal } from "../../components/ui/Overlays";
import { ProgressBar, Timeline } from "../../components/ui/DataDisplay";
import { QueryBody } from "../../components/ui/QueryBody";
import { useEndpointQuery, useAction, asList } from "../../hooks/useAsync";
import { useToast } from "../../contexts/ToastContext";
import { useEndpointSupport } from "../../contexts/ApiStatusContext";
import { api, ENDPOINTS, uploadResume } from "../../services/api/endpoints";
import { ApiError } from "../../services/api/client";
import type { Job, Resume, ResumeAnalysis, ResumeOptimization, ResumeVersion } from "../../types/api";
import { formatBytes, formatDateTime, relativeTime } from "../../utils/format";
import { cn } from "../../utils/cn";

const ACCEPTED = ".pdf,.doc,.docx,.txt,.md,.rtf";
const MAX_BYTES = 10 * 1024 * 1024;

function listOf<T>(data: T[] | { items: T[] } | undefined): T[] {
  return asList(data as T[] | { items: T[] } | undefined);
}

function triggerDownload(blob: Blob, fileName: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fileName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 2000);
}

/* ---------------- Upload dialog ---------------- */

export function ResumeUploadDialog({ open, onClose, onUploaded }: { open: boolean; onClose: () => void; onUploaded: (resume: Resume) => void }) {
  const toast = useToast();
  const support = useEndpointSupport(ENDPOINTS.uploadResume);
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [progress, setProgress] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!open) {
      abortRef.current?.abort();
      setFile(null);
      setTitle("");
      setProgress(null);
      setError(null);
    }
  }, [open]);

  const pickFile = (f: File | undefined | null) => {
    if (!f) return;
    const ext = f.name.split(".").pop()?.toLowerCase() ?? "";
    if (!ACCEPTED.split(",").includes(`.${ext}`)) {
      setError("This file type is not supported. Upload a PDF, Word, RTF, TXT or Markdown file.");
      return;
    }
    if (f.size > MAX_BYTES) {
      setError("This file is larger than 10 MB. Export a smaller version and try again.");
      return;
    }
    setError(null);
    setFile(f);
    if (!title) setTitle(f.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " "));
  };

  const onDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    pickFile(e.dataTransfer.files?.[0]);
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Choose a resume file to upload.");
      return;
    }
    const controller = new AbortController();
    abortRef.current = controller;
    setProgress(0);
    setError(null);
    try {
      const resume = await uploadResume(file, title.trim() || file.name, setProgress, controller.signal);
      toast.success("Resume uploaded", "JobPilot AI is parsing it now.");
      onUploaded(resume);
      onClose();
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setProgress(null);
      setError(err instanceof ApiError ? err.message : "The upload failed. Please try again.");
    }
  };

  const uploading = progress !== null && progress < 100 || (progress === 100 && !error && progress !== null);

  return (
    <Modal
      open={open}
      onClose={() => {
        if (progress !== null && progress < 100) return;
        onClose();
      }}
      title="Upload resume"
      description="Your file is stored with your account and parsed to power matching, analysis and tailoring."
      dismissible={!uploading}
      footer={
        support === "unsupported" ? (
          <Button variant="secondary" onClick={onClose}>
            Close
          </Button>
        ) : (
          <>
            <Button variant="secondary" onClick={onClose} disabled={uploading}>
              Cancel
            </Button>
            <Button variant="primary" type="submit" form="upload-resume-form" loading={uploading} disabled={!file}>
              Upload resume
            </Button>
          </>
        )
      }
    >
      {support === "unsupported" ? (
        <UnavailableState feature="Resume upload" spec={ENDPOINTS.uploadResume} compact />
      ) : (
        <form id="upload-resume-form" onSubmit={submit} className="space-y-5">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            className={cn("flex flex-col items-center justify-center rounded-xl border border-dashed px-6 py-8 text-center transition-colors", dragging ? "border-sage bg-sage-wash/50" : "border-line bg-ivory/50")}
          >
            <span className="mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-paper text-charcoal shadow-soft" aria-hidden="true">
              <Upload className="h-4 w-4" />
            </span>
            {file ? (
              <p className="text-sm text-ink">
                <span className="font-medium">{file.name}</span> <span className="text-mist">· {formatBytes(file.size)}</span>
              </p>
            ) : (
              <p className="text-sm text-charcoal">Drag a file here, or choose one from your device</p>
            )}
            <p className="mt-1 text-xs text-mist">PDF, DOCX, RTF, TXT or Markdown · up to 10 MB</p>
            <Button size="sm" variant="secondary" className="mt-4" onClick={() => inputRef.current?.click()} disabled={uploading}>
              {file ? "Choose a different file" : "Choose file"}
            </Button>
            <input ref={inputRef} type="file" accept={ACCEPTED} className="sr-only" aria-label="Resume file" onChange={(e) => pickFile(e.target.files?.[0])} tabIndex={-1} />
          </div>
          <FormField label="Resume name" htmlFor="resume-title" hint="How this version appears in your Resume Studio.">
            <Input id="resume-title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Product design · 2026" />
          </FormField>
          {progress !== null ? (
            <div aria-live="polite">
              <ProgressBar label={progress >= 100 ? "Processing on the server" : "Uploading"} value={progress} />
            </div>
          ) : null}
          {error ? (
            <p role="alert" className="rounded-lg border border-danger/25 bg-danger-soft px-3 py-2 text-xs text-danger">
              {error}
            </p>
          ) : null}
        </form>
      )}
    </Modal>
  );
}

/* ---------------- Resume Studio ---------------- */

const RESUME_SOURCE_LABEL: Record<ResumeVersion["source"], string> = {
  upload: "Uploaded",
  edit: "Edited",
  optimized: "Optimised",
  tailored: "Tailored",
};

function ResumeDetail({ resume, onChanged, onDeleted }: { resume: Resume; onChanged: () => void; onDeleted: () => void }) {
  const toast = useToast();
  const versions = useEndpointQuery(ENDPOINTS.resumeVersions, (s) => api.resumeVersions(resume.id, s), [resume.id]);
  const [preview, setPreview] = useState<string | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<unknown>(null);
  const [editing, setEditing] = useState(false);
  const [summary, setSummary] = useState(resume.summary ?? "");
  const [renameOpen, setRenameOpen] = useState(false);
  const [newTitle, setNewTitle] = useState(resume.title);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const download = useAction(() => api.downloadResume(resume.id));
  const update = useAction((body: Partial<Pick<Resume, "title" | "is_primary" | "summary">>) => api.updateResume(resume.id, body));
  const remove = useAction(() => api.deleteResume(resume.id));
  const navigate = useNavigate();

  useEffect(() => {
    setPreview((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return null;
    });
    setPreviewError(null);
    setSummary(resume.summary ?? "");
    setEditing(false);
    setNewTitle(resume.title);
  }, [resume.id, resume.summary, resume.title]);

  useEffect(() => () => {
    setPreview((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return null;
    });
  }, []);

  const loadPreview = async () => {
    setPreviewLoading(true);
    setPreviewError(null);
    try {
      const blob = await api.downloadResume(resume.id);
      const isPdf = (resume.file_type ?? "").includes("pdf") || (resume.file_name ?? "").toLowerCase().endsWith(".pdf");
      const typed = isPdf ? new Blob([blob], { type: "application/pdf" }) : blob;
      setPreview(URL.createObjectURL(typed));
    } catch (err) {
      setPreviewError(err);
    } finally {
      setPreviewLoading(false);
    }
  };

  const onDownload = async () => {
    try {
      const blob = await download.run();
      triggerDownload(blob, resume.file_name ?? `${resume.title}.pdf`);
    } catch (err) {
      toast.error("Download failed", err instanceof Error ? err.message : undefined);
    }
  };

  const setPrimary = async () => {
    try {
      await update.run({ is_primary: true });
      toast.success("Primary resume updated", `${resume.title} is now used by default for matching.`);
      onChanged();
    } catch (err) {
      toast.error("Could not set primary", err instanceof Error ? err.message : undefined);
    }
  };

  const saveSummary = async () => {
    try {
      await update.run({ summary: summary.trim() || null });
      toast.success("Summary saved");
      setEditing(false);
      onChanged();
    } catch (err) {
      toast.error("Could not save summary", err instanceof Error ? err.message : undefined);
    }
  };

  const rename = async (e: FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    try {
      await update.run({ title: newTitle.trim() });
      toast.success("Resume renamed");
      setRenameOpen(false);
      onChanged();
    } catch (err) {
      toast.error("Could not rename resume", err instanceof Error ? err.message : undefined);
    }
  };

  const doDelete = async () => {
    try {
      await remove.run();
      toast.success("Resume deleted");
      setConfirmDelete(false);
      onDeleted();
    } catch (err) {
      toast.error("Could not delete resume", err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <div className="space-y-6">
      <Card>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-serif text-2xl leading-tight text-ink">{resume.title}</h2>
              {resume.is_primary ? <StatusBadge tone="sage">Primary</StatusBadge> : null}
            </div>
            <p className="mt-1 text-xs text-mist">
              {resume.file_name ?? "No file name"} · {formatBytes(resume.size_bytes)} · Uploaded {formatDateTime(resume.created_at)}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="secondary" icon={<Download className="h-3.5 w-3.5" aria-hidden="true" />} onClick={onDownload} loading={download.pending}>
              Download
            </Button>
            <Button size="sm" variant="secondary" icon={<Pencil className="h-3.5 w-3.5" aria-hidden="true" />} onClick={() => setRenameOpen(true)}>
              Rename
            </Button>
            {!resume.is_primary ? (
              <Button size="sm" variant="secondary" icon={<Star className="h-3.5 w-3.5" aria-hidden="true" />} onClick={setPrimary} loading={update.pending}>
                Set as primary
              </Button>
            ) : null}
            <Button size="sm" variant="danger" icon={<Trash2 className="h-3.5 w-3.5" aria-hidden="true" />} onClick={() => setConfirmDelete(true)}>
              Delete
            </Button>
          </div>
        </div>
        <div className="mt-5 flex flex-wrap gap-2">
          <Button size="sm" variant="soft" icon={<FileSearch className="h-3.5 w-3.5" aria-hidden="true" />} onClick={() => navigate("/resumes/analysis")}>
            Analyse this resume
          </Button>
          <Button size="sm" variant="soft" icon={<Wand2 className="h-3.5 w-3.5" aria-hidden="true" />} onClick={() => navigate("/resumes/optimization")}>
            Tailor to a job
          </Button>
        </div>
        {resume.status === "failed" ? (
          <p role="alert" className="mt-4 flex items-start gap-2 rounded-lg border border-danger/25 bg-danger-soft px-3 py-2 text-xs text-danger">
            <CircleAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            {resume.error_message ?? "The backend could not parse this file. Upload a text-based PDF or DOCX."}
          </p>
        ) : null}
      </Card>

      <Card>
        <CardHeader
          title="Summary"
          description="Used as the headline context when JobPilot AI matches and tailors this resume."
          action={
            editing ? null : (
              <Button size="sm" variant="ghost" icon={<Pencil className="h-3.5 w-3.5" aria-hidden="true" />} onClick={() => setEditing(true)}>
                Edit
              </Button>
            )
          }
        />
        {editing ? (
          <div className="space-y-3">
            <FormField label="Summary" htmlFor="resume-summary">
              <Textarea id="resume-summary" value={summary} onChange={(e) => setSummary(e.target.value)} rows={5} maxLength={2000} />
            </FormField>
            <div className="flex justify-end gap-2">
              <Button size="sm" variant="secondary" onClick={() => { setEditing(false); setSummary(resume.summary ?? ""); }}>
                Cancel
              </Button>
              <Button size="sm" variant="primary" onClick={saveSummary} loading={update.pending}>
                Save summary
              </Button>
            </div>
          </div>
        ) : resume.summary ? (
          <p className="whitespace-pre-line text-sm leading-relaxed text-charcoal">{resume.summary}</p>
        ) : (
          <p className="text-sm text-mist">No summary added. Add one to give matching more context about your focus.</p>
        )}
        {resume.skills?.length ? (
          <div className="mt-5">
            <p className="mb-2 text-xs font-medium text-ink">Skills detected</p>
            <div className="flex flex-wrap gap-1.5">
              {resume.skills.map((s) => (
                <Chip key={s}>{s}</Chip>
              ))}
            </div>
          </div>
        ) : null}
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Version history" description="Each upload, edit and optimisation is kept as a version." />
          <QueryBody query={versions} spec={ENDPOINTS.resumeVersions} feature="Version history" skeleton="lines" isEmpty={(v) => v.length === 0} empty={<p className="py-4 text-sm text-mist">No versions recorded yet.</p>}>
            {(list) => (
              <Timeline
                items={list.map((v) => ({
                  id: v.id,
                  title: `Version ${v.version_number} · ${RESUME_SOURCE_LABEL[v.source]}`,
                  detail: v.note ?? undefined,
                  time: relativeTime(v.created_at),
                  tone: v.source === "optimized" || v.source === "tailored" ? "success" : "sage",
                }))}
              />
            )}
          </QueryBody>
        </Card>

        <Card>
          <CardHeader
            title="Preview"
            description="Rendered in your browser from the stored file."
            action={
              preview ? (
                <Button size="sm" variant="ghost" onClick={() => { URL.revokeObjectURL(preview); setPreview(null); }}>
                  Hide
                </Button>
              ) : null
            }
          />
          {previewLoading ? (
            <LoadingSkeleton variant="lines" rows={4} label="Loading preview" />
          ) : previewError ? (
            <ErrorState error={previewError} compact title="Preview unavailable" onRetry={loadPreview} />
          ) : preview ? (
            <iframe title={`Preview of ${resume.title}`} src={preview} className="h-[520px] w-full rounded-lg border border-line bg-paper" />
          ) : (
            <EmptyState
              compact
              icon={<Eye className="h-4 w-4" aria-hidden="true" />}
              title="Preview not loaded"
              description="Previews load on demand to keep the page light. PDF files render inline; other formats download instead."
              action={
                <Button size="sm" variant="secondary" onClick={loadPreview} disabled={resume.status === "failed"}>
                  Load preview
                </Button>
              }
            />
          )}
        </Card>
      </div>

      <Modal
        open={renameOpen}
        onClose={() => setRenameOpen(false)}
        title="Rename resume"
        size="sm"
        footer={
          <>
            <Button variant="secondary" onClick={() => setRenameOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" type="submit" form="rename-resume-form" loading={update.pending}>
              Save name
            </Button>
          </>
        }
      >
        <form id="rename-resume-form" onSubmit={rename} className="space-y-4">
          <FormField label="Name" htmlFor="rename-resume" required error={!newTitle.trim() ? "A name is required." : null}>
            <Input id="rename-resume" value={newTitle} onChange={(e) => setNewTitle(e.target.value)} data-autofocus />
          </FormField>
        </form>
      </Modal>

      <ConfirmationDialog
        open={confirmDelete}
        tone="danger"
        title="Delete this resume?"
        description={<>“{resume.title}” and its version history will be removed. Applications already tailored from it keep their own copies.</>}
        confirmLabel="Delete resume"
        pending={remove.pending}
        onCancel={() => setConfirmDelete(false)}
        onConfirm={doDelete}
      />
    </div>
  );
}

export function ResumeStudioPage() {
  const { resumeId } = useParams();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const toast = useToast();
  const [uploadOpen, setUploadOpen] = useState(false);
  const resumes = useEndpointQuery(ENDPOINTS.resumes, (s) => api.resumes(s), []);

  useEffect(() => {
    if (params.get("action") === "upload") {
      setUploadOpen(true);
      const next = new URLSearchParams(params);
      next.delete("action");
      setParams(next, { replace: true });
    }
  }, [params, setParams]);

  const items = useMemo(() => listOf<Resume>(resumes.data as Resume[] | { items: Resume[] } | undefined), [resumes.data]);
  const selected = items.find((r) => r.id === resumeId) ?? null;

  const selectResume = (id: string) => navigate(`/resumes/${encodeURIComponent(id)}`);

  const onUploaded = (resume: Resume) => {
    resumes.setData((prev) => {
      const list = listOf<Resume>(prev as Resume[] | { items: Resume[] } | undefined);
      return [resume, ...list.filter((r) => r.id !== resume.id)] as unknown as typeof prev;
    });
    navigate(`/resumes/${encodeURIComponent(resume.id)}`);
  };

  return (
    <PageContainer wide>
      <PageHeader
        title="Resume Studio"
        description="Your resume library. Upload versions, review how they were parsed and keep one primary resume for matching."
        actions={
          <Button variant="primary" icon={<Upload className="h-4 w-4" aria-hidden="true" />} onClick={() => setUploadOpen(true)} disabled={resumes.status === "unsupported"}>
            Upload resume
          </Button>
        }
      />
      <div className="grid gap-6 lg:grid-cols-[minmax(0,340px)_minmax(0,1fr)] xl:grid-cols-[380px_minmax(0,1fr)]">
        <section aria-label="Resume library" className="space-y-3">
          <QueryBody
            query={resumes}
            spec={ENDPOINTS.resumes}
            feature="Resume library"
            skeleton="cards"
            skeletonRows={3}
            isEmpty={(d) => listOf<Resume>(d as Resume[] | { items: Resume[] }).length === 0}
            empty={
              <Card>
                <EmptyState
                  icon={<FileText className="h-5 w-5" aria-hidden="true" />}
                  title="No resumes yet"
                  description="Upload your current resume to unlock matching, analysis and tailored versions."
                  action={
                    <Button variant="primary" size="sm" icon={<Upload className="h-3.5 w-3.5" aria-hidden="true" />} onClick={() => setUploadOpen(true)}>
                      Upload resume
                    </Button>
                  }
                />
              </Card>
            }
          >
            {() => (
              <ul className="space-y-3" aria-label="Resumes">
                {items.map((r) => (
                  <li key={r.id}>
                    <ResumeCard resume={r} selected={selected?.id === r.id} onSelect={() => selectResume(r.id)} />
                  </li>
                ))}
              </ul>
            )}
          </QueryBody>
        </section>

        <section aria-label="Selected resume" className="min-w-0">
          {resumes.status !== "ready" ? null : selected ? (
            <ResumeDetail
              key={selected.id}
              resume={selected}
              onChanged={() => resumes.refetch()}
              onDeleted={() => {
                resumes.setData((prev) => listOf<Resume>(prev as Resume[] | { items: Resume[] } | undefined).filter((r) => r.id !== selected.id) as unknown as typeof prev);
                navigate("/resumes", { replace: true });
              }}
            />
          ) : items.length ? (
            <Card>
              <EmptyState icon={<FileText className="h-5 w-5" aria-hidden="true" />} title="Select a resume" description="Choose a resume from the library to review its details, versions and preview." />
            </Card>
          ) : null}
          {resumeId && resumes.status === "ready" && !selected ? (
            <Card className="mt-0">
              <EmptyState compact title="This resume is no longer available" description="It may have been deleted. Choose another resume from the library." />
            </Card>
          ) : null}
          {resumes.status === "loading" || resumes.status === "checking" ? <LoadingSkeleton variant="detail" label="Loading resume" /> : null}
          {resumes.status === "unsupported" ? <Card><UnavailableState feature="Resume Studio" spec={ENDPOINTS.resumes} /></Card> : null}
        </section>
      </div>
      <ResumeUploadDialog
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        onUploaded={(r) => {
          onUploaded(r);
          toast.info("Resume added to your library");
        }}
      />
    </PageContainer>
  );
}

/* ---------------- Resume Analysis ---------------- */

function useResumeOptions() {
  return useEndpointQuery(ENDPOINTS.resumes, (s) => api.resumes(s), []);
}

function ResumePicker({ value, onChange, resumes }: { value: string; onChange: (id: string) => void; resumes: Resume[] }) {
  return (
    <FormField label="Resume" htmlFor="resume-picker" className="sm:max-w-sm">
      <Select id="resume-picker" value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">Choose a resume</option>
        {resumes.map((r) => (
          <option key={r.id} value={r.id}>
            {r.title}{r.is_primary ? " (primary)" : ""}
          </option>
        ))}
      </Select>
    </FormField>
  );
}

export function ResumeAnalysisPage() {
  const [params, setParams] = useSearchParams();
  const options = useResumeOptions();
  const items = listOf<Resume>(options.data as Resume[] | { items: Resume[] } | undefined);
  const resumeId = params.get("resume") ?? items.find((r) => r.is_primary)?.id ?? items[0]?.id ?? "";
  const analysis = useAction((id: string) => api.analyzeResume(id));
  const [result, setResult] = useState<ResumeAnalysis | null>(null);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    setResult(null);
    setError(null);
  }, [resumeId]);

  const run = async () => {
    if (!resumeId) return;
    setError(null);
    try {
      setResult(await analysis.run(resumeId));
    } catch (err) {
      setError(err);
    }
  };

  return (
    <PageContainer wide>
      <PageHeader title="Resume Analysis" description="Assess how a resume reads to recruiters and applicant tracking systems, with specific, prioritised suggestions." />
      {options.status === "unsupported" ? (
        <Card><UnavailableState feature="Resume analysis" spec={ENDPOINTS.analyzeResume} /></Card>
      ) : (
        <div className="space-y-6">
          <Card>
            <QueryBody query={options} spec={ENDPOINTS.resumes} feature="Resumes" skeleton="lines" isEmpty={() => items.length === 0} empty={<EmptyState compact title="Upload a resume first" description="Analysis runs on a resume in your Resume Studio." />}>
              {() => (
                <div className="flex flex-col gap-4 sm:flex-row sm:items-end">
                  <ResumePicker value={resumeId} onChange={(id) => setParams({ resume: id })} resumes={items} />
                  <Button variant="primary" onClick={run} loading={analysis.pending} disabled={!resumeId} icon={<FileSearch className="h-4 w-4" aria-hidden="true" />}>
                    {result ? "Run analysis again" : "Analyse resume"}
                  </Button>
                </div>
              )}
            </QueryBody>
          </Card>

          {analysis.pending ? <LoadingSkeleton variant="detail" label="Analysing resume" /> : null}
          {error ? <Card><ErrorState error={error} title="Analysis could not be completed" onRetry={run} compact /></Card> : null}
          {!result && !analysis.pending && !error && items.length ? (
            <Card>
              <EmptyState compact icon={<FileSearch className="h-4 w-4" aria-hidden="true" />} title="No analysis yet" description="Run an analysis to see scores, strengths, gaps and suggested edits." />
            </Card>
          ) : null}

          {result ? (
            <div className="grid gap-6 lg:grid-cols-3">
              <Card className="lg:col-span-1">
                <CardHeader title="Scores" description="Overall quality and applicant-tracking readiness" />
                <div className="flex items-center gap-6">
                  <div className="text-center">
                    <ScoreRing score={result.overall_score} size={72} label="Overall score" />
                    <p className="mt-2 text-[11px] text-mist">Overall</p>
                  </div>
                  <div className="text-center">
                    <ScoreRing score={result.ats_score} size={72} label="ATS score" />
                    <p className="mt-2 text-[11px] text-mist">ATS readiness</p>
                  </div>
                </div>
                {result.generated_at ? <p className="mt-5 text-[11px] text-mist">Generated {formatDateTime(result.generated_at)}</p> : null}
              </Card>
              <div className="grid gap-6 lg:col-span-2 md:grid-cols-2">
                <Card>
                  <CardHeader title="Strengths" />
                  {result.strengths.length ? (
                    <ul className="space-y-2.5">
                      {result.strengths.map((s) => (
                        <li key={s} className="flex gap-2.5 text-sm text-charcoal">
                          <CircleCheck className="mt-0.5 h-4 w-4 shrink-0 text-success" aria-hidden="true" />
                          {s}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-mist">No strengths were reported.</p>
                  )}
                </Card>
                <Card>
                  <CardHeader title="Weaknesses" />
                  {result.weaknesses.length ? (
                    <ul className="space-y-2.5">
                      {result.weaknesses.map((s) => (
                        <li key={s} className="flex gap-2.5 text-sm text-charcoal">
                          <CircleAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning" aria-hidden="true" />
                          {s}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-mist">No weaknesses were reported.</p>
                  )}
                </Card>
                <Card className="md:col-span-2">
                  <CardHeader title="Suggested edits" description="Ordered by expected impact" />
                  {result.suggestions.length ? (
                    <ol className="divide-y divide-line">
                      {result.suggestions.map((s, i) => {
                        const tone: Tone = s.priority === "high" ? "danger" : s.priority === "medium" ? "warning" : "neutral";
                        return (
                          <li key={`${s.title}-${i}`} className="flex gap-4 py-4 first:pt-0 last:pb-0">
                            <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-sage" aria-hidden="true" />
                            <div className="min-w-0 flex-1">
                              <div className="flex flex-wrap items-center gap-2">
                                <p className="text-sm font-medium text-ink">{s.title}</p>
                                <StatusBadge tone={tone}>{s.priority} priority</StatusBadge>
                              </div>
                              <p className="mt-1 text-xs leading-relaxed text-mist">{s.detail}</p>
                            </div>
                          </li>
                        );
                      })}
                    </ol>
                  ) : (
                    <p className="text-sm text-mist">No suggestions were generated for this resume.</p>
                  )}
                </Card>
                <Card className="md:col-span-2">
                  <CardHeader title="Keywords detected" description="Terms recruiters and screening systems look for" />
                  {result.keywords.length ? (
                    <div className="flex flex-wrap gap-1.5">
                      {result.keywords.map((k) => (
                        <Chip key={k}>{k}</Chip>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-mist">No keywords were extracted.</p>
                  )}
                </Card>
              </div>
            </div>
          ) : null}
        </div>
      )}
    </PageContainer>
  );
}

/* ---------------- Resume Optimization ---------------- */

export function ResumeOptimizationPage() {
  const [params, setParams] = useSearchParams();
  const options = useResumeOptions();
  const jobs = useEndpointQuery(ENDPOINTS.savedJobs, (s) => api.savedJobs({ page_size: 50 }, s), []);
  const items = listOf<Resume>(options.data as Resume[] | { items: Resume[] } | undefined);
  const jobItems: Job[] = listOf<Job>(jobs.data as Job[] | { items: Job[] } | undefined);
  const [resumeId, setResumeId] = useState(params.get("resume") ?? "");
  const [jobId, setJobId] = useState(params.get("job") ?? "");
  const [result, setResult] = useState<ResumeOptimization | null>(null);
  const optimise = useAction((rid: string, jid?: string) => api.optimizeResume(rid, jid));
  const toast = useToast();
  const effectiveResume = resumeId || items.find((r) => r.is_primary)?.id || items[0]?.id || "";

  useEffect(() => {
    setParams((prev) => {
      const next = new URLSearchParams(prev);
      if (effectiveResume) next.set("resume", effectiveResume);
      if (jobId) next.set("job", jobId);
      else next.delete("job");
      return next;
    }, { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [effectiveResume, jobId]);

  const run = async () => {
    setResult(null);
    try {
      setResult(await optimise.run(effectiveResume, jobId || undefined));
    } catch (err) {
      toast.error("Tailoring failed", err instanceof Error ? err.message : undefined);
    }
  };

  const copyText = async () => {
    const text = result?.tailored_text ?? "";
    try {
      await navigator.clipboard.writeText(text);
      toast.success("Copied tailored text");
    } catch {
      toast.error("Copy failed", "Select the text and copy it manually.");
    }
  };

  return (
    <PageContainer wide>
      <PageHeader title="Resume Optimization" description="Generate a version of your resume tailored to a specific role. Review every change before you use it." />
      {options.status === "unsupported" ? (
        <Card><UnavailableState feature="Resume optimisation" spec={ENDPOINTS.optimizeResume} /></Card>
      ) : (
        <div className="grid gap-6 xl:grid-cols-[minmax(0,360px)_minmax(0,1fr)]">
          <div className="space-y-6">
            <Card>
              <CardHeader title="Inputs" description="Choose a base resume and, optionally, a saved role to tailor towards." />
              <QueryBody query={options} spec={ENDPOINTS.resumes} feature="Resumes" skeleton="lines" isEmpty={() => items.length === 0} empty={<EmptyState compact title="Upload a resume first" description="Tailoring needs a base resume." />}>
                {() => (
                  <div className="space-y-5">
                    <ResumePicker value={effectiveResume} onChange={setResumeId} resumes={items} />
                    <FormField label="Target role" htmlFor="opt-job" hint={jobs.status === "unsupported" ? "Saved jobs are not exposed by this backend. The resume is tailored generally." : "Optional. Choose a saved role to tailor against."}>
                      <Select id="opt-job" value={jobId} onChange={(e) => setJobId(e.target.value)} disabled={jobs.status !== "ready"}>
                        <option value="">General tailoring (no specific role)</option>
                        {jobItems.map((j) => (
                          <option key={j.id} value={j.id}>
                            {j.title} · {j.company}
                          </option>
                        ))}
                      </Select>
                    </FormField>
                    <Button variant="primary" block onClick={run} loading={optimise.pending} disabled={!effectiveResume} icon={<Wand2 className="h-4 w-4" aria-hidden="true" />}>
                      Generate tailored version
                    </Button>
                    <p className="text-xs leading-relaxed text-mist">Nothing is sent to employers. The tailored version is saved to the resume’s history only if the backend records it.</p>
                  </div>
                )}
              </QueryBody>
            </Card>
          </div>

          <div className="min-w-0 space-y-6">
            {optimise.pending ? <LoadingSkeleton variant="detail" label="Tailoring resume" /> : null}
            {!result && !optimise.pending ? (
              <Card>
                <EmptyState icon={<Wand2 className="h-5 w-5" aria-hidden="true" />} title="No tailored version yet" description="Generate a version to see each proposed change side by side. You decide which changes to keep." />
              </Card>
            ) : null}
            {result ? (
              <>
                <Card>
                  <CardHeader
                    title="Proposed changes"
                    description={`${result.changes.length} ${result.changes.length === 1 ? "change" : "changes"} proposed · review before use`}
                    action={
                      result.tailored_text ? (
                        <Button size="sm" variant="secondary" icon={<Copy className="h-3.5 w-3.5" aria-hidden="true" />} onClick={copyText}>
                          Copy tailored text
                        </Button>
                      ) : null
                    }
                  />
                  {result.changes.length ? (
                    <ul className="space-y-4">
                      {result.changes.map((c, i) => (
                        <li key={`${c.section}-${i}`} className="rounded-lg border border-line p-4">
                          <p className="text-xs font-medium uppercase tracking-wide text-mist">{c.section}</p>
                          <div className="mt-3 grid gap-3 md:grid-cols-2">
                            <div>
                              <p className="mb-1 text-[11px] text-mist">Before</p>
                              <p className="rounded-md bg-danger-soft/50 px-3 py-2 text-xs leading-relaxed text-charcoal line-through decoration-danger/40">{c.before || "—"}</p>
                            </div>
                            <div>
                              <p className="mb-1 text-[11px] text-mist">After</p>
                              <p className="rounded-md bg-success-soft/70 px-3 py-2 text-xs leading-relaxed text-ink">{c.after}</p>
                            </div>
                          </div>
                          {c.reason ? <p className="mt-3 text-xs text-mist">Why: {c.reason}</p> : null}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-mist">The backend did not propose any section-level changes.</p>
                  )}
                </Card>
                {result.tailored_text ? (
                  <Card>
                    <CardHeader title="Tailored text" description="Full text as generated. Verify facts before you use it." />
                    <div className="max-h-96 overflow-y-auto whitespace-pre-line rounded-lg bg-ivory p-4 text-sm leading-relaxed text-charcoal scroll-quiet">{result.tailored_text}</div>
                  </Card>
                ) : null}
                {result.cover_letter ? (
                  <Card>
                    <CardHeader title="Cover letter draft" description="Generated alongside the tailored resume" />
                    <div className="whitespace-pre-line text-sm leading-relaxed text-charcoal">{result.cover_letter}</div>
                  </Card>
                ) : null}
              </>
            ) : null}
          </div>
        </div>
      )}
    </PageContainer>
  );
}

