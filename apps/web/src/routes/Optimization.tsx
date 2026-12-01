// Optimization (`/app/optimization`): run formulations on the active planning scenario and read why a plan looks as it does.
import * as Plot from "@observablehq/plot";
import { useMutation } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router";

import { PlotFigure } from "../components/PlotFigure";
import { PolyVerification } from "../features/optimization/PolyVerification";
import { Button, Callout, ErrorState, Metric, Panel, Skeleton, StatusChip, Td, Th } from "../components/ui";
import { api, useDataMode } from "../lib/api";
import { EVAL_LABEL, fmt, LIMITED_BY, m3w, metres, pct } from "../lib/format";
import { usePlanning, useRun, useRunPlan } from "../lib/queries";
import { useActiveRuns, useWorkspace } from "../lib/store";
import type { Formulation, Run, SweepPoint } from "../lib/types";

const FORMULATIONS: { id: Formulation; name: string; text: string }[] = [
  { id: "det", name: "Deterministic", text: "One nominal response. Looks safe if the nominal aquifer is right." },
  { id: "scn", name: "Scenario-robust", text: "Every documented scenario must respect the protected limits (default)." },
  { id: "box", name: "Box-robust", text: "Coefficient-wise worst case of the ensemble. Simple, often over-conservative." },
  { id: "bud", name: "Budgeted (Γ = 2)", text: "At most two coefficients deviate at once. Must be checked against the ensemble." },
  { id: "poly", name: "Polyhedral-robust", text: "A polyhedral uncertainty set with coupling caps between wells (LP duality). Between scenario- and box-robust." },
  { id: "fair", name: "Fair robust", text: "Minimise the largest normalized shortage, then maximise supply." },
];

function Sensitivity({ run }: { run: Run }) {
  const [points, setPoints] = useState<{ frontier?: SweepPoint[]; kappa?: SweepPoint[] }>({});
  const sweep = useMutation({
    mutationFn: async () => {
      const [frontier, kappa] = await Promise.all([
        api.sweep(run.run_id, "fairness_frontier", [1, 0.9, 0.8, 0.7, "tau_star"]),
        api.sweep(run.run_id, "kappa", [0, 0.25, 0.5, 0.75, 1, 1.25]),
      ]);
      return { frontier: frontier.points, kappa: kappa.points };
    },
    onSuccess: setPoints,
  });
  const frontierOpts = useMemo<Plot.PlotOptions | null>(() => {
    const data = (points.frontier ?? []).filter((p) => p.fulfilment_pct !== undefined);
    if (!data.length) return null;
    return {
      height: 260,
      marginLeft: 56,
      x: { label: "Cap on any participant's normalized shortage τ_cap (–)", reverse: true, domain: [1.02, 0.64] },
      y: { label: "Demand fulfilment (%)", domain: [0, 100], grid: true },
      marks: [
        Plot.line(data, { x: "value", y: "fulfilment_pct", stroke: "var(--accent)", strokeWidth: 2 }),
        Plot.dot(data, { x: "value", y: "fulfilment_pct", fill: "var(--accent)", r: 4, tip: true }),
        Plot.text(data, { x: "value", y: "fulfilment_pct", text: (d: SweepPoint) => `${fmt(d.fulfilment_pct, 2)}%`, dy: -12, fill: "var(--text)" }),
      ],
    };
  }, [points.frontier]);
  const kappaOpts = useMemo<Plot.PlotOptions | null>(() => {
    const data = (points.kappa ?? []).filter((p) => p.fulfilment_pct !== undefined);
    if (!data.length) return null;
    return {
      height: 260,
      marginLeft: 56,
      x: { label: "Bound-width multiplier κ around the nominal response (–)" },
      y: { label: "Demand fulfilment (%)", domain: [0, 100], grid: true },
      marks: [
        Plot.ruleX([1], { stroke: "var(--text-secondary)", strokeDasharray: "4 4" }),
        Plot.line(data, { x: "value", y: "fulfilment_pct", stroke: "var(--accent)", strokeWidth: 2 }),
        Plot.dot(data, { x: "value", y: "fulfilment_pct", fill: "var(--accent)", r: 4, tip: true }),
      ],
    };
  }, [points.kappa]);
  return (
    <Panel
      title="Sensitivity: fairness and bound width"
      figure="FIG. 06"
      actions={
        <Button size="sm" onClick={() => sweep.mutate()} loading={sweep.isPending} disabled={sweep.isPending}>
          Compute sensitivity
        </Button>
      }
    >
      {sweep.isError ? <ErrorState error={sweep.error} /> : null}
      {!frontierOpts && !sweep.isPending ? (
        <p className="text-sm text-muted">
          Re-solves the scenario-robust plan under fairness caps, and this formulation under wider or narrower uncertainty (κ). Results are in-sample on
          the documented ensemble.
        </p>
      ) : null}
      <div className="grid gap-8 lg:grid-cols-2">
        {frontierOpts ? (
          <PlotFigure
            options={frontierOpts}
            label="Fairness–efficiency frontier"
            caption="How much supply does sharing the shortage cost? Each point is a scenario-robust plan with u ≤ τ_cap·d for every participant."
          />
        ) : null}
        {kappaOpts ? (
          <PlotFigure
            options={kappaOpts}
            label="Bound-width sensitivity"
            caption="κ scales each scenario's deviation from the nominal response (1 = as documented). Not a probability or confidence level."
          />
        ) : null}
      </div>
    </Panel>
  );
}

