import { defineConfig } from "@playwright/test";

// E2E against a running stack (API on :8000 + `npm run dev`). In environments with a pre-installed Chromium,
// set PW_CHROMIUM_PATH (e.g. /opt/pw-browsers/chromium-<rev>/chrome-linux/chrome); in CI run `npx playwright install chromium`.
export default defineConfig({
  testDir: "e2e",
  timeout: 90_000,
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: process.env.KUAN_E2E_BASE_URL ?? "http://127.0.0.1:5173",
    viewport: { width: 1440, height: 900 },
    launchOptions: process.env.PW_CHROMIUM_PATH ? { executablePath: process.env.PW_CHROMIUM_PATH } : {},
  },
});
