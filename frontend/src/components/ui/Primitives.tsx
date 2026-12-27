import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import { AlertTriangle, Loader2, Lock, WifiOff } from "lucide-react";
import { cn } from "../../utils/cn";
import { ApiError } from "../../services/api/client";
import type { EndpointSpec } from "../../services/api/endpoints";

/* ---------------- Button ---------------- */

export type ButtonVariant = "primary" | "secondary" | "ghost" | "soft" | "danger";
export type ButtonSize = "sm" | "md" | "lg";

const BUTTON_VARIANT: Record<ButtonVariant, string> = {
  primary: "bg-charcoal text-paper hover:bg-ink shadow-soft",
  secondary: "bg-paper text-ink border border-line hover:bg-stone-soft",
  ghost: "text-charcoal hover:bg-stone-soft",
  soft: "bg-sage-wash text-sage-strong hover:bg-stone",
  danger: "bg-paper text-danger border border-danger/30 hover:bg-danger-soft",
};

const BUTTON_SIZE: Record<ButtonSize, string> = {
  sm: "h-8 px-3 text-xs gap-1.5",
  md: "h-9 px-3.5 text-sm gap-2",
  lg: "h-11 px-5 text-sm gap-2",
};

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  icon?: ReactNode;
  block?: boolean;
}

export function Button({ variant = "secondary", size = "md", loading, icon, block, className, children, disabled, type = "button", ...rest }: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={cn(
        "inline-flex select-none items-center justify-center whitespace-nowrap rounded-lg font-medium transition-colors duration-150 disabled:opacity-50",
        BUTTON_VARIANT[variant],
        BUTTON_SIZE[size],
        block && "w-full",
        className,
      )}
      {...rest}
    >
      {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : icon}
      {children}
    </button>
  );
}

export interface IconButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children"> {
  label: string;
  children: ReactNode;
  variant?: "ghost" | "secondary";
  size?: "sm" | "md";
}

/** Icon-only button. `label` becomes the accessible name and the tooltip text. */
export function IconButton({ label, children, variant = "ghost", size = "md", className, type = "button", ...rest }: IconButtonProps) {
  return (
    <button
      type={type}
      aria-label={label}
      title={label}
      className={cn(
        "inline-flex items-center justify-center rounded-lg text-charcoal transition-colors disabled:opacity-50",
        variant === "ghost" ? "hover:bg-stone-soft" : "border border-line bg-paper hover:bg-stone-soft",
        size === "md" ? "h-9 w-9" : "h-8 w-8",
        className,
      )}
      {...rest}
    >
      {children}
    </button>
  );
}

/* ---------------- Card & surfaces ---------------- */

export function Card({ children, className, padded = true, as: Tag = "div" }: { children: ReactNode; className?: string; padded?: boolean; as?: "div" | "section" | "article" }) {
  return <Tag className={cn("rounded-xl border border-line bg-paper shadow-soft", padded && "p-5 sm:p-6", className)}>{children}</Tag>;
}

export function CardHeader({ title, description, action, className }: { title: ReactNode; description?: ReactNode; action?: ReactNode; className?: string }) {
  return (
    <div className={cn("mb-4 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between", className)}>
      <div className="min-w-0">
        <h2 className="text-sm font-semibold text-ink">{title}</h2>
        {description ? <p className="mt-0.5 text-xs leading-relaxed text-mist">{description}</p> : null}
      </div>
      {action ? <div className="flex shrink-0 items-center gap-2">{action}</div> : null}
    </div>
  );
}

export function Divider({ className }: { className?: string }) {
  return <hr className={cn("border-line", className)} />;
}

/* ---------------- Badges ---------------- */

export type Tone = "neutral" | "success" | "warning" | "danger" | "sage" | "info";

const TONE_CLASS: Record<Tone, string> = {
  neutral: "bg-neutral-soft text-charcoal",
  success: "bg-success-soft text-success",
  warning: "bg-warning-soft text-warning",
  danger: "bg-danger-soft text-danger",
  sage: "bg-sage-wash text-sage-strong",
  info: "bg-stone text-charcoal",
};

