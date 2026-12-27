import { API_BASE_URL, ApiError, apiRequest } from "./client";
import type { EndpointSpec } from "./endpoints";

/**
 * Backend capability discovery.
 *
 * FastAPI publishes its routes at /openapi.json. The frontend reads that document once and
 * only offers features whose routes are actually registered. This prevents the UI from
 * showing a provider, feature or action as working when the backend cannot perform it.
 */

export type OpenApiIndex = Map<string, Set<string>>;

export type BackendPhase = "checking" | "online" | "unreachable" | "undocumented";

export type SupportState = "checking" | "supported" | "unsupported" | "unknown";

interface OpenApiDocument {
  paths?: Record<string, Record<string, unknown>>;
}

/** Normalises a path so {job_id} and {id} compare equal. */
export function normalizeRoute(path: string): string {
  return path.replace(/\{[^}]+\}/g, "{}").replace(/\/+$/, "") || "/";
}

export function buildOpenApiIndex(doc: OpenApiDocument): OpenApiIndex {
  const index: OpenApiIndex = new Map();
  for (const [path, operations] of Object.entries(doc.paths ?? {})) {
    const key = normalizeRoute(path);
    const methods = index.get(key) ?? new Set<string>();
    for (const method of Object.keys(operations)) {
      methods.add(method.toLowerCase());
    }
    index.set(key, methods);
  }
  return index;
}

export interface CapabilityResult {
  phase: BackendPhase;
  index: OpenApiIndex | null;
}

/** Loads the OpenAPI document. Never throws: failures are encoded in `phase`. */
export async function discoverBackend(signal?: AbortSignal): Promise<CapabilityResult> {
  try {
    const doc = await apiRequest<OpenApiDocument>("/api/v1/openapi.json", { auth: false, signal });
    if (!doc || typeof doc !== "object" || !doc.paths) {
      return { phase: "undocumented", index: null };
    }
    return { phase: "online", index: buildOpenApiIndex(doc) };
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    if (err instanceof ApiError && err.isNetwork) return { phase: "unreachable", index: null };
    // 404 / HTML fallback / parse failures: the backend is up but does not publish its schema.
    return { phase: "undocumented", index: null };
  }
}

export function supportFor(phase: BackendPhase, index: OpenApiIndex | null, spec: EndpointSpec): SupportState {
  if (phase === "checking") return "checking";
  if (phase !== "online" || !index) return "unknown";
  const methods = index.get(normalizeRoute(spec.path));
  return methods?.has(spec.method.toLowerCase()) ? "supported" : "unsupported";
}

export const API_DOCS_URL = `${API_BASE_URL}/docs`;
