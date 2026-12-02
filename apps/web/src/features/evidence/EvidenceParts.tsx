// Subsurface evidence and "what to measure next" (Phase 2 boreholes + sample-density gate, Phase 3 EVSI).
// Presentational only: every number comes from the KUAN API (engine), nothing is computed here.
import { Callout, DataClassBadge, StatusChip, Td, Th } from "../../components/ui";
import { fmt, m3w, metres } from "../../lib/format";
import type { BoreholeOut, InterpolationGate, SourceType, VoiAction, VoiResult } from "../../lib/types";

const SOURCE_TEXT: Record<SourceType, string> = {
  observed: "observed",
  interpreted: "interpreted",
  hypothetical: "hypothetical",
  software_test: "software test",
};
const NOT_FIELD: SourceType[] = ["hypothetical", "software_test"];

/** Provenance of one logged interval. The word is always shown; colour only marks data that are not field records. */
export function SourceBadge({ type }: { type: SourceType }) {
  return (
    <span
      className={`label-mono inline-flex items-center rounded-xs border px-1.5 py-0.5 ${NOT_FIELD.includes(type) ? "border-warning text-warning" : "border-hair text-main"}`}
      title={`Source: ${SOURCE_TEXT[type] ?? type}`}
    >
      {SOURCE_TEXT[type] ?? type}
    </span>
  );
}

export function GatePanel({ gate }: { gate: InterpolationGate }) {
  const blocked = gate.status === "blocked";
  return (
    <div className="space-y-4" data-testid="interpolation-gate">
      <div className="flex flex-wrap items-center gap-3">
        <StatusChip status={blocked ? "not_assessable" : "within"} label={blocked ? "interpolation blocked" : "interpolation allowed"} />
        <span className="text-sm text-muted">Variogram / kriging needs enough well-spread boreholes. KUAN checks before it interpolates.</span>
      </div>
      <dl className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div>
          <dt className="label-mono text-muted">Distinct borehole locations</dt>
          <dd className={`num mt-1 text-xl ${gate.n_distinct < gate.min_samples ? "text-warning" : "text-main"}`}>
            {gate.n_distinct} of {gate.min_samples} needed
          </dd>
        </div>
        <div>
          <dt className="label-mono text-muted">Spread (σ₂/σ₁, not collinear)</dt>
          <dd className="num mt-1 text-xl">
            {gate.collinearity_ratio === null ? "–" : fmt(gate.collinearity_ratio, 2)} <span className="text-sm text-muted">min {fmt(gate.min_collinearity_ratio, 2)}</span>
          </dd>
        </div>
        <div>
          <dt className="label-mono text-muted">Coverage of the mapped area</dt>
          <dd className="num mt-1 text-xl">
            {gate.coverage_fraction === null ? "–" : `${fmt(100 * gate.coverage_fraction, 0)} %`} <span className="text-sm text-muted">min {fmt(100 * gate.min_coverage, 0)} %</span>
          </dd>
        </div>
      </dl>
      {gate.issues.length ? (
        <ul className="space-y-1 text-sm">
          {gate.issues.map((i) => (
            <li key={`${i.rule_id}-${i.field}`} className="flex gap-3">
              <span className="label-mono w-20 shrink-0 text-warning">{i.rule_id}</span>
              <span>{i.message}</span>
            </li>
          ))}
        </ul>
      ) : null}
      {blocked && gate.recommendation ? (
        <Callout tone="warning" title={gate.diagnostic_label ?? "Interpolation blocked"}>
          <p>{gate.recommendation}</p>
        </Callout>
      ) : null}
    </div>
  );
}

function weathering(iv: BoreholeOut["intervals"][number]): string {
  if (!iv.weathering_class) return "–";
  return iv.weathering_name ? `${iv.weathering_class} · ${iv.weathering_name}` : iv.weathering_class;
}

