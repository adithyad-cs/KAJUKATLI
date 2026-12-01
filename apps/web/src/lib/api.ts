// API client. Two data modes (VITE_DATA_MODE):
//  * live: the KUAN API (same origin via the Vite proxy, or VITE_API_BASE_URL);
//  * snapshot: precomputed responses of the real engine, exported by scripts/export_snapshot.py (demo fallback).
// No result is ever computed or invented in the browser.
import type {
  BoreholeOut,
  Cluster,
  FieldManifest,
  Formulation,
  PlanningScenario,
  Problem,
  Run,
  SceneManifest,
  ScenarioSetDetail,
  SweepPoint,
  InterpolationGate,
  VoiResult,
} from "./types";

export const DATA_MODE: "live" | "snapshot" = import.meta.env.VITE_DATA_MODE === "snapshot" ? "snapshot" : "live";
const BASE: string = import.meta.env.VITE_API_BASE_URL ?? "";
export const DEMO_CLUSTER_ID = "clu_demo_synthetic";
export const DEMO_PLANNING_ID = "psc_demo_week";

export class ApiError extends Error {
  constructor(
    public readonly problem: Problem,
    public readonly status: number,
  ) {
    super(problem.detail || problem.title);
  }
}

export class SnapshotReadOnlyError extends Error {
  constructor(action: string) {
    super(`Offline snapshot: "${action}" needs the live KUAN service. Snapshot mode shows precomputed engine runs only.`);
  }
}

interface SnapshotIndex {
  meta: { computed_at: string; engine_version: string; note: string };
  entries: Record<string, string>;
  runs: Record<string, string>;
  sweeps: Record<string, string>;
  voi?: Record<string, string>;
  binary: Record<string, string>;
}

let snapshotIndex: Promise<SnapshotIndex> | null = null;
function loadIndex(): Promise<SnapshotIndex> {
  snapshotIndex ??= fetch("/snapshot/index.json").then((r) => {
    if (!r.ok) throw new Error("Snapshot index missing: run scripts/export_snapshot.py before building snapshot mode");
    return r.json() as Promise<SnapshotIndex>;
  });
  return snapshotIndex;
}

export async function snapshotMeta(): Promise<SnapshotIndex["meta"] | null> {
  if (DATA_MODE !== "snapshot") return null;
  return (await loadIndex()).meta;
}

export function keyFor(method: string, path: string): string {
  const url = new URL(path, "http://kuan.local");
  const params = [...url.searchParams.entries()].sort(([a], [b]) => a.localeCompare(b));
  const q = params.length ? `?${params.map(([k, v]) => `${k}=${v}`).join("&")}` : "";
  return `${method.toUpperCase()} ${url.pathname}${q}`;
}

async function snapshotRequest<T>(method: string, path: string, body?: unknown): Promise<T> {
  const idx = await loadIndex();
  let file = idx.entries[keyFor(method, path)];
  if (!file && method === "POST" && path === "/api/v1/optimization-runs") {
    const b = body as { planning_scenario_id?: string; formulation?: string; options?: Record<string, unknown> };
    const defaultOpts = !b.options || Object.keys(b.options).length === 0 || JSON.stringify(b.options) === JSON.stringify({ gamma: 2, fairness_cap: null, kappa: 1, limit_offsets_m: {} });
    if (b.planning_scenario_id === DEMO_PLANNING_ID && defaultOpts) file = idx.runs[b.formulation ?? ""];
  }
  if (!file && method === "POST" && path.endsWith("/voi")) {
    // only the default analysis (no body or an empty one) was precomputed for the snapshot
    const isDefault = body === undefined || (typeof body === "object" && body !== null && Object.keys(body).length === 0);
    if (isDefault) file = idx.voi?.[path.split("/")[4] ?? ""];
  }
  if (!file && method === "POST" && path.endsWith("/sweeps")) {
    const runId = path.split("/")[4];
    file = idx.sweeps[`${runId}|${(body as { kind: string }).kind}`];
  }
  if (!file) {
    if (method === "GET") throw new Error(`Not available in the offline snapshot: ${path}`);
    throw new SnapshotReadOnlyError(`${method} ${path}`);
  }
  const r = await fetch(`/snapshot/${file}`);
  if (!r.ok) throw new Error(`Snapshot file missing: ${file}`);
  return (await r.json()) as T;
}

