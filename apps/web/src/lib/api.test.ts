import { describe, expect, it } from "vitest";

import { isMissingApi, keyFor, normaliseBase } from "./api";

describe("snapshot request keys", () => {
  it("sort query parameters so the exporter and the client agree", () => {
    expect(keyFor("get", "/api/v1/clusters/c/scenes/r?scenario_id=s1&compare_run_id=r2")).toBe(
      "GET /api/v1/clusters/c/scenes/r?compare_run_id=r2&scenario_id=s1",
    );
    expect(keyFor("POST", "/api/v1/clusters/demo")).toBe("POST /api/v1/clusters/demo");
  });
  it("keeps comma-separated run lists verbatim", () => {
    expect(keyFor("GET", "/api/v1/comparisons?run_ids=a,b")).toBe("GET /api/v1/comparisons?run_ids=a,b");
  });
});

describe("API base URL", () => {
  it("is empty when unset or blank", () => {
    expect(normaliseBase(undefined)).toBe("");
    expect(normaliseBase("  ")).toBe("");
    expect(normaliseBase("/")).toBe("");
  });
  it("drops trailing slashes and a mistaken /api or /api/v1 suffix", () => {
    expect(normaliseBase("https://kuan-api.onrender.com/")).toBe("https://kuan-api.onrender.com");
    expect(normaliseBase("https://kuan-api.onrender.com/api")).toBe("https://kuan-api.onrender.com");
    expect(normaliseBase("https://kuan-api.onrender.com/api/v1/")).toBe("https://kuan-api.onrender.com");
  });
});

describe("snapshot fallback trigger", () => {
  it("treats static-host answers as 'no API here'", () => {
    expect(isMissingApi(404, "text/html")).toBe(true); // Vercel 404 for /api/*
    expect(isMissingApi(200, "text/html; charset=utf-8")).toBe(true); // SPA page served for /api/*
    expect(isMissingApi(502, "text/plain")).toBe(true); // gateway error while the service is down
  });
  it("never masks real API answers", () => {
    expect(isMissingApi(422, "application/problem+json")).toBe(false);
    expect(isMissingApi(503, "application/problem+json")).toBe(false);
    expect(isMissingApi(404, "application/problem+json")).toBe(false);
    expect(isMissingApi(200, "application/json")).toBe(false);
    expect(isMissingApi(429, "text/plain")).toBe(false);
  });
});
