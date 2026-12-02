// Landing hero data: a dramatised view of the CALC-01 software-test benchmark cluster (docs/LANDING_PAGE_AND_MOTION_SPEC.md §1).
// Every value shown in the hero comes from hero-scene.json, which scripts/export_hero_scene.py writes from the engine
// (kuan_engine hero_scene module); engine/tests/test_hero_scene.py fails if the file goes stale. Nothing here
// recomputes the science: this module only maps coordinates, samples the exported grids and formats labels.
import raw from "./hero-scene.json";

export type DataClass = "software_test" | "conceptual" | "modelled";

export interface HeroInterval {
  from_mbgl: number;
  to_mbgl: number;
  unit_code: string;
  unit_name: string;
}

export interface HeroWell {
  well_id: string;
  name: string;
  x_m: number;
  y_m: number;
  collar_masl: number;
  total_depth_m: number;
  casing_depth_m: number;
  pump_depth_m: number;
  static_water_level_mbgl: number;
  intervals: HeroInterval[];
  water_strikes: number[];
  capacity_m3_per_week: number;
  demand_m3_per_week: number;
  robust_pumping_m3_per_week: number;
  robust_limited_by: string;
  deterministic_pumping_m3_per_week: number;
  deterministic_limited_by: string;
  data_class: "software_test";
}

export interface HeroReceptor {
  receptor_id: string;
  name: string;
  kind: string;
  x_m: number;
  y_m: number;
  baseline_drawdown_m: number | null;
  protected_limit_m: number | null;
  robust_nominal_drawdown_m: number | null;
  robust_worst_drawdown_m: number | null;
  binding: boolean;
  data_class: "software_test";
}

export interface HeroSceneData {
  format: string;
  engine_version: string;
  model_version: string;
  cluster_id: string;
  crs: string;
  notice: string;
  grid: { origin_x_m: number; origin_y_m: number; spacing_m: number; nx: number; ny: number };
  layers: {
    data_class: "conceptual";
    limitation: string;
    soil_thickness_m: number;
    bottom_masl: number;
    ground_masl: number[];
    base_saprolite_masl: number[];
    base_fissured_masl: number[];
    water_table_masl: number[];
  };
  plan: {
    formulation: string;
    label: string;
    comparison_formulation: string;
    comparison_label: string;
    scenario_set_id: string;
    n_scenarios: number;
    evaluation_label: string;
    drawdown_scenario_id: string;
    drawdown_scenario_label: string;
    drawdown_m: number[];
    drawdown_data_class: "modelled";
    drawdown_limitations: string[];
  };
  wells: HeroWell[];
  receptors: HeroReceptor[];
}

export const HERO: HeroSceneData = raw as HeroSceneData;

// ------------------------------------------------------------------------------------------------ scene mapping
// Engine coordinates: x east, y north (m, KUAN-LOCAL-SYNTH), z elevation (m asl). Scene: y up, north = −z.
export const BLOCK = {
  centerX: 350,
  centerY: 120,
  halfSize: 500, // m: the exported grid spans 1 km
  datum: 600, // m asl mapped to scene y = 0
};
export const SCALE = 12 / 1000; // scene units per metre (horizontal)
export const VERTICAL_EXAGGERATION = 4;
export const DRAWDOWN_DISPLAY_FACTOR = 8; // drawdown drawn 8× deeper still (display only), clamped above the saprolite base
// The cut-away quarter: north-east of the block centre. It holds W2 (curtailed by the robust plan), W4 and receptor R2.
export const CUT = { minX: 350, maxX: 850, minY: 120, maxY: 620 };

export function toScene(x: number, y: number, z: number): [number, number, number] {
  return [(x - BLOCK.centerX) * SCALE, (z - BLOCK.datum) * SCALE * VERTICAL_EXAGGERATION, -(y - BLOCK.centerY) * SCALE];
}

