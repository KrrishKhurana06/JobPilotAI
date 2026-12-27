import { useCallback, useEffect, useRef, useState, type DependencyList, type Dispatch, type SetStateAction } from "react";
import type { EndpointSpec } from "../services/api/endpoints";
import type { SupportState } from "../services/api/capabilities";
import { useEndpointSupport } from "../contexts/ApiStatusContext";

export type QueryStatus = "idle" | "checking" | "unsupported" | "loading" | "error" | "ready";

export interface EndpointQuery<T> {
  status: QueryStatus;
  data: T | undefined;
  error: unknown;
  /** True while a refetch runs after data has already been shown. */
  refreshing: boolean;
  refetch: () => void;
  setData: Dispatch<SetStateAction<T | undefined>>;
}

/**
 * Loads data for one backend endpoint.
 *
 * - Waits for the capability check, then reports "unsupported" without calling the API
 *   when the connected backend does not expose the route.
 * - Aborts in-flight requests when deps change or the component unmounts.
 * - Pass `fetcher = null` to disable the query.
 */
export function useEndpointQuery<T>(
  spec: EndpointSpec | null,
  fetcher: ((signal: AbortSignal) => Promise<T>) | null,
  deps: DependencyList,
): EndpointQuery<T> {
  const support: SupportState = useEndpointSupport(spec);
  const [data, setData] = useState<T | undefined>(undefined);
  const [error, setError] = useState<unknown>(null);
  const [loaded, setLoaded] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  const runnable = Boolean(fetcher) && support !== "checking" && support !== "unsupported";

  useEffect(() => {
    if (!runnable || !fetcherRef.current) return;
    const controller = new AbortController();
    setError(null);
    setRefreshing(loaded);
    fetcherRef.current(controller.signal)
      .then((result) => {
        if (controller.signal.aborted) return;
        setData(result);
        setLoaded(true);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(err);
        setLoaded(true);
      })
      .finally(() => {
        if (!controller.signal.aborted) setRefreshing(false);
      });
    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [runnable, reloadKey, ...deps]);

  const refetch = useCallback(() => setReloadKey((k) => k + 1), []);

  let status: QueryStatus;
  if (!fetcher) status = "idle";
  else if (support === "checking") status = "checking";
  else if (support === "unsupported") status = "unsupported";
  else if (error && !loaded) status = "error";
  else if (!loaded) status = "loading";
  else if (error) status = "error";
  else status = "ready";

  return { status, data, error, refreshing, refetch, setData };
}

/** Wraps an async action with pending + error state. */
export function useAction<TArgs extends unknown[], TResult>(fn: (...args: TArgs) => Promise<TResult>) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const fnRef = useRef(fn);
  fnRef.current = fn;

  const run = useCallback(async (...args: TArgs): Promise<TResult> => {
    setPending(true);
    setError(null);
    try {
      return await fnRef.current(...args);
    } catch (err) {
      setError(err);
      throw err;
    } finally {
      setPending(false);
    }
  }, []);

  return { run, pending, error, reset: () => setError(null) };
}

/** Returns a value that only updates after `delay` ms of inactivity. */
export function useDebouncedValue<T>(value: T, delay = 300): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const id = window.setTimeout(() => setDebounced(value), delay);
    return () => window.clearTimeout(id);
  }, [value, delay]);
  return debounced;
}

/** Normalises FastAPI-style list responses: either a bare array or a paginated envelope. */
export function asList<T>(value: T[] | { items: T[] } | undefined | null): T[] {
  if (!value) return [];
  return Array.isArray(value) ? value : value.items ?? [];
}

export function asTotal<T>(value: T[] | { items: T[]; total?: number } | undefined | null): number {
  if (!value) return 0;
  if (Array.isArray(value)) return value.length;
  return value.total ?? value.items?.length ?? 0;
}
