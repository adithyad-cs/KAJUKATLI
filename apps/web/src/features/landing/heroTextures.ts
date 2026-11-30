// Procedural textures for the landing hero (no downloaded assets: docs/LANDING_PAGE_AND_MOTION_SPEC.md §4).
// Generated once from seeded noise into DataTextures. Colours derive from the design tokens.
import * as THREE from "three";

import { hexToRgb, TOKENS } from "../../lib/colors";

function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Tileable value noise: a cells × cells lattice of random values, smoothly interpolated over size × size pixels. */
function valueNoise(size: number, cells: number, seed: number): Float32Array {
  const r = mulberry32(seed);
  const lattice = new Float32Array(cells * cells);
  for (let i = 0; i < lattice.length; i++) lattice[i] = r();
  const out = new Float32Array(size * size);
  const s = (v: number) => v * v * (3 - 2 * v);
  for (let y = 0; y < size; y++) {
    const fy = (y / size) * cells;
    const y0 = Math.floor(fy) % cells;
    const y1 = (y0 + 1) % cells;
    const ty = s(fy - Math.floor(fy));
    for (let x = 0; x < size; x++) {
      const fx = (x / size) * cells;
      const x0 = Math.floor(fx) % cells;
      const x1 = (x0 + 1) % cells;
      const tx = s(fx - Math.floor(fx));
      const a = lattice[y0 * cells + x0]! + (lattice[y0 * cells + x1]! - lattice[y0 * cells + x0]!) * tx;
      const b = lattice[y1 * cells + x0]! + (lattice[y1 * cells + x1]! - lattice[y1 * cells + x0]!) * tx;
      out[y * size + x] = a + (b - a) * ty;
    }
  }
  return out;
}

export function fbm(size: number, seed: number, octaves = 4, baseCells = 4): Float32Array {
  const out = new Float32Array(size * size);
  let amp = 1;
  let total = 0;
  for (let o = 0; o < octaves; o++) {
    const n = valueNoise(size, baseCells << o, seed + o * 101);
    for (let i = 0; i < out.length; i++) out[i] = out[i]! + n[i]! * amp;
    total += amp;
    amp *= 0.5;
  }
  for (let i = 0; i < out.length; i++) out[i] = out[i]! / total;
  return out;
}

function dataTexture(data: Uint8Array, size: number, srgb: boolean, repeat = true): THREE.DataTexture {
  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  tex.wrapS = tex.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.needsUpdate = true;
  return tex;
}

// Texture pixels are generated once per page load and reused by every hero mount (fresh GPU textures each time).
const cache = new Map<string, Uint8Array>();
function cached(key: string, make: () => Uint8Array): Uint8Array {
  let d = cache.get(key);
  if (!d) {
    d = make();
    cache.set(key, d);
  }
  return d;
}

/** Mottled rock grain, multiplied with each layer colour (values 0.8–1). */
export function grainTexture(size = 256, seed = 7): THREE.DataTexture {
  return dataTexture(cached(`grain${size}:${seed}`, () => grainPixels(size, seed)), size, true);
}

function grainPixels(size: number, seed: number): Uint8Array {
  const n = fbm(size, seed, 4, 4);
  const fine = valueNoise(size, 64, seed + 9);
  const d = new Uint8Array(size * size * 4);
  for (let i = 0; i < size * size; i++) {
    const v = Math.round(255 * (0.8 + 0.16 * n[i]! + 0.04 * fine[i]!));
    d.set([v, v, v, 255], i * 4);
  }
  return d;
}

/** Height noise used as a bump map on rock faces and terrain. */
export function bumpTexture(size = 256, seed = 11): THREE.DataTexture {
  return dataTexture(cached(`bump${size}:${seed}`, () => bumpPixels(size, seed)), size, false);
}

function bumpPixels(size: number, seed: number): Uint8Array {
  const n = fbm(size, seed, 5, 8);
  const d = new Uint8Array(size * size * 4);
  for (let i = 0; i < size * size; i++) {
    const v = Math.round(255 * n[i]!);
    d.set([v, v, v, 255], i * 4);
  }
  return d;
}