export function BoreholeLog({ bh }: { bh: BoreholeOut }) {
  return (
    <details className="rounded-sm border border-hair" data-testid="borehole-log">
      <summary className="flex cursor-pointer flex-wrap items-center gap-3 px-3 py-2 text-sm">
        <span className="font-semibold">{bh.name}</span>
        <DataClassBadge cls={bh.data_class === "mixed" ? "interpreted" : bh.data_class} />
        <span className="num text-muted">
          {bh.intervals.length} intervals · {metres(bh.total_depth_m, 1)} deep · {bh.crs}
          {bh.vertical_datum ? ` · ${bh.vertical_datum}` : ""}
        </span>
      </summary>
      <div className="overflow-x-auto border-t border-hair" tabIndex={0} role="region" aria-label={`Interval log of ${bh.name}`}>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr>
              <Th right>From (m bgl)</Th>
              <Th right>To (m bgl)</Th>
              <Th>Lithology</Th>
              <Th>Weathering</Th>
              <Th>Fracture</Th>
              <Th right>Water strike</Th>
              <Th>Source</Th>
              <Th right>Confidence</Th>
            </tr>
          </thead>
          <tbody>
            {bh.intervals.map((iv) => (
              <tr key={iv.seq}>
                <Td right>{fmt(iv.from_depth_m, 2)}</Td>
                <Td right>{fmt(iv.to_depth_m, 2)}</Td>
                <Td>
                  <span className="num">{iv.lithology_code}</span>
                  {iv.lithology_name ? <span className="text-muted"> · {iv.lithology_name}</span> : null}
                </Td>
                <Td>{weathering(iv)}</Td>
                <Td>{iv.fracture_observed === null ? "–" : iv.fracture_observed ? "observed" : "none seen"}</Td>
                <Td right>{iv.water_strike_depth_m === null ? "–" : metres(iv.water_strike_depth_m, 1)}</Td>
                <Td>
                  <SourceBadge type={iv.source_type} />
                  {iv.interpreter_id ? <span className="ml-2 text-xs text-muted">{iv.interpreter_id}</span> : null}
                </Td>
                <Td right>
                  <span title={iv.confidence_basis ?? undefined}>{NOT_FIELD.includes(iv.source_type) ? "n/a" : fmt(iv.confidence, 2)}</span>
                </Td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="px-3 py-2 text-xs text-muted">
          {bh.depth_reference}. Coordinates are stored as given ({bh.crs}); KUAN never reprojects silently.
          {bh.data_class === "software_test" ? " Software-test log sampled from the conceptual layering — not a field record; water strikes are test markers." : ""}
          {bh.data_class === "hypothetical"
            ? " Hypothetical log placed in the cited two-tier weathered/fractured gneiss profile — not a field record; water strikes are illustrative depths."
            : ""}
        </p>
      </div>
    </details>
  );
}

function share(a: VoiAction): string {
  return a.evsi_fraction_of_evpi === null ? "–" : `${fmt(100 * a.evsi_fraction_of_evpi, 0)} %`;
}

export function rankedActions(result: VoiResult): VoiAction[] {
  const ranked = result.actions.filter((a) => a.rank !== null).sort((a, b) => (a.rank ?? 0) - (b.rank ?? 0));
  return [...ranked, ...result.actions.filter((a) => a.rank === null)];
}

export function VoiTable({ result }: { result: VoiResult }) {
  const evpi = result.evpi_m3eq_per_week ?? 0;
  const rows = rankedActions(result);
  return (
    <div className="space-y-4" data-testid="voi-ranking">
      {result.recommendation ? (
        <Callout tone="info" title={result.recommendation.action_id ? "Recommended next measurement" : "No clear next measurement"}>
          <p>{result.recommendation.text}</p>
          <p className="mt-2">
            <StatusChip status="binding" label="pending hydrogeologist review" />
          </p>
        </Callout>
      ) : null}
      <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Ranked candidate measurements">
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr>
              <Th right>Rank</Th>
              <Th>Candidate measurement</Th>
              <Th right>EVSI (m³-eq/week)</Th>
              <Th right>Share of EVPI</Th>
              <Th right>Expected supply recovery</Th>
              <Th right>Credible scenarios</Th>
              <Th right>Signal ÷ σ</Th>
              <Th right>Cost</Th>
            </tr>
          </thead>
          <tbody>
            {rows.map((a) => (
              <tr key={a.action_id} data-action={a.action_id}>
                <Td right>{a.rank ?? "–"}</Td>
                <Td>
                  <details>
                    <summary className="cursor-pointer">
                      <span className="font-medium">{a.label}</span>
                      <span className="label-mono ml-2 text-muted">{a.origin}</span>
                    </summary>
                    <div className="mt-2 max-w-xl space-y-1 text-xs text-muted">
                      <p>{a.kind_label}. Addresses: {a.addresses || "–"}.</p>
                      {a.status === "assessed" ? (
                        <>
                          <p>{a.explanation}</p>
                          <p>{a.what_would_change}</p>
                          <p>
                            Risk after narrowing: expected exceedance {metres(a.expected_exceedance_after_m, 4)}; {fmt(100 * (a.exceedance_outcome_share ?? 0), 2)} % of simulated
                            outcomes (under the assumed prior) exceed a limit in the true scenario.
                          </p>
                        </>
                      ) : (
                        <p className="text-warning">{a.status.replace(/_/g, " ")}: {a.reason}</p>
                      )}
                    </div>
                  </details>
                </Td>
                <Td right>
                  {a.evsi_m3eq_per_week === null ? (
                    "–"
                  ) : (
                    <span className="inline-flex items-center gap-2">
                      <span aria-hidden className="inline-block h-1.5 w-16 rounded-full bg-surface-2">
                        <span className="block h-1.5 rounded-full bg-accent" style={{ width: `${Math.max(0, Math.min(100, evpi > 0 ? (100 * a.evsi_m3eq_per_week) / evpi : 0))}%` }} />
                      </span>
                      {fmt(a.evsi_m3eq_per_week, 2)} ± {fmt(a.evsi_standard_error_m3eq, 2)}
                    </span>
                  )}
                </Td>
                <Td right>{share(a)}</Td>
                <Td right>
                  {a.shortage_reduction_m3_per_week === null ? "–" : `${m3w(a.shortage_reduction_m3_per_week)} (+${fmt(a.fulfilment_gain_pct_points, 2)} pp)`}
                </Td>
                <Td right>{a.mean_credible_subset_size === null ? "–" : `${fmt(a.mean_credible_subset_size, 1)} of ${result.n_scenarios}`}</Td>
                <Td right>{a.signal_to_noise === null ? "–" : fmt(a.signal_to_noise, 1)}</Td>
                <Td right>{a.cost === null ? "not entered" : `${fmt(a.cost, 0)} ${a.cost_unit ?? ""}`}</Td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-muted">
        EVSI = expected reduction of decision loss (unmet demand + ρ × limit exceedance) per planning week if the measurement is made and the plan is re-solved
        over the scenarios it leaves credible. Perfect-information bound EVPI = {fmt(result.evpi_m3eq_per_week, 2)} m³-eq/week. Supply recovery is the expected
        fall in unmet usable demand. Monte Carlo: {result.method.n_noise} noise draws per scenario, seed {result.method.seed}; ± is one standard error.
      </p>
      <details className="text-xs text-muted">
        <summary className="cursor-pointer">Method, assumptions and limitations</summary>
        <div className="mt-2 space-y-2">
          <p>
            Rule: {result.method.decision_rule}. ρ = {fmt(result.method.rho_m3eq_per_m, 0)} m³-eq per metre (stakeholder parameter, illustrative); κ ={" "}
            {fmt(result.method.lr_keep, 2)}; prior: {result.method.prior_rationale}. Data class: {result.data_class}; provenance: {result.provenance}.
          </p>
          <ul className="list-disc pl-5">
            {[...result.assumptions, ...result.limitations].map((x) => (
              <li key={x}>{x}</li>
            ))}
          </ul>
        </div>
      </details>
    </div>
  );
}
