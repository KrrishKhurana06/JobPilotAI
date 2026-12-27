import type { ReactNode } from "react";
import { ChevronLeft, ChevronRight, Search, X, Check, Circle, CircleDot, Lock, AlertTriangle } from "lucide-react";
import { cn } from "../../utils/cn";
import { Button, Card, Select, type Tone } from "./Primitives";

/* ---------------- StatCard ---------------- */

export function StatCard({ label, value, hint, icon, loading, tone }: { label: string; value: ReactNode; hint?: ReactNode; icon?: ReactNode; loading?: boolean; tone?: Tone }) {
  return (
    <Card className="flex flex-col gap-4 p-5">
      <div className="flex items-center justify-between gap-3">
        <p className="text-xs font-medium text-mist">{label}</p>
        {icon ? <span className={cn("flex h-8 w-8 items-center justify-center rounded-lg bg-ivory", tone === "warning" ? "text-warning" : tone === "danger" ? "text-danger" : "text-charcoal")} aria-hidden="true">{icon}</span> : null}
      </div>
      <div>
        {loading ? (
          <div className="skeleton-shimmer h-7 w-16 rounded-md" aria-label="Loading" />
        ) : (
          <p className="font-serif text-3xl leading-none tabular text-ink">{value}</p>
        )}
        {hint ? <p className="mt-2 text-xs leading-relaxed text-mist">{hint}</p> : null}
      </div>
    </Card>
  );
}

/* ---------------- SearchInput ---------------- */

