import { Link, useNavigate } from "react-router-dom";
import { Activity, Bell, BriefcaseBusiness, CalendarClock, Compass, FileText, Kanban, Sparkles, Bookmark, Mic } from "lucide-react";
import { PageContainer, PageHeader } from "../components/layout/AppShell";
import { useAuth } from "../contexts/AuthContext";
import { useEndpointQuery, asList, asTotal } from "../hooks/useAsync";
import { api, ENDPOINTS } from "../services/api/endpoints";
import { ActivityFeed, ProgressBar, StatCard } from "../components/ui/DataDisplay";
import { Button, Card, CardHeader, EmptyState, StatusBadge } from "../components/ui/Primitives";
import { QueryBody } from "../components/ui/QueryBody";
import { APPLICATION_STATUS, INTERVIEW_TYPE_LABEL, formatDateTime, relativeTime, SEVERITY_TONE } from "../utils/format";
import type { Application, ApplicationStatus, Interview, Severity } from "../types/api";
import { APPLICATION_STATUS_ORDER } from "../services/api/endpoints";
import { cn } from "../utils/cn";

function greeting(): string {
  const h = new Date().getHours();
  if (h < 12) return "Good morning";
  if (h < 18) return "Good afternoon";
  return "Good evening";
}

const ACTIVE_STATUSES: ApplicationStatus[] = ["applied", "screening", "interviewing", "offer"];

/* Restrained tonal palette for the pipeline bar: stone and sage only. */
const PIPELINE_SHADE: Record<ApplicationStatus, string> = {
  saved: "bg-stone",
  applied: "bg-sage-soft",
  screening: "bg-sage",
  interviewing: "bg-charcoal/70",
  offer: "bg-success",
  rejected: "bg-danger/50",
  withdrawn: "bg-mist/40",
};

