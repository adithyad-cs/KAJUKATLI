// Types mirroring the M1 API responses (services/api/kuan_api). Field names keep the unit suffixes.

export type DataClass =
  | "measured"
  | "interpreted"
  | "modelled"
  | "simulated"
  | "conceptual"
  | "cited_prior"
  | "hypothetical"
  | "derived"
  | "software_test";
export type Formulation = "det" | "scn" | "box" | "bud" | "poly" | "fair";
export type SolverStatus =
  | "optimal"
  | "feasible"
  | "infeasible"
  | "unbounded"
  | "time_limit"
  | "numerical_issue"
  | "error"
  | "not_assessable";

export interface Well {
  well_id: string;
  name: string;
  x_m: number;
  y_m: number;
  ground_elevation_masl: number | null;
  total_depth_m: number | null;
  casing_depth_m: number | null;
  pump_depth_m: number | null;
  pump_rate_m3_per_h: number | null;
  allowed_hours_per_week: number | null;
  capacity_m3_per_week: number;
  demand_m3_per_week: number;
  delivery_factor: number;
  owner_alias: string;
  data_class: DataClass;
}

export interface Receptor {
  receptor_id: string;
  name: string;
  kind: string;
  x_m: number;
  y_m: number;
  baseline_drawdown_m: number | null;
  protected_limit_m: number | null;
  threshold_source: string | null;
  data_class: DataClass;
}

export interface Borehole {
  borehole_id: string;
  well_id: string;
  name: string;
  x_m: number;
  y_m: number;
  collar_masl: number;
  total_depth_m: number;
  casing_depth_m: number | null;
  pump_depth_m: number | null;
  static_water_level_mbgl: number;
  intervals: { from_mbgl: number; to_mbgl: number; unit_code: string; unit_name: string }[];
  water_strikes: { depth_mbgl: number; note: string }[];
  data_class: DataClass;
}

export type ClusterKind = "software_test_benchmark" | "cited_prior_hybrid" | "user";

export interface RegionalPrior {
  key: string;
  label: string;
  value: string;
  unit: string | null;
  source: string;
}

export interface ProvenanceLabel {
  key: DataClass;
  label: string;
  applies_to: string;
}

export interface Cluster {
  cluster_id: string;
  name: string;
  crs: string;
  vertical_datum: string | null;
  is_software_test: boolean;
  cluster_kind: ClusterKind;
  data_class: DataClass | null;
  display_frame: { x0_m: number; y0_m: number; dz_m: number; slope_x: number };
  regional_priors: RegionalPrior[] | null;
  layout: {
    data_class: DataClass;
    footprint_m: [number, number];
    wells: { well_id: string; name: string; crop: string; area_ac: number; crop_water_use_mm_per_day: number; pump_hp: number; pump_rate_m3_per_h: number }[];
    receptors: { receptor_id: string; name: string; ground_rl_msl_m: number; static_depth_mbgl: number; allowed_drawdown_m: number }[];
    notes: string[];
  } | null;
  provenance_labels: ProvenanceLabel[];
  wells: Well[];
  receptors: Receptor[];
  scenario_sets: { set_id: string; name: string; role: string; nominal_scenario_id: string | null; scenario_count: number }[];
  boreholes: { boreholes: Borehole[]; limitations: string[] } | null;
  notice: string | null;
}

export interface ValidationIssue {
  rule_id: string;
  severity: "blocker" | "warning" | "info";
  entity: string;
  entity_id: string | null;
  field: string | null;
  message: string;
  fix: string;
}

export interface ValidationReport {
  valid: boolean;
  blocker_count: number;
  warning_count: number;
  completeness_pct: number;
  unchecked_receptor_ids: string[];
  excluded_well_ids: string[];
  issues: ValidationIssue[];
}

export interface PlanningScenario {
  planning_scenario_id: string;
  cluster_id: string;
  name: string;
  status: "draft" | "validated";
  overrides: Record<string, Record<string, number | null>>;
  validation: ValidationReport | null;
  input_snapshot_hash: string | null;
  created_at: string;
  bundle?: { scenario_sets: ScenarioSetDetail[] };
}

export interface ScenarioDetail {
  scenario_id: string;
  label: string;
  receptor_ids: string[];
  well_ids: string[];
  alpha_m_per_m3_per_week: number[][];
  unit: string;
  response_method: string;
  parameters: {
    transmissivity_m2_per_day?: number;
    storativity?: number;
    connection_hypothesis?: { hypothesis_id: string; label: string; status: string; multiplier: number };
  };
  calibration_status: string;
  data_class: DataClass;
  limitations: string[];
}

export interface ScenarioSetDetail {
  set_id: string;
  name: string;
  role: "optimization" | "holdout" | "stress";
  nominal_scenario_id: string | null;
  scenarios: ScenarioDetail[];
}

