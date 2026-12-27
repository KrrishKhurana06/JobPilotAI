import { createContext, useCallback, useContext, useMemo, useRef, useState, type ReactNode } from "react";
import { CircleAlert, CircleCheck, Info, TriangleAlert, X } from "lucide-react";

export type ToastTone = "success" | "error" | "info" | "warning";

interface ToastItem {
  id: number;
  tone: ToastTone;
  title: string;
  description?: string;
}

interface ToastValue {
  notify: (tone: ToastTone, title: string, description?: string) => void;
  success: (title: string, description?: string) => void;
  error: (title: string, description?: string) => void;
  info: (title: string, description?: string) => void;
  warning: (title: string, description?: string) => void;
}

const ToastContext = createContext<ToastValue | null>(null);

const TONE_STYLES: Record<ToastTone, { icon: typeof Info; iconClass: string }> = {
  success: { icon: CircleCheck, iconClass: "text-success" },
  error: { icon: CircleAlert, iconClass: "text-danger" },
  warning: { icon: TriangleAlert, iconClass: "text-warning" },
  info: { icon: Info, iconClass: "text-sage" },
};

const MAX_TOASTS = 4;
const DISMISS_MS = 4800;

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const nextId = useRef(1);

  const dismiss = useCallback((id: number) => {
    setItems((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const notify = useCallback(
    (tone: ToastTone, title: string, description?: string) => {
      const id = nextId.current++;
      setItems((prev) => [...prev.slice(-(MAX_TOASTS - 1)), { id, tone, title, description }]);
      window.setTimeout(() => dismiss(id), DISMISS_MS);
    },
    [dismiss],
  );

  const value = useMemo<ToastValue>(
    () => ({
      notify,
      success: (t, d) => notify("success", t, d),
      error: (t, d) => notify("error", t, d),
      info: (t, d) => notify("info", t, d),
      warning: (t, d) => notify("warning", t, d),
    }),
    [notify],
  );

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div
        className="pointer-events-none fixed bottom-4 right-4 left-4 z-[70] flex flex-col items-end gap-2 sm:left-auto"
        role="region"
        aria-label="Notifications"
        aria-live="polite"
      >
        {items.map((toast) => {
          const { icon: Icon, iconClass } = TONE_STYLES[toast.tone];
          return (
            <div
              key={toast.id}
              role={toast.tone === "error" ? "alert" : "status"}
              className="fade-up pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-xl border border-line bg-paper px-4 py-3 shadow-lift sm:w-96"
            >
              <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${iconClass}`} aria-hidden="true" />
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-ink">{toast.title}</p>
                {toast.description ? <p className="mt-0.5 text-xs leading-relaxed text-mist">{toast.description}</p> : null}
              </div>
              <button
                type="button"
                onClick={() => dismiss(toast.id)}
                className="-m-1 rounded-md p-1 text-mist hover:bg-stone hover:text-ink"
                aria-label="Dismiss notification"
              >
                <X className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastValue {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used within ToastProvider");
  return ctx;
}
