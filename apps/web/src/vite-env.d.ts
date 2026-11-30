/// <reference types="vite/client" />
interface ImportMetaEnv {
  readonly VITE_DATA_MODE?: "live" | "snapshot";
  readonly VITE_API_BASE_URL?: string;
  readonly VITE_KUAN_ENV?: string;
}
interface ImportMeta {
  readonly env: ImportMetaEnv;
}
