// Colour values for canvas/WebGL use. Mirrors src/styles/tokens.css (the only other place raw colours live).

export const TOKENS = {
  ink950: "#0B0E11",
  basalt900: "#12171C",
  basalt800: "#1A2128",
  slate700: "#2B353F",
  slate500: "#5D6B78",
  slate300: "#A7B3BD",
  mineral100: "#EDEAE2",
  mineral50: "#F6F4EF",
  aquifer700: "#1B6B63",
  aquifer500: "#2E9E93",
  aquifer400: "#45B8AC",
  aquifer300: "#7FD1C7",
  amber700: "#8A5A10",
  amber400: "#E8AE45",
  critical700: "#A3332D",
  critical500: "#E0564F",
  saprolite400: "#C9A27A",
  fissure400: "#7FA88C",
  basement400: "#9C8F7E",
  diverging_neutral: "#B9B5AC",
} as const;

export type RGB = [number, number, number];

export function hexToRgb(hex: string): RGB {
  const v = parseInt(hex.slice(1), 16);
  return [((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255];
}

// matplotlib "cividis" sampled at 17 points (extracted from matplotlib 3.10.8; CVD-friendly sequential map).
export const CIVIDIS: [number, number, number, number][] = [
  [0.0, 0.0, 0.1351, 0.3048], [0.0625, 0.0, 0.1788, 0.4148], [0.125, 0.1034, 0.2204, 0.4358],
  [0.1875, 0.1951, 0.2644, 0.4259], [0.25, 0.2637, 0.3078, 0.4228], [0.3125, 0.3242, 0.3513, 0.4263],
  [0.375, 0.3808, 0.3952, 0.4357], [0.4375, 0.4352, 0.4398, 0.4511], [0.5, 0.4887, 0.4853, 0.471],
  [0.5625, 0.5478, 0.5319, 0.4717], [0.625, 0.6091, 0.5798, 0.4636], [0.6875, 0.672, 0.6293, 0.448],
  [0.75, 0.7365, 0.6806, 0.424], [0.8125, 0.8027, 0.734, 0.3902], [0.875, 0.8707, 0.7896, 0.3433],
  [0.9375, 0.9411, 0.8475, 0.2758], [1.0, 0.9957, 0.9093, 0.2178],
];

// KUAN diverging map (DESIGN_SYSTEM §2): aquifer-500 ↔ neutral ↔ signal-amber-400. CVD validation pending (UX-T07).
export const DIVERGING: [number, number, number, number][] = [
  [0.0, ...hexToRgb(TOKENS.aquifer500)],
  [0.5, ...hexToRgb(TOKENS.diverging_neutral)],
  [1.0, ...hexToRgb(TOKENS.amber400)],
];

export function sample(map: [number, number, number, number][], t: number): RGB {
  const x = Math.min(1, Math.max(0, Number.isFinite(t) ? t : 0));
  for (let i = 1; i < map.length; i++) {
    const b = map[i]!;
    const a = map[i - 1]!;
    if (x <= b[0]) {
      const f = (x - a[0]) / (b[0] - a[0] || 1);
      return [a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2]), a[3] + f * (b[3] - a[3])];
    }
  }
  const last = map[map.length - 1]!;
  return [last[1], last[2], last[3]];
}

export function cssGradient(map: [number, number, number, number][]): string {
  const stops = map.map(([t, r, g, b]) => `rgb(${Math.round(r * 255)} ${Math.round(g * 255)} ${Math.round(b * 255)}) ${t * 100}%`);
  return `linear-gradient(90deg, ${stops.join(", ")})`;
}

export const LAYER_COLORS: Record<string, string> = {
  SOI: "#8C7A66",
  SAP: TOKENS.saprolite400,
  FIS: TOKENS.fissure400,
  BAS: TOKENS.basement400,
};