const TONE_DOT: Record<Tone, string> = {
  neutral: "bg-mist",
  success: "bg-success",
  warning: "bg-warning",
  danger: "bg-danger",
  sage: "bg-sage",
  info: "bg-charcoal/50",
};

export function StatusBadge({ tone = "neutral", children, dot = true, className }: { tone?: Tone; children: ReactNode; dot?: boolean; className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2 py-0.5 text-[11px] font-medium leading-5", TONE_CLASS[tone], className)}>
      {dot ? <span className={cn("h-1.5 w-1.5 rounded-full", TONE_DOT[tone])} aria-hidden="true" /> : null}
      {children}
    </span>
  );
}

export function Chip({ children, className }: { children: ReactNode; className?: string }) {
  return <span className={cn("inline-flex items-center rounded-md border border-line bg-paper px-2 py-0.5 text-[11px] text-charcoal", className)}>{children}</span>;
}

export function Avatar({ name, size = "md" }: { name: string; size?: "sm" | "md" | "lg" }) {
  const initials = name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() ?? "")
    .join("") || "•";
  const sizeClass = size === "sm" ? "h-7 w-7 text-[10px]" : size === "lg" ? "h-12 w-12 text-sm" : "h-9 w-9 text-xs";
  return (
    <span aria-hidden="true" className={cn("inline-flex shrink-0 items-center justify-center rounded-full bg-stone font-medium text-charcoal", sizeClass)}>
      {initials}
    </span>
  );
}

/** Circular score meter used for match scores. Uses a single sage tone for quiet emphasis. */
export function ScoreRing({ score, size = 44, label }: { score: number | null | undefined; size?: number; label?: string }) {
  if (score === null || score === undefined) {
    return (
      <span className="inline-flex items-center justify-center rounded-full border border-dashed border-line text-[10px] text-mist" style={{ width: size, height: size }} aria-label="Match score not available">
        —
      </span>
    );
  }
  const clamped = Math.max(0, Math.min(100, Math.round(score)));
  const r = (size - 6) / 2;
  const c = 2 * Math.PI * r;
  return (
    <span className="relative inline-flex items-center justify-center" style={{ width: size, height: size }} role="img" aria-label={label ?? `Match score ${clamped} out of 100`}>
      <svg width={size} height={size} className="-rotate-90" aria-hidden="true">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--color-stone)" strokeWidth={3} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--color-sage)" strokeWidth={3} strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c - (c * clamped) / 100} />
      </svg>
      <span className="absolute text-[11px] font-semibold tabular text-ink">{clamped}</span>
    </span>
  );
}

/* ---------------- Form controls ---------------- */

const CONTROL_BASE =
  "w-full rounded-lg border border-line bg-paper text-sm text-ink placeholder:text-mist transition-colors focus:border-sage focus:outline-none focus:ring-2 focus:ring-sage/20 disabled:cursor-not-allowed disabled:opacity-60 aria-[invalid=true]:border-danger";

export function Input({ className, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn(CONTROL_BASE, "h-10 px-3", className)} {...rest} />;
}

export function Textarea({ className, ...rest }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={cn(CONTROL_BASE, "min-h-24 px-3 py-2 leading-relaxed", className)} {...rest} />;
}

export function Select({ className, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={cn(CONTROL_BASE, "h-10 cursor-pointer appearance-none bg-[length:12px] bg-[right_0.75rem_center] bg-no-repeat pl-3 pr-8", className)} style={{ backgroundImage: "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%23898A83' stroke-width='2'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E\")" }} {...rest}>
      {children}
    </select>
  );
}

export function Checkbox({ label, description, className, ...rest }: InputHTMLAttributes<HTMLInputElement> & { label: ReactNode; description?: ReactNode }) {
  return (
    <label className={cn("flex cursor-pointer items-start gap-3", className)}>
      <input type="checkbox" className="mt-0.5 h-4 w-4 rounded border-line text-sage accent-sage focus:ring-sage/30" {...rest} />
      <span className="min-w-0">
        <span className="block text-sm text-ink">{label}</span>
        {description ? <span className="block text-xs leading-relaxed text-mist">{description}</span> : null}
      </span>
    </label>
  );
}

