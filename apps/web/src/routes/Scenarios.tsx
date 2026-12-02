// Scenario Builder (`/app/scenarios`): validation, the documented response ensemble and what-if variants.
import { useMemo, useState } from "react";

import { Button, Callout, DataClassBadge, ErrorState, Panel, Skeleton, StatusChip, Td, Th } from "../components/ui";
import { useDataMode } from "../lib/api";
import { fmt } from "../lib/format";
import { useCluster, useCreatePlanning, usePlanning, usePlanningScenarios } from "../lib/queries";
import { useWorkspace } from "../lib/store";
import type { PlanningScenario } from "../lib/types";

type Overrides = PlanningScenario["overrides"];

function NumberField({ label, unit, value, onChange, step = "any" }: { label: string; unit: string; value: string; onChange: (v: string) => void; step?: string }) {
  return (
    <label className="block text-sm">
      <span className="text-muted">{label}</span>
      <span className="mt-1 flex items-center rounded-xs border border-hair bg-surface-2 focus-within:border-accent">
        <input
          type="number"
          step={step}
          inputMode="decimal"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="num w-full bg-transparent px-2 py-1.5 text-right outline-none"
        />
        <span className="label-mono pr-2 text-muted">{unit}</span>
      </span>
    </label>
  );
}

export default function Scenarios() {
  const mode = useDataMode();
  const cluster = useCluster();
  const list = usePlanningScenarios(!!cluster.data);
  const { planningScenarioId, setPlanningScenario } = useWorkspace();
  const active = usePlanning(planningScenarioId);
  const create = useCreatePlanning();
  const [name, setName] = useState("What-if variant");
  const [edits, setEdits] = useState<Record<string, Record<string, string>>>({});

  const base = cluster.data;
  const defaults = useMemo(() => {
    if (!base) return {} as Record<string, Record<string, string>>;
    return {
      demand_m3_per_week: Object.fromEntries(base.wells.map((w) => [w.well_id, String(w.demand_m3_per_week)])),
      allowed_hours_per_week: Object.fromEntries(base.wells.map((w) => [w.well_id, String(w.allowed_hours_per_week ?? "")])),
      protected_limit_m: Object.fromEntries(base.receptors.map((r) => [r.receptor_id, String(r.protected_limit_m ?? "")])),
      baseline_drawdown_m: Object.fromEntries(base.receptors.map((r) => [r.receptor_id, String(r.baseline_drawdown_m ?? "")])),
    } as Record<string, Record<string, string>>;
  }, [base]);
  const values = useMemo(() => {
    const out: Record<string, Record<string, string>> = {};
    for (const key of Object.keys(defaults)) out[key] = { ...defaults[key], ...edits[key] };
    return out;
  }, [defaults, edits]);

  const overrides: Overrides = useMemo(() => {
    if (!base) return {};
    const out: Overrides = {};
    const add = (key: string, id: string, original: number | null) => {
      const raw = values[key]?.[id];
      if (raw === undefined) return;
      const v = raw === "" ? null : Number(raw);
      if (v !== original) (out[key] ??= {})[id] = v;
    };
    base.wells.forEach((w) => {
      add("demand_m3_per_week", w.well_id, w.demand_m3_per_week);
      add("allowed_hours_per_week", w.well_id, w.allowed_hours_per_week);
    });
    base.receptors.forEach((r) => {
      add("protected_limit_m", r.receptor_id, r.protected_limit_m);
      add("baseline_drawdown_m", r.receptor_id, r.baseline_drawdown_m);
    });
    return out;
  }, [base, values]);

  if (cluster.isPending || active.isPending) return <Skeleton className="h-96" />;
  if (cluster.isError) return <ErrorState error={cluster.error} />;
  if (active.isError) return <ErrorState error={active.error} />;
  const ps = active.data;
  const report = ps.validation;
  const optSet = ps.bundle?.scenario_sets.find((s) => s.role === "optimization");
  const stress = ps.bundle?.scenario_sets.find((s) => s.role === "stress");
  const nominal = optSet?.scenarios.find((s) => s.scenario_id === optSet.nominal_scenario_id);
  const setVal = (key: string, id: string, v: string) => setEdits((s) => ({ ...s, [key]: { ...s[key], [id]: v } }));
  const changed = Object.keys(overrides).length > 0;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="label-mono text-muted">Scenario Builder</p>
          <h1 className="mt-1 text-3xl font-semibold">{ps.name}</h1>
          <p className="mt-1 text-sm text-muted">
            Input snapshot <span className="num">{ps.input_snapshot_hash?.slice(0, 16) ?? "not frozen"}</span> · status <StatusChip status={ps.status === "validated" ? "optimal" : "not_assessable"} label={ps.status} />
          </p>
        </div>
        <label className="text-sm">
          <span className="mr-2 text-muted">Active planning scenario</span>
          <select
            value={planningScenarioId}
            onChange={(e) => setPlanningScenario(e.target.value)}
            className="rounded-xs border border-hair bg-surface-2 px-2 py-1.5"
          >
            {(list.data ?? []).map((p) => (
              <option key={p.planning_scenario_id} value={p.planning_scenario_id}>
                {p.name} ({p.status})
              </option>
            ))}
          </select>
        </label>
      </div>

      <Panel title="Data-quality report" figure="TAB. 04">
        {report ? (
          <>
            <div className="mb-4 flex flex-wrap gap-6 text-sm">
              <span>{report.valid ? <StatusChip status="optimal" label="valid — runs allowed" /> : <StatusChip status="infeasible" label="blocked" />}</span>
              <span className="num">{report.blocker_count} blockers</span>
              <span className="num">{report.warning_count} warnings</span>
              <span className="num">completeness {fmt(report.completeness_pct, 0)}%</span>
            </div>
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr>
                  <Th>Rule</Th>
                  <Th>Severity</Th>
                  <Th>Record</Th>
                  <Th>Finding</Th>
                  <Th>How to fix</Th>
                </tr>
              </thead>
              <tbody>
                {report.issues.map((i, k) => (
                  <tr key={`${i.rule_id}-${k}`}>
                    <Td mono>{i.rule_id}</Td>
                    <Td>
                      <StatusChip status={i.severity === "blocker" ? "infeasible" : i.severity === "warning" ? "binding" : "within"} label={i.severity} />
                    </Td>
                    <Td mono>{i.entity_id ?? i.entity}</Td>
                    <Td>{i.message}</Td>
                    <Td>
                      <span className="text-muted">{i.fix}</span>
                    </Td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        ) : (
          <p className="text-sm text-muted">Not validated yet.</p>
        )}
      </Panel>

      <Panel title="Documented response ensemble" figure="TAB. 05" actions={optSet?.scenarios[0] ? <DataClassBadge cls={optSet.scenarios[0].data_class} /> : null}>
        {cluster.data.is_software_test ? (
          <Callout tone="provenance" title="Software-test benchmark values">
            Theis (tier T0) coefficients for T × S × connection hypothesis. They are not regional estimates for Davanagere or Karnataka; real ranges come
            from pumping tests and expert review. The expert-assumed H2 hypothesis multiplies the W2 → R2 coefficient by 1.8.
          </Callout>
        ) : (
          <Callout tone="provenance" title="Derived from cited regional priors">
            Theis (tier T0) coefficients computed forward — no curve fitting — from cited CGWB/NAQUIM regional ranges and exact distances in the projected
            frame. 171 m²/day is the cited exploratory-well transmissivity; 20 and 60 m²/day are grid points chosen inside the cited range; S spans the cited
            fractured-zone (0.002) to weathered-zone (0.02) values. Not calibrated to any well. The expert-assumed H2 hypothesis multiplies the W2 → R2
            coefficient by 1.8.
          </Callout>
        )}
        <div className="mt-4 overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr>
                <Th>Scenario</Th>
                <Th right>T (m²/day)</Th>
                <Th right>S (–)</Th>
                <Th>Connection hypothesis</Th>
                <Th>Calibration</Th>
                <Th>Role</Th>
              </tr>
            </thead>
            <tbody>
              {[...(optSet?.scenarios ?? []), ...(stress?.scenarios ?? [])].map((s) => (
                <tr key={s.scenario_id}>
                  <Td mono>
                    {s.label}
                    {s.scenario_id === optSet?.nominal_scenario_id ? <span className="ml-2 text-accent">nominal</span> : null}
                  </Td>
                  <Td right>{fmt(s.parameters.transmissivity_m2_per_day, 0)}</Td>
                  <Td right>{s.parameters.storativity}</Td>
                  <Td>{s.parameters.connection_hypothesis?.label}</Td>
                  <Td>{s.calibration_status}</Td>
                  <Td>{stress?.scenarios.includes(s) ? <span className="text-warning">out-of-set stress</span> : "optimization set"}</Td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {nominal ? (
          <div className="mt-4 overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
            <p className="label-mono mb-2 text-muted">Nominal coefficients α (×10⁻⁴ m per m³/week)</p>
            <table className="border-collapse text-sm">
              <thead>
                <tr>
                  <Th>Receptor</Th>
                  {nominal.well_ids.map((w) => (
                    <Th key={w} right>
                      {w.replace("wel_", "")}
                    </Th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {nominal.alpha_m_per_m3_per_week.map((row, j) => (
                  <tr key={nominal.receptor_ids[j]}>
                    <Td mono>{nominal.receptor_ids[j]?.replace("rcp_", "")}</Td>
                    {row.map((v, i) => (
                      <Td key={nominal.well_ids[i]} right>
                        {fmt(v * 1e4, 3)}
                      </Td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      </Panel>

      <Panel title="Create a what-if variant" figure="FORM 01">
        {mode === "snapshot" ? (
          <Callout tone="warning">Creating variants needs the live KUAN service; the offline snapshot is read-only.</Callout>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              create.mutate(
                { name, overrides },
                { onSuccess: (p) => p.status === "validated" && setPlanningScenario(p.planning_scenario_id) },
              );
            }}
            className="space-y-5"
          >
            <label className="block max-w-md text-sm">
              <span className="text-muted">Name</span>
              <input value={name} onChange={(e) => setName(e.target.value)} required className="mt-1 w-full rounded-xs border border-hair bg-surface-2 px-2 py-1.5" />
            </label>
            <div className="grid gap-6 lg:grid-cols-2">
              <fieldset className="space-y-3">
                <legend className="label-mono mb-2 text-muted">Wells: usable demand and allowed hours</legend>
                {base!.wells.map((w) => (
                  <div key={w.well_id} className="grid grid-cols-[3rem_1fr_1fr] items-end gap-3">
                    <span className="num pb-2">{w.name}</span>
                    <NumberField label="Demand" unit="m³/week" value={values.demand_m3_per_week?.[w.well_id] ?? ""} onChange={(v) => setVal("demand_m3_per_week", w.well_id, v)} />
                    <NumberField label="Allowed hours" unit="h/week" value={values.allowed_hours_per_week?.[w.well_id] ?? ""} onChange={(v) => setVal("allowed_hours_per_week", w.well_id, v)} />
                  </div>
                ))}
              </fieldset>
              <fieldset className="space-y-3">
                <legend className="label-mono mb-2 text-muted">Receptors: protected limit and baseline drawdown</legend>
                {base!.receptors.map((r) => (
                  <div key={r.receptor_id} className="grid grid-cols-[3rem_1fr_1fr] items-end gap-3">
                    <span className="num pb-2">{r.name}</span>
                    <NumberField label="Protected limit" unit="m" value={values.protected_limit_m?.[r.receptor_id] ?? ""} onChange={(v) => setVal("protected_limit_m", r.receptor_id, v)} />
                    <NumberField label="Baseline" unit="m" value={values.baseline_drawdown_m?.[r.receptor_id] ?? ""} onChange={(v) => setVal("baseline_drawdown_m", r.receptor_id, v)} />
                  </div>
                ))}
                <p className="text-xs text-muted">Leaving a baseline empty makes the receptor unchecked — KUAN then does not treat it as protected.</p>
              </fieldset>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <Button type="submit" variant="primary" loading={create.isPending} disabled={!changed || create.isPending}>
                Create and validate variant
              </Button>
              {!changed ? <span className="text-xs text-muted">Change at least one value to create a variant.</span> : null}
              {create.data ? (
                <span className="text-sm">
                  Created <span className="num">{create.data.name}</span>:{" "}
                  {create.data.status === "validated" ? "validated and now active" : `${create.data.validation?.blocker_count} blocker(s); fix them before running`}
                </span>
              ) : null}
            </div>
            {create.isError ? <ErrorState error={create.error} /> : null}
          </form>
        )}
      </Panel>
    </div>
  );
}
