import { describe, expect, it, vi } from "vitest";

import { failedModuleUrl, isChunkLoadError, retryable } from "./retryableImport";

describe("retryable import", () => {
  it("reuses a successful load", async () => {
    const factory = vi.fn(() => Promise.resolve({ default: 1 }));
    const load = retryable(factory);
    expect(await load()).toEqual({ default: 1 });
    expect(await load()).toEqual({ default: 1 });
    expect(factory).toHaveBeenCalledTimes(1);
  });

  it("requests the module again after a failure instead of keeping the rejection", async () => {
    const factory = vi.fn().mockRejectedValueOnce(new TypeError("Importing a module script failed.")).mockResolvedValueOnce({ default: 2 });
    const load = retryable(factory as () => Promise<{ default: number }>);
    await expect(load()).rejects.toThrow("Importing a module script failed.");
    expect(await load()).toEqual({ default: 2 });
    expect(factory).toHaveBeenCalledTimes(2);
  });

  it("reads the failed same-origin module URL (without an old attempt marker) and ignores other origins", () => {
    const origin = window.location.origin;
    expect(failedModuleUrl(new TypeError(`Failed to fetch dynamically imported module: ${origin}/src/routes/Overview.tsx?attempt=3`))).toBe(
      `${origin}/src/routes/Overview.tsx`,
    );
    expect(failedModuleUrl(new TypeError(`Failed to fetch dynamically imported module: ${origin}/assets/Overview-a1b2.js`))).toBe(`${origin}/assets/Overview-a1b2.js`);
    expect(failedModuleUrl(new TypeError("Failed to fetch dynamically imported module: https://cdn.example.org/x.js"))).toBeNull();
    expect(failedModuleUrl(new TypeError("Importing a module script failed."))).toBeNull();
  });

  it("recognises chunk-load failures in the major browsers' wording", () => {
    expect(isChunkLoadError(new TypeError("Failed to fetch dynamically imported module: /a.js"))).toBe(true);
    expect(isChunkLoadError(new TypeError("Importing a module script failed."))).toBe(true);
    expect(isChunkLoadError(new TypeError("error loading dynamically imported module: /a.js"))).toBe(true);
    expect(isChunkLoadError(new Error("Cannot read properties of undefined"))).toBe(false);
  });
});
