import { useState, type FormEvent, type ReactNode } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { ArrowLeft, Eye, EyeOff, Check, ShieldCheck } from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import { useEndpointSupport } from "../../contexts/ApiStatusContext";
import { useAction } from "../../hooks/useAsync";
import { ApiError } from "../../services/api/client";
import { api, ENDPOINTS } from "../../services/api/endpoints";
import { Button, FormField, Input, UnavailableState } from "../../components/ui/Primitives";
import { cn } from "../../utils/cn";

function AuthLayout({ title, subtitle, children, footer }: { title: string; subtitle: string; children: ReactNode; footer: ReactNode }) {
  return (
    <div className="grid min-h-screen bg-ivory lg:grid-cols-[1.05fr_1fr]">
      <aside className="hidden flex-col justify-between border-r border-line bg-stone-soft/60 p-12 lg:flex xl:p-16">
        <Link to="/login" className="flex items-center gap-3 self-start" aria-label="JobPilot AI">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-charcoal text-paper" aria-hidden="true">
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round">
              <path d="M5 4.5h14v15H5z" />
              <path d="M9 9h6M9 12.5h4" />
            </svg>
          </span>
          <span className="font-serif text-lg text-ink">JobPilot AI</span>
        </Link>
        <div className="max-w-md">
          <p className="font-serif text-3xl leading-snug text-ink xl:text-[34px]">A calmer way to run your job search.</p>
          <p className="mt-4 text-sm leading-relaxed text-mist">
            Discover roles, understand how your experience matches them, tailor your materials and keep every application, interview and follow-up in one place. Nothing is sent on your behalf without your approval.
          </p>
          <ul className="mt-8 space-y-3 text-sm text-charcoal">
            {["Match scores explained by skill", "Tailored resumes you review before use", "Approval gates for every external action"].map((line) => (
              <li key={line} className="flex items-center gap-3">
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-sage-wash text-sage-strong">
                  <Check className="h-3 w-3" aria-hidden="true" />
                </span>
                {line}
              </li>
            ))}
          </ul>
        </div>
        <p className="flex items-center gap-2 text-xs text-mist">
          <ShieldCheck className="h-4 w-4" aria-hidden="true" />
          Your credentials are sent only to the configured JobPilot AI backend.
        </p>
      </aside>
      <main className="flex items-center justify-center px-5 py-12 sm:px-10">
        <div className="fade-up w-full max-w-sm">
          <Link to="/login" className="mb-10 flex items-center gap-2.5 lg:hidden" aria-label="JobPilot AI">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-charcoal text-paper" aria-hidden="true">
              <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth={1.8}>
                <path d="M5 4.5h14v15H5z" />
                <path d="M9 9h6M9 12.5h4" />
              </svg>
            </span>
            <span className="font-serif text-lg text-ink">JobPilot AI</span>
          </Link>
          <h1 className="font-serif text-[28px] leading-tight text-ink">{title}</h1>
          <p className="mt-2 text-sm leading-relaxed text-mist">{subtitle}</p>
          <div className="mt-8">{children}</div>
          <div className="mt-8 border-t border-line pt-6 text-sm text-mist">{footer}</div>
        </div>
      </main>
    </div>
  );
}

function errorMessage(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.isNetwork) return "The JobPilot AI backend cannot be reached. Check the API base URL and try again.";
    if (err.status === 401 || err.status === 400) return "Those credentials don't match an account. Check the email and password.";
    return err.message;
  }
  return "Something went wrong. Please try again.";
}

function PasswordInput({ id, value, onChange, autoComplete, invalid, describedBy }: { id: string; value: string; onChange: (v: string) => void; autoComplete: string; invalid?: boolean; describedBy?: string }) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="relative">
      <Input
        id={id}
        type={visible ? "text" : "password"}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        autoComplete={autoComplete}
        aria-invalid={invalid || undefined}
        aria-describedby={describedBy}
        className="pr-11"
        required
      />
      <button
        type="button"
        onClick={() => setVisible((v) => !v)}
        aria-label={visible ? "Hide password" : "Show password"}
        className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-mist hover:bg-stone-soft hover:text-ink"
      >
        {visible ? <EyeOff className="h-4 w-4" aria-hidden="true" /> : <Eye className="h-4 w-4" aria-hidden="true" />}
      </button>
    </div>
  );
}

