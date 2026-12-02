// Aquifer 3D (`/app/aquifer`): model-driven drawdown fields in the conceptual hard-rock frame (docs/3D_SIMULATION_SPECIFICATION.md).
import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { useSearchParams } from "react-router";

import { Button, Callout, DataClassBadge, ErrorState, Panel, Skeleton, StatusChip } from "../components/ui";
import { Plan2D } from "../features/aquifer-3d/Plan2D";
import type { AquiferScene, FieldKind, Label, LayerId, PickInfo, SceneData, ViewState } from "../features/aquifer-3d/SceneController";
import { api } from "../lib/api";
import { hasWebGL2, PROFILE_SETTINGS, type QualityProfile } from "../lib/capabilities";
import { CIVIDIS, cssGradient, DIVERGING } from "../lib/colors";
import { fmt } from "../lib/format";
import { loadField, sampleAt, type DecodedField } from "../lib/kfb";
import { useCluster, useRun, useRunPlan } from "../lib/queries";
import { useActiveRuns, useWorkspace } from "../lib/store";
import type { DataClass, Formulation, Run } from "../lib/types";

/** Layer list; `inputs` marks layers whose class is the cluster's input class (software_test or hypothetical). */
const LAYERS: { id: LayerId; label: string; cls: DataClass | "inputs" }[] = [
  { id: "terrain", label: "Terrain", cls: "conceptual" },
  { id: "conceptual-layers", label: "Conceptual layers and section", cls: "conceptual" },
  { id: "water-table", label: "Static water table (no field shown)", cls: "conceptual" },
  { id: "wells", label: "Wells: casing, open interval, pump", cls: "inputs" },
  { id: "boreholes", label: "Borehole logs (lithology)", cls: "inputs" },
  { id: "water-strikes", label: "Water strikes", cls: "inputs" },
  { id: "receptors", label: "Protected receptors", cls: "inputs" },
];
const NAMES: Record<Formulation, string> = { det: "Deterministic", scn: "Scenario-robust", box: "Box-robust", bud: "Budgeted", poly: "Polyhedral-robust", fair: "Fair robust" };

function NumberSlider({ label, unit, min, max, step, value, onChange }: { label: string; unit: string; min: number; max: number; step: number; value: number; onChange: (v: number) => void }) {
  return (
    <label className="block text-sm">
      <span className="flex justify-between text-muted">
        <span>{label}</span>
        <span className="num">{unit}</span>
      </span>
      <span className="mt-1 flex items-center gap-2">
        <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} className="w-full accent-[var(--accent)]" aria-label={label} />
        <input type="number" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Math.min(max, Math.max(min, Number(e.target.value))))} className="num w-16 rounded-xs border border-hair bg-surface-2 px-1 py-0.5 text-right" aria-label={`${label} value`} />
      </span>
    </label>
  );
}

/** Field value at each receptor vs the optimizer's evaluation of the same plan and scenario (browser-side T-RESP-04). */
function browserConsistency(field: DecodedField | undefined, run: Run | undefined, scenarioId: string | null, cluster: { receptors: { receptor_id: string; x_m: number; y_m: number }[] } | undefined) {
  if (!field || !run || !cluster || !scenarioId) return null;
  const outcome = run.evaluations.flatMap((e) => e.outcomes ?? []).find((o) => o.scenario_id === scenarioId);
  if (!outcome) return null;
  let worst = 0;
  for (const r of cluster.receptors) {
    const expected = outcome.drawdown_m[r.receptor_id];
    const got = sampleAt(field, "drawdown_m", r.x_m, r.y_m);
    if (expected === undefined || got === null) continue;
    worst = Math.max(worst, Math.abs(got - expected));
  }
  return { worst, passed: worst <= 1e-6 };
}

