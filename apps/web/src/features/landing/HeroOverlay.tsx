// DOM layer of the landing hero: labels anchored to the 3D scene, hover tooltip, selection panel, legend and controls.
// Everything a pointer can reveal is also reachable from the legend (keyboard and touch), so nothing depends on hover.
import { TOKENS } from "../../lib/colors";
import { HERO, hoverLine, infoFor, LAYERS, receptorId, wellId, type DataClass, type HeroObjectId } from "./heroData";
import { useHero, type LabelRegistry } from "./heroStore";
import { phaseReached } from "./heroTimeline";

const CLASS_LABEL: Record<DataClass, string> = { software_test: "Software test", conceptual: "Conceptual", modelled: "Modelled" };

export function ClassTag({ cls }: { cls: DataClass }) {
  return <span className="label-mono rounded-xs border border-hair px-1.5 py-0.5 text-[10px] text-muted">{CLASS_LABEL[cls]}</span>;
}

// Visible only when its intro step has been reached (data-show) and its anchor faces the camera (data-onscreen, set
// by the frame loop).
const LABEL_BASE = "absolute left-0 top-0 opacity-0 transition-opacity duration-500 [&[data-show='1'][data-onscreen='1']]:opacity-100";

export function HeroLabels({ registry, desktop }: { registry: LabelRegistry; desktop: boolean }) {
  const phase = useHero((s) => s.phase);
  const selected = useHero((s) => s.selected);
  const hover = useHero((s) => s.hover?.id ?? null);
  const highlight = useHero((s) => s.highlight);
  const active = (id: HeroObjectId) => selected === id || hover === id || highlight === id;
  const ref = (key: string) => (el: HTMLDivElement | null) => registry.register(key, el);
  const layer = [
    ["layer:soil", "Soil", "soil"],
    ["layer:saprolite", "Weathered zone · saprolite", "saprolite"],
    ["layer:fissured", "Fissured layer", "fissured"],
    ["layer:basement", "Less-weathered basement", "basement"],
  ] as const;
  const pill = (on: boolean) =>
    `label-mono whitespace-nowrap rounded-xs px-1.5 py-0.5 text-[10px] ${on ? "bg-accent text-[color:var(--on-accent)]" : "bg-[rgb(11_14_17_/_0.72)] text-main"}`;
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden="true">
      {desktop
        ? layer.map(([key, text, id], i) => (
            <div key={key} ref={ref(key)} className={LABEL_BASE} data-show={phaseReached(phase, "reveal") && !selected ? "1" : "0"} style={{ transitionDelay: `${i * 140}ms` }}>
              <div className="flex -translate-x-[calc(100%-3px)] -translate-y-1/2 items-center gap-1.5">
                <span className={pill(active(id))}>{text}</span>
                <span className="h-px w-4 bg-[var(--text-secondary)]" />
                <span className="size-1.5 rounded-full bg-[var(--text)]" />
              </div>
            </div>
          ))
        : null}
      <div ref={ref("layer:water")} className={LABEL_BASE} data-show={desktop && phaseReached(phase, "living") ? "1" : "0"}>
        <div className="-translate-x-1/2 -translate-y-[140%]">
          <span className={pill(active("aquifer"))}>Water table · modelled</span>
        </div>
      </div>
      {HERO.wells.map((w) => (
        <div key={w.well_id} ref={ref(wellId(w))} className={LABEL_BASE} data-show={phaseReached(phase, "wells") ? "1" : "0"}>
          <div className="-translate-x-1/2 -translate-y-full">
            <span className={pill(active(wellId(w)))}>{w.name}</span>
          </div>
        </div>
      ))}
      {HERO.receptors.map((r) => (
        <div key={r.receptor_id} ref={ref(receptorId(r))} className={LABEL_BASE} data-show={phaseReached(phase, "wells") ? "1" : "0"}>
          <div className="-translate-x-1/2 -translate-y-full">
            <span className={pill(active(receptorId(r)))}>◎ {r.name}</span>
          </div>
        </div>
      ))}
    </div>
  );
}

export function HeroTooltip() {
  const hover = useHero((s) => s.hover);
  const selected = useHero((s) => s.selected);
  if (!hover || hover.id === selected) return null; // the details panel already shows it
  const line = hoverLine(hover.id, hover.at);
  if (!line) return null;
  const w = typeof window !== "undefined" ? window.innerWidth : 1440;
  const left = hover.clientX > w - 300 ? hover.clientX - 16 : hover.clientX + 18;
  return (
    <div
      role="tooltip"
      className="pointer-events-none fixed z-30 max-w-[17rem] rounded-sm border border-hair bg-surface-1 px-3 py-2 shadow-[var(--shadow-float)]"
      style={{ left, top: hover.clientY + 18, transform: hover.clientX > w - 300 ? "translateX(-100%)" : undefined }}
    >
      <div className="flex items-center justify-between gap-3">
        <span className="text-sm font-semibold">{line.title}</span>
        <ClassTag cls={line.dataClass} />
      </div>
      <p className="num mt-1 text-xs text-muted">{line.line}</p>
      <p className="mt-1 text-[10px] text-muted">Click for details</p>
    </div>
  );
}

