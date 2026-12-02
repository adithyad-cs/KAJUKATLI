// "Product truth" (LANDING §2, section 4): real engine output on the CALC-01 software-test benchmark (the cluster the
// landing cutaway shows), computed on demand — never hard-coded.
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";

import { DataClassBadge } from "../../components/ui";
import { api, BENCHMARK_CLUSTER_ID, BENCHMARK_PLANNING_ID, useDataMode } from "../../lib/api";
import { pct } from "../../lib/format";
import type { Run } from "../../lib/types";

export function ProductTruth() {
  const mode = useDataMode();
  const ref = useRef<HTMLDivElement>(null);
  const [runs, setRuns] = useState<[Run, Run] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    let started = false;
    const io = new IntersectionObserver((entries) => {
      if (started || !entries.some((e) => e.isIntersecting)) return;
      started = true;
      api
        .seedCluster(BENCHMARK_CLUSTER_ID)
        .then(() =>
          Promise.all([
            api.createRun(BENCHMARK_PLANNING_ID, "det", undefined, "landing-preview-det-v2"),
            api.createRun(BENCHMARK_PLANNING_ID, "scn", undefined, "landing-preview-scn-v2"),
          ]),
        )
        .then((r) => setRuns(r as [Run, Run]))
        .catch((e: unknown) => setError(e instanceof Error ? e.message : String(e)));
    });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  const v = (r: Run) => r.evaluations.find((e) => e.role === "optimization");
  return (
    <div ref={ref} className="rounded-md border border-hair bg-surface-1 p-6">
      <div className="flex items-center justify-between gap-3">
        <p className="label-mono text-muted">FIG. 04 — {mode === "snapshot" ? "PRECOMPUTED ENGINE OUTPUT (OFFLINE SNAPSHOT)" : "LIVE ENGINE OUTPUT"}, CALC-01 SOFTWARE-TEST BENCHMARK</p>
        <DataClassBadge cls="software_test" />
      </div>
      {error ? <p className="mt-4 text-sm text-muted">The preview needs the KUAN service ({error}).</p> : null}
      {!runs && !error ? <p className="mt-4 text-sm text-muted">Computing two plans with the engine…</p> : null}
      {runs ? (
        <div className="mt-5 grid gap-6 sm:grid-cols-2">
          {runs.map((r) => (
            <div key={r.run_id}>
              <p className="text-sm text-muted">{r.formulation_label}</p>
              <p className="num mt-1 text-3xl">{pct(r.metrics?.fulfilment_pct)}</p>
              <p className="text-xs text-muted">demand fulfilment</p>
              <p className={`num mt-3 text-lg ${(v(r)?.violations ?? 0) > 0 ? "text-danger" : "text-accent"}`}>
                {v(r)?.violations} of {v(r)?.n_scenarios} scenarios exceed a protected limit
              </p>
              <p className="text-xs text-muted">{v(r)?.evaluation_label === "in_sample" ? "in-sample evaluation" : "evaluated on the documented ensemble"}</p>
            </div>
          ))}
        </div>
      ) : null}
      <p className="mt-5 text-xs text-muted">
        Computed by the KUAN engine (HiGHS) {mode === "snapshot" ? "when the offline snapshot was exported" : "on the live service"}, run IDs {runs ? runs.map((r) => r.run_id.slice(-6)).join(" · ") : "…"}. Software-test benchmark values, not field data.{" "}
        <Link to="/app/compare" className="text-accent underline">
          Inspect the comparison
        </Link>
      </p>
    </div>
  );
}