export function fromScene(sx: number, sy: number, sz: number): { x: number; y: number; z: number } {
  return {
    x: sx / SCALE + BLOCK.centerX,
    y: -sz / SCALE + BLOCK.centerY,
    z: sy / (SCALE * VERTICAL_EXAGGERATION) + BLOCK.datum,
  };
}

export function elevationToSceneY(z: number): number {
  return (z - BLOCK.datum) * SCALE * VERTICAL_EXAGGERATION;
}

export function inCut(x: number, y: number): boolean {
  return x >= CUT.minX && x <= CUT.maxX && y >= CUT.minY && y <= CUT.maxY;
}

// ------------------------------------------------------------------------------------------------ grid sampling
export type GridName = "ground_masl" | "base_saprolite_masl" | "base_fissured_masl" | "water_table_masl" | "drawdown_m";

function gridArray(data: HeroSceneData, name: GridName): number[] {
  return name === "drawdown_m" ? data.plan.drawdown_m : data.layers[name];
}

/** Bilinear interpolation of an exported grid at (x, y) in metres; clamps to the grid extent. */
export function sample(data: HeroSceneData, name: GridName, x: number, y: number): number {
  const g = data.grid;
  const a = gridArray(data, name);
  const fx = Math.min(g.nx - 1, Math.max(0, (x - g.origin_x_m) / g.spacing_m));
  const fy = Math.min(g.ny - 1, Math.max(0, (y - g.origin_y_m) / g.spacing_m));
  const ix = Math.min(g.nx - 2, Math.floor(fx));
  const iy = Math.min(g.ny - 2, Math.floor(fy));
  const tx = fx - ix;
  const ty = fy - iy;
  const v = (i: number, j: number) => a[j * g.nx + i]!;
  return (
    v(ix, iy) * (1 - tx) * (1 - ty) + v(ix + 1, iy) * tx * (1 - ty) + v(ix, iy + 1) * (1 - tx) * ty + v(ix + 1, iy + 1) * tx * ty
  );
}

export interface Column {
  ground: number;
  baseSoil: number;
  baseSaprolite: number;
  baseFissured: number;
  bottom: number;
  waterTable: number;
  drawdown: number;
}

export function columnAt(data: HeroSceneData, x: number, y: number): Column {
  const ground = sample(data, "ground_masl", x, y);
  return {
    ground,
    baseSoil: ground - data.layers.soil_thickness_m,
    baseSaprolite: sample(data, "base_saprolite_masl", x, y),
    baseFissured: sample(data, "base_fissured_masl", x, y),
    bottom: data.layers.bottom_masl,
    waterTable: sample(data, "water_table_masl", x, y),
    drawdown: sample(data, "drawdown_m", x, y),
  };
}

/** Displayed water level under the robust plan: exaggerated drawdown, never drawn below the saprolite base. */
export function displayedWaterLevel(c: Column, factor = DRAWDOWN_DISPLAY_FACTOR): number {
  const floor = c.baseSaprolite + 0.6;
  const span = c.waterTable - floor;
  if (span <= 0) return c.waterTable;
  // Smooth saturation: ≈ the exaggerated drawdown where it is small, never deeper than the floor.
  const depth = Math.max(0, c.drawdown) * factor;
  return c.waterTable - span * (1 - Math.exp(-depth / span));
}

// ------------------------------------------------------------------------------------------------ objects and labels
export type LayerId = "ground" | "soil" | "saprolite" | "fissured" | "basement";
export type HeroObjectId = LayerId | "aquifer" | `well:${string}` | `receptor:${string}`;