export function HeroInfoPanel({ className = "" }: { className?: string }) {
  const selected = useHero((s) => s.selected);
  const at = useHero((s) => s.selectedAt);
  const select = useHero((s) => s.select);
  const info = selected ? infoFor(selected, at ?? undefined) : null;
  return (
    <section aria-live="polite" aria-label="Details of the selected layer, well or receptor" className={`flex flex-col ${className} ${info ? "" : "pointer-events-none"}`}>
      {info ? (
        <div className="pointer-events-auto min-h-0 overflow-auto rounded-md border border-hair bg-surface-1 p-4 shadow-[var(--shadow-float)] md:overflow-visible">
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <span className="label-mono text-[10px] text-muted">{info.kicker}</span>
                <ClassTag cls={info.dataClass} />
              </div>
              <h2 className="mt-1 text-lg font-semibold leading-tight">{info.title}</h2>
            </div>
            <button
              type="button"
              onClick={() => select(null)}
              className="-mr-1 -mt-1 grid size-8 shrink-0 place-items-center rounded-sm text-muted hover:text-main focus-visible:outline-2 focus-visible:outline-[var(--focus)]"
              aria-label="Close details (Escape)"
            >
              ✕
            </button>
          </div>
          <p className="mt-2 text-sm text-muted">{info.summary}</p>
          {info.facts.length ? (
            <dl className="mt-3 grid grid-cols-[minmax(0,9.5rem)_1fr] gap-x-3 gap-y-1.5 text-xs">
              {info.facts.map(([k, v]) => (
                <div key={k} className="contents">
                  <dt className="text-muted">{k}</dt>
                  <dd className="num break-words text-main">{v}</dd>
                </div>
              ))}
            </dl>
          ) : null}
          {info.note ? <p className="mt-3 border-t border-hair pt-2 text-[11px] text-muted">{info.note}</p> : null}
        </div>
      ) : null}
    </section>
  );
}

const SWATCH: Record<string, string> = {
  ground: "#4F5A43",
  soil: "#5A4A3A",
  saprolite: TOKENS.saprolite400,
  fissured: TOKENS.fissure400,
  basement: TOKENS.basement400,
  aquifer: TOKENS.aquifer400,
};

export function HeroLegend({ className = "" }: { className?: string }) {
  const selected = useHero((s) => s.selected);
  const select = useHero((s) => s.select);
  const setHighlight = useHero((s) => s.setHighlight);
  const chip = (id: HeroObjectId, label: string, swatch?: string) => (
    <button
      key={id}
      type="button"
      aria-pressed={selected === id}
      onMouseEnter={() => setHighlight(id)}
      onMouseLeave={() => setHighlight(null)}
      onFocus={() => setHighlight(id)}
      onBlur={() => setHighlight(null)}
      onClick={() => select(selected === id ? null : id)}
      className={`label-mono inline-flex h-7 shrink-0 items-center gap-1.5 rounded-xs border px-2 text-[10px] transition-colors focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[var(--focus)] ${
        selected === id ? "border-[var(--accent)] bg-accent text-[color:var(--on-accent)]" : "border-hair bg-[rgb(11_14_17_/_0.6)] text-main hover:border-[var(--accent)]"
      }`}
    >
      {swatch ? <span className="size-2.5 rounded-[1px]" style={{ background: swatch }} aria-hidden="true" /> : null}
      {label}
    </button>
  );
  return (
    <nav aria-label="Inspect the cutaway" className={`pointer-events-auto ${className}`}>
      <div className="flex items-center gap-1.5 md:flex-wrap">
        <span className="label-mono mr-1 text-[10px] text-muted">Layers</span>
        {LAYERS.map((l) => chip(l.id, l.short, SWATCH[l.id]))}
        {chip("aquifer", "Water table", SWATCH.aquifer)}
      </div>
      <div className="mt-1.5 flex items-center gap-1.5 md:flex-wrap">
        <span className="label-mono mr-1 text-[10px] text-muted">Wells</span>
        {HERO.wells.map((w) => chip(wellId(w), w.name))}
        <span className="label-mono ml-2 mr-1 text-[10px] text-muted">Receptors</span>
        {HERO.receptors.map((r) => chip(receptorId(r), r.name))}
      </div>
    </nav>
  );
}

export function HeroControls({ className = "" }: { className?: string }) {
  const paused = useHero((s) => s.paused);
  const setPaused = useHero((s) => s.setPaused);
  const send = useHero((s) => s.send);
  const btn =
    "grid h-8 min-w-8 place-items-center rounded-xs border border-hair bg-[rgb(11_14_17_/_0.6)] px-2 text-xs text-main hover:border-[var(--accent)] focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[var(--focus)]";
  return (
    <div role="group" aria-label="Scene controls" className={`pointer-events-auto flex items-center gap-1.5 ${className}`}>
      <button type="button" className={btn} onClick={() => send("zoomIn")} aria-label="Zoom in" title="Zoom in (+ or scroll up)">
        +
      </button>
      <button type="button" className={btn} onClick={() => send("zoomOut")} aria-label="Zoom out" title="Zoom out (−)">
        −
      </button>
      <button type="button" className={btn} onClick={() => send("reset")} aria-label="Reset view" title="Reset view (R)">
        ↺
      </button>
      <button type="button" className={`${btn} label-mono text-[10px]`} onClick={() => setPaused(!paused)} aria-pressed={paused}>
        {paused ? "▶ Play motion" : "❚❚ Pause motion"}
      </button>
    </div>
  );
}
