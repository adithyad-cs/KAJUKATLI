// Observable Plot wrapper (ADR-009). Every chart answers a stated question and carries a data-table alternative.
import * as Plot from "@observablehq/plot";
import { useEffect, useRef } from "react";

export function PlotFigure({ options, caption, label }: { options: Plot.PlotOptions; caption: string; label: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const width = Math.max(320, el.clientWidth || 640);
    const chart = Plot.plot({
      width,
      style: { background: "transparent", color: "var(--text-secondary)", fontFamily: "var(--font-sans)", fontSize: "12px" },
      ...options,
    });
    chart.setAttribute("role", "img");
    chart.setAttribute("aria-label", label);
    el.replaceChildren(chart);
    return () => chart.remove();
  }, [options, label]);
  return (
    <figure className="m-0">
      <div ref={ref} className="w-full overflow-hidden" />
      <figcaption className="mt-2 text-xs text-muted">{caption}</figcaption>
    </figure>
  );
}
