// 2D plan view of a KFB/1 field: the WebGL2 fallback (AT-3D-23) and an always-available alternative to 3D.
import { useEffect, useRef } from "react";

import { CIVIDIS, DIVERGING, sample } from "../../lib/colors";
import type { DecodedField } from "../../lib/kfb";
import type { Receptor, ReceptorStatus, Well } from "../../lib/types";

export function Plan2D({
  field,
  diverging,
  wells,
  receptors,
}: {
  field: DecodedField;
  diverging: boolean;
  wells: Well[];
  receptors: (Receptor & Partial<ReceptorStatus>)[];
}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const { nx, ny } = field;
  const [ox, oy] = field.manifest.geometry.origin;
  const [sx, sy] = field.manifest.geometry.spacing;
  const name = field.manifest.display_array;
  const lo = field.manifest.legend?.display_range?.[0] ?? 0;
  const hi = field.manifest.legend?.display_range?.[1] ?? 1;

  useEffect(() => {
    const c = canvas.current;
    const ctx = c?.getContext("2d");
    const values = field.arrays[name];
    if (!c || !ctx || !values) return;
    c.width = nx;
    c.height = ny;
    const img = ctx.createImageData(nx, ny);
    const map = diverging ? DIVERGING : CIVIDIS;
    for (let j = 0; j < ny; j++)
      for (let i = 0; i < nx; i++) {
        const v = values[j * nx + i] ?? 0;
        const [r, g, b] = sample(map, (v - lo) / (hi - lo || 1));
        const k = ((ny - 1 - j) * nx + i) * 4; // flip: north up
        img.data[k] = r * 255;
        img.data[k + 1] = g * 255;
        img.data[k + 2] = b * 255;
        img.data[k + 3] = 255;
      }
    ctx.putImageData(img, 0, 0);
  }, [field, name, nx, ny, diverging, lo, hi]);

  const W = (nx - 1) * sx;
  const H = (ny - 1) * sy;
  const px = (x: number) => ((x - ox) / W) * 100;
  const py = (y: number) => (1 - (y - oy) / H) * 100;
  return (
    <div className="relative aspect-square w-full max-w-[720px]">
      <canvas ref={canvas} className="absolute inset-0 h-full w-full [image-rendering:pixelated]" aria-label={`${field.manifest.legend?.title ?? name}, plan view`} role="img" />
      <svg viewBox="0 0 100 100" className="absolute inset-0 h-full w-full" aria-hidden>
        {receptors.map((r) => (
          <g key={r.receptor_id}>
            <circle cx={px(r.x_m)} cy={py(r.y_m)} r={2.4} fill="none" stroke={r.status === "violated" ? "var(--danger)" : r.status === "binding" ? "var(--warning)" : "var(--accent)"} strokeWidth={0.6} />
            <text x={px(r.x_m) + 3} y={py(r.y_m) + 1} fontSize={3} fill="var(--text)">
              {r.name} {r.status ?? ""}
            </text>
          </g>
        ))}
        {wells.map((w) => (
          <g key={w.well_id}>
            <rect x={px(w.x_m) - 1} y={py(w.y_m) - 1} width={2} height={2} fill="var(--text)" />
            <text x={px(w.x_m) + 2} y={py(w.y_m) - 2} fontSize={3} fill="var(--text)">
              {w.name}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}