function RunResult({ run }: { run: Run }) {
  const mode = useDataMode();
  const ev = run.evaluations.find((e) => e.role === "optimization");
  const stress = run.evaluations.find((e) => e.role === "stress");
  if (!run.metrics) {
    return (
      <Panel title="Result" figure="RUN">
        <div className="space-y-4">
          <StatusChip status={run.solver_status} />
          {run.explanations.map((e) => (
            <p key={e.text} className={e.kind === "diagnostic" ? "text-warning" : "text-muted"}>
              {e.text}
            </p>
          ))}
          {run.diagnostic ? (
            <Callout tone="danger" title={run.diagnostic.label}>
              <p>{run.diagnostic.message}</p>
              <p className="mt-1">No schedule can be exported for an infeasible run.</p>
            </Callout>
          ) : null}
        </div>
      </Panel>
    );
  }
  const m = run.metrics;
  return (
    <div className="space-y-6">
      <Panel title={run.formulation_label} figure={`RUN …${run.run_id.slice(-6)}`} actions={<StatusChip status={run.solver_status} />}>
        <div className="grid grid-cols-2 gap-6 md:grid-cols-3 2xl:grid-cols-6">
          <Metric label="Demand fulfilment" value={pct(m.fulfilment_pct)} />
          <Metric label="Total pumping" value={m3w(m.total_pumping_m3_per_week)} />
          <Metric label="Unmet usable demand" value={m3w(m.total_unmet_m3_per_week)} />
          <Metric label="Max normalized shortage" value={fmt(m.max_normalized_shortage, 3)} tone={m.max_normalized_shortage >= 0.999 ? "warning" : undefined} />
          <Metric
            label="Scenarios exceeding a limit"
            value={`${ev?.violations} of ${ev?.n_scenarios}`}
            tone={(ev?.violations ?? 0) > 0 ? "danger" : "accent"}
            hint={ev ? EVAL_LABEL[ev.evaluation_label] : undefined}
          />
          <Metric label="Price of robustness" value={m.price_of_robustness_pct === null ? "–" : pct(m.price_of_robustness_pct)} hint={m.price_of_robustness_pct === null ? "reference plan" : "vs deterministic, same inputs"} />
        </div>
        {stress ? (
          <p className="mt-4 text-sm text-muted">
            Out-of-set stress test — {stress.name}: <span className={stress.violations ? "text-danger" : "text-accent"}>{stress.violations} of {stress.n_scenarios}</span> scenarios exceed a limit — the robustness
            statement is conditional on the documented set.
          </p>
        ) : null}
        <p className="mt-2 text-xs text-muted">{run.boundary_statement}</p>
      </Panel>

      <div className="grid gap-6 xl:grid-cols-[3fr_2fr]">
        <Panel title="Weekly schedule" figure="TAB. 06">
          <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr>
                  <Th>Well</Th>
                  <Th right>Pumping</Th>
                  <Th right>Upper bound</Th>
                  <Th right>Demand</Th>
                  <Th right>Unmet</Th>
                  <Th right>ν</Th>
                  <Th>Limited by</Th>
                </tr>
              </thead>
              <tbody>
                {run.schedule.map((w) => (
                  <tr key={w.well_id}>
                    <Td mono>{w.name}</Td>
                    <Td right>{fmt(w.pumping_m3_per_week)}</Td>
                    <Td right>{fmt(w.upper_bound_m3_per_week)}</Td>
                    <Td right>{fmt(w.demand_m3_per_week)}</Td>
                    <Td right>{fmt(w.unmet_m3_per_week)}</Td>
                    <Td right>{fmt(w.normalized_shortage, 3)}</Td>
                    <Td>
                      <span className={w.limited_by === "curtailed" ? "text-warning" : "text-muted"}>{LIMITED_BY[w.limited_by]}</span>
                    </Td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-2 text-xs text-muted">Volumes in m³/week. ν = unmet ÷ demand. Upper bound = min(capacity, demand ÷ η).</p>
          </div>
        </Panel>
        <Panel title="Protected receptors" figure="TAB. 07">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr>
                <Th>Receptor</Th>
                <Th>Status</Th>
                <Th right>Limit</Th>
                <Th right>Nominal</Th>
                <Th right>Worst</Th>
              </tr>
            </thead>
            <tbody>
              {run.receptors.map((r) => (
                <tr key={r.receptor_id}>
                  <Td mono>{r.name}</Td>
                  <Td>
                    <StatusChip status={r.status} />
                  </Td>
                  <Td right>{metres(r.protected_limit_m, 3)}</Td>
                  <Td right>{metres(r.nominal_drawdown_m, 3)}</Td>
                  <Td right>{metres(r.worst_drawdown_m, 3)}</Td>
                </tr>
              ))}
            </tbody>
          </table>
          {run.shadow_prices?.finite_difference_0_01m ? (
            <div className="mt-4 text-sm">
              <p className="label-mono text-muted">Marginal value of 1 m extra protected limit</p>
              <ul className="mt-2 space-y-1">
                {Object.entries(run.shadow_prices.finite_difference_0_01m).map(([rid, v]) => (
                  <li key={rid} className="num">
                    {rid.replace("rcp_", "")}: {fmt(v, 1)} m³ usable supply per m (finite difference) · LP dual {fmt(run.shadow_prices!.lp_duals[rid], 1)}
                  </li>
                ))}
              </ul>
              <p className="mt-1 text-xs text-muted">{run.shadow_prices.note}</p>
            </div>
          ) : null}
        </Panel>
      </div>

      {run.polyhedral ? (
        <Panel title="Polyhedral uncertainty set — worst-case verification" figure="TAB. 07b">
          <PolyVerification poly={run.polyhedral} receptors={run.receptors} />
        </Panel>
      ) : null}

      <Panel title="Why this plan" figure="EXP">
        <ul className="space-y-2">
          {run.explanations.map((e) => (
            <li key={`${e.kind}-${e.text}`} className="flex gap-3 text-sm">
              <span className="label-mono w-28 shrink-0 text-muted">{e.kind.replace(/_/g, " ")}</span>
              <span>{e.text}</span>
            </li>
          ))}
        </ul>
        <div className="mt-4 flex flex-wrap gap-3 text-sm">
          {mode === "live" ? (
            <a className="text-accent underline" href={api.reportUrl(run.run_id)} target="_blank" rel="noreferrer">
              Open printable report
            </a>
          ) : (
            <span className="text-muted">Reports need the live service.</span>
          )}
          <span className="num text-muted">input {run.input_snapshot_hash.slice(0, 12)} · solved in {fmt(run.solve_time_s * 1000, 1)} ms</span>
        </div>
      </Panel>
      {run.formulation === "scn" ? <Sensitivity run={run} /> : null}
    </div>
  );
}

/** P-POLY preset on the demo: the default polyhedra (ensemble box + pairwise coupling caps), one click to compare. */
function PolyPreset({ psId, disabled }: { psId: string; disabled: boolean }) {
  const runs = useActiveRuns();
  const runPlan = useRunPlan();
  const navigate = useNavigate();
  const compareAll = useMutation({
    mutationFn: async () => {
      for (const f of ["poly", "scn", "box"] as Formulation[]) if (!runs[f]) await runPlan.mutateAsync({ planningScenarioId: psId, formulation: f });
    },
    onSuccess: () => navigate("/app/compare?plans=scn,box,poly"),
  });
  return (
    <div className="rounded-md border border-hair bg-surface-1 p-4 text-sm" data-testid="poly-preset">
      <p className="label-mono text-muted">Preset</p>
      <p className="mt-1 font-semibold">Pairwise coupling caps</p>
      <p className="mt-1 text-muted">
        For each protected receptor, U = {"{"}α ≥ 0 : α<sub>i</sub> ≤ max<sub>ω</sub> α<sub>i</sub><sup>ω</sup>, α<sub>a</sub> + α<sub>b</sub> ≤ max<sub>ω</sub>(α
        <sub>a</sub>
        <sup>ω</sup> + α<sub>b</sub>
        <sup>ω</sup>){"}"} over every pair of wells, derived from the documented scenarios. Every documented scenario lies inside U, and U is never larger
        than the box, so the plan sits between scenario-robust and box-robust. A pre-solve gate rejects empty or unbounded sets.
      </p>
      <Button size="sm" className="mt-3" disabled={disabled || compareAll.isPending} loading={compareAll.isPending} onClick={() => compareAll.mutate()}>
        Run and compare with scenario- and box-robust
      </Button>
      {compareAll.isError ? <ErrorState error={compareAll.error} /> : null}
    </div>
  );
}

export default function Optimization() {
  const psId = useWorkspace((s) => s.planningScenarioId);
  const planning = usePlanning(psId);
  const runs = useActiveRuns();
  const [selected, setSelected] = useState<Formulation>("scn");
  const runPlan = useRunPlan();
  const current = useRun(runs[selected]);

  if (planning.isPending) return <Skeleton className="h-96" />;
  if (planning.isError) return <ErrorState error={planning.error} />;
  const blocked = planning.data.status !== "validated";
  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div>
        <p className="label-mono text-muted">Optimization</p>
        <h1 className="mt-1 text-3xl font-semibold">Weekly allocation — {planning.data.name}</h1>
      </div>
      {blocked ? <Callout tone="warning" title="Planning scenario not validated">Fix the blockers in the Scenario Builder before running.</Callout> : null}
      <fieldset className="grid gap-3 md:grid-cols-3 2xl:grid-cols-6">
        <legend className="sr-only">Formulation</legend>
        {FORMULATIONS.map((f) => (
          <label
            key={f.id}
            className={`cursor-pointer rounded-md border p-4 text-sm ${selected === f.id ? "border-accent bg-surface-2" : "border-hair bg-surface-1 hover:bg-surface-2"}`}
          >
            <input type="radio" name="formulation" value={f.id} checked={selected === f.id} onChange={() => setSelected(f.id)} className="sr-only" />
            <span className="flex items-center justify-between">
              <span className="font-semibold">{f.name}</span>
              {runs[f.id] ? <span className="label-mono text-accent">run</span> : null}
            </span>
            <span className="mt-1 block text-muted">{f.text}</span>
          </label>
        ))}
      </fieldset>
      {selected === "poly" ? <PolyPreset psId={psId} disabled={blocked} /> : null}
      <div className="flex flex-wrap items-center gap-3">
        <Button
          variant="primary"
          disabled={blocked || runPlan.isPending}
          loading={runPlan.isPending}
          onClick={() => runPlan.mutate({ planningScenarioId: psId, formulation: selected })}
        >
          Run {FORMULATIONS.find((f) => f.id === selected)?.name.toLowerCase()} plan
        </Button>
        <span className="text-xs text-muted">Solved by the KUAN engine (HiGHS) on the frozen input snapshot. Every run is stored with an immutable manifest.</span>
      </div>
      {runPlan.isError ? <ErrorState error={runPlan.error} /> : null}
      {current.isFetching && !current.data ? <Skeleton className="h-64" /> : null}
      {current.isError ? <ErrorState error={current.error} /> : null}
      {current.data ? <RunResult run={current.data} /> : !runs[selected] ? <p className="text-sm text-muted">No run yet for this formulation.</p> : null}
    </div>
  );
}
