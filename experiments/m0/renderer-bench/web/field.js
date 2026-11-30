// Synthetic benchmark field (NOT a groundwater model). Deterministic, identical for both engines.
// Smooth logarithmic "cone-like" radial superposition from 5 points with depth layering, normalized to [0,1].
// Layout: x fastest, then y, then z (matches vtkImageData and THREE.Data3DTexture conventions).
export function makeField(nx, ny, nz) {
  const wells = [[0.30, 0.35, 1.0], [0.62, 0.30, 0.8], [0.45, 0.62, 0.9], [0.75, 0.70, 0.6], [0.22, 0.78, 0.7]];
  const norm = Math.log(1 + 0.25 / 0.02);
  const data = new Float32Array(nx * ny * nz);
  let max = 0, idx = 0;
  for (let k = 0; k < nz; k++) {
    const z = nz > 1 ? k / (nz - 1) : 0;
    const depth = Math.exp(-1.5 * z) * (1 + 0.2 * Math.sin(12 * z));
    for (let j = 0; j < ny; j++) {
      const y = ny > 1 ? j / (ny - 1) : 0;
      for (let i = 0; i < nx; i++, idx++) {
        const x = nx > 1 ? i / (nx - 1) : 0;
        let v = 0;
        for (let w = 0; w < 5; w++) {
          const dx = x - wells[w][0], dy = y - wells[w][1];
          const r = Math.sqrt(dx * dx + dy * dy);
          v += wells[w][2] * Math.log(1 + 0.25 / (r + 0.02)) / norm;
        }
        v = v * depth + 0.05 * Math.sin(9 * x) * Math.cos(7 * y);
        if (v < 0) v = 0;
        data[idx] = v;
        if (v > max) max = v;
      }
    }
  }
  for (let n = 0; n < data.length; n++) data[n] /= max;
  return data;
}

// 256-entry perceptual ramp (viridis-like, computed; no external asset).
export function colormapRGBA() {
  const stops = [[0.0, [68, 1, 84]], [0.25, [59, 82, 139]], [0.5, [33, 145, 140]], [0.75, [94, 201, 98]], [1.0, [253, 231, 37]]];
  const out = new Uint8Array(256 * 4);
  for (let n = 0; n < 256; n++) {
    const t = n / 255;
    let a = 0;
    while (a < stops.length - 2 && t > stops[a + 1][0]) a++;
    const [t0, c0] = stops[a], [t1, c1] = stops[a + 1];
    const f = (t - t0) / (t1 - t0);
    for (let c = 0; c < 3; c++) out[n * 4 + c] = Math.round(c0[c] + f * (c1[c] - c0[c]));
    out[n * 4 + 3] = 255;
  }
  return out;
}

export function stats(times) {
  const s = [...times].sort((a, b) => a - b);
  const mean = s.reduce((a, b) => a + b, 0) / s.length;
  const p95 = s[Math.min(s.length - 1, Math.floor(0.95 * (s.length - 1)))];
  return { meanFrameMs: +mean.toFixed(2), p95FrameMs: +p95.toFixed(2), minFrameMs: +s[0].toFixed(2), maxFrameMs: +s[s.length - 1].toFixed(2), frames: s.length };
}

export function heapMB() {
  return performance.memory ? +(performance.memory.usedJSHeapSize / 1048576).toFixed(1) : null;
}

export function params() {
  const q = new URLSearchParams(location.search);
  const [nx, ny, nz] = (q.get('dims') || '64x64x32').split('x').map(Number);
  const [w, h] = (q.get('size') || '960x540').split('x').map(Number);
  return { nx, ny, nz, w, h, mode: q.get('mode') || 'mip', frames: +(q.get('frames') || 10) };
}
