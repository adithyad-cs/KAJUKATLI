import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import type { BoreholeOut, InterpolationGate, VoiAction, VoiResult } from "../../lib/types";
import { BoreholeLog, GatePanel, rankedActions, SourceBadge, VoiTable } from "./EvidenceParts";

// Component fixtures (shape of the API responses; values are test inputs, not results).
const gate: InterpolationGate = {
  allowed: false,
  status: "blocked",
  n_samples: 5,
  n_distinct: 5,
  min_samples: 30,
  collinearity_ratio: 0.82,
  min_collinearity_ratio: 0.1,
  coverage_fraction: 1,
  min_coverage: 0.5,
  issues: [
    {
      rule_id: "V-SD-01",
      severity: "blocker",
      entity: "interpolation",
      entity_id: null,
      field: null,
      message: "Only 5 distinct sample locations; at least 30 are required for a variogram",
      fix: "…",
    },
  ],
  recommendation: "Do not interpolate. Use discrete structural scenarios.",
  diagnostic_label: "Diagnostic — interpolation blocked",
  cluster_id: "clu_x",
  crs: "EPSG:32643",
  sample_source_types: ["observed"],
};

const iv = (seq: number, source: "observed" | "interpreted" | "hypothetical"): BoreholeOut["intervals"][number] => ({
  seq,
  from_depth_m: seq * 10,
  to_depth_m: seq * 10 + 10,
  lithology_code: "FIS",
  lithology_name: "fissured / fractured weathered rock",
  weathering_class: "W3",
  weathering_name: "moderately weathered",
  fracture_observed: source === "observed" ? true : null,
  water_strike_depth_m: seq === 1 ? 14.5 : null,
  source_type: source,
  data_class: source === "observed" ? "measured" : source,
  confidence: 0.7,
  confidence_basis: null,
  interpreter_id: source === "interpreted" ? "int-07" : null,
});

const borehole: BoreholeOut = {
  borehole_id: "bh_1",
  cluster_id: "clu_x",
  name: "Test log",
  x: 500000,
  y: 1600000,
  crs: "EPSG:32643",
  ground_elevation_m: 600,
  vertical_datum: "EGM2008",
  total_depth_m: 30,
  data_class: "mixed",
  depth_reference: "m below ground level, borehole assumed vertical",
  provenance: { source_types: { observed: 1, interpreted: 1, hypothetical: 1, software_test: 0 }, reprojected: false },
  warnings: [],
  intervals: [iv(0, "observed"), iv(1, "interpreted"), iv(2, "hypothetical")],
  created_at: null,
};

const action = (id: string, rank: number | null, evsi: number | null, status: VoiAction["status"] = "assessed"): VoiAction => ({
  action_id: id,
  kind: "pumping_test",
  kind_label: "Controlled pumping test",
  label: `Test ${id}`,
  well_id: "wel_W2",
  receptor_id: "rcp_R2",
  sigma_m: 0.02,
  cost: null,
  cost_unit: null,
  feasible: status !== "not_feasible",
  origin: "documented",
  addresses: "W2→R2",
  status,
  reason: status === "assessed" ? null : "no consent",
  rank,
  evsi_m3eq_per_week: evsi,
  evsi_standard_error_m3eq: evsi === null ? null : 1.5,
  evsi_m3eq_over_horizon: evsi,
  evsi_fraction_of_evpi: evsi === null ? null : evsi / 300,
  expected_loss_after_m3eq: null,
  shortage_reduction_m3_per_week: evsi,
  fulfilment_after_pct: null,
  fulfilment_gain_pct_points: evsi === null ? null : evsi / 20,
  expected_exceedance_after_m: 0,
  exceedance_outcome_share: 0,
  mean_credible_subset_size: 9,
  predicted_range_m: [0, 0.1],
  signal_to_noise: 5,
  max_usable_supply_gain_m3_per_week: null,
  evsi_per_cost_unit: null,
  net_value: null,
  net_value_unit: null,
  explanation: `why ${id}`,
  what_would_change: `change ${id}`,
});