export const LAYERS: { id: LayerId; name: string; short: string; role: string; dataClass: DataClass }[] = [
  {
    id: "ground",
    name: "Ground surface",
    short: "Ground",
    role: "Software-test terrain of the benchmark cluster. The field plots are illustrative texture, not mapped land use.",
    dataClass: "software_test",
  },
  {
    id: "soil",
    name: "Soil and colluvium",
    short: "Soil",
    role: "Thin cover at the top of the profile; rainfall recharge passes through it. Not modelled hydraulically in Phase 1.",
    dataClass: "conceptual",
  },
  {
    id: "saprolite",
    name: "Weathered zone (saprolite)",
    short: "Saprolite",
    role: "Clay-rich weathered rock: the storage layer of a hard-rock aquifer, with low permeability. The water table lies here.",
    dataClass: "conceptual",
  },
  {
    id: "fissured",
    name: "Fissured (fractured) layer",
    short: "Fissured",
    role: "Weathering fractures make this the transmissive layer that feeds borewells. The fracture lines are conceptual: proximity is not connectivity.",
    dataClass: "conceptual",
  },
  {
    id: "basement",
    name: "Less-weathered basement",
    short: "Basement",
    role: "Sparsely fractured fresh rock with very low permeability and storage.",
    dataClass: "conceptual",
  },
];

export function wellId(w: HeroWell): HeroObjectId {
  return `well:${w.well_id}`;
}

export function receptorId(r: HeroReceptor): HeroObjectId {
  return `receptor:${r.receptor_id}`;
}

export interface HeroInfo {
  id: HeroObjectId;
  title: string;
  kicker: string;
  dataClass: DataClass;
  summary: string;
  facts: [string, string][];
  note?: string;
}

const LIMITED_BY: Record<string, string> = {
  curtailed: "curtailed to protect receptors",
  full_demand: "meets its full demand",
  capacity: "limited by pump capacity",
  drawdown_limit: "limited by a protected drawdown limit",
  fairness_cap: "limited by the fairness cap",
};

const fmt = (v: number | null | undefined, digits = 1) =>
  v === null || v === undefined || !Number.isFinite(v) ? "–" : v.toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits });

export function isPumping(w: HeroWell): boolean {
  return w.robust_pumping_m3_per_week > 0;
}

export function isExposed(w: { x_m: number; y_m: number }): boolean {
  return inCut(w.x_m, w.y_m);
}

function layersPenetrated(w: HeroWell): string {
  return w.intervals.map((i) => `${i.unit_code} ${fmt(i.from_mbgl, 1)}–${fmt(i.to_mbgl, 1)} m`).join(" · ");
}

export function wellInfo(w: HeroWell): HeroInfo {
  const deepest = w.intervals[w.intervals.length - 1]?.unit_name ?? "–";
  return {
    id: wellId(w),
    title: `Borewell ${w.name}`,
    kicker: "Benchmark borewell",
    dataClass: "software_test",
    summary: `${fmt(w.total_depth_m, 0)} m deep, cased to ${fmt(w.casing_depth_m, 0)} m, open below into the fissured layer; reaches the ${deepest.toLowerCase()}.`,
    facts: [
      ["Total depth", `${fmt(w.total_depth_m, 0)} m`],
      ["Casing / open interval", `0–${fmt(w.casing_depth_m, 0)} m / ${fmt(w.casing_depth_m, 0)}–${fmt(w.total_depth_m, 0)} m`],
      ["Pump depth", `${fmt(w.pump_depth_m, 0)} m`],
      ["Static water level", `${fmt(w.static_water_level_mbgl, 1)} m below ground`],
      ["Layers (software-test log)", layersPenetrated(w)],
      ["Water strikes (test markers)", w.water_strikes.map((s) => `${fmt(s, 1)} m`).join(", ")],
      ["Scenario-robust plan", `${fmt(w.robust_pumping_m3_per_week)} m³/week — ${LIMITED_BY[w.robust_limited_by] ?? w.robust_limited_by}`],
      ["Deterministic plan", `${fmt(w.deterministic_pumping_m3_per_week)} m³/week`],
      ["Demand / capacity", `${fmt(w.demand_m3_per_week, 0)} / ${fmt(w.capacity_m3_per_week, 0)} m³/week`],
    ],
    note: isPumping(w)
      ? "Pumping animation is illustrative; the drawdown cone is the engine's modelled drawdown (shown exaggerated)."
      : "Not pumped in the scenario-robust plan: pumping here would push a protected receptor past its limit in some documented scenarios.",
  };
}

