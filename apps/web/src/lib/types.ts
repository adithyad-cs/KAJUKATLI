// Types mirroring the M1 API responses (services/api/kuan_api). Field names keep the unit suffixes.

export type DataClass = "measured" | "interpreted" | "modelled" | "simulated" | "synthetic" | "conceptual";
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

export interface Cluster {
  cluster_id: string;
  name: string;
  crs: string;
  is_synthetic: boolean;
  data_class: DataClass;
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
  is_synthetic: boolean;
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
  is_synthetic: boolean;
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
