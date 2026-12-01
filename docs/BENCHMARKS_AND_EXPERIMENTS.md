# 24 — Benchmarks and Experiments

| Field | Value |
|---|---|
| Document | `docs/BENCHMARKS_AND_EXPERIMENTS.md` (24 of 34) |
| Status | **Executed**: renderer software benchmarks (B-3D-SW), synthetic optimization [CALC-01], synthetic VOI [CALC-02], M1 and landing measurements (§7–§8), B-VOI-01 (§9). **Planned**: everything else listed in §4 |
| Last updated | 2026-12-01 |
| Owner (role) | QA/research lead with each workstream owner |

## 1. Integrity rules

1. Numbers in this document come from executed runs. The raw JSON was converted to tables by script, not transcribed by hand.
2. Anything not executed is marked **planned** or **untested**, with no estimates presented as results.
3. Benchmarks were run **outside the repository** in an isolated scratchpad, as authorised by the user. The experiment code is not production code and was not committed. If the team wants the scripts preserved, they can be copied into an `experiments/` folder after explicit approval (scratchpad storage is ephemeral).

## 2. Executed: renderer benchmarks on CPU software rendering (B-3D-SW)

### 2.1 Environment

| Item | Value |
|---|---|
| Machine | Cloud container; Intel Xeon @ 2.30 GHz; 4 vCPU; 16 GB RAM; **no GPU** |
| OS | Linux 6.18.44 |
| Browser | HeadlessChrome 158.0.8127.36 via Playwright 1.63.0; Node 22.23.5 |
| WebGL | WebGL2 via **ANGLE + SwiftShader (Vulkan 1.3.0 Subzero), software rendering**; `MAX_3D_TEXTURE_SIZE` 2048; `OES_texture_float_linear` and `EXT_color_buffer_float` available |
| WebGPU | Not available |
| Libraries | three.js r187 (`three@0.187.0` npm tarball); VTK.js 38.1.0 (`vtk.js@38.1.0` UMD build, the same release as `@kitware/vtk.js@38.1.0`) |
| Canvas | 960 × 540, device pixel ratio 1 |

### 2.2 Dataset and procedure

* **Field**: a deterministic synthetic scalar field. It is a smooth logarithmic radial superposition from five points with depth modulation, normalised to [0, 1], and is **not a groundwater model**. Layout is x-fastest, then y, then z (matching `vtkImageData` and `THREE.Data3DTexture`).
* **Grids**: 64×64×32 (131,072 voxels), 128×128×48 (786,432), 192×192×64 (2,359,296), 256×256×96 (6,291,456); stress 384×384×128 (18,874,368).
* **Sampling parity**: both engines work in index space with one sample per voxel (three.js `VolumeRenderShader1` relative step 1.0; vtk.js `sampleDistance = 1.0`, auto-adjust off).
* **Timing**: after building the scene and rendering a first frame, the camera orbits 6° per frame. Each frame is `render()` followed by a 1-pixel `readPixels` to force completion. There are 2 warm-up frames, then 10 (small grids), 8 (192³-class) or 6 (256³-class) timed frames; 4 for the stress grid.
* **Modes**: three.js `mip` (VolumeRenderShader1 style 0), `iso` (style 1: raymarched shaded isosurface, not a mesh), `slices` (three textured planes sampling the 3D texture with a custom shader). vtk.js `mip` (MIP blend), `composite` (colour + opacity transfer functions), `clip` (MIP + one clipping plane), `slices` (three `vtkImageSlice` with `vtkImageMapper`), `marching` (CPU `vtkImageMarchingCubes` at 0.3, then mesh render).
* **Picking**: 50 vertical well cylinders (three.js `InstancedMesh` + `Raycaster`; vtk.js appended `CylinderSource` polydata + `CellPicker`), 200 random screen picks.
* **Context switch**: render a three.js scene, dispose it (`dispose()` + `forceContextLoss()`), then initialise vtk.js and render a 128×128×48 volume in the same page.
* **Heap**: `performance.memory.usedJSHeapSize` (Chromium, precise-memory flag). GPU memory is **not measurable** from WebGL; the estimated texture size is reported instead.