export function SearchInput({ value, onChange, placeholder = "Search", label = "Search", className, autoFocusKey }: { value: string; onChange: (v: string) => void; placeholder?: string; label?: string; className?: string; autoFocusKey?: string }) {
  return (
    <div className={cn("relative w-full", className)} role="search">
      <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-mist" aria-hidden="true" />
      <input
        type="search"
        aria-label={label}
        data-autofocus={autoFocusKey ? "true" : undefined}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="h-10 w-full rounded-lg border border-line bg-paper pl-9 pr-9 text-sm text-ink placeholder:text-mist focus:border-sage focus:outline-none focus:ring-2 focus:ring-sage/20 [&::-webkit-search-cancel-button]:hidden"
      />
      {value ? (
        <button type="button" onClick={() => onChange("")} aria-label="Clear search" className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-1 text-mist hover:bg-stone-soft hover:text-ink">
          <X className="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      ) : null}
    </div>
  );
}

/* ---------------- FilterBar ---------------- */

export function FilterBar({ children, onReset, activeCount = 0, className }: { children: ReactNode; onReset?: () => void; activeCount?: number; className?: string }) {
  return (
    <div className={cn("flex flex-col gap-3 md:flex-row md:flex-wrap md:items-center", className)}>
      {children}
      {onReset && activeCount > 0 ? (
        <Button variant="ghost" size="sm" onClick={onReset} icon={<X className="h-3.5 w-3.5" aria-hidden="true" />}>
          Clear filters
          <span className="rounded-full bg-stone px-1.5 text-[10px] tabular">{activeCount}</span>
        </Button>
      ) : null}
    </div>
  );
}

export function FilterSelect({ label, value, onChange, options, className }: { label: string; value: string; onChange: (v: string) => void; options: { value: string; label: string }[]; className?: string }) {
  return (
    <Select aria-label={label} value={value} onChange={(e) => onChange(e.target.value)} className={cn("md:w-auto md:min-w-40", className)}>
      {options.map((o) => (
        <option key={o.value} value={o.value}>
          {o.label}
        </option>
      ))}
    </Select>
  );
}

/* ---------------- DataTable ---------------- */

export interface Column<T> {
  id: string;
  header: string;
  cell: (row: T) => ReactNode;
  /** Columns with low priority are hidden below the md breakpoint. */
  priority?: "high" | "low";
  align?: "left" | "right";
  sortKey?: string;
  className?: string;
}

export interface DataTableProps<T> {
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string;
  onRowClick?: (row: T) => void;
  selectedKey?: string | null;
  caption: string;
  sort?: { key: string; direction: "asc" | "desc" } | null;
  onSort?: (key: string) => void;
  emptyState?: ReactNode;
}

export function DataTable<T>({ columns, rows, rowKey, onRowClick, selectedKey, caption, sort, onSort, emptyState }: DataTableProps<T>) {
  if (!rows.length && emptyState) return <>{emptyState}</>;
  return (
    <div className="scroll-quiet overflow-x-auto rounded-xl border border-line bg-paper">
      <table className="w-full min-w-[640px] border-collapse text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-line bg-ivory/60">
            {columns.map((col) => {
              const sortable = Boolean(onSort && col.sortKey);
              const active = sort && col.sortKey === sort.key;
              return (
                <th
                  key={col.id}
                  scope="col"
                  aria-sort={active ? (sort!.direction === "asc" ? "ascending" : "descending") : undefined}
                  className={cn(
                    "px-4 py-3 text-xs font-medium text-mist",
                    col.align === "right" ? "text-right" : "text-left",
                    col.priority === "low" && "hidden lg:table-cell",
                    col.className,
                  )}
                >
                  {sortable ? (
                    <button type="button" onClick={() => onSort?.(col.sortKey!)} className="inline-flex items-center gap-1 rounded-md hover:text-ink">
                      {col.header}
                      <span className={cn("text-[10px]", active ? "text-sage" : "text-stone")} aria-hidden="true">
                        {active ? (sort!.direction === "asc" ? "▲" : "▼") : "↕"}
                      </span>
                    </button>
                  ) : (
                    col.header
                  )}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const key = rowKey(row);
            const selected = selectedKey === key;
            const clickable = Boolean(onRowClick);
            return (
              <tr
                key={key}
                onClick={clickable ? () => onRowClick?.(row) : undefined}
                onKeyDown={
                  clickable
                    ? (e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          onRowClick?.(row);
                        }
                      }
                    : undefined
                }
                tabIndex={clickable ? 0 : undefined}
                aria-selected={clickable ? selected : undefined}
                className={cn(
                  "border-b border-line last:border-b-0 transition-colors",
                  clickable && "cursor-pointer hover:bg-ivory/70 focus-visible:bg-ivory/70",
                  selected && "bg-sage-wash/50",
                )}
              >
                {columns.map((col) => (
                  <td
                    key={col.id}
                    className={cn(
                      "px-4 py-3.5 align-middle text-charcoal",
                      col.align === "right" ? "text-right" : "text-left",
                      col.priority === "low" && "hidden lg:table-cell",
                      col.className,
                    )}
                  >
                    {col.cell(row)}
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

/* ---------------- Pagination ---------------- */

export function Pagination({ page, pageSize, total, onPageChange, onPageSizeChange, pageSizes = [10, 20, 50] }: { page: number; pageSize: number; total: number; onPageChange: (p: number) => void; onPageSizeChange?: (s: number) => void; pageSizes?: number[] }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  const from = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const to = Math.min(total, page * pageSize);
  return (
    <nav aria-label="Pagination" className="flex flex-col gap-3 pt-4 sm:flex-row sm:items-center sm:justify-between">
      <p className="text-xs text-mist tabular" aria-live="polite">
        {total === 0 ? "No results" : `Showing ${from}–${to} of ${total}`}
      </p>
      <div className="flex items-center justify-between gap-2 sm:justify-end">
        {onPageSizeChange ? (
          <label className="flex items-center gap-2 text-xs text-mist">
            <span className="sr-only sm:not-sr-only">Rows</span>
            <Select aria-label="Rows per page" value={pageSize} onChange={(e) => onPageSizeChange(Number(e.target.value))} className="h-8 w-20 text-xs">
              {pageSizes.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </Select>
          </label>
        ) : null}
        <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => onPageChange(page - 1)} icon={<ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />} aria-label="Previous page">
          <span className="hidden sm:inline">Previous</span>
        </Button>
        <span className="min-w-20 text-center text-xs text-charcoal tabular">
          Page {page} of {pages}
        </span>
        <Button size="sm" variant="secondary" disabled={page >= pages} onClick={() => onPageChange(page + 1)} aria-label="Next page">
          <span className="hidden sm:inline">Next</span>
          <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
        </Button>
      </div>
    </nav>
  );
}

/* ---------------- Timeline & ActivityFeed ---------------- */

export interface TimelineItem {
  id: string;
  title: string;
  detail?: string | null;
  time?: string | null;
  tone?: Tone;
}

export function Timeline({ items, emptyLabel = "No events recorded yet." }: { items: TimelineItem[]; emptyLabel?: string }) {
  if (!items.length) return <p className="py-6 text-center text-sm text-mist">{emptyLabel}</p>;
  return (
    <ol className="relative space-y-5 pl-6" aria-label="Timeline">
      <span className="absolute bottom-2 left-[7px] top-2 w-px bg-line" aria-hidden="true" />
      {items.map((item) => (
        <li key={item.id} className="relative">
          <span
            className={cn(
              "absolute -left-6 top-1 flex h-3.5 w-3.5 items-center justify-center rounded-full border bg-paper",
              item.tone === "success" ? "border-success" : item.tone === "danger" ? "border-danger" : item.tone === "warning" ? "border-warning" : "border-sage-soft",
            )}
            aria-hidden="true"
          >
            <span className={cn("h-1.5 w-1.5 rounded-full", item.tone === "success" ? "bg-success" : item.tone === "danger" ? "bg-danger" : item.tone === "warning" ? "bg-warning" : "bg-sage")} />
          </span>
          <div className="flex flex-col gap-0.5 sm:flex-row sm:items-baseline sm:justify-between sm:gap-4">
            <p className="text-sm text-ink">{item.title}</p>
            {item.time ? <time className="shrink-0 text-xs text-mist tabular">{item.time}</time> : null}
          </div>
          {item.detail ? <p className="mt-1 text-xs leading-relaxed text-mist">{item.detail}</p> : null}
        </li>
      ))}
    </ol>
  );
}

export function ActivityFeed({ items, emptyLabel = "No recent activity." }: { items: { id: string; title: string; detail?: string | null; time?: string | null; icon?: ReactNode }[]; emptyLabel?: string }) {
  if (!items.length) return <p className="py-6 text-center text-sm text-mist">{emptyLabel}</p>;
  return (
    <ul className="divide-y divide-line">
      {items.map((item) => (
        <li key={item.id} className="flex items-start gap-3 py-3 first:pt-0 last:pb-0">
          <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-ivory text-charcoal" aria-hidden="true">
            {item.icon ?? <Circle className="h-2 w-2 fill-current" />}
          </span>
          <div className="min-w-0 flex-1">
            <p className="text-sm leading-snug text-ink">{item.title}</p>
            {item.detail ? <p className="mt-0.5 truncate text-xs text-mist">{item.detail}</p> : null}
          </div>
          {item.time ? <time className="shrink-0 text-[11px] text-mist tabular">{item.time}</time> : null}
        </li>
      ))}
    </ul>
  );
}

/* ---------------- Progress & Stepper ---------------- */

export function ProgressBar({ value, label, className }: { value: number; label?: string; className?: string }) {
  const clamped = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <div className={cn("w-full", className)}>
      {label ? (
        <div className="mb-1.5 flex items-center justify-between text-xs text-mist">
          <span>{label}</span>
          <span className="tabular text-charcoal">{clamped}%</span>
        </div>
      ) : null}
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-stone" role="progressbar" aria-valuenow={clamped} aria-valuemin={0} aria-valuemax={100} aria-label={label ?? "Progress"}>
        <div className="h-full rounded-full bg-sage transition-[width] duration-500" style={{ width: `${clamped}%` }} />
      </div>
    </div>
  );
}

export type StepState = "completed" | "current" | "pending" | "blocked" | "approval";

export interface StepperItem {
  id: string;
  label: string;
  description?: string;
  state: StepState;
  kindLabel?: string;
  children?: ReactNode;
}

const STEP_ICON: Record<StepState, ReactNode> = {
  completed: <Check className="h-3.5 w-3.5" aria-hidden="true" />,
  current: <CircleDot className="h-3.5 w-3.5" aria-hidden="true" />,
  pending: <Circle className="h-3.5 w-3.5" aria-hidden="true" />,
  blocked: <Lock className="h-3.5 w-3.5" aria-hidden="true" />,
  approval: <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />,
};

const STEP_CLASS: Record<StepState, string> = {
  completed: "border-success bg-success-soft text-success",
  current: "border-sage bg-sage-wash text-sage-strong",
  pending: "border-line bg-paper text-mist",
  blocked: "border-line bg-ivory text-mist",
  approval: "border-warning bg-warning-soft text-warning",
};

const STATE_LABEL: Record<StepState, string> = {
  completed: "Completed",
  current: "In progress",
  pending: "Pending",
  blocked: "Waiting",
  approval: "Needs your approval",
};

export function Stepper({ steps, className }: { steps: StepperItem[]; className?: string }) {
  return (
    <ol className={cn("relative", className)} aria-label="Workflow progress">
      {steps.map((step, index) => (
        <li key={step.id} className="relative flex gap-4 pb-7 last:pb-0">
          {index < steps.length - 1 ? <span className={cn("absolute left-[15px] top-8 bottom-0 w-px", step.state === "completed" ? "bg-success/50" : "bg-line")} aria-hidden="true" /> : null}
          <span className={cn("relative z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border", STEP_CLASS[step.state])} aria-hidden="true">
            {STEP_ICON[step.state]}
          </span>
          <div className="min-w-0 flex-1 pt-0.5">
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <p className={cn("text-sm", step.state === "current" || step.state === "approval" ? "font-medium text-ink" : "text-charcoal")}>{step.label}</p>
              {step.kindLabel ? <span className="rounded-md bg-stone-soft px-1.5 py-0.5 text-[10px] uppercase tracking-wide text-mist">{step.kindLabel}</span> : null}
              <span className="sr-only">{STATE_LABEL[step.state]}</span>
              <span className="text-[11px] text-mist" aria-hidden="true">{STATE_LABEL[step.state]}</span>
            </div>
            {step.description ? <p className="mt-1 text-xs leading-relaxed text-mist">{step.description}</p> : null}
            {step.children ? <div className="mt-3">{step.children}</div> : null}
          </div>
        </li>
      ))}
    </ol>
  );
}

/** Simple sectional wrapper for lists with a heading row. */
export function Section({ title, description, action, children, className }: { title: string; description?: string; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={cn("space-y-4", className)} aria-label={title}>
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-sm font-semibold text-ink">{title}</h2>
          {description ? <p className="mt-0.5 text-xs text-mist">{description}</p> : null}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}
