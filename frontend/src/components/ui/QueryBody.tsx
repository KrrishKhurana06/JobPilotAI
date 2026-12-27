import type { ReactNode } from "react";
import type { EndpointQuery } from "../../hooks/useAsync";
import type { EndpointSpec } from "../../services/api/endpoints";
import { ErrorState, LoadingSkeleton, UnavailableState } from "./Primitives";

interface QueryBodyProps<T> {
  query: EndpointQuery<T>;
  /** Endpoint used for the "not available on this backend" message. */
  spec?: EndpointSpec | null;
  /** Human-readable feature name for unavailable/error messaging. */
  feature: string;
  skeleton?: "list" | "cards" | "table" | "detail" | "lines";
  skeletonRows?: number;
  isEmpty?: (data: T) => boolean;
  empty?: ReactNode;
  compact?: boolean;
  children: (data: T) => ReactNode;
}

/**
 * Renders the right state for a backend query: skeleton while loading, an explicit unavailable
 * message when the backend does not expose the route, an error with retry, an empty state, or content.
 */
export function QueryBody<T>({ query, spec, feature, skeleton = "list", skeletonRows = 4, isEmpty, empty, compact, children }: QueryBodyProps<T>) {
  switch (query.status) {
    case "idle":
      return null;
    case "checking":
    case "loading":
      return <LoadingSkeleton variant={skeleton} rows={skeletonRows} label={`Loading ${feature.toLowerCase()}`} />;
    case "unsupported":
      return <UnavailableState feature={feature} spec={spec} compact={compact} />;
    case "error":
      return <ErrorState error={query.error} onRetry={query.refetch} compact={compact} title={`${feature} could not be loaded`} />;
    case "ready":
      if (query.data === undefined || query.data === null) return empty ?? null;
      if (isEmpty?.(query.data)) return <>{empty ?? null}</>;
      return <>{children(query.data)}</>;
    default:
      return null;
  }
}