### 2.3 Results — full matrix and repeats (generated table)

| Run | Engine | Mode | Grid (voxels) | Data gen ms | Upload+first frame ms | Mean frame ms | p95 ms | JS heap MB | Extra |
|---|---|---|---|---|---|---|---|---|---|
| matrix | three | mip | 64×64×32 (131,072) | 22.4 | 77.8 | 16.11 | 17.8 | 5.8 |  |
| matrix | three | iso | 64×64×32 (131,072) | 19.4 | 103.4 | 48.19 | 50.1 | 5.6 |  |
| matrix | three | slices | 64×64×32 (131,072) | 19.9 | 32 | 1.74 | 2 | 5.8 |  |
| matrix | three | mip | 128×128×48 (786,432) | 86.4 | 76.4 | 21.42 | 23.5 | 8.3 |  |
| matrix | three | iso | 128×128×48 (786,432) | 87.2 | 127.3 | 73.47 | 77.8 | 8.2 |  |
| matrix | three | slices | 128×128×48 (786,432) | 110.3 | 36.1 | 1.97 | 2.2 | 8.7 |  |
| matrix | three | mip | 192×192×64 (2,359,296) | 298.5 | 118.9 | 46.79 | 49.9 | 14.5 |  |
| matrix | three | iso | 192×192×64 (2,359,296) | 327.2 | 182.5 | 90.51 | 94.9 | 14.9 |  |
| matrix | three | slices | 192×192×64 (2,359,296) | 285.5 | 40.9 | 1.7 | 1.9 | 14.3 |  |
| matrix | three | mip | 256×256×96 (6,291,456) | 824.6 | 169.5 | 73.47 | 76.2 | 29.9 |  |
| matrix | three | iso | 256×256×96 (6,291,456) | 901.8 | 265.9 | 160.55 | 167.4 | 29.9 |  |
| matrix | three | slices | 256×256×96 (6,291,456) | 738 | 83.9 | 2.8 | 3.3 | 29.3 |  |
| matrix | vtk.js | mip | 64×64×32 (131,072) | 28.3 | 136.2 | 23.98 | 24.6 | 10.3 |  |
| matrix | vtk.js | composite | 64×64×32 (131,072) | 20.1 | 129.8 | 49.71 | 51.6 | 11.1 |  |
| matrix | vtk.js | clip | 64×64×32 (131,072) | 20.3 | 125.3 | 23.53 | 25.1 | 11.1 |  |
| matrix | vtk.js | slices | 64×64×32 (131,072) | 28.7 | 67.8 | 6.56 | 7.1 | 10.4 |  |
| matrix | vtk.js | marching | 64×64×32 (131,072) | 30.2 | 111.4 | 21.84 | 23.4 | 13.1 | MC extract 38.7 ms, 14548 tris |
| matrix | vtk.js | mip | 128×128×48 (786,432) | 111.9 | 137.9 | 38 | 41.4 | 12.6 |  |
| matrix | vtk.js | composite | 128×128×48 (786,432) | 116.9 | 166.2 | 69.05 | 74 | 13.7 |  |
| matrix | vtk.js | clip | 128×128×48 (786,432) | 108.2 | 122.5 | 25.53 | 27.8 | 12.4 |  |
| matrix | vtk.js | slices | 128×128×48 (786,432) | 113.3 | 64.8 | 5.69 | 6.5 | 12.6 |  |
| matrix | vtk.js | marching | 128×128×48 (786,432) | 119.8 | 233.6 | 54.02 | 56.4 | 28.4 | MC extract 113 ms, 53581 tris |
| matrix | vtk.js | mip | 192×192×64 (2,359,296) | 259.1 | 158.5 | 49.53 | 53.3 | 19.1 |  |
| matrix | vtk.js | composite | 192×192×64 (2,359,296) | 297.8 | 217.2 | 104.91 | 111.9 | 18.4 |  |
| matrix | vtk.js | clip | 192×192×64 (2,359,296) | 338.5 | 153.6 | 40.06 | 43.7 | 18.4 |  |
| matrix | vtk.js | slices | 192×192×64 (2,359,296) | 264 | 64.5 | 6.78 | 7.1 | 18.9 |  |
| matrix | vtk.js | marching | 192×192×64 (2,359,296) | 296.2 | 448.1 | 85.48 | 88.1 | 48 | MC extract 257.9 ms, 117429 tris |
| matrix | vtk.js | mip | 256×256×96 (6,291,456) | 1094.2 | 194.2 | 75.37 | 85 | 33.5 |  |
| matrix | vtk.js | composite | 256×256×96 (6,291,456) | 874.1 | 341.2 | 138.87 | 145.3 | 33.1 |  |
| matrix | vtk.js | clip | 256×256×96 (6,291,456) | 669.2 | 190 | 47.07 | 49.8 | 33.4 |  |
| matrix | vtk.js | slices | 256×256×96 (6,291,456) | 765.1 | 81.2 | 6.42 | 6.8 | 33.4 |  |
| matrix | vtk.js | marching | 256×256×96 (6,291,456) | 717.2 | 672.3 | 171.18 | 176.3 | 49.9 | MC extract 408 ms, 218277 tris |
| repeat | three | mip | 128×128×48 (786,432) | 92.1 | 87.8 | 25.83 | 27.3 | 8.5 |  |
| repeat | three | mip | 128×128×48 (786,432) | 109.3 | 105.9 | 26.46 | 30.6 | 8.9 |  |
| repeat | three | mip | 128×128×48 (786,432) | 99 | 103.7 | 28.05 | 32.2 | 8.2 |  |
| repeat | vtk.js | mip | 128×128×48 (786,432) | 142.6 | 150.7 | 38.36 | 39.6 | 12.7 |  |
| repeat | vtk.js | mip | 128×128×48 (786,432) | 130.6 | 138 | 40.77 | 42.6 | 12 |  |
| repeat | vtk.js | mip | 128×128×48 (786,432) | 121.8 | 143.5 | 38.09 | 41.6 | 12.3 |  |
| repeat | three | mip | 256×256×96 (6,291,456) | 899.6 | 207.6 | 84.45 | 85 | 29.2 |  |
| repeat | three | mip | 256×256×96 (6,291,456) | 843 | 218.7 | 82.67 | 87.2 | 29.8 |  |
| repeat | vtk.js | mip | 256×256×96 (6,291,456) | 750.7 | 232.4 | 85.97 | 92.2 | 33.2 |  |
| repeat | vtk.js | mip | 256×256×96 (6,291,456) | 793.3 | 239.9 | 84.55 | 95.3 | 33.2 |  |
| repeat | three | pick | 64×64×32 (131,072) | 22.1 | 67.2 | 4.8 | 5.1 | 6 | pick mean 0.09 ms / p95 0.3 ms (200 picks) |
| repeat | vtk.js | pick | 64×64×32 (131,072) | 24.8 | 526.3 | 20.6 | 21.1 | 13.9 | pick mean 2.05 ms / p95 5.9 ms (200 picks) |
| repeat | three→vtk.js | context switch | 128×128×48 | – | – | – | – | 14.8 → 13.3 → 20.1 | steps(ms): three-rendered=51.7, three-disposed=231, vtk-rendered-after-switch=183.4; contextLost=True; canvases=1; errors=0 |
| repeat | three | mip | 384×384×128 (18,874,368) | 2146.1 | 394 | 148.13 | 150.5 | 77.6 |  |
| repeat | vtk.js | mip | 384×384×128 (18,874,368) | 2191.3 | 412.7 | 160.58 | 160.4 | 81.2 |  |

