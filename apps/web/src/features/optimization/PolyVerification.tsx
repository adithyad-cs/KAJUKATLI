// P-POLY result block: the resolved polyhedral uncertainty set and its independent worst-case checks.
import { StatusChip, Td, Th } from "../../components/ui";
import { metres } from "../../lib/format";
import type { PolyhedralSummary, ReceptorStatus } from "../../lib/types";

const SOURCE: Record<PolyhedralSummary["source"], string> = {
  ensemble_box_pairs: "Ensemble box + pairwise coupling caps (derived from the documented scenarios)",
  ensemble_box: "Ensemble box (coefficient-wise maximum)",
  explicit: "Explicit polyhedra supplied with the request",
};

export function vertexSummary(poly: PolyhedralSummary): { vertices: number; exceeding: number; verified: boolean } {
  const checks = Object.values(poly.vertex_check ?? {});
  return {
    vertices: checks.reduce((n, c) => n + (c.n_vertices ?? 0), 0),
    exceeding: checks.reduce((n, c) => n + (c.exceeding_vertices ?? 0), 0),
    verified: checks.length > 0 && checks.every((c) => c.status === "verified"),
  };
}

export function PolyVerification({ poly, receptors }: { poly: PolyhedralSummary; receptors: ReceptorStatus[] }) {
  const names = new Map(receptors.map((r) => [r.receptor_id, r.name]));
  const total = vertexSummary(poly);
  return (
    <div className="space-y-3" data-testid="poly-verification">
      <p className="text-sm">
        <span className="text-muted">Uncertainty set: </span>
        {SOURCE[poly.source]}.
      </p>
      <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Worst-case vertex verification">
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr>
              <Th>Receptor</Th>
              <Th right>Rows in U</Th>
              <Th right>Worst case over U (primal LP)</Th>
              <Th right>Limit</Th>
              <Th right>Vertices checked</Th>
              <Th right>Vertices above the limit</Th>
              <Th>Status</Th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(poly.worst_case_drawdown_m).map(([rid, worst]) => {
              const vc = poly.vertex_check?.[rid];
              return (
                <tr key={rid}>
                  <Td mono>{names.get(rid) ?? rid}</Td>
                  <Td right>{poly.n_rows[rid]}</Td>
                  <Td right>{metres(worst, 4)}</Td>
                  <Td right>{metres(vc?.limit_m, 2)}</Td>
                  <Td right>{vc?.n_vertices ?? "–"}</Td>
                  <Td right>{vc?.exceeding_vertices ?? "–"}</Td>
                  <Td>
                    <StatusChip status={vc?.status === "verified" ? "within" : vc?.status === "violated" ? "violated" : "unchecked"} label={vc?.status?.replace(/_/g, " ") ?? "not checked"} />
                  </Td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-muted">
        {total.verified ? `${total.exceeding} of ${total.vertices} vertices exceed a protected limit. ` : ""}
        {poly.method}. Every vertex of U is enumerated independently of the LP dual. In-sample: U is built from the documented ensemble, so this check
        says nothing about aquifer behaviour outside it.
      </p>
    </div>
  );
}