export default function Aquifer() {
  const [params, setParams] = useSearchParams();
  const runs = useActiveRuns();
  const psId = useWorkspace((s) => s.planningScenarioId);
  const { quality, setQuality } = useWorkspace();
  const cluster = useCluster();
  const clusterId = useWorkspace((s) => s.clusterId);
  const benchmark = cluster.data?.is_software_test ?? false;
  const inputClass: DataClass = benchmark ? "software_test" : "hypothetical";
  const runPlan = useRunPlan();
  const runA = params.get("a") ?? runs.scn ?? runs.det ?? null;
  const runB = params.get("b") ?? (runA !== runs.det ? runs.det : null) ?? null;
  const runAData = useRun(runA ?? undefined);
  const [scenarioId, setScenarioId] = useState<string | null>(null);
  const [webgl] = useState(() => hasWebGL2());
  const [mode, setMode] = useState<"3d" | "2d">(webgl ? "3d" : "2d");
  const [view, setView] = useState<Omit<ViewState, "pixelRatioCap" | "decimate">>({
    ve: 5,
    warp: 20,
    field: "drawdown-surface",
    visible: { terrain: true, "conceptual-layers": true, "water-table": true, wells: true, boreholes: true, "water-strikes": true, receptors: true },
    section: null,
  });
  const [pick, setPick] = useState<PickInfo | null>(null);
  const [labels, setLabels] = useState<Label[]>([]);
  const [stats, setStats] = useState<{ p95_ms: number; mean_ms: number; frames: number } | null>(null);
  const [contextLost, setContextLost] = useState(false);
  const viewport = useRef<HTMLDivElement>(null);
  const scene = useRef<AquiferScene | null>(null);

  const sceneQ = useQuery({
    queryKey: ["scene", clusterId, runA, runB, scenarioId],
    queryFn: () => api.scene(clusterId, runA!, runB, scenarioId),
    enabled: !!runA && runAData.data?.cluster_id === clusterId,
  });
  const fieldsQ = useQuery({
    queryKey: ["scene-fields", sceneQ.data?.scene_key],
    enabled: !!sceneQ.data,
    queryFn: async () => {
      const layers = sceneQ.data!.layers;
      const get = async (id: string) => {
        const l = layers.find((x) => x.id === id);
        return l?.field_id && !l.blocked ? loadField(l.field_id) : undefined;
      };
      const [geo, dd, env, diff] = await Promise.all([get("conceptual-layers"), get("drawdown-surface"), get("drawdown-envelope"), get("difference")]);
      return { geo: geo!, fields: { "drawdown-surface": dd, "drawdown-envelope": env, difference: diff } };
    },
  });

  const optSet = runAData.data?.evaluations.find((e) => e.role === "optimization");
  const stressSet = runAData.data?.evaluations.find((e) => e.role === "stress");
  const nominalId = sceneQ.data?.resolved_scenario_id ?? null;
  const consistency = useMemo(() => browserConsistency(fieldsQ.data?.fields["drawdown-surface"], runAData.data, scenarioId ?? nominalId, cluster.data), [fieldsQ.data, runAData.data, scenarioId, nominalId, cluster.data]);
  const blocked = consistency ? !consistency.passed : false;

  const sceneData: SceneData | null = useMemo(() => {
    if (!sceneQ.data || !fieldsQ.data || !cluster.data) return null;
    const rec = sceneQ.data.layers.find((l) => l.id === "receptors")?.features as SceneData["receptors"] | undefined;
    return {
      layers: fieldsQ.data.geo,
      fields: blocked ? {} : fieldsQ.data.fields,
      wells: cluster.data.wells,
      boreholes: cluster.data.boreholes?.boreholes ?? [],
      receptors: rec ?? cluster.data.receptors,
    };
  }, [sceneQ.data, fieldsQ.data, cluster.data, blocked]);

  // create / dispose the VTK.js scene with the 3D mode (one WebGL context at a time)
  useEffect(() => {
    if (mode !== "3d" || !viewport.current || !sceneData) return;
    let disposed = false;
    let instance: AquiferScene | null = null;
    void import("../features/aquifer-3d/SceneController").then(({ AquiferScene: Ctor }) => {
      if (disposed || !viewport.current) return;
      instance = new Ctor(
        viewport.current,
        { ...view, pixelRatioCap: PROFILE_SETTINGS[quality].pixelRatioCap, decimate: quality === "low" ? 2 : 1 },
        { onPick: setPick, onLabels: setLabels, onFrameStats: setStats, onContextLost: setContextLost },
      );
      instance.setData(sceneData);
      scene.current = instance;
    });
    return () => {
      disposed = true;
      instance?.dispose();
      scene.current = null;
    };
    // view/quality changes are pushed incrementally below; only data and mode recreate the scene
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode, sceneData]);

  useEffect(() => {
    scene.current?.update({ ...view, pixelRatioCap: PROFILE_SETTINGS[quality].pixelRatioCap, decimate: quality === "low" ? 2 : 1 });
  }, [view, quality]);

  if (cluster.isPending) return <Skeleton className="h-96" />;
  if (cluster.isError) return <ErrorState error={cluster.error} />;
  if (!runA) {
    return (
      <div className="mx-auto max-w-3xl">
        <Callout title="No plan to show yet">
          <p>The 3D workspace shows modelled drawdown for a computed plan. Run the deterministic and scenario-robust plans first.</p>
          <Button
            size="sm"
            variant="primary"
            className="mt-3"
            loading={runPlan.isPending}
            onClick={async () => {
              await runPlan.mutateAsync({ planningScenarioId: psId, formulation: "det" });
              await runPlan.mutateAsync({ planningScenarioId: psId, formulation: "scn" });
            }}
          >
            Run both plans
          </Button>
        </Callout>
      </div>
    );
  }
  const activeField = view.field !== "none" ? fieldsQ.data?.fields[view.field] : undefined;
  const legend = activeField?.manifest.legend;
  const extent = fieldsQ.data?.geo.manifest.geometry;
  const sectionRange = extent ? { x: [extent.origin[0], extent.origin[0] + (extent.dimensions[0] - 1) * extent.spacing[0]], y: [extent.origin[1], extent.origin[1] + (extent.dimensions[1] - 1) * extent.spacing[1]] } : null;
  const onKey = (e: KeyboardEvent<HTMLDivElement>) => {
    if (scene.current?.key(e.key)) e.preventDefault();
  };
  const scenarios = [...(optSet?.outcomes ?? []), ...(stressSet?.outcomes ?? [])];
  const nominalSetId = cluster.data?.scenario_sets.find((x) => x.role === "optimization")?.nominal_scenario_id ?? null;
  const nominalLabel = scenarios.find((o) => o.scenario_id === nominalSetId)?.label ?? nominalSetId ?? "documented nominal";

  return (
    <div className="mx-auto max-w-[1600px] space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="label-mono text-muted">Aquifer 3D</p>
          <h1 className="mt-1 text-3xl font-semibold">Modelled drawdown for {runAData.data ? NAMES[runAData.data.formulation].toLowerCase() : "…"} plan</h1>
          <p className="mt-1 text-sm text-muted">
            Depth-averaged analytical (Theis T0) response — {benchmark ? "software-test benchmark" : "derived from cited regional priors on a hypothetical layout"}. Values in tooltips are true, not exaggerated.
          </p>
        </div>
        <div className="flex flex-wrap gap-3 text-sm">
          <label>
            <span className="mr-2 text-muted">Plan A</span>
            <select className="rounded-xs border border-hair bg-surface-2 px-2 py-1.5" value={runA} onChange={(e) => setParams({ a: e.target.value, ...(runB ? { b: runB } : {}) })}>
              {Object.entries(runs).map(([f, id]) => (
                <option key={id} value={id}>
                  {NAMES[f as Formulation]}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className="mr-2 text-muted">Plan B (difference)</span>
            <select className="rounded-xs border border-hair bg-surface-2 px-2 py-1.5" value={runB ?? ""} onChange={(e) => setParams({ a: runA, ...(e.target.value ? { b: e.target.value } : {}) })}>
              <option value="">None</option>
              {Object.entries(runs)
                .filter(([, id]) => id !== runA)
                .map(([f, id]) => (
                  <option key={id} value={id}>
                    {NAMES[f as Formulation]}
                  </option>
                ))}
            </select>
          </label>
          <label>
            <span className="mr-2 text-muted">Scenario</span>
            <select className="rounded-xs border border-hair bg-surface-2 px-2 py-1.5" value={scenarioId ?? ""} onChange={(e) => setScenarioId(e.target.value || null)}>
              <option value="">Nominal ({nominalLabel})</option>
              {scenarios.map((o) => (
                <option key={o.scenario_id} value={o.scenario_id}>
                  {o.label}
                  {o.violated_receptor_ids.length ? " — exceeds a limit" : ""}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-[280px_minmax(0,1fr)_320px]">
        <Panel title="Layers and view" className="order-2 xl:order-1">
          <div className="space-y-5 text-sm">
            <fieldset>
              <legend className="label-mono mb-2 text-muted">Modelled field</legend>
              {(
                [
                  ["drawdown-surface", "Drawdown, plan A, selected scenario"],
                  ["drawdown-envelope", `Worst drawdown over ${optSet?.n_scenarios ?? 18} scenarios`],
                  ["difference", "Difference A − B"],
                  ["none", "None"],
                ] as [FieldKind, string][]
              ).map(([id, label]) => (
                <label key={id} className={`flex items-center gap-2 py-0.5 ${id === "difference" && !runB ? "opacity-50" : ""}`}>
                  <input type="radio" name="field" checked={view.field === id} disabled={id === "difference" && !runB} onChange={() => setView((v) => ({ ...v, field: id }))} />
                  {label}
                </label>
              ))}
              {!runB ? <p className="mt-1 text-xs text-muted">Choose plan B to enable the difference view.</p> : null}
            </fieldset>
            <fieldset>
              <legend className="label-mono mb-2 text-muted">Layers</legend>
              {LAYERS.map((l) => (
                <label key={l.id} className="flex items-center justify-between gap-2 py-0.5">
                  <span className="flex items-center gap-2">
                    <input type="checkbox" checked={view.visible[l.id]} onChange={(e) => setView((v) => ({ ...v, visible: { ...v.visible, [l.id]: e.target.checked } }))} />
                    {l.label}
                  </span>
                  <DataClassBadge cls={l.cls === "inputs" ? inputClass : l.cls} />
                </label>
              ))}
            </fieldset>
            <NumberSlider label="Vertical exaggeration" unit="×" min={1} max={20} step={1} value={view.ve} onChange={(ve) => setView((v) => ({ ...v, ve }))} />
            <NumberSlider label="Drawdown warp (display only)" unit="×" min={0} max={60} step={1} value={view.warp} onChange={(warp) => setView((v) => ({ ...v, warp }))} />
            <fieldset>
              <legend className="label-mono mb-2 text-muted">Section through the conceptual layers</legend>
              <div className="flex flex-wrap gap-2">
                {(["none", "x", "y"] as const).map((a) => (
                  <Button
                    key={a}
                    size="sm"
                    className="whitespace-nowrap"
                    variant={(view.section?.axis ?? "none") === a ? "primary" : "secondary"}
                    onClick={() => setView((v) => ({ ...v, section: a === "none" || !sectionRange ? null : { axis: a, value: Math.round((sectionRange[a][0]! + sectionRange[a][1]!) / 20) * 10 } }))}
                  >
                    {a === "none" ? "Off" : a === "x" ? "North–south" : "East–west"}
                  </Button>
                ))}
              </div>
              {view.section && sectionRange ? (
                <div className="mt-3">
                  <NumberSlider
                    label={view.section.axis === "x" ? "Cut at x" : "Cut at y"}
                    unit="m"
                    min={sectionRange[view.section.axis][0]!}
                    max={sectionRange[view.section.axis][1]!}
                    step={10}
                    value={view.section.value}
                    onChange={(value) => setView((v) => ({ ...v, section: v.section ? { ...v.section, value } : null }))}
                  />
                </div>
              ) : null}
            </fieldset>
            <label className="block">
              <span className="label-mono text-muted">Quality profile</span>
              <select className="mt-1 w-full rounded-xs border border-hair bg-surface-2 px-2 py-1.5" value={quality} onChange={(e) => setQuality(e.target.value as QualityProfile)}>
                {(Object.keys(PROFILE_SETTINGS) as QualityProfile[]).map((q) => (
                  <option key={q} value={q}>
                    {PROFILE_SETTINGS[q].label}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </Panel>

        <div className="order-1 min-w-0 xl:order-2">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <Button size="sm" variant={mode === "3d" ? "primary" : "secondary"} disabled={!webgl} onClick={() => setMode("3d")} title={webgl ? undefined : "WebGL2 is not available in this browser"}>
              3D view
            </Button>
            <Button size="sm" variant={mode === "2d" ? "primary" : "secondary"} onClick={() => setMode("2d")}>
              2D plan view
            </Button>
            {mode === "3d" ? (
              <>
                <Button size="sm" variant="ghost" onClick={() => scene.current?.home()}>
                  Reset view
                </Button>
                <Button size="sm" variant="ghost" onClick={() => scene.current?.view("plan")}>
                  Plan
                </Button>
                <Button size="sm" variant="ghost" onClick={() => scene.current?.view("south")}>
                  From south
                </Button>
                <Button size="sm" variant="ghost" onClick={() => scene.current?.view("east")}>
                  From east
                </Button>
              </>
            ) : null}
            {consistency ? (
              <span className="ml-auto">
                <StatusChip status={consistency.passed ? "within" : "violated"} label={`field = optimizer at receptors · max error ${consistency.worst.toExponential(1)} m`} />
              </span>
            ) : null}
          </div>
          {!webgl ? <Callout tone="warning" title="3D unavailable">WebGL2 is not available, so the same fields are shown in 2D.</Callout> : null}
          {blocked ? (
            <Callout tone="danger" title="Field blocked">
              The field does not match the optimizer at the receptors (tolerance 1e-6 m), so it is not shown.
            </Callout>
          ) : null}
          {sceneQ.isError ? <ErrorState error={sceneQ.error} /> : null}
          {fieldsQ.isError ? <ErrorState error={fieldsQ.error} /> : null}
          {!sceneData && !sceneQ.isError && !fieldsQ.isError ? <Skeleton className="h-[560px]" /> : null}
          {sceneData && mode === "3d" ? (
            <div className="relative h-[clamp(420px,62vh,760px)] overflow-hidden rounded-md border border-hair">
              <div
                ref={viewport}
                tabIndex={0}
                onKeyDown={onKey}
                className="absolute inset-0 focus-visible:outline-2"
                role="application"
                aria-label="Aquifer 3D viewport. Arrow keys orbit, plus and minus zoom, R resets, P plan view, X and Y section views. Click an object to inspect it."
              />
              <div className="pointer-events-none absolute inset-0">
                {labels
                  .filter((l) => l.visible)
                  .map((l) => (
                    <span
                      key={l.id}
                      className={`label-mono absolute -translate-x-1/2 -translate-y-full whitespace-nowrap rounded-xs bg-overlay px-1.5 py-0.5 ${l.tone === "violated" ? "text-danger" : l.tone === "binding" ? "text-warning" : l.tone === "well" ? "text-main" : "text-accent"}`}
                      style={{ left: l.x, top: l.y }}
                    >
                      {l.text}
                    </span>
                  ))}
                <span className="label-mono absolute right-3 top-3 text-warning opacity-80">{benchmark ? "Software test" : "Cited priors · hypothetical layout"}</span>
                <div className="absolute bottom-3 right-3 rounded-sm bg-overlay px-3 py-2 text-xs">
                  {legend ? (
                    <>
                      <p className="text-main">{legend.title}</p>
                      <div className="mt-1 h-2 w-48" style={{ background: cssGradient(view.field === "difference" ? DIVERGING : CIVIDIS) }} />
                      <p className="num mt-1 flex justify-between text-muted">
                        <span>{fmt(legend.display_range?.[0], 2)}</span>
                        <span>{legend.units}</span>
                        <span>{fmt(legend.display_range?.[1], 2)}</span>
                      </p>
                      {legend.reference_lines?.length ? <p className="text-muted">Limits: {legend.reference_lines.map((r) => `${r.label} ${fmt(r.value, 2)} m`).join(" · ")}</p> : null}
                    </>
                  ) : (
                    <p className="text-muted">No modelled field shown</p>
                  )}
                  <p className="label-mono mt-1 text-muted">VE ×{view.ve} · drawdown warp ×{view.warp} · grid 10 m · symbols not to scale</p>
                </div>
                {contextLost ? <div className="absolute inset-0 grid place-items-center bg-overlay text-sm">Graphics context lost — rebuilding…</div> : null}
              </div>
            </div>
          ) : null}
          {sceneData && mode === "2d" ? (
            activeField ? (
              <Panel title={`${activeField.manifest.legend?.title ?? "Field"} (plan view)`} figure="FIG. 10">
                <Plan2D field={activeField} diverging={view.field === "difference"} wells={sceneData.wells} receptors={sceneData.receptors} />
                <div className="mt-2 h-2 w-64" style={{ background: cssGradient(view.field === "difference" ? DIVERGING : CIVIDIS) }} />
                <p className="num mt-1 text-xs text-muted">
                  {fmt(legend?.display_range?.[0], 2)} – {fmt(legend?.display_range?.[1], 2)} {legend?.units} · north up · 10 m grid · {benchmark ? "software test" : "derived"}
                </p>
              </Panel>
            ) : (
              <Callout>Select a modelled field to show it in plan view.</Callout>
            )
          ) : null}
          <p className="mt-2 text-xs text-muted">
            {stats ? `Measured interaction frame time: mean ${fmt(stats.mean_ms, 1)} ms, p95 ${fmt(stats.p95_ms, 1)} ms over ${stats.frames} frames (${PROFILE_SETTINGS[quality].label}). ` : ""}
            Conceptual layers are orientation surfaces and the borehole logs are {benchmark ? "software-test logs" : "hypothetical logs"}; none is interpreted from field records, and none is used by the Phase 1 response model.
          </p>
        </div>

        <Panel title="Inspector" className="order-3">
          {pick ? (
            <div className="space-y-3 text-sm">
              <p className="font-semibold">{pick.title}</p>
              <dl className="space-y-1">
                {pick.rows.map(([k, v]) => (
                  <div key={k} className="grid grid-cols-[8rem_1fr] gap-2">
                    <dt className="text-muted">{k}</dt>
                    <dd className="num m-0 break-words">{v}</dd>
                  </div>
                ))}
              </dl>
              {pick.provenance ? (
                <div>
                  <p className="label-mono text-muted">Provenance</p>
                  <dl className="mt-1 space-y-1 text-xs">
                    {Object.entries(pick.provenance)
                      .filter(([k]) => !["limitations"].includes(k))
                      .map(([k, v]) => (
                        <div key={k} className="grid grid-cols-[8rem_1fr] gap-2">
                          <dt className="text-muted">{k}</dt>
                          <dd className="num m-0 break-all">{Array.isArray(v) ? v.join(", ") : String(v ?? "–")}</dd>
                        </div>
                      ))}
                  </dl>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-muted">
                    {((pick.provenance.limitations as string[] | undefined) ?? []).map((l) => (
                      <li key={l}>{l}</li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </div>
          ) : (
            <p className="text-sm text-muted">Click a well, borehole log, receptor or the drawdown surface to inspect values and provenance. Keyboard: focus the viewport, then arrows, + / −, R, P, X, Y.</p>
          )}
          {runAData.data ? (
            <div className="mt-6 space-y-2 border-t border-hair pt-4 text-sm">
              <p className="label-mono text-muted">Receptors for plan A</p>
              {runAData.data.receptors.map((r) => (
                <p key={r.receptor_id} className="flex items-center justify-between gap-2">
                  <span>{r.name}</span>
                  <StatusChip status={r.status} />
                </p>
              ))}
            </div>
          ) : null}
        </Panel>
      </div>
    </div>
  );
}
