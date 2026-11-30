import { describe, expect, it } from "vitest";

import { keyFor } from "./api";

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
