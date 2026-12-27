import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Bell, CalendarDays, CheckCheck, ChevronLeft, ChevronRight, History, Mic, Search } from "lucide-react";
import { PageContainer, PageHeader } from "../components/layout/AppShell";
import { Button, Card, CardHeader, EmptyState, StatusBadge, Chip, type Tone } from "../components/ui/Primitives";
import { ActivityFeed, FilterSelect, Pagination, SearchInput } from "../components/ui/DataDisplay";
import { QueryBody } from "../components/ui/QueryBody";
import { asList, useAction, useEndpointQuery } from "../hooks/useAsync";
import { useToast } from "../contexts/ToastContext";
import { api, ENDPOINTS } from "../services/api/endpoints";
import type { ActivityEvent, AppNotification, Application, Interview, Severity } from "../types/api";
import { INTERVIEW_TYPE_LABEL, SEVERITY_TONE, formatDateTime, formatTime, isSameDay, relativeTime } from "../utils/format";
import { cn } from "../utils/cn";
import { ScheduleInterviewDialog } from "./applications/ApplicationsPages";

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

/* ---------------- Calendar ---------------- */

interface CalendarEvent {
  id: string;
  date: Date;
  title: string;
  detail: string;
  kind: "interview" | "follow-up";
  to: string;
}