export function CommandCenterPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const firstName = (user?.full_name || user?.email || "").split(/[\s@]/)[0];

  const applications = useEndpointQuery(ENDPOINTS.applications, (s) => api.applications({ page_size: 100 }, s), []);
  const interviews = useEndpointQuery(ENDPOINTS.interviews, (s) => api.interviews({ status: "scheduled" }, s), []);
  const saved = useEndpointQuery(ENDPOINTS.savedJobs, (s) => api.savedJobs({ page_size: 1 }, s), []);
  const resumes = useEndpointQuery(ENDPOINTS.resumes, (s) => api.resumes(s), []);
  const recommendations = useEndpointQuery(ENDPOINTS.recommendations, (s) => api.recommendations(s), []);
  const notifications = useEndpointQuery(ENDPOINTS.notifications, (s) => api.notifications({ page_size: 5 }, s), []);
  const activity = useEndpointQuery(ENDPOINTS.activity, (s) => api.activity({ page_size: 6 }, s), []);

  const appItems: Application[] = asList(applications.data);
  const counts = APPLICATION_STATUS_ORDER.reduce<Record<ApplicationStatus, number>>((acc, s) => {
    acc[s] = appItems.filter((a) => a.status === s).length;
    return acc;
  }, { saved: 0, applied: 0, screening: 0, interviewing: 0, offer: 0, rejected: 0, withdrawn: 0 });
  const totalApps = appItems.length;
  const activeCount = appItems.filter((a) => ACTIVE_STATUSES.includes(a.status)).length;
  const responses = counts.screening + counts.interviewing + counts.offer + counts.rejected;
  const responseRate = counts.applied + counts.screening + counts.interviewing + counts.offer + counts.rejected > 0 ? Math.round((responses / (counts.applied + counts.screening + counts.interviewing + counts.offer + counts.rejected)) * 100) : 0;

  const upcoming: Interview[] = asList(interviews.data)
    .filter((i) => new Date(i.scheduled_at).getTime() >= Date.now() - 3600_000)
    .sort((a, b) => new Date(a.scheduled_at).getTime() - new Date(b.scheduled_at).getTime())
    .slice(0, 5);

  const firstInterviewCount = asTotal(interviews.data);
  const aggregateLoading = applications.status === "loading" || applications.status === "checking";

  return (
    <PageContainer wide>
      <PageHeader
        eyebrow={new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}
        title={firstName ? `${greeting()}, ${firstName}` : greeting()}
        description="Your search at a glance: where things stand, what needs attention next, and what the system recommends."
        actions={
          <>
            <Button variant="secondary" icon={<Compass className="h-4 w-4" aria-hidden="true" />} onClick={() => navigate("/jobs")}>
              Discover jobs
            </Button>
            <Button variant="primary" icon={<Kanban className="h-4 w-4" aria-hidden="true" />} onClick={() => navigate("/applications?action=new")}>
              Add application
            </Button>
          </>
        }
      />

      <section aria-label="Key figures" className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard label="Active applications" value={applications.status === "ready" ? activeCount : "—"} loading={aggregateLoading} hint={applications.status === "ready" ? `${totalApps} tracked in total` : applications.status === "unsupported" ? "Not exposed by backend" : "Across applied and interviewing"} icon={<Kanban className="h-4 w-4" aria-hidden="true" />} />
        <StatCard label="Upcoming interviews" value={interviews.status === "ready" ? firstInterviewCount : "—"} loading={interviews.status === "loading"} hint={interviews.status === "unsupported" ? "Not exposed by backend" : "Scheduled and not yet completed"} icon={<Mic className="h-4 w-4" aria-hidden="true" />} />
        <StatCard label="Saved jobs" value={saved.status === "ready" ? asTotal(saved.data as never) : "—"} loading={saved.status === "loading"} hint={saved.status === "unsupported" ? "Not exposed by backend" : "Ready to review or apply"} icon={<Bookmark className="h-4 w-4" aria-hidden="true" />} />
        <StatCard label="Resume versions" value={resumes.status === "ready" ? asTotal(resumes.data) : "—"} loading={resumes.status === "loading"} hint={resumes.status === "unsupported" ? "Not exposed by backend" : "Uploaded and parsed resumes"} icon={<FileText className="h-4 w-4" aria-hidden="true" />} />
      </section>

      <div className="mt-6 grid gap-6 xl:grid-cols-3">
        <div className="space-y-6 xl:col-span-2">
          <Card>
            <CardHeader
              title="Application pipeline"
              description={applications.status === "ready" ? `${totalApps} applications · ${responseRate}% response rate` : "Status across your tracked applications"}
              action={
                <Link to="/applications" className="text-xs font-medium text-charcoal underline-offset-4 hover:underline">
                  Open pipeline
                </Link>
              }
            />
            <QueryBody
              query={applications}
              spec={ENDPOINTS.applications}
              feature="Application pipeline"
              skeleton="lines"
              isEmpty={() => totalApps === 0}
              empty={
                <EmptyState
                  compact
                  icon={<Kanban className="h-4 w-4" aria-hidden="true" />}
                  title="No applications tracked yet"
                  description="Add a role you are pursuing, or find one in Job Discovery and move it into your pipeline."
                  action={
                    <Button size="sm" variant="primary" onClick={() => navigate("/jobs")}>
                      Discover jobs
                    </Button>
                  }
                />
              }
            >
              {() => (
                <div className="space-y-5">
                  <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-stone" role="img" aria-label={`Pipeline distribution: ${APPLICATION_STATUS_ORDER.map((s) => `${APPLICATION_STATUS[s].label} ${counts[s]}`).join(", ")}`}>
                    {APPLICATION_STATUS_ORDER.filter((s) => counts[s] > 0).map((s) => (
                      <span key={s} className={cn("h-full transition-[width] duration-500", PIPELINE_SHADE[s])} style={{ width: `${(counts[s] / totalApps) * 100}%` }} />
                    ))}
                  </div>
                  <ul className="grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-4">
                    {APPLICATION_STATUS_ORDER.map((s) => (
                      <li key={s}>
                        <Link to={`/applications?status=${s}`} className="group flex items-center justify-between gap-3 rounded-lg py-1 hover:text-ink">
                          <span className="flex items-center gap-2 text-xs text-mist group-hover:text-charcoal">
                            <span className={cn("h-2 w-2 rounded-full", PIPELINE_SHADE[s])} aria-hidden="true" />
                            {APPLICATION_STATUS[s].label}
                          </span>
                          <span className="font-serif text-xl tabular text-ink">{counts[s]}</span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </QueryBody>
          </Card>

          <Card>
            <CardHeader
              title="Upcoming events"
              description="Interviews on your calendar, nearest first"
              action={
                <Link to="/calendar" className="text-xs font-medium text-charcoal underline-offset-4 hover:underline">
                  Calendar
                </Link>
              }
            />
            <QueryBody
              query={interviews}
              spec={ENDPOINTS.interviews}
              feature="Upcoming events"
              skeleton="lines"
              isEmpty={() => upcoming.length === 0}
              empty={<EmptyState compact icon={<CalendarClock className="h-4 w-4" aria-hidden="true" />} title="Nothing scheduled" description="Interviews you schedule from an application will appear here." />}
            >
              {() => (
                <ul className="divide-y divide-line">
                  {upcoming.map((event) => (
                    <li key={event.id} className="flex items-center gap-4 py-3.5 first:pt-0 last:pb-0">
                      <div className="flex h-11 w-11 shrink-0 flex-col items-center justify-center rounded-lg border border-line bg-ivory text-center">
                        <span className="text-[10px] uppercase tracking-wide text-mist">{new Date(event.scheduled_at).toLocaleDateString(undefined, { month: "short" })}</span>
                        <span className="text-sm font-semibold leading-none text-ink tabular">{new Date(event.scheduled_at).getDate()}</span>
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium text-ink">{event.company ?? "Interview"}{event.role ? ` · ${event.role}` : ""}</p>
                        <p className="mt-0.5 text-xs text-mist">{INTERVIEW_TYPE_LABEL[event.interview_type]} · {formatDateTime(event.scheduled_at)}</p>
                      </div>
                      <StatusBadge tone="sage">{relativeTime(event.scheduled_at)}</StatusBadge>
                    </li>
                  ))}
                </ul>
              )}
            </QueryBody>
          </Card>

          <Card>
            <CardHeader title="Recent activity" description="The latest changes across your workspace" action={<Link to="/activity" className="text-xs font-medium text-charcoal underline-offset-4 hover:underline">View history</Link>} />
            <QueryBody
              query={activity}
              spec={ENDPOINTS.activity}
              feature="Activity feed"
              skeleton="lines"
              isEmpty={(d) => (Array.isArray(d) ? d : d.items).length === 0}
              empty={<EmptyState compact icon={<Activity className="h-4 w-4" aria-hidden="true" />} title="No activity yet" description="Actions you take across JobPilot AI will be recorded here." />}
            >
              {(d) => (
                <ActivityFeed
                  items={asList(d).map((ev) => ({ id: ev.id, title: ev.title, detail: ev.detail, time: relativeTime(ev.created_at), icon: <Sparkles className="h-3 w-3" aria-hidden="true" /> }))}
                />
              )}
            </QueryBody>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader title="AI recommendations" description="Suggested next steps from your profile and pipeline" />
            <QueryBody
              query={recommendations}
              spec={ENDPOINTS.recommendations}
              feature="AI recommendations"
              skeleton="lines"
              isEmpty={(d) => d.length === 0}
              empty={<EmptyState compact icon={<Sparkles className="h-4 w-4" aria-hidden="true" />} title="No recommendations yet" description="Complete your career profile and upload a resume to receive guidance." action={<Button size="sm" onClick={() => navigate("/career")}>Complete profile</Button>} />}
            >
              {(items) => (
                <ul className="space-y-4">
                  {items.slice(0, 4).map((rec) => (
                    <li key={rec.id} className="rounded-lg border border-line bg-ivory/60 p-4">
                      <p className="text-sm font-medium text-ink">{rec.title}</p>
                      <p className="mt-1 text-xs leading-relaxed text-mist">{rec.detail}</p>
                      <p className="mt-2 text-[10px] uppercase tracking-wide text-sage-strong">AI suggestion · review before acting</p>
                    </li>
                  ))}
                </ul>
              )}
            </QueryBody>
          </Card>

          <Card>
            <CardHeader
              title="Notifications"
              description="Unread and recent updates"
              action={
                <Link to="/notifications" className="text-xs font-medium text-charcoal underline-offset-4 hover:underline">
                  All
                </Link>
              }
            />
            <QueryBody
              query={notifications}
              spec={ENDPOINTS.notifications}
              feature="Notifications"
              skeleton="lines"
              isEmpty={(d) => (Array.isArray(d) ? d : d.items).length === 0}
              empty={<EmptyState compact icon={<Bell className="h-4 w-4" aria-hidden="true" />} title="You're all caught up" description="New updates will appear here." />}
            >
              {(d) => (
                <ul className="divide-y divide-line">
                  {asList(d).slice(0, 5).map((n) => (
                    <li key={n.id} className="flex items-start gap-3 py-3 first:pt-0 last:pb-0">
                      <span className={cn("mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full", n.read_at ? "bg-line" : "bg-sage")} aria-hidden="true" />
                      <div className="min-w-0">
                        <p className={cn("text-sm leading-snug", n.read_at ? "text-charcoal" : "font-medium text-ink")}>{n.title}</p>
                        <p className="mt-0.5 text-[11px] text-mist">
                          <span className="capitalize">{n.severity}</span> · {relativeTime(n.created_at)}
                        </p>
                        <span className="sr-only">{SEVERITY_TONE[n.severity as Severity]}</span>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </QueryBody>
          </Card>

          <Card>
            <CardHeader title="Progress" description="Momentum across your applications" />
            <QueryBody query={applications} spec={ENDPOINTS.applications} feature="Progress" skeleton="lines" isEmpty={() => totalApps === 0} empty={<p className="text-sm text-mist">Progress appears once you track applications.</p>}>
              {() => (
                <div className="space-y-5">
                  <ProgressBar label="Response rate" value={responseRate} />
                  <ProgressBar label="Interview conversion" value={totalApps ? Math.round(((counts.interviewing + counts.offer) / totalApps) * 100) : 0} />
                  <div className="grid grid-cols-2 gap-3 pt-1">
                    <div className="rounded-lg bg-ivory p-3">
                      <p className="text-[11px] text-mist">Offers</p>
                      <p className="mt-1 font-serif text-2xl tabular text-ink">{counts.offer}</p>
                    </div>
                    <div className="rounded-lg bg-ivory p-3">
                      <p className="text-[11px] text-mist">Rejections</p>
                      <p className="mt-1 font-serif text-2xl tabular text-ink">{counts.rejected}</p>
                    </div>
                  </div>
                </div>
              )}
            </QueryBody>
          </Card>

          <Card>
            <CardHeader title="Quick actions" description="Common next steps" />
            <div className="grid gap-2">
              {[
                { to: "/jobs", label: "Discover new roles", icon: Compass },
                { to: "/agent", label: "Start the personal agent", icon: BriefcaseBusiness },
                { to: "/resumes?action=upload", label: "Upload a resume", icon: FileText },
                { to: "/interviews?action=new", label: "Practise an interview", icon: Mic },
              ].map((a) => (
                <Link key={a.to} to={a.to} className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-charcoal hover:bg-stone-soft hover:text-ink">
                  <a.icon className="h-4 w-4 text-mist" aria-hidden="true" />
                  {a.label}
                </Link>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </PageContainer>
  );
}
