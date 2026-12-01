// Scenario Comparison (`/app/compare`): fair comparison of plans built from identical inputs (FR-P1-047).
import * as Plot from "@observablehq/plot";
import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";

import { PlotFigure } from "../components/PlotFigure";
import { vertexSummary } from "../features/optimization/PolyVerification";
import { Button, Callout, ErrorState, Panel, Skeleton, Td, Th } from "../components/ui";
import { api } from "../lib/api";
import { EVAL_LABEL, fmt, m3w, pct } from "../lib/format";
import { useRun, useRunPlan } from "../lib/queries";
import { useActiveRuns, useWorkspace } from "../lib/store";
import type { Formulation, PolyhedralSummary, Run } from "../lib/types";

const ORDER: Formulation[] = ["det", "scn", "box", "bud", "poly", "fair"];
const SERIES = ["var(--color-slate-300)", "var(--accent)", "var(--color-aquifer-300)", "var(--color-aquifer-700)", "var(--color-fissure-400)", "var(--color-saprolite-400)"];
type CmpRun = Awaited<ReturnType<typeof api.compare>>["runs"][number];
const METRICS: [string, (r: CmpRun) => string][] = [
  ["Demand fulfilment", (r) => pct(r.metrics?.fulfilment_pct)],
  ["Total pumping", (r) => m3w(r.metrics?.total_pumping_m3_per_week)],
  ["Unmet usable demand", (r) => m3w(r.metrics?.total_unmet_m3_per_week)],
  ["Max normalized shortage", (r) => fmt(r.metrics?.max_normalized_shortage, 3)],
  ["Price of robustness", (r) => (r.metrics?.price_of_robustness_pct == null ? "reference" : pct(r.metrics.price_of_robustness_pct))],
];
const SHORT: Record<Formulation, string> = { det: "Deterministic", scn: "Scenario-robust", box: "Box-robust", bud: "Budgeted Γ=2", poly: "Polyhedral-robust", fair: "Fair robust" };

/** Worst-case vertex check of a P-POLY run (props are immutable, so the summary never touches memoized data). */
function VertexCell({ poly }: { poly: PolyhedralSummary | null }) {
  if (!poly) return <span className="text-muted">–</span>;
  const v = vertexSummary(poly);
  return <span className={v.exceeding > 0 ? "text-danger" : "text-accent"}>{`${v.exceeding} of ${v.vertices} vertices exceed`}</span>;
}

