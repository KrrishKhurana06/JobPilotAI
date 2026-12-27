import { Navigate, Route, Routes, Outlet, Link, useLocation } from "react-router-dom";
import { Compass } from "lucide-react";
import { useAuth } from "./contexts/AuthContext";
import { AppShell, PageContainer, PageHeader } from "./components/layout/AppShell";
import { EmptyState, ErrorState, LoadingSkeleton } from "./components/ui/Primitives";
import { LoginPage, RegisterPage, ForgotPasswordPage } from "./pages/auth/AuthPages";
import { OnboardingPage } from "./pages/OnboardingPage";
import { CommandCenterPage } from "./pages/CommandCenterPage";
import { AgentPage } from "./pages/AgentPage";
import { JobDiscoveryPage, SavedJobsPage, JobDetailPage } from "./pages/jobs/JobsPages";
import { JobSourcesPage } from "./pages/JobSourcesPage";
import { ResumeStudioPage, ResumeAnalysisPage, ResumeOptimizationPage } from "./pages/resumes/ResumePages";
import { ApplicationsPage, ApplicationDetailPage } from "./pages/applications/ApplicationsPages";
import { AutomationPage } from "./pages/AutomationPage";
import { InterviewStudioPage } from "./pages/InterviewStudioPage";
import { CalendarPage, NotificationsPage, ActivityPage } from "./pages/OperationsPages";
import { CareerProfilePage, CareerCopilotPage, SkillsIntelligencePage } from "./pages/career/CareerPages";
import { SettingsPage } from "./pages/SettingsPage";
import { ONBOARDING_SKIP_KEY } from "./pages/OnboardingPage";

function FullPageLoading() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-ivory px-6">
      <div className="w-full max-w-sm">
        <LoadingSkeleton variant="lines" rows={3} label="Restoring your session" />
      </div>
    </div>
  );
}

/** Protects every authenticated route and handles offline backends without pretending to be signed in. */
function RequireAuth() {
  const { status, refreshUser } = useAuth();
  const location = useLocation();

  if (status === "loading") return <FullPageLoading />;
  if (status === "anonymous") {
    return <Navigate to="/login" replace state={{ from: `${location.pathname}${location.search}` }} />;
  }
  if (status === "offline") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-ivory px-6">
        <div className="w-full max-w-md rounded-2xl border border-line bg-paper shadow-soft">
          <ErrorState
            error={new Error("The JobPilot AI backend could not be reached, so your workspace cannot be loaded.")}
            title="Workspace unavailable"
            onRetry={() => void refreshUser()}
          />
        </div>
      </div>
    );
  }
  return <Outlet />;
}

/** Sends new users through onboarding once, unless they explicitly skipped it. */
function RequireOnboarding() {
  const { user } = useAuth();
  const skipped = typeof window !== "undefined" && window.localStorage.getItem(ONBOARDING_SKIP_KEY) === "1";
  if (user?.onboarding_completed === false && !skipped) {
    return <Navigate to="/onboarding" replace />;
  }
  return <Outlet />;
}

function NotFoundPage() {
  return (
    <PageContainer>
      <PageHeader title="Page not found" description="The page you are looking for does not exist or has moved." />
      <EmptyState
        icon={<Compass className="h-5 w-5" aria-hidden="true" />}
        title="Nothing here yet"
        description="Use the navigation to return to your workspace."
        action={
          <Link to="/" className="inline-flex h-9 items-center rounded-lg bg-charcoal px-3.5 text-sm font-medium text-paper hover:bg-ink">
            Go to dashboard
          </Link>
        }
      />
    </PageContainer>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />

      <Route element={<RequireAuth />}>
        <Route path="/onboarding" element={<OnboardingPage />} />
        <Route element={<RequireOnboarding />}>
          <Route element={<AppShell />}>
            <Route index element={<CommandCenterPage />} />
            <Route path="agent" element={<AgentPage />} />
            <Route path="jobs" element={<JobDiscoveryPage />} />
            <Route path="jobs/saved" element={<SavedJobsPage />} />
            <Route path="jobs/:jobId" element={<JobDetailPage />} />
            <Route path="sources" element={<JobSourcesPage />} />
            <Route path="resumes" element={<ResumeStudioPage />} />
            <Route path="resumes/analysis" element={<ResumeAnalysisPage />} />
            <Route path="resumes/optimization" element={<ResumeOptimizationPage />} />
            <Route path="resumes/:resumeId" element={<ResumeStudioPage />} />
            <Route path="applications" element={<ApplicationsPage />} />
            <Route path="applications/:applicationId" element={<ApplicationDetailPage />} />
            <Route path="automation" element={<AutomationPage />} />
            <Route path="interviews" element={<InterviewStudioPage />} />
            <Route path="calendar" element={<CalendarPage />} />
            <Route path="copilot" element={<CareerCopilotPage />} />
            <Route path="career" element={<CareerProfilePage />} />
            <Route path="skills" element={<SkillsIntelligencePage />} />
            <Route path="notifications" element={<NotificationsPage />} />
            <Route path="activity" element={<ActivityPage />} />
            <Route path="settings" element={<Navigate to="/settings/account" replace />} />
            <Route path="settings/:tab" element={<SettingsPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Route>
      </Route>
    </Routes>
  );
}
