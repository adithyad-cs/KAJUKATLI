// Subsurface Evidence & Next Measurement (`/app/evidence`): logged boreholes, the sample-density gate that blocks
// continuous interpolation when N < 30, and the ranked value-of-information table ("what to measure next").
// No 3D on this screen (one WebGL context at a time lives in Aquifer 3D).
import { useQuery } from "@tanstack/react-query";

import { Button, Callout, DataClassBadge, ErrorState, Panel, Skeleton } from "../components/ui";
import { BoreholeLog, GatePanel, VoiTable } from "../features/evidence/EvidenceParts";
import { api } from "../lib/api";
import { fmt, m3w, pct } from "../lib/format";
import { useRunPlan } from "../lib/queries";
import { useActiveRuns, useWorkspace } from "../lib/store";

function Boreholes() {
  const clusterId = useWorkspace((s) => s.clusterId);
  const q = useQuery({ queryKey: ["boreholes", clusterId], queryFn: () => api.boreholes(clusterId) });
  if (q.isPending) return <Skeleton className="h-48" />;
  if (q.isError) return <ErrorState error={q.error} onRetry={() => void q.refetch()} />;
  const { items, interpolation_gate: gate } = q.data;
  return (
    <div className="grid gap-6 xl:grid-cols-[2fr_3fr] xl:items-start">
      <Panel title="Sample-density gate" figure="GATE">
        <GatePanel gate={gate} />
      </Panel>
      <Panel title={`Logged boreholes (${items.length})`} figure="TAB. 10">
        {items.length === 0 ? (
          <p className="text-sm text-muted">No boreholes logged for this cluster yet.</p>
        ) : (
          <div className="space-y-2">
            {items.map((bh) => (
              <BoreholeLog key={bh.borehole_id} bh={bh} />
            ))}
          </div>
        )}
        <p className="mt-3 text-xs text-muted">
          Each interval carries its provenance: observed (logged), interpreted (named interpreter), hypothetical (illustrative layout) or software test
          (generated benchmark). Open a borehole to read its log.
        </p>
      </Panel>
    </div>
  );
}

function NextMeasurement() {
  const psId = useWorkspace((s) => s.planningScenarioId);
  const runs = useActiveRuns();
  const runPlan = useRunPlan();
  const scnRun = runs.scn;
  const voi = useQuery({ queryKey: ["voi", scnRun], queryFn: () => api.voi(scnRun!), enabled: !!scnRun, staleTime: Infinity, retry: 0 });
  if (!scnRun) {
    return (
      <Callout tone="info" title="A scenario-robust plan is needed first">
        <p>The value of a measurement is judged against the plan it could change. Run the scenario-robust plan on the active planning scenario.</p>
        <Button
          size="sm"
          variant="primary"
          className="mt-3"
          loading={runPlan.isPending}
          disabled={runPlan.isPending}
          onClick={() => runPlan.mutate({ planningScenarioId: psId, formulation: "scn" })}
        >
          Run the scenario-robust plan
        </Button>
        {runPlan.isError ? <ErrorState error={runPlan.error} /> : null}
      </Callout>
    );
  }
  if (voi.isPending) return <Skeleton className="h-64" />;
  if (voi.isError) return <ErrorState error={voi.error} onRetry={() => void voi.refetch()} />;
  const v = voi.data;
  if (v.status !== "assessed") {
    return (
      <Callout tone="warning" title="Not assessable">
        <p>{v.reason}</p>
      </Callout>
    );
  }
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-4 text-sm">
        <DataClassBadge cls={v.data_class} />
        <span className="label-mono text-muted">derived by the engine</span>
        <span className="num text-muted">
          Current plan: {pct(v.prior.fulfilment_pct)} fulfilment · expected loss {fmt(v.prior.expected_loss_m3eq_per_week, 2)} m³-eq/week · unmet{" "}
          {m3w(v.prior.expected_shortage_m3_per_week)}
        </span>
      </div>
      {v.base_run_note ? <p className="text-xs text-muted">{v.base_run_note}</p> : null}
      <VoiTable result={v} />
    </div>
  );
}

export default function Evidence() {
  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div>
        <p className="label-mono text-muted">Subsurface evidence</p>
        <h1 className="mt-1 text-3xl font-semibold">What we know below ground — and what to measure next</h1>
      </div>
      <Boreholes />
      <Panel title="What to measure next" figure="VOI">
        <NextMeasurement />
      </Panel>
    </div>
  );
}
