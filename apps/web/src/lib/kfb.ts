// KFB/1 field bundle decoding (docs/3D_SIMULATION_SPECIFICATION.md §6) and receptor consistency sampling.
import { api, fetchBinary } from "./api";
import type { FieldManifest } from "./types";

export interface DecodedField {
  manifest: FieldManifest;
  arrays: Record<string, Float32Array>;
  nx: number;
  ny: number;
}

const cache = new Map<string, Promise<DecodedField>>();

export function decodeField(manifest: FieldManifest, buffer: ArrayBuffer): DecodedField {
  const [nx, ny] = manifest.geometry.dimensions;
  const arrays: Record<string, Float32Array> = {};
  for (const a of manifest.arrays) {
    if (a.dtype !== "float32") throw new Error(`Unsupported dtype ${a.dtype}`);
    if (a.byte_offset + a.byte_length > buffer.byteLength) throw new Error(`Field ${manifest.field_id} is truncated`);
    // Little-endian Float32 per the contract; copy to guarantee alignment.
    const view = new DataView(buffer, a.byte_offset, a.byte_length);
    const out = new Float32Array(a.byte_length / 4);
    for (let i = 0; i < out.length; i++) out[i] = view.getFloat32(i * 4, true);
    if (out.length !== nx * ny) throw new Error(`Array ${a.name} has ${out.length} values, expected ${nx * ny}`);
    arrays[a.name] = out;
  }
  return { manifest, arrays, nx, ny };
}

export function loadField(fieldId: string): Promise<DecodedField> {
  let p = cache.get(fieldId);
  if (!p) {
    p = api.field(fieldId).then(async (m) => decodeField(m, await fetchBinary(m.binary_url)));
    p.catch(() => cache.delete(fieldId));
    cache.set(fieldId, p);
  }
  return p;
}

/** Value at grid node nearest to (x, y); exact when the point lies on a node (receptors do by construction). */
export function sampleAt(field: DecodedField, name: string, x: number, y: number): number | null {
  const { origin, spacing } = field.manifest.geometry;
  const ix = Math.round((x - origin[0]) / spacing[0]);
  const iy = Math.round((y - origin[1]) / spacing[1]);
  if (ix < 0 || iy < 0 || ix >= field.nx || iy >= field.ny) return null;
  const arr = field.arrays[name];
  return arr ? (arr[iy * field.nx + ix] ?? null) : null;
}

export function onNode(field: DecodedField, x: number, y: number): boolean {
  const { origin, spacing } = field.manifest.geometry;
  const fx = (x - origin[0]) / spacing[0];
  const fy = (y - origin[1]) / spacing[1];
  return Math.abs(fx - Math.round(fx)) < 1e-9 && Math.abs(fy - Math.round(fy)) < 1e-9;
}