export function LoginPage() {
  const { signIn, status, user, sessionNotice, clearNotice } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? "/";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [touched, setTouched] = useState(false);
  const login = useAction((em: string, pw: string) => signIn(em, pw));

  if (status === "authenticated") {
    return <Navigate to={user?.onboarding_completed === false ? "/onboarding" : from} replace />;
  }

  const emailValid = /^\S+@\S+\.\S+$/.test(email);
  const passwordValid = password.length > 0;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (!emailValid || !passwordValid) return;
    clearNotice();
    try {
      const me = await login.run(email.trim(), password);
      navigate(me?.onboarding_completed === false ? "/onboarding" : from, { replace: true });
    } catch {
      /* error rendered below */
    }
  };

  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Sign in to continue where your search left off."
      footer={
        <div className="flex flex-col gap-2 sm:flex-row sm:justify-between">
          <span>New to JobPilot AI?</span>
          <div className="flex gap-4">
            <Link to="/register" className="font-medium text-ink underline-offset-4 hover:underline">
              Create an account
            </Link>
            <Link to="/forgot-password" className="text-charcoal underline-offset-4 hover:underline">
              Forgot password?
            </Link>
          </div>
        </div>
      }
    >
      {sessionNotice ? (
        <div role="status" className="mb-6 rounded-lg border border-warning/25 bg-warning-soft px-4 py-3 text-sm text-warning">
          {sessionNotice}
        </div>
      ) : null}
      <form onSubmit={submit} noValidate className="space-y-5" aria-describedby={login.error ? "login-error" : undefined}>
        <FormField label="Email" htmlFor="login-email" required error={touched && !emailValid ? "Enter a valid email address." : null}>
          <Input id="login-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" autoFocus aria-invalid={touched && !emailValid ? true : undefined} />
        </FormField>
        <FormField label="Password" htmlFor="login-password" required error={touched && !passwordValid ? "Enter your password." : null}>
          <PasswordInput id="login-password" value={password} onChange={setPassword} autoComplete="current-password" invalid={touched && !passwordValid} />
        </FormField>
        {login.error ? (
          <div id="login-error" role="alert" className="rounded-lg border border-danger/25 bg-danger-soft px-4 py-3 text-sm text-danger">
            {errorMessage(login.error)}
          </div>
        ) : null}
        <Button type="submit" variant="primary" size="lg" block loading={login.pending}>
          Sign in
        </Button>
      </form>
    </AuthLayout>
  );
}

