// API client with three data modes (VITE_DATA_MODE):
//  * live: the KUAN API only (same origin via the Vite proxy, or VITE_API_BASE_URL); errors are shown as errors;
//  * snapshot: precomputed responses of the real engine, exported by scripts/export_snapshot.py into public/snapshot/;
//  * auto (default): live when an API is configured and reachable, otherwise the offline snapshot.
//    - a production build without VITE_API_BASE_URL never calls /api: it uses the snapshot directly;
//    - otherwise a short health probe decides on first use, and a later network/CORS failure (or a host that has no
//      API, e.g. a static site answering 404 or HTML) switches the session to the snapshot. Real API answers
//      (problem+json errors such as 422 or 429) are never masked by the fallback.
// No result is ever computed or invented in the browser.
import { useSyncExternalStore } from "react";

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

export type DataMode = "live" | "snapshot";
type ModeSetting = DataMode | "auto";

/** API origin from VITE_API_BASE_URL: trailing slashes and a mistaken /api or /api/v1 suffix are removed. */
export function normaliseBase(raw: string | undefined): string {
  let base = (raw ?? "").trim();
  if (!base || base === "/") return "";
  base = base.replace(/\/+$/, "");
  base = base.replace(/\/api(\/v1)?$/, "");
  return base;
}

/** True when a response cannot come from the KUAN API (a static host answering 404/5xx or an HTML page). */
export function isMissingApi(status: number, contentType: string): boolean {
  const json = contentType.includes("json");
  if (json) return false; // the API answered (including problem+json errors)
  return status === 404 || status === 405 || status >= 500 || (status >= 200 && status < 300);
}

const MODE_SETTING: ModeSetting =
  import.meta.env.VITE_DATA_MODE === "snapshot" ? "snapshot" : import.meta.env.VITE_DATA_MODE === "live" ? "live" : "auto";
const BASE: string = normaliseBase(import.meta.env.VITE_API_BASE_URL);
const PROBE_TIMEOUT_MS = 10_000;
export const BENCHMARK_CLUSTER_ID = "clu_calc01_benchmark";
export const BENCHMARK_PLANNING_ID = "psc_demo_week";
export const HYBRID_CLUSTER_ID = "davanagere-hybrid-01";
export const HYBRID_PLANNING_ID = "psc_davanagere_week";

export interface ClusterOption {
  id: string;
  planningId: string;
  seedPath: string;
  label: string;
  short: string;
}

/** The two built-in clusters. The Davanagere hybrid cluster is the default; the CALC-01 benchmark stays selectable. */
export const CLUSTER_OPTIONS: ClusterOption[] = [
  {
    id: HYBRID_CLUSTER_ID,
    planningId: HYBRID_PLANNING_ID,
    seedPath: "/api/v1/clusters/davanagere-hybrid",
    label: "Davanagere hybrid — cited priors, hypothetical layout",
    short: "Davanagere hybrid",
  },
  {
    id: BENCHMARK_CLUSTER_ID,
    planningId: BENCHMARK_PLANNING_ID,
    seedPath: "/api/v1/clusters/demo",
    label: "CALC-01 software-test benchmark",
    short: "CALC-01 benchmark",
  },
];
export const DEFAULT_CLUSTER_ID = HYBRID_CLUSTER_ID;

export function clusterOption(id: string): ClusterOption {
  return CLUSTER_OPTIONS.find((o) => o.id === id) ?? CLUSTER_OPTIONS[0]!;
}

let currentMode: DataMode = MODE_SETTING === "snapshot" ? "snapshot" : "live";
let fallbackReason: string | null = null;
const listeners = new Set<() => void>();

/** The data mode in use right now (it can change once, from live to snapshot, in auto mode). */
export function dataMode(): DataMode {
  return currentMode;
}

/** Why the session fell back to the offline snapshot (null when it did not). */
export function snapshotFallbackReason(): string | null {
  return fallbackReason;
}