### 2.4 Results — smoke runs (generated table)

| Run | Engine | Mode | Grid (voxels) | Data gen ms | Upload+first frame ms | Mean frame ms | p95 ms | JS heap MB | Extra |
|---|---|---|---|---|---|---|---|---|---|
| smoke | vtk.js | mip | 64×64×32 (131,072) | 20.1 | 103.3 | 20.68 | 21.3 | 9.6 |  |
| smoke | vtk.js | slices | 64×64×32 (131,072) | 18.4 | 51.1 | 5.68 | 5.9 | 10.6 |  |
| smoke | vtk.js | marching | 64×64×32 (131,072) | 18.5 | 96.4 | 17.64 | 17.9 | 13.6 | MC extract 36.3 ms, 14548 tris |
| smoke | vtk.js | clip | 64×64×32 (131,072) | 28.4 | 96.8 | 16.92 | 17.9 | 11 |  |
| smoke | vtk.js | pick | 64×64×32 (131,072) | 19.3 | 347 | 17.72 | 18.3 | 19.1 | pick mean 1.3 ms / p95 3.9 ms (200 picks) |
| smoke | three | slices | 64×64×32 (131,072) | 19.4 | 41.2 | 2.26 | 2.5 | 5.6 |  |
| smoke | three | iso | 64×64×32 (131,072) | 25.1 | 103.6 | 41.46 | 44.6 | 6.2 |  |
| smoke | three | pick | 64×64×32 (131,072) | 23.3 | 52.6 | 3.8 | 3.8 | 6.2 | pick mean 0.07 ms / p95 0.2 ms (200 picks) |