export async function request<T>(method: string, path: string, body?: unknown, headers?: Record<string, string>): Promise<T> {
  if (DATA_MODE === "snapshot") return snapshotRequest<T>(method, path, body);
  const r = await fetch(`${BASE}${path}`, {
    method,
    headers: { Accept: "application/json", ...(body !== undefined ? { "Content-Type": "application/json" } : {}), ...headers },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  const ct = r.headers.get("content-type") ?? "";
  if (!r.ok) {
    if (ct.includes("json")) throw new ApiError((await r.json()) as Problem, r.status);
    throw new ApiError({ type: "about:blank", title: r.statusText, status: r.status, detail: `HTTP ${r.status}` }, r.status);
  }
  return (await r.json()) as T;
}

export async function fetchBinary(path: string): Promise<ArrayBuffer> {
  if (DATA_MODE === "snapshot") {
    const idx = await loadIndex();
    const file = idx.binary[path];
    if (!file) throw new Error(`Field data not in the snapshot: ${path}`);
    return (await fetch(`/snapshot/${file}`)).arrayBuffer();
  }
  const r = await fetch(`${BASE}${path}`);
  if (!r.ok) throw new Error(`Field data request failed (${r.status})`);
  return r.arrayBuffer();
}

export const api = {
  seedDemo: () => request<Cluster>("POST", "/api/v1/clusters/demo"),
  cluster: (id: string) => request<Cluster>("GET", `/api/v1/clusters/${id}`),
  planningList: (clusterId: string) =>
    request<{ items: PlanningScenario[] }>("GET", `/api/v1/clusters/${clusterId}/planning-scenarios`).then((r) => r.items),
  planning: (id: string) => request<PlanningScenario>("GET", `/api/v1/planning-scenarios/${id}`),
  createPlanning: (clusterId: string, name: string, overrides: PlanningScenario["overrides"]) =>
    request<PlanningScenario>("POST", `/api/v1/clusters/${clusterId}/planning-scenarios`, { name, overrides }),
  validatePlanning: (id: string) => request<PlanningScenario>("POST", `/api/v1/planning-scenarios/${id}/validate`),
  responseSet: (id: string) => request<ScenarioSetDetail & { cluster_id: string }>("GET", `/api/v1/response-scenario-sets/${id}`),
  runList: (clusterId: string) =>
    request<{ items: { run_id: string; formulation: Formulation; solver_status: string; planning_scenario_id: string; created_at: string; fulfilment_pct: number | null }[] }>(
      "GET",
      `/api/v1/clusters/${clusterId}/optimization-runs`,
    ).then((r) => r.items),
  run: (id: string) => request<Run>("GET", `/api/v1/optimization-runs/${id}`),
  createRun: (planningScenarioId: string, formulation: Formulation, options?: Record<string, unknown>, idempotencyKey?: string) =>
    request<Run>(
      "POST",
      "/api/v1/optimization-runs",
      { planning_scenario_id: planningScenarioId, formulation, ...(options ? { options } : {}) },
      idempotencyKey ? { "Idempotency-Key": idempotencyKey } : undefined,
    ),
  sweep: (runId: string, kind: "fairness_frontier" | "kappa" | "limit", values: (number | "tau_star")[], receptorId?: string) =>
    request<{ points: SweepPoint[]; note: string }>("POST", `/api/v1/optimization-runs/${runId}/sweeps`, {
      kind,
      values,
      ...(receptorId ? { receptor_id: receptorId } : {}),
    }),
  scene: (clusterId: string, runId: string, compareRunId?: string | null, scenarioId?: string | null) => {
    const q = new URLSearchParams();
    if (compareRunId) q.set("compare_run_id", compareRunId);
    if (scenarioId) q.set("scenario_id", scenarioId);
    const qs = q.toString();
    return request<SceneManifest>("GET", `/api/v1/clusters/${clusterId}/scenes/${runId}${qs ? `?${qs}` : ""}`);
  },
  compare: (runIds: string[]) =>
    request<{ input_snapshot_hash: string; runs: (Pick<Run, "run_id" | "formulation" | "formulation_label" | "solver_status" | "metrics" | "schedule" | "receptors"> & { evaluations: Run["evaluations"] })[]; fair_comparison: string }>(
      "GET",
      `/api/v1/comparisons?run_ids=${runIds.join(",")}`,
    ),
  field: (id: string) => request<FieldManifest>("GET", `/api/v1/fields/${id}`),
  boreholes: (clusterId: string) =>
    request<{ items: BoreholeOut[]; interpolation_gate: InterpolationGate }>("GET", `/api/v1/clusters/${clusterId}/boreholes`),
  voi: (runId: string) => request<VoiResult>("POST", `/api/v1/optimization-runs/${runId}/voi`, {}),
  reportUrl: (runId: string) => `${BASE}/api/v1/optimization-runs/${runId}/report`,
};