export function receptorInfo(r: HeroReceptor): HeroInfo {
  const kind = r.kind.replace(/_/g, " ");
  return {
    id: receptorId(r),
    title: `Protected receptor ${r.name}`,
    kicker: "Benchmark receptor",
    dataClass: "software_test",
    summary: `A ${kind} whose modelled drawdown must stay within its protected limit in every documented scenario.`,
    facts: [
      ["Protected limit", `${fmt(r.protected_limit_m, 2)} m`],
      ["Baseline drawdown", `${fmt(r.baseline_drawdown_m, 2)} m`],
      ["Robust plan, nominal response", `${fmt(r.robust_nominal_drawdown_m, 3)} m`],
      [`Robust plan, worst of ${HERO.plan.n_scenarios} scenarios`, `${fmt(r.robust_worst_drawdown_m, 3)} m`],
      ["Status", r.binding ? "binding: at its limit in the worst scenario" : "within its limit"],
    ],
    note: "Evaluated on the same documented scenarios used for the optimization (in-sample).",
  };
}

function nearestPumpingWell(data: HeroSceneData, x: number, y: number): { well: HeroWell; distance: number } | null {
  let best: { well: HeroWell; distance: number } | null = null;
  for (const w of data.wells) {
    if (!isPumping(w)) continue;
    const d = Math.hypot(w.x_m - x, w.y_m - y);
    if (!best || d < best.distance) best = { well: w, distance: d };
  }
  return best;
}

export function layerInfo(id: LayerId, at?: { x: number; y: number }): HeroInfo {
  const meta = LAYERS.find((l) => l.id === id)!;
  const facts: [string, string][] = [];
  if (at) {
    const c = columnAt(HERO, at.x, at.y);
    const span: Record<LayerId, [number, number]> = {
      ground: [c.ground, c.ground],
      soil: [c.ground, c.baseSoil],
      saprolite: [c.baseSoil, c.baseSaprolite],
      fissured: [c.baseSaprolite, c.baseFissured],
      basement: [c.baseFissured, c.bottom],
    };
    const [top, base] = span[id];
    if (id === "ground") {
      facts.push(["Elevation here", `${fmt(c.ground, 1)} m asl`]);
      facts.push(["Depth to water here", `${fmt(c.ground - c.waterTable, 1)} m`]);
    } else {
      facts.push(["Here: top / base", `${fmt(top, 1)} / ${fmt(base, 1)} m asl`]);
      facts.push(["Thickness here", id === "basement" ? `${fmt(top - base, 1)} m to the base of the block` : `${fmt(top - base, 1)} m`]);
      if (id === "saprolite" || id === "fissured") facts.push(["Saturated", id === "fissured" ? "yes" : `below ${fmt(c.waterTable, 1)} m asl`]);
    }
    facts.push(["Location (local)", `x ${fmt(at.x, 0)} m, y ${fmt(at.y, 0)} m`]);
  }
  return {
    id,
    title: meta.name,
    kicker: meta.dataClass === "software_test" ? "Software-test terrain" : "Conceptual layer",
    dataClass: meta.dataClass,
    summary: meta.role,
    facts,
    note: id === "ground" ? undefined : "Layer surfaces are conceptual software-test surfaces: not interpreted from boreholes and not used by the Phase 1 response model.",
  };
}

