import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Every build ships the offline snapshot (public/snapshot/, exported by scripts/export_snapshot.py); `--mode snapshot`
// forces snapshot mode, otherwise the client chooses live or snapshot at run time (src/lib/api.ts).
export default defineConfig(() => ({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: { "/api": { target: "http://127.0.0.1:8000", changeOrigin: false } },
  },
  preview: { port: 4173, strictPort: true, proxy: { "/api": "http://127.0.0.1:8000" } },
  build: { target: "es2022", chunkSizeWarningLimit: 1500, sourcemap: false },
}));