An earlier first smoke run (three.js MIP 64³-class: 21.82 ms mean) is superseded by these runs. Its vtk.js counterpart failed until a render-window interactor was attached (vtk.js volume rendering expects one), which is noted as an integration requirement.

Library payload (registry tarballs, before tree-shaking): `three.module.js` 658,900 B (129,337 B gzip -9) + `three.core.js` 1,474,799 B (289,875 B gzip); vtk.js UMD 2,536,995 B (670,592 B gzip). Unpacked package sizes from the registry: `@kitware/vtk.js` 14.96 MB, `three` 21.03 MB, `@react-three/fiber` 2.40 MB, `motion` 1.02 MB, `@observablehq/plot` 1.74 MB, `plotly.js-dist-min` 6.18 MB.

### 2.5 Interpretation and caveats

* **Relative, not absolute.** Software rasterisation makes fill-rate the bottleneck. Real laptop GPUs will be several times faster, by an unknown factor until measured (B-3D-01).
* **Variance** between runs is about ±15% (three.js MIP at 128×128×48: 21.4–28.1 ms across 4 runs).
* **p95 caveat**: p95 is the sorted value at index ⌊0.95·(n−1)⌋. With n ≤ 6 frames it is effectively the second-largest frame and can sit below the mean (last row).
* **Mode parity**: three.js `iso` is a raymarched shaded isosurface, comparable to vtk.js `composite` only in cost class, not in output. vtk.js `marching` produces a reusable mesh. Picking scenes differ in construction (instanced vs appended polydata).
* **Visual check**: renders were inspected in a composite image (both MIPs, the vtk.js clipped volume, the marching-cubes mesh, the three.js isosurface and the vtk.js slices). The vtk.js slices displayed a uniform colour because the image-slice transfer function was not tuned in the benchmark. This does not affect timing, but the implementation must configure image-property colour mapping explicitly.
* **Conclusion used for ADR-004**: comparable raymarching cost, decisive advantage to vtk.js in native scientific features, clean context switching. Selection remains provisional until B-3D-01…06 pass on real hardware.

### 2.6 Reproduction

Scripts (scratchpad, not repository): a synthetic field generator, two benchmark pages, a context-switch page and a Playwright driver serving local files through request interception. Command pattern: `node run_bench.js <scratch> <out.json> engine:mode:dims:frames …`. Raw outputs: `matrix.json`, `repeat.json`, `smoke.json`; renders in `bench/out/*.png`. Re-running in another container will give different absolute numbers.

