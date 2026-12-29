import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { Building2, ClipboardList, Hourglass, Mic, Plus, Search, Sparkles, Video, History, Play, MicOff } from "lucide-react";
import { PageContainer, PageHeader } from "../components/layout/AppShell";
import { InterviewCard } from "../components/domain/Cards";
import { Button, Card, CardHeader, EmptyState, FormField, Input, Select, Textarea, StatusBadge, UnavailableState, ScoreRing, ErrorState, LoadingSkeleton, Chip } from "../components/ui/Primitives";
import { Modal, Tabs, type TabItem } from "../components/ui/Overlays";
import { ProgressBar, StatCard, Timeline } from "../components/ui/DataDisplay";
import { QueryBody } from "../components/ui/QueryBody";
import { asList, useAction, useEndpointQuery } from "../hooks/useAsync";
import { useToast } from "../contexts/ToastContext";
import { useEndpointSupport } from "../contexts/ApiStatusContext";
import { api, ENDPOINTS } from "../services/api/endpoints";
import { ApiError } from "../services/api/client";
import type { AnswerEvaluation, Interview, InterviewSession, InterviewType, PrepQuestion } from "../types/api";
import { INTERVIEW_TYPE_LABEL, formatDateTime, relativeTime } from "../utils/format";
import { cn } from "../utils/cn";
import { ScheduleInterviewDialog } from "./applications/ApplicationsPages";

type Tab = "sessions" | "practice" | "research" | "history";

const TABS: TabItem[] = [
  { id: "sessions", label: "Sessions", icon: <ClipboardList className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "practice", label: "Practice & mock", icon: <Mic className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "research", label: "Company research", icon: <Building2 className="h-3.5 w-3.5" aria-hidden="true" /> },
  { id: "history", label: "History", icon: <History className="h-3.5 w-3.5" aria-hidden="true" /> },
];

function listOf<T>(data: T[] | { items: T[] } | undefined): T[] {
  return asList(data);
}

function CreateSessionDialog({ open, onClose, onCreated }: { open: boolean; onClose: () => void; onCreated: (s: InterviewSession) => void }) {
  const toast = useToast();
  const [form, setForm] = useState({ title: "", interview_type: "technical" as InterviewType, company: "", role: "" });
  const [touched, setTouched] = useState(false);
  const create = useAction((body: Parameters<typeof api.createInterviewSession>[0]) => api.createInterviewSession(body));
  useEffect(() => {
    if (open) {
      setForm({ title: "", interview_type: "technical", company: "", role: "" });
      setTouched(false);
      create.reset();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);
  const missing = !form.title.trim();
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (missing) return;
    try {
      const s = await create.run({ title: form.title.trim(), interview_type: form.interview_type, company: form.company.trim() || undefined, role: form.role.trim() || undefined });
      toast.success("Practice session created", s.title);
      onCreated(s);
      onClose();
    } catch {
      /* inline */
    }
  };
  return (
    <Modal open={open} onClose={onClose} title="New practice session" description="Sessions group your questions, answers and evaluations."
      footer={<><Button variant="secondary" onClick={onClose} disabled={create.pending}>Cancel</Button><Button variant="primary" type="submit" form="session-form" loading={create.pending}>Create session</Button></>}>
      <form id="session-form" onSubmit={submit} noValidate className="grid gap-5 sm:grid-cols-2">
        <FormField label="Session title" htmlFor="ss-title" required error={touched && missing ? "Give the session a title." : null} className="sm:col-span-2">
          <Input id="ss-title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} data-autofocus placeholder="e.g. Staff engineer · system design" />
        </FormField>
        <FormField label="Interview format" htmlFor="ss-type">
          <Select id="ss-type" value={form.interview_type} onChange={(e) => setForm({ ...form, interview_type: e.target.value as InterviewType })}>
            {(Object.keys(INTERVIEW_TYPE_LABEL) as InterviewType[]).map((t) => <option key={t} value={t}>{INTERVIEW_TYPE_LABEL[t]}</option>)}
          </Select>
        </FormField>
        <FormField label="Company" htmlFor="ss-company"><Input id="ss-company" value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} /></FormField>
        <FormField label="Role" htmlFor="ss-role" className="sm:col-span-2"><Input id="ss-role" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} /></FormField>
        {create.error ? <p role="alert" className="text-xs text-danger sm:col-span-2">{create.error instanceof ApiError ? create.error.message : "Could not create the session."}</p> : null}
      </form>
    </Modal>
  );
}