export function Switch({ checked, onChange, label, disabled, description }: { checked: boolean; onChange: (next: boolean) => void; label: string; disabled?: boolean; description?: string }) {
  return (
    <div className="flex items-start justify-between gap-4">
      <div className="min-w-0">
        <p className="text-sm text-ink" id={`switch-${label.replace(/\W+/g, "-")}`}>{label}</p>
        {description ? <p className="mt-0.5 text-xs leading-relaxed text-mist">{description}</p> : null}
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        aria-labelledby={`switch-${label.replace(/\W+/g, "-")}`}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className={cn(
          "relative mt-0.5 inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors disabled:opacity-50",
          checked ? "bg-sage" : "bg-stone",
        )}
      >
        <span className={cn("inline-block h-4 w-4 rounded-full bg-paper shadow-soft transition-transform", checked ? "translate-x-[18px]" : "translate-x-0.5")} />
      </button>
    </div>
  );
}

export function FormField({ label, htmlFor, hint, error, required, children, className }: { label: string; htmlFor: string; hint?: ReactNode; error?: string | null; required?: boolean; children: ReactNode; className?: string }) {
  return (
    <div className={cn("flex flex-col gap-1.5", className)}>
      <label htmlFor={htmlFor} className="text-xs font-medium text-charcoal">
        {label}
        {required ? <span className="ml-0.5 text-danger" aria-hidden="true">*</span> : null}
      </label>
      {children}
      {error ? (
        <p id={`${htmlFor}-error`} className="text-xs text-danger">{error}</p>
      ) : hint ? (
        <p id={`${htmlFor}-hint`} className="text-xs leading-relaxed text-mist">{hint}</p>
      ) : null}
    </div>
  );
}

/* ---------------- Skeleton, empty, error, unavailable ---------------- */

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("skeleton-shimmer rounded-md", className)} aria-hidden="true" />;
}