export function subscribeDataMode(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** React hook: re-renders when the session switches to the offline snapshot. */
export function useDataMode(): DataMode {
  return useSyncExternalStore(subscribeDataMode, dataMode, dataMode);
}

function switchToSnapshot(reason: string) {
  if (currentMode === "snapshot") return;
  currentMode = "snapshot";
  fallbackReason = reason;
  for (const l of listeners) l();
}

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
  meta: { computed_at: string; engine_version: string; note: string; default_cluster_id?: string };
  entries: Record<string, string>;
  runs: Record<string, string>;
  sweeps: Record<string, string>;
  voi?: Record<string, string>;
  binary: Record<string, string>;
}

let snapshotIndex: Promise<SnapshotIndex> | null = null;
function loadIndex(): Promise<SnapshotIndex> {
  snapshotIndex ??= fetch("/snapshot/index.json").then((r) => {
    const ct = r.headers.get("content-type") ?? "";
    if (!r.ok || !ct.includes("json")) {
      snapshotIndex = null;
      throw new Error("Snapshot index missing: run scripts/export_snapshot.py before building");
    }
    return r.json() as Promise<SnapshotIndex>;
  });
  return snapshotIndex;
}

async function snapshotAvailable(): Promise<boolean> {
  try {
    await loadIndex();
    return true;
  } catch {
    return false;
  }
}

async function liveApiReachable(): Promise<boolean> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), PROBE_TIMEOUT_MS);
  try {
    const r = await fetch(`${BASE}/api/v1/health/live`, { headers: { Accept: "application/json" }, signal: ctrl.signal });
    return r.ok && (r.headers.get("content-type") ?? "").includes("json");
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}

let resolving: Promise<DataMode> | null = null;
/** Settles the data mode once per page load (auto mode only). */
function resolveMode(): Promise<DataMode> {
  if (MODE_SETTING !== "auto") return Promise.resolve(currentMode);
  resolving ??= (async () => {
    if (import.meta.env.PROD && !BASE) {
      if (await snapshotAvailable()) switchToSnapshot("no live API is configured for this deployment");
      return currentMode;
    }
    if (!(await liveApiReachable()) && (await snapshotAvailable())) switchToSnapshot("the live KUAN service is unreachable");
    return currentMode;
  })();
  return resolving;
}

/** Settles (once per page load) and returns the data mode; components use it before choosing live-only queries. */
export function resolveDataMode(): Promise<DataMode> {
  return resolveMode();
}

export async function snapshotMeta(): Promise<SnapshotIndex["meta"] | null> {
  if ((await resolveMode()) !== "snapshot") return null;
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
    if (defaultOpts) file = idx.runs[`${b.planning_scenario_id ?? ""}|${b.formulation ?? ""}`];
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
  if ((await resolveMode()) === "snapshot") return snapshotRequest<T>(method, path, body);
  let r: Response;
  try {
    r = await fetch(`${BASE}${path}`, {
      method,
      headers: { Accept: "application/json", ...(body !== undefined ? { "Content-Type": "application/json" } : {}), ...headers },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (err) {
    // Network failure or a CORS rejection: fall back to the snapshot when auto mode allows it.
    if (MODE_SETTING === "auto" && (await snapshotAvailable())) {
      switchToSnapshot("the live KUAN service became unreachable");
      return snapshotRequest<T>(method, path, body);
    }
    throw err;
  }
  const ct = r.headers.get("content-type") ?? "";
  if (MODE_SETTING === "auto" && isMissingApi(r.status, ct) && (await snapshotAvailable())) {
    switchToSnapshot(`the live KUAN service answered HTTP ${r.status} without data`);
    return snapshotRequest<T>(method, path, body);
  }
  if (!r.ok) {
    if (ct.includes("json")) throw new ApiError((await r.json()) as Problem, r.status);
    throw new ApiError({ type: "about:blank", title: r.statusText, status: r.status, detail: `HTTP ${r.status}` }, r.status);
  }
  return (await r.json()) as T;
}

export async function fetchBinary(path: string): Promise<ArrayBuffer> {
  if ((await resolveMode()) === "snapshot") {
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
  seedCluster: (clusterId: string) => request<Cluster>("POST", clusterOption(clusterId).seedPath),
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