## 3. Planned: real-hardware renderer protocol (B-3D-01…07)

| ID | Device class (minimum) | Test | Pass threshold |
|---|---|---|---|
| B-3D-01 | Laptop, integrated GPU (Intel Iris Xe class or equivalent), Chrome stable, 1920×1080 | Balanced profile: terrain + wells + receptors + drawdown surface + 3 slices (128×128×48) orbit | p95 frame time ≤ 33 ms (≥ 30 fps) |
| B-3D-02 | Same | High profile: composite volume 192×192×48 | p95 ≤ 50 ms (≥ 20 fps) |
| B-3D-03 | Same | Picking latency and selection feedback | ≤ 100 ms end to end |
| B-3D-04 | Same | Workspace first meaningful render after route change, 20 Mbps throttled | ≤ 2.5 s |
| B-3D-05 | Mid-range Android phone, Chrome | View-and-inspect mode, Low-power profile | p95 ≤ 50 ms; no crashes in 5 min |
| B-3D-06 | Safari (macOS, if available) | Functional parity of WebGL2 features (float textures, linear filtering) | All AT-3D functional tests pass |
| B-3D-07 | Build | Tree-shaken ESM bundle with Geometry + Volume profiles, gzip | Workspace route chunk ≤ 900 KB gzip; landing route ≤ 600 KB gzip (initial) |

Recording template per run: device model, OS, browser version, GPU string (`WEBGL_debug_renderer_info`), profile, scene manifest hash, frame-time series (CSV), heap snapshots, screenshots, observer notes.

## 4. Planned: other experiments