export interface ScheduleRow {
  well_id: string;
  name: string;
  owner_alias: string;
  pumping_m3_per_week: number;
  upper_bound_m3_per_week: number;
  capacity_m3_per_week: number;
  demand_m3_per_week: number;
  delivery_factor: number;
  usable_supply_m3_per_week: number;
  unmet_m3_per_week: number;
  normalized_shortage: number;
  limited_by: "curtailed" | "fairness_cap" | "capacity" | "full_demand" | "drawdown_limit";
  pumping_hours_equivalent_h_per_week: number | null;
}

export interface Evaluation {
  scenario_set_id: string;
  name: string;
  role: string;
  evaluation_label: "in_sample" | "hold_out" | "overlap" | "stress";
  n_scenarios: number;
  violations: number;
  worst_drawdown_m: Record<string, number>;
  worst_margin_m: Record<string, number>;
  nominal_drawdown_m: Record<string, number> | null;
  outcomes?: {
    scenario_id: string;
    label: string;
    drawdown_m: Record<string, number>;
    margin_m: Record<string, number>;
    violated_receptor_ids: string[];
  }[];
}

export interface ReceptorStatus {
  receptor_id: string;
  name: string;
  status: "within" | "binding" | "violated" | "unchecked";
  protected_limit_m?: number | null;
  baseline_drawdown_m?: number | null;
  nominal_drawdown_m?: number | null;
  worst_drawdown_m?: number;
  worst_margin_m?: number;
  threshold_source?: string | null;
}

export interface Explanation {
  kind: string;
  text: string;
  refs: Record<string, unknown>;
}

export interface Run {
  run_id: string;
  cluster_id: string;
  planning_scenario_id: string;
  planning_scenario_name: string;
  formulation: Formulation;
  formulation_label: string;
  solver_status: SolverStatus;
  solver_message: string;
  created_at: string;
  input_snapshot_hash: string;
  is_software_test: boolean;
  data_class: DataClass;
  scenario_set_id: string;
  scenario_set_name: string;
  boundary_statement: string;
  limitations: string[];
  unchecked_receptor_ids: string[];
  solve_time_s: number;
  explanations: Explanation[];
  diagnostic: { label: string; message: string; relaxations: Record<string, unknown>[]; exportable: false } | null;
  schedule: ScheduleRow[];
  metrics: {
    fulfilment_pct: number;
    total_pumping_m3_per_week: number;
    usable_supply_m3_per_week: number;
    total_demand_m3_per_week: number;
    total_unmet_m3_per_week: number;
    max_normalized_shortage: number;
    shortage_spread: number;
    objective_m3_equivalent: number;
    price_of_robustness_pct: number | null;
  } | null;
  evaluations: Evaluation[];
  receptors: ReceptorStatus[];
  shadow_prices: {
    unit: string;
    finite_difference_0_01m: Record<string, number | null> | null;
    lp_duals: Record<string, number>;
    note: string;
  } | null;
  fairness: { tau_star: number; rule: string } | null;
  manifest_url: string;
  /** P-POLY only: resolved uncertainty sets, primal worst case and the vertex check at the returned plan. */
  polyhedral?: PolyhedralSummary | null;
}

export interface VertexCheck {
  status: "verified" | "violated" | "not_enumerated";
  n_vertices?: number;
  max_drawdown_m?: number | null;
  limit_m?: number;
  exceeding_vertices?: number;
  reason?: string;
}

export interface PolyhedralSummary {
  name: string;
  source: "explicit" | "ensemble_box" | "ensemble_box_pairs";
  n_rows: Record<string, number>;
  max_sum_alpha_m_per_m3_per_week: Record<string, number>;
  worst_case_drawdown_m: Record<string, number>;
  method: string;
  vertex_check: Record<string, VertexCheck> | null;
}

export type SourceType = "observed" | "interpreted" | "hypothetical" | "software_test";

export interface BoreholeIntervalOut {
  seq: number;
  from_depth_m: number;
  to_depth_m: number;
  lithology_code: string;
  lithology_name: string | null;
  weathering_class: string | null;
  weathering_name: string | null;
  fracture_observed: boolean | null;
  water_strike_depth_m: number | null;
  source_type: SourceType;
  data_class: DataClass;
  confidence: number;
  confidence_basis: string | null;
  interpreter_id: string | null;
}

export interface ValidationIssueOut {
  rule_id: string;
  severity: "blocker" | "warning" | "info";
  entity: string;
  entity_id: string | null;
  field: string | null;
  message: string;
  fix: string;
}

export interface BoreholeOut {
  borehole_id: string;
  cluster_id: string;
  name: string;
  x: number;
  y: number;
  crs: string;
  ground_elevation_m: number | null;
  vertical_datum: string | null;
  total_depth_m: number | null;
  data_class: DataClass | "mixed";
  depth_reference: string;
  provenance: { source_types: Record<SourceType, number>; reprojected: boolean };
  warnings: ValidationIssueOut[];
  intervals: BoreholeIntervalOut[];
  created_at: string | null;
}

