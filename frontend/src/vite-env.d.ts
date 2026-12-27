/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Base URL of the existing FastAPI backend, e.g. https://api.example.com. Empty = same origin. */
  readonly VITE_API_BASE_URL?: string;
  /** Optional application version label shown in Settings > System status. */
  readonly VITE_APP_VERSION?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