| ID | Question | Method | Metric / threshold | Status |
|---|---|---|---|---|
| B-OPT-01 | Solver scaling | Random feasible instances: \|I\| ∈ {5, 20, 50}, \|J\| ∈ {2, 10, 30}, \|Ω\| ∈ {18, 100, 500} | Solve time p95 ≤ 2 s on `1c-2g`; status always definitive | Planned |
| B-OPT-02 | Backend agreement | Same instances through SciPy-HiGHS and highspy | Objective relative difference ≤ 1e-7 | Planned |
| B-OPT-03 | Golden regression | Re-run [CALC-01] inside `kuan_engine` | Matches §5 within ±0.1 m³/week | Planned |
| B-MF-01 | MODFLOW 6.8.2 runtime | 3-layer template, 60×60–100×100 cells, 12 weekly periods; unit-pulse runs per well | Wall time per run and per ensemble on Render worker plan; peak RAM | Planned |
| B-MF-02 | Superposition error | Full-plan run vs summed unit responses | Max relative error at receptors (threshold A-H07) | Planned |
| B-SP-01 | Spatial simulation cost | GSTools CondSRF 128² surfaces × 100 realizations; 3D 128²×32 × 50 | Wall time, memory | Planned |
| B-SP-02 | Synthetic-truth recovery | [SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md) §9 | Variogram range error, coverage at hold-out boreholes | Planned |
| B-VOI-01 | EVSI convergence | [CALC-02] with N_noise ∈ {50, 200, 1000} | EVSI standard error; rank stability | **Executed** 2026-12-01 (§9) |
| B-API-01 | API latency on Render | `0.5c-512mb` vs `1c-2g`; health, list, optimize-small, field download | p95 latency; cold-start time after deploy | Planned |
| B-DEP-01 | Static-site rewrite proxy spike | `/api/*` rewrite to the API: POST JSON, `Set-Cookie`, large binary, timeouts | Pass or fail per behaviour ([RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §7) | Planned (needs deployment authorisation) |
| B-LP-01 | Landing performance | Lighthouse-style lab metrics + frame timing on the B-3D-01 laptop and phone | LCP ≤ 2.5 s, CLS ≤ 0.1, hero p95 ≤ 33 ms laptop / Low-power poster on phone | Planned |

## 5. Executed: synthetic numerical experiments

### 5.1 [CALC-01] Robust allocation on a five-well synthetic cluster

* **Purpose**: demonstrate deterministic versus robust behaviour, price of robustness, budget caution and fairness cost.
* **Method**: Theis-based response generator (equivalent continuous rate, t = 7 d) over an 18-scenario ensemble. LPs solved by exact vectorised vertex enumeration (5 decision variables), checked by feasibility evaluation across all scenarios. The $E_1$ implementation was checked against tabulated values (tolerance 1e-8).
* **Inputs and full results**: [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §13.
* **Headline**: the deterministic plan meets 100% of demand but violates protected limits in 9 of 18 scenarios. The scenario-robust plan reaches 73.59% with zero violations (price of robustness 26.41%) and curtails W2 completely. The box set gives 69.01%. The Γ = 2 budget gives 79.94% with 5 violations. The fairness frontier at τ_cap 0.9 / 0.8 / 0.7 gives 68.11% / 60.97% / 50.65%; strict min–max (τ* = 0.6657) gives 33.43%. Shadow prices (scenario-robust): R1 1,288.8, R2 105.5 m³ usable per m of limit.

### 5.2 [CALC-02] Expected Value of Sample Information for two pumping tests

* **Method**: preposterior Monte Carlo (seed 20261129; 200 noise draws per true scenario; σ = 0.02 m; credible-subset rule κ = 1/20; ρ = 10,000 m³-eq per m; equal priors over 18 scenarios). P-SCN is re-solved per credible subset (47 distinct plans).
* **Results**: EVPI 342.27 m³-eq/week. Test at W2 observed at R2: EVSI 74.25 m³-eq/week (mean credible subset 10.13 of 18). Test at W1 observed at R1: EVSI 0.00 (predicted signal ≤ 0.024 m ≈ noise). Full discussion: [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) §6.
* **Status**: synthetic; illustrates method behaviour only.

## 6. Evaluation metrics (decision layer)

As defined in [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §11: demand fulfilment, total planned pumping, worst-case modelled drawdown, constraint margin, violation count, normalized shortage distribution, response model error (hold-out residuals), uncertainty calibration (coverage only when formally assessed), value of information, data completeness, solver time and stability. A single "water saved" KPI is explicitly **not** used.

## 7. Executed: M1 implementation measurements (2026-11-30)

**Environment**: the same cloud container (Intel Xeon @ 2.10 GHz, 4 vCPU, no GPU); local PostgreSQL 16; API under uvicorn 0.55.0 (single process); web production build served by `vite preview`; headless Chromium 1243 via the pre-installed Playwright 1.63. Localhost only, no network throttling: web vitals are optimistic.

| Measurement | Result |
|---|---|
| CALC-01 golden test (T-MATH-11) | All five plans reproduce the documented values (engine: SciPy-HiGHS) |
| Engine solve, scenario-robust LP (36 rows) | 2.3 ms |
| `POST /optimization-runs` end to end (solve, evaluation on 22 scenarios, price of robustness, finite-difference shadow prices, manifest, PostgreSQL write) | p50 22–33 ms, p95 25–37 ms depending on the formulation (n = 15 each) |
| `GET health/ready` / `GET cluster` | p50 3.0 / 5.5 ms |
| Scene with field generation (surface + 18-scenario envelope + difference + layers), cold | 732 ms |
| Scene with cached fields | p50 45 ms, p95 58 ms |
| Field data download (256 KB, gzip) | p50 19.5 ms |
| Field–optimizer consistency at receptors (engine float64 and float32; browser decode) | max error 3.9 × 10⁻⁹ m (tolerance 10⁻⁶ m) |
| Bundles (gzip) | app core 169 KB; three.js/R3F hero chunk 244 KB (lazy); VTK.js workspace chunk 235 KB (lazy); charts 82 KB (lazy) |
| Landing (production build, localhost) | LCP 160 ms desktop / 148 ms mobile; CLS 0 (was 0.1008 before the font-loading fix) |
| ENTER KUAN → workspace (dev server, several runs) | 2.2–2.5 s with the camera dive; 0.9–1.3 s with reduced motion (both include route-chunk loading) |
| 3D interaction frame time (SwiftShader **CPU** rendering, 1440×900 window) | Low-power mean 84.6 ms (p95 ≈ 100 ms); Balanced mean 154.6 ms (p95 ≈ 183 ms) |

**Limitations**: the 3D frame times reflect software rendering and about 60 separate actors; real-GPU performance (B-3D-01…06) is still untested. Merging well and borehole geometry into fewer actors is an identified optimisation.

## 8. Executed: landing hero measurements (2026-11-30)

**Environment**: as §7 (4 vCPU Xeon, no GPU, SwiftShader software WebGL — `KHR_parallel_shader_compile` unavailable); production build served by `vite preview` on localhost, no throttling.

| Measurement | Result |
|---|---|
| Landing LCP / CLS | 1.31 s / 0 (1440×900), 1.34 s / 0 (1366×768), 1.52 s / 0 (390×844 phone). LCP is the animated headline (entrance delay 0.35–1.0 s); budget 2.5 s |
| Bundles (gzip) | Initial 197 KB (includes 18 KB hero data); hero chunk (three.js + R3F + scene) 255 KB, lazy; together 452 KB (budget 600 KB) |
| Scene build | 102 ms (73 ms procedural textures, generated once per page load) |
| Longest main-thread task while the hero appears | 394–580 ms: shader compilation, synchronous here because the software renderer lacks parallel compilation (`compileAsync` is used, so GPUs with the extension compile off the main thread — not verified) |
| Hero frame time, automatic profile (Low-power on this 4-core machine) | 36 ms (1440×900), 29 ms (1366×768), 16.7 ms (390×844) |
| Hero frame time at 1440×900, forced profile | Low 39 ms; Balanced 109 ms; High 125 ms |
| ENTER KUAN → `/app/overview` (dive, Low profile) | 1.99 s (budget 2.0 s with the chunk prefetched) |
| WebGL contexts across 3 landing ↔ workspace round trips | Created − released = 1 (the live hero); before the VTK.js fix, 2 |
| Requests to other hosts | 0 (live stack: 296 requests; snapshot build: 79) |

**Limitations**: software rendering only, so GPU frame times, mobile GPUs and the parallel-compile behaviour are unverified (B-3D-01…06, B-LP-01).

## 9. Executed: B-VOI-01 EVSI convergence (2026-12-01)

**Setup**: the engine's `kuan_engine.voi.analyse` on the synthetic demo cluster with the five default candidates (the two [CALC-02] tests and three binding-constraint candidates); equal prior weights (assumption), ρ = 10 000 m³-eq/m, κ = 1/20, σ = 0.02 m; five seeds per setting (20261129, 1, 2, 3, 4). Cloud container, 4 vCPU Intel Xeon, no GPU; single analyses, wall-clock time. A scratchpad driver called the engine; it is not part of the repository.

| Noise draws per scenario | EVSI(A1), seed 20261129 (m³-eq/week) | EVSI(A1) range over 5 seeds | Mean standard error | Distinct rankings of the 5 candidates | Mean time per analysis |
|---|---|---|---|---|---|
| 50 | 81.36 ± 4.37 | 56.23–85.96 | 6.76 | 1 | 0.14 s |
| 200 | 74.25 ± 4.04 | 70.83–80.35 | 3.66 | 1 | 0.18 s |
| 1000 | 76.13 ± 1.36 | 73.20–76.13 | 1.46 | 1 | 0.33 s |

**Reading**: the standard error shrinks roughly as $1/\sqrt{N}$, and the ranking did not change in any of the 15 runs. At the default N = 200 the documented A1 value (74.25) lies within about one standard error of the N = 1000 estimates. The analysis is fast enough to run inside the request (ADR-026). These are synthetic, within-model values.

## Related documents

[3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) · [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) · [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) · [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) · [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md)
