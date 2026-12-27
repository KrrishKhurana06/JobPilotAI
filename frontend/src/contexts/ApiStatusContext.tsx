import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { discoverBackend, supportFor, type BackendPhase, type OpenApiIndex, type SupportState } from "../services/api/capabilities";
import { API_BASE_URL } from "../services/api/client";
import type { EndpointSpec } from "../services/api/endpoints";

interface ApiStatusValue {
  phase: BackendPhase;
  index: OpenApiIndex | null;
  baseUrl: string;
  lastChecked: Date | null;
  recheck: () => void;
  supports: (spec: EndpointSpec) => SupportState;
}

const ApiStatusContext = createContext<ApiStatusValue | null>(null);

/**
 * Tracks whether the connected backend is reachable and which routes it exposes.
 * Pages use `supports(spec)` to decide between a live query and an explicit
 * "not available on this backend" state.
 */
export function ApiStatusProvider({ children }: { children: ReactNode }) {
  const [phase, setPhase] = useState<BackendPhase>("checking");
  const [index, setIndex] = useState<OpenApiIndex | null>(null);
  const [lastChecked, setLastChecked] = useState<Date | null>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    let cancelled = false;
    discoverBackend(controller.signal)
      .then((result) => {
        if (cancelled) return;
        setPhase(result.phase);
        setIndex(result.index);
        setLastChecked(new Date());
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [version]);

  const recheck = useCallback(() => {
    setPhase("checking");
    setVersion((v) => v + 1);
  }, []);

  const supports = useCallback((spec: EndpointSpec) => supportFor(phase, index, spec), [phase, index]);

  const value = useMemo<ApiStatusValue>(
    () => ({ phase, index, baseUrl: API_BASE_URL || window.location.origin, lastChecked, recheck, supports }),
    [phase, index, lastChecked, recheck, supports],
  );

  return <ApiStatusContext.Provider value={value}>{children}</ApiStatusContext.Provider>;
}

export function useApiStatus(): ApiStatusValue {
  const ctx = useContext(ApiStatusContext);
  if (!ctx) throw new Error("useApiStatus must be used within ApiStatusProvider");
  return ctx;
}

/** Support state for a single endpoint on the connected backend. */
export function useEndpointSupport(spec: EndpointSpec | null): SupportState {
  const { supports } = useApiStatus();
  return spec ? supports(spec) : "supported";
}