export default function Compare() {
  const psId = useWorkspace((s) => s.planningScenarioId);
  const runs = useActiveRuns();
  const available = ORDER.filter((f) => runs[f]);
  const [params] = useSearchParams();
  const [chosen, setChosen] = useState<Formulation[]>(() => {
    const fromUrl = (params.get("plans") ?? "").split(",").filter((f): f is Formulation => (ORDER as string[]).includes(f));
    return fromUrl.length >= 2 ? fromUrl : ["det", "scn"];
  });
  const selected = ORDER.filter((f) => chosen.includes(f) && runs[f]); // canonical order (stable requests and columns)
  const ids = selected.map((f) => runs[f]!);
  const runPlan = useRunPlan();
  const navigate = useNavigate();
  const cmp = useQuery({ queryKey: ["compare", ids], queryFn: () => api.compare(ids), enabled: ids.length >= 2 });
  const detail = [useRun(runs.det), useRun(runs.scn), useRun(runs.box), useRun(runs.bud), useRun(runs.poly), useRun(runs.fair)];
  const full: Run[] = detail.map((d) => d.data).filter((r): r is Run => !!r && selected.includes(r.formulation));

  const polyById = useMemo<Record<string, PolyhedralSummary>>(
    () => Object.fromEntries(full.flatMap((r) => (r.polyhedral ? [[r.run_id, r.polyhedral] as const] : []))),
    [full],
  );

  const matrix = useMemo<Plot.PlotOptions | null>(() => {
    const rows = full.flatMap((r) =>
      (r.evaluations.find((e) => e.role === "optimization")?.outcomes ?? []).map((o) => {
        const exceeded = o.violated_receptor_ids.map((x) => x.replace("rcp_", ""));
        return {
          plan: SHORT[r.formulation],
          scenario: o.label,
          // Colour encodes how many limits are exceeded; the cell label names the receptors (not colour alone).
          state: exceeded.length === 0 ? "within limits" : exceeded.length === 1 ? "exceeds one limit" : "exceeds more than one limit",
          receptors: exceeded.join(" + "),
        };
      }),
    );
    type Row = (typeof rows)[number];
    if (!rows.length) return null;
    return {
      height: 40 + 22 * new Set(rows.map((r) => r.scenario)).size,
      marginLeft: 150,
      marginBottom: 40,
      x: { label: null, domain: full.map((r) => SHORT[r.formulation]) },
      y: { label: "Documented scenario (T / S / hypothesis)" },
      color: { domain: ["within limits", "exceeds one limit", "exceeds more than one limit"], range: ["var(--accent)", "var(--warning)", "var(--danger)"], legend: true },
      marks: [
        Plot.cell(rows, {
          x: "plan",
          y: "scenario",
          fill: "state",
          inset: 1,
          tip: true,
          title: (d: Row) => `${d.scenario} · ${d.plan}: ${d.receptors ? `exceeds the protected limit at ${d.receptors}` : "within limits"}`,
        }),
        Plot.text(rows.filter((d) => d.receptors), { x: "plan", y: "scenario", text: "receptors", fill: "var(--on-accent)", fontSize: 11 }),
      ],
    };
  }, [full]);

  const drawdown = useMemo<Plot.PlotOptions | null>(() => {
    const rows = full.flatMap((r) => r.receptors.filter((x) => x.worst_drawdown_m !== undefined).map((x) => ({ plan: SHORT[r.formulation], receptor: x.name, worst: x.worst_drawdown_m!, limit: x.protected_limit_m! })));
    if (!rows.length) return null;
    const limits = [...new Map(rows.map((r) => [r.receptor, r.limit])).entries()].map(([receptor, limit]) => ({ receptor, limit }));
    return {
      height: 260,
      marginLeft: 56,
      fx: { label: null },
      x: { label: null, axis: null },
      y: { label: "Worst modelled drawdown (m)", grid: true },
      color: { legend: true, domain: ORDER.map((f) => SHORT[f]), range: SERIES },
      marks: [
        Plot.barY(rows, { fx: "receptor", x: "plan", y: "worst", fill: "plan", tip: true }),
        Plot.ruleY(limits, { fx: "receptor", y: "limit", stroke: "var(--danger)", strokeWidth: 2, strokeDasharray: "6 3" }),
        Plot.text(limits, { fx: "receptor", y: "limit", text: () => "protected limit", dy: -8, frameAnchor: "right", fill: "var(--danger)" }),
      ],
    };
  }, [full]);

  const shortage = useMemo<Plot.PlotOptions | null>(() => {
    const rows = full.flatMap((r) => r.schedule.map((w) => ({ plan: SHORT[r.formulation], well: w.name, nu: w.normalized_shortage })));
    if (!rows.length) return null;
    return {
      height: 240,
      marginLeft: 56,
      fx: { label: null },
      x: { label: null, axis: null },
      y: { label: "Normalized shortage ν (–)", domain: [0, 1], grid: true },
      color: { legend: true, domain: ORDER.map((f) => SHORT[f]), range: SERIES },
      marks: [Plot.barY(rows, { fx: "well", x: "plan", y: "nu", fill: "plan", tip: true }), Plot.ruleY([0])],
    };
  }, [full]);

  const runMissing = async () => {
    for (const f of ["det", "scn"] as Formulation[]) if (!runs[f]) await runPlan.mutateAsync({ planningScenarioId: psId, formulation: f });
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="label-mono text-muted">Scenario comparison</p>
          <h1 className="mt-1 text-3xl font-semibold">One assumed aquifer, or every documented one</h1>
        </div>
        {runs.det && runs.scn ? (
          <Button onClick={() => navigate(`/app/aquifer?a=${runs.scn}&b=${runs.det}`)}>Open the difference in Aquifer 3D</Button>
        ) : null}
      </div>
      {available.length < 2 ? (
        <Callout tone="info" title="Two plans are needed">
          <p>Run at least the deterministic and the scenario-robust plans on the same planning scenario.</p>
          <Button size="sm" variant="primary" className="mt-3" onClick={() => void runMissing()} loading={runPlan.isPending}>
            Run the missing plans
          </Button>
        </Callout>
      ) : (
        <fieldset className="flex flex-wrap gap-4 text-sm">
          <legend className="label-mono mb-2 text-muted">Plans in the comparison</legend>
          {available.map((f) => (
            <label key={f} className="flex items-center gap-2">
              <input type="checkbox" checked={chosen.includes(f)} onChange={(e) => setChosen((c) => (e.target.checked ? [...c, f] : c.filter((x) => x !== f)))} />
              {SHORT[f]}
            </label>
          ))}
        </fieldset>
      )}
      {runPlan.isError ? <ErrorState error={runPlan.error} /> : null}
      {cmp.isError ? <ErrorState error={cmp.error} /> : null}
      {cmp.isPending && ids.length >= 2 ? <Skeleton className="h-48" /> : null}
      {cmp.data ? (
        <Panel title="Comparison on identical inputs" figure="TAB. 08">
          <p className="mb-3 text-xs text-muted">
            {cmp.data.fair_comparison}. Input snapshot <span className="num">{cmp.data.input_snapshot_hash.slice(0, 16)}</span>.
          </p>
          <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr>
                  <Th>Metric</Th>
                  {cmp.data.runs.map((r) => (
                    <Th key={r.run_id} right>
                      {SHORT[r.formulation]}
                    </Th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {METRICS.map(([label, f]) => (
                  <tr key={label}>
                    <Td>{label}</Td>
                    {cmp.data.runs.map((r) => (
                      <Td key={r.run_id} right>
                        {f(r)}
                      </Td>
                    ))}
                  </tr>
                ))}
                {cmp.data.runs.some((r) => r.formulation === "poly") ? (
                  <tr>
                    <Td>Worst case checked at every vertex of the uncertainty set</Td>
                    {cmp.data.runs.map((r) => (
                      <Td key={r.run_id} right>
                        <VertexCell poly={polyById[r.run_id] ?? null} />
                      </Td>
                    ))}
                  </tr>
                ) : null}
                {["optimization", "stress"].map((role) => (
                  <tr key={role}>
                    <Td>{role === "optimization" ? "Documented scenarios exceeding a limit" : "Out-of-set stress scenarios exceeding a limit"}</Td>
                    {cmp.data.runs.map((r) => {
                      const ev = r.evaluations.find((e) => e.role === role);
                      return (
                        <Td key={r.run_id} right>
                          <span className={(ev?.violations ?? 0) > 0 ? "text-danger" : "text-accent"}>
                            {ev ? `${ev.violations} of ${ev.n_scenarios}` : "–"}
                          </span>
                          <span className="ml-2 text-xs text-muted">{ev ? EVAL_LABEL[ev.evaluation_label] : ""}</span>
                        </Td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-xs text-muted">
            The robust plan&apos;s zero on the documented set is in-sample: it holds by construction. The informative facts are the deterministic plan&apos;s
            violations, the supply cost, and the out-of-set stress row.
          </p>
        </Panel>
      ) : null}
      {matrix ? (
        <Panel title="Which documented scenarios exceed a protected limit?" figure="FIG. 07">
          <PlotFigure options={matrix} label="Violation matrix" caption="Each cell: one documented response scenario evaluated against one plan. Colour: how many protected limits are exceeded; the label names the receptors. Tooltips show details." />
        </Panel>
      ) : null}
      <div className="grid gap-6 xl:grid-cols-2">
        {drawdown ? (
          <Panel title="Worst modelled drawdown against the limit" figure="FIG. 08">
            <PlotFigure options={drawdown} label="Worst drawdown per receptor" caption="Worst case over the documented ensemble, per receptor and plan; dashed line: protected limit." />
          </Panel>
        ) : null}
        {shortage ? (
          <Panel title="Who carries the shortage?" figure="FIG. 09">
            <PlotFigure options={shortage} label="Normalized shortage per participant" caption="ν = unmet ÷ demand per participant (1 = fully curtailed). Fairness is a visible, agreed choice." />
          </Panel>
        ) : null}
      </div>
    </div>
  );
}