export function CalendarPage() {
  const [cursor, setCursor] = useState(() => {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), 1);
  });
  const [selected, setSelected] = useState<Date>(() => new Date());
  const [scheduleOpen, setScheduleOpen] = useState(false);
  const interviews = useEndpointQuery(ENDPOINTS.interviews, (s) => api.interviews({}, s), []);
  const apps = useEndpointQuery(ENDPOINTS.applications, (s) => api.applications({ page_size: 100 }, s), []);

  const events = useMemo<CalendarEvent[]>(() => {
    const out: CalendarEvent[] = [];
    for (const i of asList<Interview>(interviews.data as Interview[] | { items: Interview[] } | undefined)) {
      if (i.status === "cancelled") continue;
      const d = new Date(i.scheduled_at);
      if (Number.isNaN(d.getTime())) continue;
      out.push({ id: `i-${i.id}`, date: d, title: `${INTERVIEW_TYPE_LABEL[i.interview_type]}${i.company ? ` · ${i.company}` : ""}`, detail: formatTime(i.scheduled_at), kind: "interview", to: i.application_id ? `/applications/${encodeURIComponent(i.application_id)}` : "/interviews" });
    }
    for (const a of asList<Application>(apps.data as Application[] | { items: Application[] } | undefined)) {
      if (!a.next_follow_up_at) continue;
      const d = new Date(a.next_follow_up_at);
      if (Number.isNaN(d.getTime())) continue;
      out.push({ id: `f-${a.id}`, date: d, title: `Follow up · ${a.company}`, detail: a.role, kind: "follow-up", to: `/applications/${encodeURIComponent(a.id)}` });
    }
    return out.sort((x, y) => x.date.getTime() - y.date.getTime());
  }, [interviews.data, apps.data]);

  const monthStart = new Date(cursor.getFullYear(), cursor.getMonth(), 1);
  const offset = (monthStart.getDay() + 6) % 7;
  const gridStart = new Date(monthStart);
  gridStart.setDate(1 - offset);
  const days = Array.from({ length: 42 }, (_, i) => {
    const d = new Date(gridStart);
    d.setDate(gridStart.getDate() + i);
    return d;
  });
  const today = new Date();
  const dayEvents = events.filter((e) => isSameDay(e.date, selected));
  const loading = interviews.status === "loading" || apps.status === "loading" || interviews.status === "checking";

  return (
    <PageContainer wide>
      <PageHeader
        title="Calendar"
        description="Interviews and follow-ups in one view. Events come from your scheduled interviews and application follow-up dates."
        actions={<Button variant="primary" icon={<Mic className="h-4 w-4" aria-hidden="true" />} onClick={() => setScheduleOpen(true)} disabled={interviews.status === "unsupported"}>Schedule interview</Button>}
      />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_340px]">
        <Card padded={false} className="overflow-hidden">
          <div className="flex items-center justify-between gap-3 border-b border-line px-5 py-4">
            <h2 className="font-serif text-xl text-ink" aria-live="polite">{cursor.toLocaleDateString(undefined, { month: "long", year: "numeric" })}</h2>
            <div className="flex items-center gap-1.5">
              <Button size="sm" variant="secondary" onClick={() => { setCursor(new Date(today.getFullYear(), today.getMonth(), 1)); setSelected(today); }}>Today</Button>
              <button type="button" aria-label="Previous month" onClick={() => setCursor(new Date(cursor.getFullYear(), cursor.getMonth() - 1, 1))} className="rounded-lg p-2 text-charcoal hover:bg-stone-soft"><ChevronLeft className="h-4 w-4" aria-hidden="true" /></button>
              <button type="button" aria-label="Next month" onClick={() => setCursor(new Date(cursor.getFullYear(), cursor.getMonth() + 1, 1))} className="rounded-lg p-2 text-charcoal hover:bg-stone-soft"><ChevronRight className="h-4 w-4" aria-hidden="true" /></button>
            </div>
          </div>
          {loading ? (
            <div className="grid grid-cols-7 gap-px bg-line">{Array.from({ length: 35 }).map((_, i) => <div key={i} className="h-20 skeleton-shimmer bg-paper" />)}</div>
          ) : interviews.status === "unsupported" && apps.status === "unsupported" ? (
            <div className="p-6"><EmptyState title="Calendar data is unavailable" description="Neither interviews nor applications are exposed by the connected backend." /></div>
          ) : (
            <div className="overflow-x-auto">
              <div className="grid min-w-[640px] grid-cols-7 gap-px bg-line" role="grid" aria-label="Month calendar">
                {WEEKDAYS.map((w) => (
                  <div key={w} role="columnheader" className="bg-ivory px-2 py-2 text-center text-[11px] font-medium uppercase tracking-wide text-mist">{w}</div>
                ))}
                {days.map((d) => {
                  const inMonth = d.getMonth() === cursor.getMonth();
                  const dayItems = events.filter((e) => isSameDay(e.date, d));
                  const isSelected = isSameDay(d, selected);
                  const isToday = isSameDay(d, today);
                  return (
                    <button
                      key={d.toISOString()}
                      type="button"
                      role="gridcell"
                      aria-selected={isSelected}
                      aria-label={`${d.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })}, ${dayItems.length} events`}
                      onClick={() => setSelected(d)}
                      className={cn("flex min-h-20 flex-col items-stretch gap-1 bg-paper p-1.5 text-left transition-colors hover:bg-ivory/70", !inMonth && "text-mist/60", isSelected && "bg-sage-wash/60 ring-1 ring-inset ring-sage/50")}
                    >
                      <span className={cn("flex h-6 w-6 items-center justify-center self-end rounded-full text-xs tabular", isToday ? "bg-charcoal text-paper" : "text-charcoal")}>{d.getDate()}</span>
                      {dayItems.slice(0, 2).map((e) => (
                        <span key={e.id} className={cn("truncate rounded px-1.5 py-0.5 text-[10px]", e.kind === "interview" ? "bg-sage-wash text-sage-strong" : "bg-warning-soft text-warning")}>{e.title}</span>
                      ))}
                      {dayItems.length > 2 ? <span className="px-1 text-[10px] text-mist">+{dayItems.length - 2} more</span> : null}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </Card>

        <Card>
          <CardHeader title={selected.toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" })} description={dayEvents.length ? `${dayEvents.length} scheduled` : "Nothing scheduled"} />
          {dayEvents.length === 0 ? (
            <EmptyState compact icon={<CalendarDays className="h-4 w-4" aria-hidden="true" />} title="A quiet day" description="Interviews and follow-ups for this date will appear here." />
          ) : (
            <ul className="space-y-3">
              {dayEvents.map((e) => (
                <li key={e.id}>
                  <Link to={e.to} className="block rounded-lg border border-line p-3.5 hover:border-sage-soft">
                    <div className="flex items-center justify-between gap-2">
                      <StatusBadge tone={e.kind === "interview" ? "sage" : "warning"}>{e.kind === "interview" ? "Interview" : "Follow-up"}</StatusBadge>
                      <span className="text-[11px] text-mist tabular">{formatTime(e.date.toISOString())}</span>
                    </div>
                    <p className="mt-2 text-sm font-medium text-ink">{e.title}</p>
                    <p className="mt-0.5 text-xs text-mist">{e.detail}</p>
                  </Link>
                </li>
              ))}
            </ul>
          )}
          <p className="mt-6 text-[11px] leading-relaxed text-mist">Calendar events are derived from your interviews and follow-up dates. External calendar sync appears under Job Sources & Alerts when the backend supports it.</p>
        </Card>
      </div>
      <ScheduleInterviewDialog open={scheduleOpen} onClose={() => setScheduleOpen(false)} onCreated={() => interviews.refetch()} />
    </PageContainer>
  );
}

/* ---------------- Notifications ---------------- */

const SEVERITY_LABEL: Record<Severity, string> = { info: "Update", success: "Success", warning: "Attention", error: "Issue" };

export function NotificationsPage() {
  const [filter, setFilter] = useState<"all" | "unread">("all");
  const toast = useToast();
  const query = useEndpointQuery(ENDPOINTS.notifications, (s) => api.notifications({ unread_only: filter === "unread", page_size: 100 }, s), [filter]);
  const markOne = useAction((id: string) => api.markNotificationRead(id));
  const markAll = useAction(() => api.markAllNotificationsRead());
  const items = asList<AppNotification>(query.data as AppNotification[] | { items: AppNotification[] } | undefined);
  const unread = items.filter((n) => !n.read_at).length;

  const markRead = async (n: AppNotification) => {
    if (n.read_at) return;
    try {
      await markOne.run(n.id);
      query.setData((prev) => asList<AppNotification>(prev as AppNotification[] | { items: AppNotification[] } | undefined).map((x) => (x.id === n.id ? { ...x, read_at: new Date().toISOString() } : x)) as unknown as typeof prev);
    } catch (err) {
      toast.error("Could not mark as read", err instanceof Error ? err.message : undefined);
    }
  };

  const readAll = async () => {
    try {
      await markAll.run();
      query.setData((prev) => asList<AppNotification>(prev as AppNotification[] | { items: AppNotification[] } | undefined).map((x) => ({ ...x, read_at: x.read_at ?? new Date().toISOString() })) as unknown as typeof prev);
      toast.success("All notifications marked as read");
    } catch (err) {
      toast.error("Could not update notifications", err instanceof Error ? err.message : undefined);
    }
  };

  return (
    <PageContainer>
      <PageHeader
        title="Notifications"
        description="Updates about your applications, interviews, automations and job alerts."
        actions={
          <>
            <div role="group" aria-label="Filter notifications" className="inline-flex rounded-lg border border-line bg-paper p-0.5">
              {(["all", "unread"] as const).map((f) => (
                <button key={f} type="button" aria-pressed={filter === f} onClick={() => setFilter(f)} className={cn("h-8 rounded-md px-3 text-xs font-medium capitalize", filter === f ? "bg-stone text-ink" : "text-mist hover:text-ink")}>{f}</button>
              ))}
            </div>
            <Button variant="secondary" icon={<CheckCheck className="h-4 w-4" aria-hidden="true" />} onClick={readAll} loading={markAll.pending} disabled={!unread || query.status !== "ready"}>Mark all read</Button>
          </>
        }
      />
      <QueryBody query={query} spec={ENDPOINTS.notifications} feature="Notifications" skeleton="list" isEmpty={() => items.length === 0} empty={<Card><EmptyState icon={<Bell className="h-5 w-5" aria-hidden="true" />} title={filter === "unread" ? "No unread notifications" : "You're all caught up"} description="Important updates will appear here as they happen." /></Card>}>
        {() => (
          <ul className="divide-y divide-line overflow-hidden rounded-xl border border-line bg-paper" aria-label="Notifications">
            {items.map((n) => (
              <li key={n.id}>
                <button type="button" onClick={() => markRead(n)} className={cn("flex w-full items-start gap-4 px-5 py-4 text-left transition-colors hover:bg-ivory/60", !n.read_at && "bg-sage-wash/25")}>
                  <span className={cn("mt-1.5 h-2 w-2 shrink-0 rounded-full", n.read_at ? "bg-line" : "bg-sage")} aria-hidden="true" />
                  <span className="min-w-0 flex-1">
                    <span className="flex flex-wrap items-center gap-2">
                      <span className={cn("text-sm", n.read_at ? "text-charcoal" : "font-medium text-ink")}>{n.title}</span>
                      <StatusBadge tone={SEVERITY_TONE[n.severity] as Tone}>{SEVERITY_LABEL[n.severity]}</StatusBadge>
                      {n.category ? <Chip>{n.category}</Chip> : null}
                    </span>
                    {n.message ? <span className="mt-1 block text-xs leading-relaxed text-mist">{n.message}</span> : null}
                    <span className="mt-1.5 block text-[11px] text-mist">{relativeTime(n.created_at)} · {formatDateTime(n.created_at)}</span>
                  </span>
                  {n.link ? <span className="shrink-0 text-xs text-charcoal underline-offset-4">Open</span> : null}
                </button>
              </li>
            ))}
          </ul>
        )}
      </QueryBody>
    </PageContainer>
  );
}

/* ---------------- Activity history ---------------- */

export function ActivityPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [kind, setKind] = useState("");
  const pageSize = 20;
  const query = useEndpointQuery(ENDPOINTS.activity, (s) => api.activity({ page, page_size: pageSize }, s), [page]);
  const items = asList<ActivityEvent>(query.data as ActivityEvent[] | { items: ActivityEvent[] } | undefined);
  const total = Array.isArray(query.data) ? query.data.length : (query.data as { total?: number } | undefined)?.total ?? items.length;
  const kinds = Array.from(new Set(items.map((i) => i.kind))).sort();
  const visible = items.filter((i) => (!kind || i.kind === kind) && (!search.trim() || `${i.title} ${i.detail ?? ""}`.toLowerCase().includes(search.trim().toLowerCase())));

  return (
    <PageContainer>
      <PageHeader title="Activity History" description="A chronological record of changes across your workspace: uploads, status changes, automations and approvals." />
      <div className="mb-5 grid gap-3 md:grid-cols-[minmax(0,1fr)_200px]">
        <SearchInput value={search} onChange={setSearch} placeholder="Search activity" label="Search activity" />
        <FilterSelect label="Activity type" value={kind} onChange={setKind} options={[{ value: "", label: "All types" }, ...kinds.map((k) => ({ value: k, label: k.replace(/[_-]/g, " ") }))]} />
      </div>
      <QueryBody query={query} spec={ENDPOINTS.activity} feature="Activity history" skeleton="lines" skeletonRows={6} isEmpty={() => items.length === 0} empty={<Card><EmptyState icon={<History className="h-5 w-5" aria-hidden="true" />} title="No activity recorded" description="Actions you take in JobPilot AI are logged here for your reference." /></Card>}>
        {() => (
          <Card>
            {visible.length ? (
              <ActivityFeed items={visible.map((ev) => ({ id: ev.id, title: ev.title, detail: ev.detail ? `${ev.detail} · ${ev.kind.replace(/[_-]/g, " ")}` : ev.kind.replace(/[_-]/g, " "), time: formatDateTime(ev.created_at), icon: <Search className="h-3 w-3" aria-hidden="true" /> }))} />
            ) : (
              <EmptyState compact title="No matching activity" description="Try a different search or activity type on this page." />
            )}
          </Card>
        )}
      </QueryBody>
      {query.status === "ready" ? <Pagination page={page} pageSize={pageSize} total={total} onPageChange={setPage} /> : null}
    </PageContainer>
  );
}

