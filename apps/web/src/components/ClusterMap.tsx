// Plan-view map of wells and receptors in the cluster frame (2D; also used beside the 3D workspace).
import type { ReceptorStatus, Receptor, Well } from "../lib/types";

export function ClusterMap({
  wells,
  receptors,
  status,
  height = 280,
  title = "Plan view of the synthetic cluster (local frame, metres)",
}: {
  wells: Well[];
  receptors: Receptor[];
  status?: ReceptorStatus[];
  height?: number;
  title?: string;
}) {
  const xs = [...wells.map((w) => w.x_m), ...receptors.map((r) => r.x_m)];
  const ys = [...wells.map((w) => w.y_m), ...receptors.map((r) => r.y_m)];
  const pad = 120;
  const minX = Math.min(...xs) - pad;
  const maxX = Math.max(...xs) + pad;
  const minY = Math.min(...ys) - pad;
  const maxY = Math.max(...ys) + pad;
  const w = maxX - minX;
  const h = maxY - minY;
  const sx = (x: number) => x - minX;
  const sy = (y: number) => maxY - y;
  const tone = (rid: string) => {
    const s = status?.find((r) => r.receptor_id === rid)?.status;
    return s === "violated" ? "var(--danger)" : s === "binding" ? "var(--warning)" : "var(--accent)";
  };
  return (
    <figure className="m-0">
      <svg viewBox={`0 0 ${w} ${h}`} style={{ height }} className="w-full" role="img" aria-label={title}>
        <rect x={0} y={0} width={w} height={h} fill="var(--surface-2)" />
        {[0, 200, 400, 600, 800].map((gx) =>
          gx > minX && gx < maxX ? <line key={`x${gx}`} x1={sx(gx)} x2={sx(gx)} y1={0} y2={h} stroke="var(--border)" strokeWidth={1} /> : null,
        )}
        {[-200, 0, 200, 400, 600].map((gy) =>
          gy > minY && gy < maxY ? <line key={`y${gy}`} y1={sy(gy)} y2={sy(gy)} x1={0} x2={w} stroke="var(--border)" strokeWidth={1} /> : null,
        )}
        {receptors.map((r) => (
          <g key={r.receptor_id} transform={`translate(${sx(r.x_m)} ${sy(r.y_m)})`}>
            <circle r={26} fill="none" stroke={tone(r.receptor_id)} strokeWidth={3} />
            <circle r={7} fill={tone(r.receptor_id)} />
            <text x={34} y={6} fontSize={28} fill="var(--text)" fontFamily="var(--font-mono)">
              {r.name}
            </text>
          </g>
        ))}
        {wells.map((wl) => (
          <g key={wl.well_id} transform={`translate(${sx(wl.x_m)} ${sy(wl.y_m)})`}>
            <rect x={-9} y={-9} width={18} height={18} fill="var(--text)" />
            <text x={16} y={-14} fontSize={28} fill="var(--text-secondary)" fontFamily="var(--font-mono)">
              {wl.name}
            </text>
          </g>
        ))}
        <g transform={`translate(${w - 230} ${h - 40})`}>
          <line x1={0} x2={200} y1={0} y2={0} stroke="var(--text-secondary)" strokeWidth={3} />
          <text x={0} y={-10} fontSize={24} fill="var(--text-secondary)" fontFamily="var(--font-mono)">
            200 m
          </text>
        </g>
      </svg>
      <figcaption className="mt-2 text-xs text-muted">
        Squares: participating wells · rings: protected receptors (colour plus status text in tables). {title}.
      </figcaption>
    </figure>
  );
}