const voi = (actions: VoiAction[]): VoiResult => ({
  status: "assessed",
  reason: null,
  method: {
    name: "evsi_preposterior",
    decision_rule: "P-SCN over the credible subset",
    loss: "L",
    rho_m3eq_per_m: 10000,
    lr_keep: 0.05,
    n_noise: 200,
    seed: 20261129,
    decision_horizon_weeks: 1,
    prior: "equal",
    prior_rationale: "equal weights over the documented scenarios (assumption)",
  },
  n_scenarios: 18,
  prior: { expected_loss_m3eq_per_week: 500, expected_shortage_m3_per_week: 500, fulfilment_pct: 70, expected_exceedance_m: 0 },
  evpi_m3eq_per_week: 300,
  actions,
  recommendation: { action_id: "a_top", label: "Test a_top", text: "Recommended next measurement: Test a_top.", review_status: "pending_hydrogeologist_review" },
  review_status: "pending_hydrogeologist_review",
  data_class: "derived",
  provenance: "derived",
  assumptions: ["A-V01: σ"],
  limitations: ["equal prior weights are an assumption"],
  run_id: "run_x",
  base_run_formulation: "scn",
  base_run_note: null,
  analysis_hash: "h",
  computed_at: "2026-12-01T00:00:00+00:00",
  is_software_test: false,
});

describe("Subsurface evidence", () => {
  afterEach(cleanup);

  it("shows why interpolation is gated when N < 30, with the recommendation", () => {
    render(<GatePanel gate={gate} />);
    expect(screen.getByText("interpolation blocked")).toBeTruthy();
    expect(screen.getByText("5 of 30 needed")).toBeTruthy();
    expect(screen.getByText("V-SD-01")).toBeTruthy();
    expect(screen.getByText("Diagnostic — interpolation blocked")).toBeTruthy();
    expect(screen.getByText(/discrete structural scenarios/)).toBeTruthy();
  });

  it("labels every interval's provenance in words, not colour alone", () => {
    render(<BoreholeLog bh={borehole} />);
    const log = screen.getByRole("region", { name: "Interval log of Test log" });
    for (const word of ["observed", "interpreted", "hypothetical"]) expect(within(log).getAllByText(word).length).toBeGreaterThan(0);
    expect(within(log).getByText("int-07")).toBeTruthy();
    expect(within(log).getAllByText("W3 · moderately weathered").length).toBe(3);
    expect(within(log).getByText("n/a")).toBeTruthy(); // confidence is not shown for hypothetical intervals
    expect(within(log).getByText(/never reprojects silently/)).toBeTruthy();
  });

  it("renders source badges with their names", () => {
    render(
      <>
        <SourceBadge type="observed" />
        <SourceBadge type="interpreted" />
        <SourceBadge type="hypothetical" />
        <SourceBadge type="software_test" />
      </>,
    );
    expect(screen.getByTitle("Source: hypothetical").textContent).toBe("hypothetical");
    expect(screen.getByTitle("Source: software test").textContent).toBe("software test");
    expect(screen.getByTitle("Source: observed").textContent).toBe("observed");
  });
});

describe("What to measure next (EVSI)", () => {
  afterEach(cleanup);

  const result = voi([action("a_low", 2, 10), action("a_off", null, null, "not_feasible"), action("a_top", 1, 74.25)]);

  it("orders ranked actions first, unranked last", () => {
    expect(rankedActions(result).map((a) => a.action_id)).toEqual(["a_top", "a_low", "a_off"]);
  });

  it("shows the ranked table, the recommendation and the review status", () => {
    render(<VoiTable result={result} />);
    const rows = screen.getByRole("region", { name: "Ranked candidate measurements" }).querySelectorAll("tbody tr");
    expect([...rows].map((r) => r.getAttribute("data-action"))).toEqual(["a_top", "a_low", "a_off"]);
    expect(rows[0]?.textContent).toContain("74.25 ± 1.50");
    expect(rows[0]?.textContent).toContain("25 %"); // share of EVPI = 74.25 / 300
    expect(rows[2]?.textContent).toContain("no consent");
    expect(screen.getByText("Recommended next measurement")).toBeTruthy();
    expect(screen.getByText("pending hydrogeologist review")).toBeTruthy();
    expect(screen.getAllByText("not entered").length).toBe(3); // KUAN never invents costs
  });
});
