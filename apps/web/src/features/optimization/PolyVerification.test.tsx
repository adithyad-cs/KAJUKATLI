import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import type { PolyhedralSummary, ReceptorStatus } from "../../lib/types";
import { PolyVerification, vertexSummary } from "./PolyVerification";

// Fixture in the shape of the API's P-POLY block (test inputs, not results).
const poly: PolyhedralSummary = {
  name: "rss: ensemble box + pairwise caps",
  source: "ensemble_box_pairs",
  n_rows: { rcp_R1: 15, rcp_R2: 15 },
  max_sum_alpha_m_per_m3_per_week: { rcp_R1: 0.001, rcp_R2: 0.001 },
  worst_case_drawdown_m: { rcp_R1: 0.55, rcp_R2: 0.4473 },
  method: "LP strong duality; the worst case is re-checked from the primal side at the returned plan",
  vertex_check: {
    rcp_R1: { status: "verified", n_vertices: 84, max_drawdown_m: 0.55, limit_m: 0.55, exceeding_vertices: 0 },
    rcp_R2: { status: "verified", n_vertices: 98, max_drawdown_m: 0.4473, limit_m: 0.45, exceeding_vertices: 0 },
  },
};
const receptors = [
  { receptor_id: "rcp_R1", name: "R1" },
  { receptor_id: "rcp_R2", name: "R2" },
] as ReceptorStatus[];

describe("P-POLY worst-case verification", () => {
  afterEach(cleanup);

  it("sums the vertex check over receptors", () => {
    expect(vertexSummary(poly)).toEqual({ vertices: 182, exceeding: 0, verified: true });
    const bad = { ...poly, vertex_check: { rcp_R1: { status: "violated" as const, n_vertices: 4, exceeding_vertices: 1 } } };
    expect(vertexSummary(bad)).toEqual({ vertices: 4, exceeding: 1, verified: false });
  });

  it("shows each receptor's worst case, vertices checked and status, labelled in-sample", () => {
    render(<PolyVerification poly={poly} receptors={receptors} />);
    expect(screen.getByText(/pairwise coupling caps/)).toBeTruthy();
    expect(screen.getByText("84")).toBeTruthy();
    expect(screen.getByText("98")).toBeTruthy();
    expect(screen.getAllByText("verified").length).toBe(2);
    expect(screen.getByText(/0 of 182 vertices exceed a protected limit/)).toBeTruthy();
    expect(screen.getByText(/In-sample/)).toBeTruthy();
  });
});
