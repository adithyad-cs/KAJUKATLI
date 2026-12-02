// Intro timeline of the landing hero (seconds from the first rendered frame). Pure functions; the scene samples them.
// A — arrival: the camera approaches the terrain out of darkness.
// B — reveal: the north-east quarter lifts away and the layers light up from the top down.
// C — living aquifer: the water table rises into place.
// D — borewells: the five benchmark wells drill in.
// Pumping: the robust plan's drawdown cones deepen and pumps start; then the composed hero holds with gentle motion.
export const TIMELINE = {
  arrival: [0, 3.6],
  cut: [2.0, 3.6],
  layers: [2.6, 4.6],
  water: [4.2, 5.6],
  wells: [5.2, 7.0],
  pumping: [6.8, 8.4],
} as const satisfies Record<string, readonly [number, number]>;

export const INTRO_END = 8.4;

export type HeroPhase = "arrival" | "reveal" | "living" | "wells" | "composed";

export const PHASE_ORDER: HeroPhase[] = ["arrival", "reveal", "living", "wells", "composed"];

export function phaseAt(t: number): HeroPhase {
  if (t >= INTRO_END) return "composed";
  if (t >= TIMELINE.wells[0]) return "wells";
  if (t >= TIMELINE.water[0]) return "living";
  if (t >= TIMELINE.cut[0]) return "reveal";
  return "arrival";
}

export function phaseReached(current: HeroPhase, wanted: HeroPhase): boolean {
  return PHASE_ORDER.indexOf(current) >= PHASE_ORDER.indexOf(wanted);
}

export const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
export const smoothstep = (v: number) => {
  const x = clamp01(v);
  return x * x * (3 - 2 * x);
};
export const easeInOutCubic = (v: number) => {
  const x = clamp01(v);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};
export const easeOutCubic = (v: number) => 1 - Math.pow(1 - clamp01(v), 3);
export const easeOutBack = (v: number) => {
  const x = clamp01(v);
  const c1 = 1.4;
  return 1 + (c1 + 1) * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
};

/** Smooth 0→1 progress of t through [start, end]. */
export function windowProgress(t: number, [start, end]: readonly [number, number]): number {
  return smoothstep((t - start) / (end - start));
}

/** Progress of item `index` of `count` within a window, each item taking `share` of the window. */
export function staggerProgress(t: number, [start, end]: readonly [number, number], index: number, count: number, share = 0.45): number {
  const span = end - start;
  const len = span * share;
  const step = count > 1 ? (span - len) / (count - 1) : 0;
  const s = start + index * step;
  return smoothstep((t - s) / len);
}
