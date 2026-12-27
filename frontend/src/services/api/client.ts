/**
 * Centralized HTTP client for the JobPilot AI FastAPI backend.
 *
 * - Base URL comes from VITE_API_BASE_URL (empty = same origin).
 * - JWT bearer token is stored in localStorage and attached to every authenticated request.
 * - A 401 on an authenticated request clears the session and emits AUTH_EXPIRED_EVENT.
 * - Errors are normalised into ApiError with a human-readable message.
 */

export const API_BASE_URL: string = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");

const TOKEN_KEY = "jobpilot.session.token";

export const AUTH_EXPIRED_EVENT = "jobpilot:auth-expired";

export const tokenStore = {
  get(): string | null {
    try {
      return window.localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  },
  set(token: string): void {
    try {
      window.localStorage.setItem(TOKEN_KEY, token);
    } catch {
      /* storage unavailable: session lives only in memory for this page */
    }
  },
  clear(): void {
    try {
      window.localStorage.removeItem(TOKEN_KEY);
    } catch {
      /* ignore */
    }
  },
};

export class ApiError extends Error {
  readonly status: number;
  readonly detail: unknown;

  constructor(status: number, message: string, detail?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }

  /** The request never reached the backend (offline, CORS, server down). */
  get isNetwork(): boolean {
    return this.status === 0;
  }

  get isUnauthorized(): boolean {
    return this.status === 401;
  }

  /** The backend does not expose this route (or method) in its current build. */
  get isUnavailable(): boolean {
    return this.status === 404 || this.status === 405 || this.status === 501;
  }
}

export type HttpMethod = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

export type QueryValue = string | number | boolean | null | undefined | ReadonlyArray<string | number>;

export interface RequestOptions {
  method?: HttpMethod;
  query?: Record<string, QueryValue>;
  body?: unknown;
  formData?: FormData;
  signal?: AbortSignal;
  /** Set to false for public endpoints such as login/register. Defaults to true. */
  auth?: boolean;
}

function buildUrl(path: string, query?: Record<string, QueryValue>): string {
  const url = new URL(`${API_BASE_URL}${path}`, window.location.origin);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value === undefined || value === null || value === "") continue;
      if (Array.isArray(value)) {
        value.forEach((v) => url.searchParams.append(key, String(v)));
      } else {
        url.searchParams.set(key, String(value));
      }
    }
  }
  return url.toString();
}

function defaultMessage(status: number): string {
  if (status === 401) return "Your session has expired. Please sign in again.";
  if (status === 403) return "You do not have permission to perform this action.";
  if (status === 404) return "This capability is not exposed by the connected backend.";
  if (status === 405 || status === 501) return "This action is not supported by the connected backend.";
  if (status === 409) return "This change conflicts with the current data. Refresh and try again.";
  if (status === 413) return "The file is too large for the backend to accept.";
  if (status === 422) return "Some fields are invalid. Please review the form.";
  if (status === 429) return "Too many requests. Please wait a moment and try again.";
  if (status >= 500) return "The backend encountered an error. Please try again shortly.";
  return `Request failed (HTTP ${status}).`;
}

function extractMessage(payload: unknown): string | null {
  if (!payload || typeof payload !== "object") return typeof payload === "string" ? payload : null;
  const record = payload as Record<string, unknown>;
  const detail = record.detail ?? record.message ?? record.error;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => (item && typeof item === "object" && "msg" in item ? String((item as { msg: unknown }).msg) : null))
      .filter((v): v is string => Boolean(v));
    if (parts.length) return parts.join(" ");
  }
  return null;
}

async function parseBody(res: Response): Promise<unknown> {
  if (res.status === 204) return undefined;
  const contentType = res.headers.get("content-type") ?? "";
  if (contentType.includes("application/json")) {
    try {
      return await res.json();
    } catch {
      return null;
    }
  }
  const text = await res.text();
  return text.length ? text : null;
}

function isAbortError(err: unknown): boolean {
  return err instanceof DOMException && err.name === "AbortError";
}

function buildHeaders(opts: RequestOptions, accept: string): Record<string, string> {
  const headers: Record<string, string> = { Accept: accept };
  if (opts.auth !== false) {
    const token = tokenStore.get();
    if (token) headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

async function send(path: string, opts: RequestOptions, accept: string): Promise<Response> {
  const headers = buildHeaders(opts, accept);
  let body: BodyInit | undefined;
  if (opts.formData) {
    body = opts.formData;
  } else if (opts.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(opts.body);
  }

  let res: Response;
  try {
    res = await fetch(buildUrl(path, opts.query), {
      method: opts.method ?? "GET",
      headers,
      body,
      signal: opts.signal,
    });
  } catch (err) {
    if (isAbortError(err)) throw err;
    throw new ApiError(0, "Cannot reach the JobPilot AI backend. Check your connection or the configured API base URL.");
  }

  if (!res.ok) {
    const payload = await parseBody(res).catch(() => null);
    if (res.status === 401 && opts.auth !== false) {
      tokenStore.clear();
      window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT));
    }
    throw new ApiError(res.status, extractMessage(payload) ?? defaultMessage(res.status), payload);
  }
  return res;
}

/** JSON request helper. Throws ApiError on any non-2xx response. */
export async function apiRequest<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const res = await send(path, opts, "application/json");
  return (await parseBody(res)) as T;
}

/** Binary download helper (resume files, data exports). */
export async function apiBlob(path: string, opts: RequestOptions = {}): Promise<Blob> {
  const res = await send(path, opts, "*/*");
  return res.blob();
}

/** Plain GET without auth, used for public metadata such as the OpenAPI document. */
export async function publicGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  return apiRequest<T>(path, { auth: false, signal });
}