export function LoadingSkeleton({ variant = "list", rows = 4, label = "Loading" }: { variant?: "list" | "cards" | "table" | "detail" | "lines"; rows?: number; label?: string }) {
  const items = Array.from({ length: rows });
  return (
    <div role="status" aria-live="polite" className="w-full">
      <span className="sr-only">{label}…</span>
      {variant === "cards" ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {items.map((_, i) => (
            <div key={i} className="rounded-xl border border-line bg-paper p-5">
              <Skeleton className="h-4 w-2/3" />
              <Skeleton className="mt-3 h-3 w-1/3" />
              <Skeleton className="mt-6 h-3 w-full" />
              <Skeleton className="mt-2 h-3 w-4/5" />
            </div>
          ))}
        </div>
      ) : variant === "table" ? (
        <div className="overflow-hidden rounded-xl border border-line bg-paper">
          {items.map((_, i) => (
            <div key={i} className="flex items-center gap-4 border-b border-line px-5 py-4 last:border-b-0">
              <Skeleton className="h-8 w-8 rounded-full" />
              <Skeleton className="h-3 flex-1" />
              <Skeleton className="hidden h-3 w-24 sm:block" />
              <Skeleton className="h-5 w-16 rounded-full" />
            </div>
          ))}
        </div>
      ) : variant === "detail" ? (
        <div className="space-y-4 rounded-xl border border-line bg-paper p-6">
          <Skeleton className="h-6 w-1/2" />
          <Skeleton className="h-3 w-1/3" />
          <div className="grid gap-3 pt-4 sm:grid-cols-3">
            <Skeleton className="h-16" />
            <Skeleton className="h-16" />
            <Skeleton className="h-16" />
          </div>
          <Skeleton className="h-3 w-full" />
          <Skeleton className="h-3 w-11/12" />
          <Skeleton className="h-3 w-4/5" />
        </div>
      ) : variant === "lines" ? (
        <div className="space-y-3">
          {items.map((_, i) => (
            <Skeleton key={i} className={cn("h-3", i % 3 === 2 ? "w-2/3" : "w-full")} />
          ))}
        </div>
      ) : (
        <div className="divide-y divide-line overflow-hidden rounded-xl border border-line bg-paper">
          {items.map((_, i) => (
            <div key={i} className="flex items-start gap-4 px-5 py-4">
              <Skeleton className="h-9 w-9 rounded-full" />
              <div className="flex-1 space-y-2">
                <Skeleton className="h-3.5 w-1/2" />
                <Skeleton className="h-3 w-1/3" />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function EmptyState({ icon, title, description, action, className, compact }: { icon?: ReactNode; title: string; description?: ReactNode; action?: ReactNode; className?: string; compact?: boolean }) {
  return (
    <div className={cn("flex flex-col items-center justify-center text-center", compact ? "px-4 py-8" : "px-6 py-14", className)}>
      {icon ? <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-full border border-line bg-ivory text-charcoal">{icon}</div> : null}
      <h3 className="text-sm font-semibold text-ink">{title}</h3>
      {description ? <p className="mt-1.5 max-w-sm text-sm leading-relaxed text-mist">{description}</p> : null}
      {action ? <div className="mt-5 flex flex-wrap items-center justify-center gap-2">{action}</div> : null}
    </div>
  );
}

export function describeError(error: unknown): { title: string; description: string; offline: boolean; unauthorized: boolean } {
  if (error instanceof ApiError) {
    if (error.isNetwork) return { title: "Backend unreachable", description: error.message, offline: true, unauthorized: false };
    if (error.isUnauthorized) return { title: "Session expired", description: error.message, offline: false, unauthorized: true };
    return { title: error.isUnavailable ? "Not available" : "Something went wrong", description: error.message, offline: false, unauthorized: false };
  }
  if (error instanceof Error) return { title: "Something went wrong", description: error.message, offline: false, unauthorized: false };
  return { title: "Something went wrong", description: "An unexpected error occurred. Please try again.", offline: false, unauthorized: false };
}

export function ErrorState({ error, title, onRetry, className, compact }: { error: unknown; title?: string; onRetry?: () => void; className?: string; compact?: boolean }) {
  const info = describeError(error);
  return (
    <div role="alert" className={cn("flex flex-col items-center justify-center text-center", compact ? "px-4 py-8" : "px-6 py-14", className)}>
      <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-full bg-danger-soft text-danger">
        {info.offline ? <WifiOff className="h-5 w-5" aria-hidden="true" /> : <AlertTriangle className="h-5 w-5" aria-hidden="true" />}
      </div>
      <h3 className="text-sm font-semibold text-ink">{title ?? info.title}</h3>
      <p className="mt-1.5 max-w-md text-sm leading-relaxed text-mist">{info.description}</p>
      {onRetry ? (
        <Button className="mt-5" size="sm" onClick={onRetry}>
          Try again
        </Button>
      ) : null}
    </div>
  );
}

/** Shown when the connected backend does not expose a capability. Never implies it works. */
export function UnavailableState({ feature, spec, className, compact }: { feature: string; spec?: EndpointSpec | null; className?: string; compact?: boolean }) {
  return (
    <div className={cn("flex flex-col items-center justify-center text-center", compact ? "px-4 py-8" : "px-6 py-14", className)}>
      <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-full border border-line bg-ivory text-mist">
        <Lock className="h-4.5 w-4.5" aria-hidden="true" />
      </div>
      <h3 className="text-sm font-semibold text-ink">{feature} is not available</h3>
      <p className="mt-1.5 max-w-md text-sm leading-relaxed text-mist">
        The connected backend does not expose this capability{spec ? <> (<code className="rounded bg-stone-soft px-1 font-mono text-[11px] text-charcoal">{spec.method} {spec.path}</code>)</> : null}. Nothing is shown as working until the backend confirms it.
      </p>
    </div>
  );
}

export function Spinner({ className }: { className?: string }) {
  return <Loader2 className={cn("h-4 w-4 animate-spin text-mist", className)} aria-label="Loading" />;
}

export function Kbd({ children }: { children: ReactNode }) {
  return <kbd className="rounded border border-line bg-paper px-1.5 py-0.5 font-mono text-[10px] text-mist">{children}</kbd>;
}