export function RegisterPage() {
  const { register, status, user } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "", confirm: "" });
  const [touched, setTouched] = useState(false);
  const reg = useAction((input: { email: string; password: string; full_name?: string }) => register(input));
  const support = useEndpointSupport(ENDPOINTS.register);

  if (status === "authenticated") return <Navigate to={user?.onboarding_completed === false ? "/onboarding" : "/"} replace />;

  const errors = {
    email: /^\S+@\S+\.\S+$/.test(form.email) ? null : "Enter a valid email address.",
    password: form.password.length >= 8 ? null : "Use at least 8 characters.",
    confirm: form.confirm === form.password && form.confirm.length > 0 ? null : "Passwords must match.",
  };
  const hasErrors = Object.values(errors).some(Boolean);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (hasErrors) return;
    try {
      await reg.run({ email: form.email.trim(), password: form.password, full_name: form.name.trim() || undefined });
      navigate("/onboarding", { replace: true });
    } catch {
      /* rendered below */
    }
  };

  return (
    <AuthLayout
      title="Create your workspace"
      subtitle="A few details to start. You can refine your career profile during onboarding."
      footer={
        <div className="flex justify-between">
          <span>Already registered?</span>
          <Link to="/login" className="font-medium text-ink underline-offset-4 hover:underline">
            Sign in
          </Link>
        </div>
      }
    >
      {support === "unsupported" ? (
        <div className="rounded-xl border bg-paper">
          <p className="text-sm text-mist">
            Registration is not exposed by the connected backend. Please contact support.
          </p>
        </div>
      ) : (
        <>
          <form onSubmit={submit} noValidate className="space-y-5">
            <FormField label="Full name" htmlFor="reg-name" hint="Optional. Shown in your workspace and on exports.">
              <Input id="reg-name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} autoComplete="name" autoFocus />
            </FormField>
            <FormField label="Email" htmlFor="reg-email" required error={touched ? errors.email : null}>
              <Input id="reg-email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} autoComplete="email" aria-invalid={touched && errors.email ? true : undefined} />
            </FormField>
            <FormField label="Password" htmlFor="reg-password" required hint="At least 8 characters." error={touched ? errors.password : null}>
              <PasswordInput id="reg-password" value={form.password} onChange={(v) => setForm({ ...form, password: v })} autoComplete="new-password" invalid={touched && Boolean(errors.password)} />
            </FormField>
            <FormField label="Confirm password" htmlFor="reg-confirm" required error={touched ? errors.confirm : null}>
              <PasswordInput id="reg-confirm" value={form.confirm} onChange={(v) => setForm({ ...form, confirm: v })} autoComplete="new-password" invalid={touched && Boolean(errors.confirm)} />
            </FormField>
            {reg.error instanceof ApiError && reg.error.status === 409 ? (
              <div role="alert" className="rounded-lg border border-danger/25 bg-danger-soft px-4 py-3 text-sm text-danger">
                An account with this email already exists.
              </div>
            ) : null}
            <Button type="submit" variant="primary" size="lg" block loading={reg.pending}>
              Create account
            </Button>
          </form>
        </>
      )}
    </AuthLayout>
  );
}

export function ForgotPasswordPage() {
  const support = useEndpointSupport(ENDPOINTS.forgotPassword);
  const [email, setEmail] = useState("");
  const [touched, setTouched] = useState(false);
  const [sentMessage, setSentMessage] = useState<string | null>(null);
  const send = useAction((em: string) => api.forgotPassword(em));

  const valid = /^\S+@\S+\.\S+$/.test(email);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (!valid) return;
    try {
      const res = await send.run(email.trim());
      setSentMessage(res?.message ?? "If an account exists for this address, password reset instructions are on their way.");
    } catch {
      /* rendered below */
    }
  };

  return (
    <AuthLayout
      title="Reset your password"
      subtitle="Enter the email you registered with and we will send reset instructions if the backend supports it."
      footer={
        <Link to="/login" className="inline-flex items-center gap-2 font-medium text-ink hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Back to sign in
        </Link>
      }
    >
      {support === "unsupported" ? (
        <div className="rounded-xl border border-line bg-paper">
          <UnavailableState feature="Password reset" spec={ENDPOINTS.forgotPassword} compact />
        </div>
      ) : sentMessage ? (
        <div role="status" className="rounded-xl border border-success/25 bg-success-soft px-5 py-4 text-sm leading-relaxed text-success">
          {sentMessage}
        </div>
      ) : (
        <form onSubmit={submit} noValidate className="space-y-5">
          <FormField label="Email" htmlFor="forgot-email" required error={touched && !valid ? "Enter a valid email address." : null}>
            <Input id="forgot-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" autoFocus />
          </FormField>
          {send.error ? (
            <div role="alert" className="rounded-lg border border-danger/25 bg-danger-soft px-4 py-3 text-sm text-danger">
              {errorMessage(send.error)}
            </div>
          ) : null}
          <Button type="submit" variant="primary" size="lg" block loading={send.pending} className={cn(support === "checking" && "opacity-70")}>
            Send reset instructions
          </Button>
        </form>
      )}
    </AuthLayout>
  );
}