export interface InterpolationGate {
  allowed: boolean;
  status: "allowed" | "blocked";
  n_samples: number;
  n_distinct: number;
  min_samples: number;
  collinearity_ratio: number | null;
  min_collinearity_ratio: number;
  coverage_fraction: number | null;
  min_coverage: number;
  issues: ValidationIssueOut[];
  recommendation: string | null;
  diagnostic_label: string | null;
  cluster_id: string;
  crs: string;
  sample_source_types: SourceType[];
}

export interface VoiAction {
  action_id: string;
  kind: "pumping_test" | "observation_period";
  kind_label: string;
  label: string;
  well_id: string | null;
  receptor_id: string | null;
  sigma_m: number;
  cost: number | null;
  cost_unit: string | null;
  feasible: boolean;
  origin: "user" | "documented" | "generated";
  addresses: string;
  status: "assessed" | "not_feasible" | "not_assessable";
  reason: string | null;
  rank: number | null;
  evsi_m3eq_per_week: number | null;
  evsi_standard_error_m3eq: number | null;
  evsi_m3eq_over_horizon: number | null;
  evsi_fraction_of_evpi: number | null;
  expected_loss_after_m3eq: number | null;
  shortage_reduction_m3_per_week: number | null;
  fulfilment_after_pct: number | null;
  fulfilment_gain_pct_points: number | null;
  expected_exceedance_after_m: number | null;
  exceedance_outcome_share: number | null;
  mean_credible_subset_size: number | null;
  predicted_range_m: [number, number] | null;
  signal_to_noise: number | null;
  max_usable_supply_gain_m3_per_week: number | null;
  evsi_per_cost_unit: number | null;
  net_value: number | null;
  net_value_unit: string | null;
  explanation: string;
  what_would_change: string;
}

export interface VoiResult {
  status: "assessed" | "not_assessable";
  reason: string | null;
  method: {
    name: string;
    decision_rule: string;
    loss: string;
    rho_m3eq_per_m: number;
    lr_keep: number;
    n_noise: number;
    seed: number;
    decision_horizon_weeks: number;
    prior: "equal" | "explicit";
    prior_rationale: string | null;
  };
  n_scenarios: number;
  prior: {
    expected_loss_m3eq_per_week: number | null;
    expected_shortage_m3_per_week: number | null;
    fulfilment_pct: number | null;
    expected_exceedance_m: number | null;
  };
  evpi_m3eq_per_week: number | null;
  actions: VoiAction[];
  recommendation: { action_id: string | null; label: string | null; text: string; review_status: string } | null;
  review_status: string;
  data_class: DataClass;
  provenance: "derived";
  assumptions: string[];
  limitations: string[];
  run_id: string;
  base_run_formulation: Formulation;
  base_run_note: string | null;
  analysis_hash: string;
  computed_at: string;
  is_software_test: boolean;
}

export interface SweepPoint {
  value: number;
  solver_status: SolverStatus;
  fulfilment_pct?: number;
  total_unmet_m3_per_week?: number;
  max_normalized_shortage?: number;
  violations?: number;
  n_scenarios?: number;
}

export interface FieldArrayMeta {
  name: string;
  dtype: "float32";
  units: string;
  byte_offset: number;
  byte_length: number;
  range: [number, number];
  sha256: string;
}

export interface FieldManifest {
  kfb_version: string;
  field_id: string;
  kind: string;
  data_class: DataClass;
  geometry: { type: "image"; dimensions: [number, number, number]; origin: [number, number, number]; spacing: [number, number, number]; crs: string };
  arrays: FieldArrayMeta[];
  display_array: string;
  binary_url: string;
  provenance: Record<string, unknown> & { labels?: string[]; limitations?: string[] };
  legend?: {
    colormap: string;
    units: string;
    title: string;
    display_range?: [number, number];
    reference_lines?: { value: number; label: string }[];
  };
  consistency?: Record<string, { passed: boolean; max_abs_error_m: number; tolerance_m: number }>;
}

export interface SceneLayer {
  id: string;
  kind: "field" | "features";
  field_id?: string;
  array?: string;
  data_class: DataClass;
  source_artifact: string;
  phase: number;
  visible: boolean;
  blocked?: boolean;
  caption?: string;
  features?: unknown[];
  legend?: FieldManifest["legend"];
  provenance?: Record<string, unknown>;
}

export interface SceneManifest {
  scene_key: string;
  cluster_id: string;
  is_software_test: boolean;
  crs: string;
  vertical_exaggeration_default: number;
  run: { run_id: string; formulation: Formulation; formulation_label: string; solver_status: SolverStatus };
  compare_run_id: string | null;
  scenario_id: string | null;
  resolved_scenario_id: string | null;
  layers: SceneLayer[];
  consistency: Record<string, Record<string, { passed: boolean; max_abs_error_m: number; tolerance_m: number }>>;
  labels: string[];
}

export interface Problem {
  type: string;
  title: string;
  status: number;
  detail: string;
  errors?: { rule_id: string; field: string; message: string }[];
  validation?: ValidationReport;
}