export function aquiferInfo(at?: { x: number; y: number }): HeroInfo {
  const facts: [string, string][] = [];
  if (at) {
    const c = columnAt(HERO, at.x, at.y);
    facts.push(["Water table here (before pumping)", `${fmt(c.waterTable, 1)} m asl, ${fmt(c.ground - c.waterTable, 1)} m below ground`]);
    facts.push(["Modelled drawdown here", `${fmt(c.drawdown, 2)} m`]);
    const near = nearestPumpingWell(HERO, at.x, at.y);
    if (near) facts.push(["Nearest pumping well", `${near.well.name}, ${fmt(near.distance, 0)} m away`]);
  }
  facts.push(["Drawdown source", `${HERO.plan.label}; response ${HERO.plan.drawdown_scenario_label}`]);
  return {
    id: "aquifer",
    title: "Aquifer and water table",
    kicker: "Modelled from software-test inputs",
    dataClass: "modelled",
    summary: "Groundwater fills the lower weathered zone and the fissured layer. The sheet shows the water level under the scenario-robust plan.",
    facts,
    note: `Drawdown is the engine's depth-averaged Theis estimate, drawn ${DRAWDOWN_DISPLAY_FACTOR}× deeper than scale for visibility. Moving the cursor reads values; it does not run a simulation.`,
  };
}

export function infoFor(id: HeroObjectId, at?: { x: number; y: number }): HeroInfo | null {
  if (id === "aquifer") return aquiferInfo(at);
  if (id.startsWith("well:")) {
    const w = HERO.wells.find((v) => `well:${v.well_id}` === id);
    return w ? wellInfo(w) : null;
  }
  if (id.startsWith("receptor:")) {
    const r = HERO.receptors.find((v) => `receptor:${v.receptor_id}` === id);
    return r ? receptorInfo(r) : null;
  }
  return layerInfo(id as LayerId, at);
}

/** One-line hover text (the full detail is in the selection panel). */
export function hoverLine(id: HeroObjectId, at?: { x: number; y: number }): { title: string; line: string; dataClass: DataClass } | null {
  if (id.startsWith("well:")) {
    const w = HERO.wells.find((v) => `well:${v.well_id}` === id);
    if (!w) return null;
    return {
      title: `${w.name} · borewell`,
      line: `${fmt(w.total_depth_m, 0)} m deep · robust plan ${fmt(w.robust_pumping_m3_per_week)} m³/week${isPumping(w) ? "" : " (curtailed)"}`,
      dataClass: "software_test",
    };
  }
  if (id.startsWith("receptor:")) {
    const r = HERO.receptors.find((v) => `receptor:${v.receptor_id}` === id);
    if (!r) return null;
    return { title: `${r.name} · protected receptor`, line: `limit ${fmt(r.protected_limit_m, 2)} m · worst case ${fmt(r.robust_worst_drawdown_m, 3)} m`, dataClass: "software_test" };
  }
  if (id === "aquifer") {
    if (!at) return { title: "Aquifer · water table", line: "modelled under the scenario-robust plan", dataClass: "modelled" };
    const c = columnAt(HERO, at.x, at.y);
    return { title: "Aquifer · water table", line: `${fmt(c.ground - c.waterTable, 1)} m below ground · modelled drawdown ${fmt(c.drawdown, 2)} m`, dataClass: "modelled" };
  }
  const meta = LAYERS.find((l) => l.id === id);
  if (!meta) return null;
  if (!at) return { title: meta.name, line: meta.dataClass, dataClass: meta.dataClass };
  const c = columnAt(HERO, at.x, at.y);
  const thick: Record<LayerId, number> = {
    ground: 0,
    soil: c.ground - c.baseSoil,
    saprolite: c.baseSoil - c.baseSaprolite,
    fissured: c.baseSaprolite - c.baseFissured,
    basement: c.baseFissured - c.bottom,
  };
  const line = id === "ground" ? `${fmt(c.ground, 1)} m asl · water ${fmt(c.ground - c.waterTable, 1)} m below` : `${fmt(thick[id as LayerId], 1)} m thick here · ${meta.dataClass}`;
  return { title: meta.name, line, dataClass: meta.dataClass };
}
