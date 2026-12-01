// Overview (`/app/overview`): the cluster, its data provenance and the latest plans. Every number comes from the API.
import { useNavigate } from "react-router";

import { ClusterMap } from "../components/ClusterMap";
import { Button, Callout, DataClassBadge, ErrorState, Metric, Panel, Skeleton, StatusChip, Td, Th } from "../components/ui";
import { useDataMode } from "../lib/api";
import { fmt, m3w, metres, pct } from "../lib/format";
import { useCluster, usePlanning, useRun, useRunPlan } from "../lib/queries";
import { useActiveRuns, useWorkspace } from "../lib/store";

export default function Overview() {
  const mode = useDataMode();
  const cluster = useCluster();
  const psId = useWorkspace((s) => s.planningScenarioId);
  const planning = usePlanning(psId);
  const runs = useActiveRuns();
  const det = useRun(runs.det);
  const scn = useRun(runs.scn);
  const runPlan = useRunPlan();
  const navigate = useNavigate();

  if (cluster.isPending) return <Skeleton className="h-96" />;
  if (cluster.isError) return <ErrorState error={cluster.error} onRetry={() => void cluster.refetch()} />;
  const c = cluster.data;
  const opt = c.scenario_sets.find((s) => s.role === "optimization");
  const runBoth = async () => {
    await runPlan.mutateAsync({ planningScenarioId: psId, formulation: "det" });
    await runPlan.mutateAsync({ planningScenarioId: psId, formulation: "scn" });
    navigate("/app/compare");
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="label-mono text-muted">Overview</p>
          <h1 className="mt-1 text-3xl font-semibold">{c.name}</h1>
          <p className="mt-1 text-sm text-muted">
            CRS <span className="num">{c.crs}</span> · planning period: one week · data class <DataClassBadge cls={c.data_class} />
          </p>
        </div>
        <Button variant="primary" onClick={() => void runBoth()} loading={runPlan.isPending} disabled={runPlan.isPending}>
          Run deterministic and robust plans
        </Button>
      </div>
      {c.notice ? <Callout tone="synthetic" title="Synthetic demonstration data">{c.notice}</Callout> : null}
      {runPlan.isError ? <ErrorState error={runPlan.error} /> : null}

      <div className="grid gap-6 lg:grid-cols-4">
        <Panel className="lg:col-span-1">
          <div className="grid grid-cols-2 gap-6 lg:grid-cols-1">
            <Metric label="Participating wells" value={String(c.wells.length)} />
            <Metric label="Protected receptors" value={String(c.receptors.length)} />
            <Metric label="Documented response scenarios" value={String(opt?.scenario_count ?? 0)} hint={opt?.name} />
            <Metric
              label="Data completeness"
              value={pct(planning.data?.validation?.completeness_pct, 0)}
              hint={planning.data ? `${planning.data.name} · ${planning.data.status}` : undefined}
            />
          </div>
        </Panel>
        <Panel title="Cluster plan view" figure="FIG. 05" className="lg:col-span-3">
          <ClusterMap wells={c.wells} receptors={c.receptors} status={scn.data?.receptors} />
        </Panel>
      </div>

      <Panel title="Latest plans for this planning scenario" figure="TAB. 01">
        {!det.data && !scn.data ? (
          <p className="text-sm text-muted">
            No plans yet. Run the deterministic and scenario-robust plans to compare them{mode === "snapshot" ? " (precomputed in snapshot mode)" : ""}.
          </p>
        ) : (
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr>
                <Th>Plan</Th>
                <Th>Status</Th>
                <Th right>Fulfilment</Th>
                <Th right>Total pumping</Th>
                <Th right>Scenarios exceeding a limit</Th>
                <Th>Evaluation</Th>
              </tr>
            </thead>
            <tbody>
              {[det.data, scn.data].filter(Boolean).map((r) => {
                const ev = r!.evaluations.find((e) => e.role === "optimization");
                return (
                  <tr key={r!.run_id}>
                    <Td>{r!.formulation_label}</Td>
                    <Td>
                      <StatusChip status={r!.solver_status} />
                    </Td>
                    <Td right>{pct(r!.metrics?.fulfilment_pct)}</Td>
                    <Td right>{m3w(r!.metrics?.total_pumping_m3_per_week)}</Td>
                    <Td right>
                      <span className={(ev?.violations ?? 0) > 0 ? "text-danger" : "text-accent"}>
                        {ev?.violations} of {ev?.n_scenarios}
                      </span>
                    </Td>
                    <Td>{ev?.evaluation_label === "in_sample" ? "in-sample" : ev?.evaluation_label === "overlap" ? "partly in-sample" : ev?.evaluation_label}</Td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </Panel>

      <div className="grid gap-6 xl:grid-cols-2">
        <Panel title="Wells, pumps and demand" figure="TAB. 02">
          <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr>
                  <Th>Well</Th>
                  <Th>Participant</Th>
                  <Th right>Pump rate × hours</Th>
                  <Th right>Capacity</Th>
                  <Th right>Usable demand</Th>
                  <Th right>η</Th>
                  <Th>Class</Th>
                </tr>
              </thead>
              <tbody>
                {c.wells.map((w) => (
                  <tr key={w.well_id}>
                    <Td mono>{w.name}</Td>
                    <Td>{w.owner_alias}</Td>
                    <Td right>
                      {fmt(w.pump_rate_m3_per_h, 0)} m³/h × {fmt(w.allowed_hours_per_week, 0)} h
                    </Td>
                    <Td right>{m3w(w.capacity_m3_per_week, 0)}</Td>
                    <Td right>{m3w(w.demand_m3_per_week, 0)}</Td>
                    <Td right>{fmt(w.delivery_factor, 2)}</Td>
                    <Td>
                      <DataClassBadge cls={w.data_class} />
                    </Td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-xs text-muted">Capacity is derived as pump rate × allowed hours per week; it is never typed in.</p>
        </Panel>
        <Panel title="Protected receptors" figure="TAB. 03">
          <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr>
                  <Th>Receptor</Th>
                  <Th>Kind</Th>
                  <Th right>Baseline</Th>
                  <Th right>Protected limit</Th>
                  <Th>Threshold source</Th>
                </tr>
              </thead>
              <tbody>
                {c.receptors.map((r) => (
                  <tr key={r.receptor_id}>
                    <Td mono>{r.name}</Td>
                    <Td>{r.kind.replace(/_/g, " ")}</Td>
                    <Td right>{metres(r.baseline_drawdown_m)}</Td>
                    <Td right>{metres(r.protected_limit_m)}</Td>
                    <Td>
                      <span className="text-xs text-muted">{r.threshold_source ?? "missing — receptor unchecked"}</span>
                    </Td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>
    </div>
  );
}