function PracticePanel({ sessions, initialSessionId }: { sessions: InterviewSession[]; initialSessionId: string }) {
  const toast = useToast();
  const [sessionId, setSessionId] = useState(initialSessionId || sessions[0]?.id || "");
  const [mode, setMode] = useState<"practice" | "mock">("practice");
  const [activeIndex, setActiveIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [evaluations, setEvaluations] = useState<Record<string, AnswerEvaluation>>({});
  const questions = useEndpointQuery(ENDPOINTS.sessionQuestions, sessionId ? (s) => api.sessionQuestions(sessionId, s) : null, [sessionId]);
  const generate = useAction(() => api.generateQuestions(sessionId));
  const generateQuestionsForSession = useAction(() => api.generateQuestionsForSession(sessionId));
  const evaluate = useAction((sessionId: string, questionId: string, answerText: string) => api.evaluateAnswer(sessionId, questionId, answerText));
  const recording = useEndpointSupport(ENDPOINTS.evaluateAnswer);
  const list: PrepQuestion[] = (questions.data as PrepQuestion[] | undefined) ?? [];
  const active = list[activeIndex];
  const [evaluating, setEvaluating] = useState(false);

  useEffect(() => {
    if (sessionId && !sessions.find((s) => s.id === sessionId)) setSessionId(sessions[0]?.id ?? "");
    setActiveIndex(0);
  }, [sessions, sessionId]);

  const doGenerate = async () => {
    try {
      const generated = await generate.run();
      questions.setData(generated);
      setActiveIndex(0);
      toast.success("Questions generated", `${generated.length} questions ready to practise`);
    } catch (err) {
      toast.error("Could not generate questions", err instanceof Error ? err.message : undefined);
    }
  };

  const doGenerateQuestionsForSession = async () => {
    try {
      const result = await generateQuestionsForSession.run();
      // Result shape: {
      //   generated_count, questions: PrepQuestion[], session_id, interview_type, difficulty,
      //   new_count, duplicate_count
      // }
      const questionsArray = result.questions as PrepQuestion[];
      const newCount = result.new_count ?? 0;
      const duplicateCount = result.duplicate_count ?? 0;
      if (questionsArray.length > 0) {
        questions.setData(questionsArray);
        setActiveIndex(0);
        if (duplicateCount > 0) {
          toast.success("Questions generated (idempotent)", `${newCount} new + ${duplicateCount} existing questions ready to practise`);
        } else {
          toast.success("Questions generated", `${newCount} new questions ready to practise`);
        }
      } else {
        toast.info("No questions generated", "The backend returned no questions.");
      }
    } catch (err) {
      toast.error("Could not generate questions", err instanceof Error ? err.message : undefined);
    }
  };

  const submitAnswer = async () => {
    if (!active || !answers[active.id]?.trim()) return;
    setEvaluating(true);
    try {
      const ev = await evaluate.run(sessionId, active.id, answers[active.id].trim());
      setEvaluations((prev) => ({ ...prev, [active.id]: ev }));
    } catch (err) {
      toast.error("Evaluation unavailable", err instanceof Error ? err.message : undefined);
    } finally {
      setEvaluating(false);
    }
  };

  if (sessions.length === 0) {
    return <Card><EmptyState icon={<Mic className="h-5 w-5" aria-hidden="true" />} title="Create a session to practise" description="Sessions hold the questions and answers you rehearse for a specific interview." /></Card>;
  }

  const answeredCount = list.filter((q) => evaluations[q.id]).length;

  return (
    <div className="grid gap-6 xl:grid-cols-[300px_minmax(0,1fr)]">
      <Card className="space-y-5">
        <FormField label="Session" htmlFor="practice-session">
          <Select id="practice-session" value={sessionId} onChange={(e) => setSessionId(e.target.value)}>
            {sessions.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
          </Select>
        </FormField>
        <div role="group" aria-label="Practice mode" className="grid grid-cols-2 gap-1 rounded-lg border border-line bg-ivory p-1">
          {(["practice", "mock"] as const).map((m) => (
            <button key={m} type="button" aria-pressed={mode === m} onClick={() => setMode(m)} className={cn("h-8 rounded-md text-xs font-medium capitalize transition-colors", mode === m ? "bg-paper text-ink shadow-soft" : "text-mist hover:text-ink")}>
              {m === "practice" ? "Practice" : "Mock interview"}
            </button>
          ))}
        </div>
        <p className="text-xs leading-relaxed text-mist">{mode === "practice" ? "Work through questions at your own pace and get feedback after each answer." : "Answer questions in sequence, as in a real interview. Feedback is shown at the end."}</p>
        {list.length > 0 ? <ProgressBar label="Answered" value={list.length ? (answeredCount / list.length) * 100 : 0} /> : null}
        <div>
          <Button variant="primary" block onClick={doGenerate} loading={generate.pending} disabled={!sessionId || questions.status === "unsupported"} icon={<Sparkles className="h-3.5 w-3.5" aria-hidden="true" />}>
            {list.length ? "Regenerate questions" : "Generate questions"}
          </Button>
          <Button variant="secondary" block onClick={doGenerateQuestionsForSession} disabled={!sessionId || questions.status === "unsupported"} icon={<Plus className="h-3.5 w-3.5" aria-hidden="true" />}>
            {list.length ? "Regenerate questions (session)" : "Generate questions (session)"}
          </Button>
        </div>
        <div className="border-t border-line pt-5">
          <p className="mb-3 text-xs font-medium text-ink">Answer recording</p>
          {recording === "unsupported" ? (
            <UnavailableState feature="Answer recording" spec={ENDPOINTS.evaluateAnswer} compact />
          ) : (
            <p className="flex items-start gap-2 text-xs leading-relaxed text-mist"><MicOff className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />Answers are typed in this version. Audio recording is shown only when the backend stores and evaluates recordings.</p>
          )}
        </div>
      </Card>

      <div className="min-w-0 space-y-6">
        <QueryBody query={questions} spec={ENDPOINTS.sessionQuestions} feature="Questions" skeleton="lines" isEmpty={() => list.length === 0} empty={
          <Card><EmptyState icon={<Sparkles className="h-5 w-5" aria-hidden="true" />} title="No questions yet" description="Generate questions for this session. They are based on the session’s role, company and format." /></Card>
        }>
          {() => active ? (
            <>
              <Card>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <p className="text-xs text-mist tabular">Question {activeIndex + 1} of {list.length}</p>
                  <div className="flex flex-wrap gap-2">
                    {active.category ? <Chip>{active.category}</Chip> : null}
                    {active.difficulty ? <StatusBadge tone={active.difficulty === "hard" ? "danger" : active.difficulty === "medium" ? "warning" : "success"}>{active.difficulty}</StatusBadge> : null}
                  </div>
                </div>
                <h2 className="mt-4 font-serif text-xl leading-snug text-ink">{active.text}</h2>
                {mode === "practice" && active.suggested_approach ? (
                  <details className="mt-4 rounded-lg bg-ivory p-4 text-sm text-charcoal">
                    <summary className="cursor-pointer text-xs font-medium text-ink">Suggested approach</summary>
                    <p className="mt-2 leading-relaxed">{active.suggested_approach}</p>
                  </details>
                ) : null}
                <div className="mt-5">
                  <FormField label="Your answer" htmlFor="answer-text" hint="Structure it with a situation, action and result where relevant.">
                    <Textarea id="answer-text" rows={7} value={answers[active.id] ?? ""} onChange={(e) => setAnswers({ ...answers, [active.id]: e.target.value })} maxLength={6000} />
                  </FormField>
                </div>
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex gap-2">
                    <Button variant="secondary" size="sm" disabled={activeIndex === 0} onClick={() => setActiveIndex((i) => i - 1)}>Previous</Button>
                    <Button variant="secondary" size="sm" disabled={activeIndex >= list.length - 1} onClick={() => setActiveIndex((i) => i + 1)}>Next question</Button>
                  </div>
                  {evaluate.error ? null : null}
                  <Button variant="primary" size="sm" onClick={submitAnswer} loading={evaluating} disabled={!answers[active.id]?.trim() || evaluate.pending || evaluating || recording === "unsupported"} icon={<Play className="h-3.5 w-3.5" aria-hidden="true" />}>
                    {mode === "mock" ? "Save answer" : "Get feedback"}
                  </Button>
                </div>
                {recording === "unsupported" ? <p className="mt-3 text-xs text-mist">Feedback is unavailable because the backend does not expose answer evaluation.</p> : null}
              </Card>
              {evaluations[active.id] && mode === "practice" ? <EvaluationCard evaluation={evaluations[active.id]} /> : null}
              {mode === "mock" && activeIndex === list.length - 1 && answeredCount === list.length ? (
                <Card>
                  <CardHeader title="Mock interview complete" description="Feedback for each answer you submitted" />
                  <div className="space-y-4">
                    {list.map((q) => evaluations[q.id] ? (
                      <div key={q.id} className="rounded-lg border border-line p-4">
                        <p className="text-sm font-medium text-ink">{q.text}</p>
                        <div className="mt-2 flex items-center gap-3"><ScoreRing score={evaluations[q.id].score} size={36} /><span className="text-xs text-mist">{evaluations[q.id].feedback ?? ""}</span></div>
                      </div>
                    ) : null)}
                  </div>
                </Card>
              ) : null}
            </>
          ) : null}
        </QueryBody>
      </div>
    </div>
  );
}

function EvaluationCard({ evaluation }: { evaluation: AnswerEvaluation }) {
  return (
    <Card>
      <div className="flex items-start gap-5">
        <ScoreRing score={evaluation.score} size={64} label={`Answer score ${evaluation.score} out of 100`} />
        <div className="min-w-0">
          <p className="text-sm font-medium text-ink">AI feedback</p>
          <p className="mt-1 text-xs text-mist">Generated by the backend. Use it as a guide, not a verdict.</p>
          {evaluation.feedback ? <p className="mt-3 text-sm leading-relaxed text-charcoal">{evaluation.feedback}</p> : null}
        </div>
      </div>
      <div className="mt-6 grid gap-6 md:grid-cols-2">
        <div>
          <p className="mb-2 text-xs font-medium text-ink">Strengths</p>
          <ul className="space-y-2 text-sm text-charcoal">{evaluation.strengths.map((s) => <li key={s} className="flex gap-2"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-success" aria-hidden="true" />{s}</li>)}</ul>
        </div>
        <div>
          <p className="mb-2 text-xs font-medium text-ink">To improve</p>
          <ul className="space-y-2 text-sm text-charcoal">{evaluation.improvements.map((s) => <li key={s} className="flex gap-2"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-warning" aria-hidden="true" />{s}</li>)}</ul>
        </div>
      </div>
    </Card>
  );
}

function ResearchPanel() {
  const [company, setCompany] = useState("");
  const [submitted, setSubmitted] = useState("");
  const support = useEndpointSupport(ENDPOINTS.companyResearch);
  const research = useEndpointQuery(ENDPOINTS.companyResearch, submitted ? (s) => api.companyResearch(submitted, s) : null, [submitted]);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (company.trim()) setSubmitted(company.trim());
  };
  return (
    <div className="grid gap-6 xl:grid-cols-[minmax(0,380px)_minmax(0,1fr)]">
      <Card>
        <CardHeader title="Company research" description="Summaries are generated by the backend from the sources it can access." />
        {support === "unsupported" ? <UnavailableState feature="Company research" spec={ENDPOINTS.companyResearch} compact /> : (
          <form onSubmit={submit} className="space-y-4">
            <FormField label="Company" htmlFor="research-company" required>
              <Input id="research-company" value={company} onChange={(e) => setCompany(e.target.value)} placeholder="e.g. Northwind Analytics" />
            </FormField>
            <Button type="submit" variant="primary" block disabled={!company.trim()} icon={<Search className="h-3.5 w-3.5" aria-hidden="true" />}>Research company</Button>
          </form>
        )}
      </Card>
      <Card>
        {!submitted ? <EmptyState icon={<Building2 className="h-5 w-5" aria-hidden="true" />} title="No company selected" description="Enter a company to see a generated summary to prepare for your interview." /> : (
          <QueryBody query={research} spec={ENDPOINTS.companyResearch} feature="Company research" skeleton="lines" isEmpty={(d) => !d.summary}>
            {(r) => (
              <div className="space-y-4">
                <CardHeader title={submitted} description="AI-generated summary · verify key facts before the interview" />
                <p className="whitespace-pre-line text-sm leading-relaxed text-charcoal">{r.summary}</p>
                {r.sources?.length ? (
                  <div>
                    <p className="mb-2 text-xs font-medium text-ink">Sources reported by the backend</p>
                    <ul className="space-y-1 text-xs text-mist">{r.sources.map((s) => <li key={s} className="truncate">{s}</li>)}</ul>
                  </div>
                ) : null}
              </div>
            )}
          </QueryBody>
        )}
      </Card>
    </div>
  );
}

export function InterviewStudioPage() {
  const [params, setParams] = useSearchParams();
  const tab = (params.get("tab") ?? "sessions") as Tab;
  const [createOpen, setCreateOpen] = useState(false);
  const [scheduleOpen, setScheduleOpen] = useState(false);
  const sessions = useEndpointQuery(ENDPOINTS.interviewSessions, (s) => api.interviewSessions(s), []);
  const interviews = useEndpointQuery(ENDPOINTS.interviews, (s) => api.interviews({ status: "scheduled" }, s), []);
  const sessionList = listOf<InterviewSession>(sessions.data as InterviewSession[] | { items: InterviewSession[] } | undefined);
  const upcoming = listOf<Interview>(interviews.data as Interview[] | { items: Interview[] } | undefined).sort((a, b) => new Date(a.scheduled_at).getTime() - new Date(b.scheduled_at).getTime());
  const scored = sessionList.filter((s) => typeof s.score === "number");
  const avg = scored.length ? Math.round(scored.reduce((sum, s) => sum + (s.score ?? 0), 0) / scored.length) : null;
  const sessionId = params.get("session") ?? "";
  const action = params.get("action");

  useEffect(() => {
    if (action === "new") {
      setCreateOpen(true);
      const next = new URLSearchParams(params);
      next.delete("action");
      setParams(next, { replace: true });
    }
  }, [action, params, setParams]);

  const openPractice = (id: string) => setParams({ tab: "practice", session: id }, { replace: true });

  return (
    <PageContainer wide>
      <PageHeader
        title="Interview Studio"
        description="Prepare for interviews with generated questions, typed practice and feedback. Track sessions, company context and past results."
        actions={
          <>
            <Button variant="secondary" icon={<Video className="h-4 w-4" aria-hidden="true" />} onClick={() => setScheduleOpen(true)} disabled={interviews.status === "unsupported"}>Schedule interview</Button>
            <Button variant="primary" icon={<Plus className="h-4 w-4" aria-hidden="true" />} onClick={() => setCreateOpen(true)} disabled={sessions.status === "unsupported"}>New session</Button>
          </>
        }
      />

      <section aria-label="Interview overview" className="mb-8 grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard label="Practice sessions" value={sessions.status === "ready" ? sessionList.length : "—"} loading={sessions.status === "loading"} icon={<ClipboardList className="h-4 w-4" aria-hidden="true" />} hint={sessions.status === "unsupported" ? "Not exposed by backend" : "Sessions you have created"} />
        <StatCard label="Average score" value={avg ?? "—"} loading={sessions.status === "loading"} icon={<Sparkles className="h-4 w-4" aria-hidden="true" />} hint={avg === null ? "Scores appear after evaluations" : "Across scored sessions"} />
        <StatCard label="Upcoming interviews" value={interviews.status === "ready" ? upcoming.length : "—"} loading={interviews.status === "loading"} icon={<Hourglass className="h-4 w-4" aria-hidden="true" />} hint="Scheduled and not cancelled" />
        <StatCard label="Completed sessions" value={sessions.status === "ready" ? sessionList.filter((s) => s.status === "completed").length : "—"} loading={sessions.status === "loading"} icon={<History className="h-4 w-4" aria-hidden="true" />} hint="Finished practice rounds" />
      </section>

      <Tabs items={TABS} value={tab} onChange={(id) => setParams({ tab: id }, { replace: true })} label="Interview studio sections" className="mb-6" />

      {tab === "sessions" ? (
        <div className="grid gap-8 xl:grid-cols-[minmax(0,1fr)_360px]">
          <section aria-label="Practice sessions" className="space-y-4">
            <h2 className="text-sm font-semibold text-ink">Practice sessions</h2>
            <QueryBody query={sessions} spec={ENDPOINTS.interviewSessions} feature="Interview sessions" skeleton="cards" isEmpty={() => sessionList.length === 0} empty={
              <Card><EmptyState icon={<Mic className="h-5 w-5" aria-hidden="true" />} title="No practice sessions yet" description="Create a session for a specific role or company, then generate questions to rehearse." action={<Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>Create session</Button>} /></Card>
            }>
              {() => (
                <ul className="grid gap-4 md:grid-cols-2">
                  {sessionList.map((s) => (
                    <li key={s.id}>
                      <Card className="flex h-full flex-col gap-4">
                        <div className="flex items-start justify-between gap-3">
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium text-ink">{s.title}</p>
                            <p className="mt-0.5 truncate text-xs text-mist">{[s.company, s.role].filter(Boolean).join(" · ") || "General practice"}</p>
                          </div>
                          {typeof s.score === "number" ? <ScoreRing score={s.score} size={38} /> : null}
                        </div>
                        <div className="flex flex-wrap items-center gap-2 text-[11px] text-mist">
                          {s.interview_type ? <Chip>{INTERVIEW_TYPE_LABEL[s.interview_type]}</Chip> : null}
                          <StatusBadge tone={s.status === "completed" ? "success" : s.status === "in_progress" ? "sage" : "neutral"}>{s.status === "completed" ? "Completed" : s.status === "in_progress" ? "In progress" : "Preparing"}</StatusBadge>
                          <span>{s.question_count ?? 0} questions · {relativeTime(s.created_at)}</span>
                        </div>
                        <div className="mt-auto">
                          <Button size="sm" variant="secondary" onClick={() => openPractice(s.id)} icon={<Play className="h-3.5 w-3.5" aria-hidden="true" />}>Practise</Button>
                        </div>
                      </Card>
                    </li>
                  ))}
                </ul>
              )}
            </QueryBody>
          </section>

          <section aria-label="Upcoming interviews" className="space-y-4">
            <h2 className="text-sm font-semibold text-ink">Upcoming interviews</h2>
            <QueryBody query={interviews} spec={ENDPOINTS.interviews} feature="Upcoming interviews" skeleton="lines" isEmpty={() => upcoming.length === 0} empty={<Card><EmptyState compact icon={<Video className="h-4 w-4" aria-hidden="true" />} title="Nothing scheduled" description="Interviews added to an application appear here." /></Card>}>
              {() => (
                <div className="space-y-3">
                  {upcoming.slice(0, 5).map((i) => (
                    <InterviewCard key={i.id} interview={i} actions={<Button size="sm" variant="ghost" onClick={() => setParams({ tab: "research" }, { replace: true })}>Research</Button>} />
                  ))}
                </div>
              )}
            </QueryBody>
          </section>
        </div>
      ) : null}

      {tab === "practice" ? (
        sessions.status === "ready" ? (
          <PracticePanel sessions={sessionList} initialSessionId={sessionId} />
        ) : (
            sessions.status === "unsupported" ? (
            <Card><UnavailableState feature="Practice sessions" spec={ENDPOINTS.interviewSessions} /></Card>
          ) : sessions.status === "error" ? (
            <Card><ErrorState error={sessions.error} onRetry={sessions.refetch} title="Sessions could not be loaded" /></Card>
          ) : (
            <LoadingSkeleton variant="detail" label="Loading sessions" />
          )
        )
      ) : null}

      {tab === "research" ? <ResearchPanel /> : null}

      {tab === "history" ? (
        <section aria-label="Interview history" className="space-y-6">
          <Card>
            <CardHeader title="Practice history" description="Sessions in the order they were created" />
            <QueryBody query={sessions} spec={ENDPOINTS.interviewSessions} feature="Interview history" skeleton="lines" isEmpty={() => sessionList.length === 0} empty={<EmptyState compact title="No history yet" description="Completed practice sessions will appear here." />}>
              {() => (
                <Timeline items={[...sessionList].sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()).map((s) => ({ id: s.id, title: s.title, detail: `${s.status.replace("_", " ")}${typeof s.score === "number" ? ` · score ${s.score}` : ""}`, time: formatDateTime(s.created_at), tone: s.status === "completed" ? "success" : "sage" }))} />
              )}
            </QueryBody>
          </Card>
        </section>
      ) : null}

      <CreateSessionDialog open={createOpen} onClose={() => setCreateOpen(false)} onCreated={(s) => { sessions.setData((prev) => [s, ...listOf<InterviewSession>(prev as InterviewSession[] | { items: InterviewSession[] } | undefined)] as unknown as typeof prev); openPractice(s.id); }} />
      <ScheduleInterviewDialog open={scheduleOpen} onClose={() => setScheduleOpen(false)} onCreated={() => interviews.refetch()} />
    </PageContainer>
  );
}