/** Tileable normal map for the water-table sheet; its offset is animated for a slow shimmer (illustrative). */
export function waterNormalTexture(size = 256, seed = 23): THREE.DataTexture {
  return dataTexture(cached(`water${size}:${seed}`, () => waterPixels(size, seed)), size, false);
}

function waterPixels(size: number, seed: number): Uint8Array {
  const h = fbm(size, seed, 4, 6);
  const d = new Uint8Array(size * size * 4);
  const at = (x: number, y: number) => h[((y + size) % size) * size + ((x + size) % size)]!;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const dx = (at(x + 1, y) - at(x - 1, y)) * 6;
      const dy = (at(x, y + 1) - at(x, y - 1)) * 6;
      const len = Math.hypot(dx, dy, 1);
      d.set([Math.round(((-dx / len) * 0.5 + 0.5) * 255), Math.round(((-dy / len) * 0.5 + 0.5) * 255), Math.round(((1 / len) * 0.5 + 0.5) * 255), 255], (y * size + x) * 4);
    }
  }
  return d;
}

const mix = (a: [number, number, number], b: [number, number, number], t: number): [number, number, number] => [
  a[0] + (b[0] - a[0]) * t,
  a[1] + (b[1] - a[1]) * t,
  a[2] + (b[2] - a[2]) * t,
];

/** Illustrative field-plot patchwork for the terrain top: muted greens and ochres from the design tokens. */
export function plotsTexture(size = 512, seed = 5): THREE.DataTexture {
  return dataTexture(cached(`plots${size}:${seed}`, () => plotsPixels(size, seed)), size, true, false);
}

function plotsPixels(size: number, seed: number): Uint8Array {
  const r = mulberry32(seed);
  const ink = hexToRgb(TOKENS.ink950);
  const palette = [
    mix(hexToRgb(TOKENS.fissure400), ink, 0.5),
    mix(hexToRgb(TOKENS.fissure400), ink, 0.62),
    mix(hexToRgb(TOKENS.saprolite400), ink, 0.55),
    mix(hexToRgb(TOKENS.saprolite400), ink, 0.66),
    mix(hexToRgb(TOKENS.basement400), ink, 0.58),
    mix(mix(hexToRgb(TOKENS.fissure400), hexToRgb(TOKENS.saprolite400), 0.5), ink, 0.56),
  ];
  const rects: [number, number, number, number][] = [];
  const split = (x0: number, y0: number, x1: number, y1: number, depth: number) => {
    const w = x1 - x0;
    const h = y1 - y0;
    if (depth === 0 || (w < 46 && h < 46)) {
      rects.push([x0, y0, x1, y1]);
      return;
    }
    const t = 0.32 + 0.36 * r();
    if (w >= h) {
      const xs = Math.round(x0 + w * t);
      split(x0, y0, xs, y1, depth - 1);
      split(xs, y0, x1, y1, depth - 1);
    } else {
      const ys = Math.round(y0 + h * t);
      split(x0, y0, x1, ys, depth - 1);
      split(x0, ys, x1, y1, depth - 1);
    }
  };
  split(0, 0, size, size, 9);
  const grain = fbm(size, seed + 3, 3, 16);
  const d = new Uint8Array(size * size * 4);
  for (const [x0, y0, x1, y1] of rects) {
    const base = palette[Math.floor(r() * palette.length)]!;
    const tone = 0.9 + 0.2 * r();
    const furrows = r() < 0.45;
    const horizontal = x1 - x0 > y1 - y0;
    for (let y = y0; y < y1; y++) {
      for (let x = x0; x < x1; x++) {
        const edge = x - x0 < 1 || y - y0 < 1 || x1 - x < 2 || y1 - y < 2;
        const furrow = furrows && ((horizontal ? y : x) % 5 === 0);
        const k = tone * (edge ? 0.62 : furrow ? 0.9 : 1) * (0.92 + 0.16 * grain[y * size + x]!);
        const i = (y * size + x) * 4;
        d[i] = Math.min(255, Math.round(base[0] * 255 * k));
        d[i + 1] = Math.min(255, Math.round(base[1] * 255 * k));
        d[i + 2] = Math.min(255, Math.round(base[2] * 255 * k));
        d[i + 3] = 255;
      }
    }
  }
  return d;
}
