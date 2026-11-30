import { describe, expect, it } from "vitest";

import { decodeField, onNode, sampleAt } from "./kfb";
import type { FieldManifest } from "./types";

function manifest(nx: number, ny: number, names: string[]): FieldManifest {
  return {
    kfb_version: "1.0",
    field_id: "fld_test",
    kind: "drawdown_surface",
    data_class: "synthetic",
    geometry: { type: "image", dimensions: [nx, ny, 1], origin: [-10, -20, 0], spacing: [10, 10, 1], crs: "KUAN-LOCAL-SYNTH" },
    arrays: names.map((name, k) => ({ name, dtype: "float32", units: "m", byte_offset: k * nx * ny * 4, byte_length: nx * ny * 4, range: [0, 1], sha256: "" })),
    display_array: names[0]!,
    binary_url: "/x",
    provenance: {},
  };
}

describe("KFB/1 decoding", () => {
  it("decodes little-endian float32 arrays in x-fastest order", () => {
    const nx = 3, ny = 2;
    const buf = new ArrayBuffer(nx * ny * 4 * 2);
    const view = new DataView(buf);
    for (let i = 0; i < nx * ny * 2; i++) view.setFloat32(i * 4, i / 10, true);
    const f = decodeField(manifest(nx, ny, ["drawdown_m", "baseline_m"]), buf);
    expect(Array.from(f.arrays.drawdown_m!).map((v) => +v.toFixed(3))).toEqual([0, 0.1, 0.2, 0.3, 0.4, 0.5]);
    expect(f.arrays.baseline_m![0]).toBeCloseTo(0.6, 6);
    // node (x = 10, y = -10) is ix = 2, iy = 1 → index 5
    expect(sampleAt(f, "drawdown_m", 10, -10)).toBeCloseTo(0.5, 6);
    expect(onNode(f, 10, -10)).toBe(true);
    expect(onNode(f, 12, -10)).toBe(false);
    expect(sampleAt(f, "drawdown_m", 500, 500)).toBeNull();
  });
  it("rejects truncated data instead of rendering it", () => {
    expect(() => decodeField(manifest(3, 2, ["drawdown_m"]), new ArrayBuffer(8))).toThrow(/truncated/);
  });
});
