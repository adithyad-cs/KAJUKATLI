# 12 — 3D Simulation Research

| Field | Value |
|---|---|
| Document | `docs/3D_SIMULATION_RESEARCH.md` (12 of 34) |
| Status | Research complete for the documentation phase; **isolated benchmarks run on CPU software rendering only**; GPU, mobile and WebGPU benchmarks pending |
| Last updated | 2026-11-29 |
| Owner (role) | Frontend/visualization lead |
| Companion | [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) (what to build), [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) (raw results and protocol) |

## 1. Question and method

**Question.** Which rendering architecture lets KUAN show *real model outputs* — layered geology, boreholes, drawdown and head fields, uncertainty ensembles, time series — interactively in a browser, while also delivering a cinematic landing hero, within Render-only static hosting and ordinary laptops?

**Method.**

1. Read official documentation and example catalogues (access status in §12).
2. Verified current versions and licences from the npm and PyPI registries on 2026-11-29.
3. Ran **isolated benchmarks** (authorised by the user, outside the repository) comparing VTK.js 38.1.0 and three.js r187 on identical synthetic grids in headless Chromium.
4. Compared four architecture options against weighted criteria.

What this research does **not** claim: GPU frame rates on real laptops, mobile performance, WebGPU behaviour, or tree-shaken production bundle sizes. Those require the protocol in [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §3 on real hardware.

## 2. Requirements the renderer must satisfy

Derived from the user directive (§6.5–6.8) and the hydrogeology rules ([HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) §4):

| Code | Capability | Data type |
|---|---|---|
| R3D-01 | Terrain surface, contours, wells, receptors, cluster boundary | PolyData, 2D image (DEM) |
| R3D-02 | Layered geology (surfaces and unit volumes), per realization | Surfaces (image data or polydata), labelled 3D image |
| R3D-03 | Boreholes segmented by interval with lithology, weathering, water strikes, fracture observations | Tubes + glyphs |
| R3D-04 | Drawdown and head fields: surfaces, contours, slices, isosurfaces, volume rendering where the model supports depth | 2D/3D image data |
| R3D-05 | Time playback of fields | Image-data time steps |
| R3D-06 | Scenario A/B comparison and difference fields | Image arithmetic |
| R3D-07 | Uncertainty: statistics fields, realization switching, envelopes | Image data |
| R3D-08 | Interactions: orbit/pan/zoom, picking of wells, boreholes and receptors, clipping plane, cross-section, layer toggles, opacity, legends, scale bar, export | – |
| R3D-09 | Provenance-aware styling (measured / interpreted / modelled / simulated / synthetic / conceptual) | – |
| R3D-10 | Quality profiles, low-power fallback, graceful WebGL failure | – |
| R3D-11 | Landing hero: art-directed conceptual cutaway with particles, lighting, camera choreography, post-processing | Conceptual geometry |

## 3. Candidate technologies (verified facts)

### 3.1 VTK.js (Kitware) — `@kitware/vtk.js` 38.1.0, BSD-3-Clause

* **Scope** (README, accessed): "a subset of VTK… 3D rendering using WebGL (+WebGPU) for both geometry and volume rendering". Its focus is the ImageData and PolyData rendering pipeline, with readers for obj, stl, vtp and vti. Development requires Node 22+ and npm 10+.
* **Capabilities evidenced by the official example catalogue** (accessed): `VolumeMapper`, `VolumeViewer`, `VolumeClipPlane`, `VolumeContour`, `VolumePicker`, `VolumeMapperBlendModes`, `VolumeMapperLightAndShadow`, `VolumeOutline`, `ImageResliceMapper`, `MultiSliceImageMapper`, `ImageMapper`, `ImageMarchingCubes`, `ImageMarchingSquares`, `CutterMapper`, `ClipPolyData`, `ClipClosedSurface`, `ImplicitPlaneWidget`, `CellPicker`, `PointPicker`, `HardwareSelector`, `ScalarBarActor`, `CubeAxes`, `OrientationMarkerWidget`, `TubeFilter`, `Glyph3DMapper`, `WarpScalar`, `ElevationReader`, `ImageStreamline`, `PiecewiseGaussianWidget` (transfer-function editor), `XMLImageDataWriter`, `ZipHttpReader`, and WebXR volume examples.
* **WebGPU**: documentation says "preliminary support". WebGL2 is therefore the production backend.
* **Bundle control**: rendering **profiles** (`Geometry`, `Volume`, `Glyph`, `Molecule`, `LIC`, `All`) are side-effect imports that register only the needed implementations.
* **React**: the official guide uses an imperative pattern (`useRef` + `useEffect` creating a render window). A declarative wrapper `react-vtk-js` 2.0.2 (BSD-3, published 2026-05-22) exists.
* **Fit**: native scientific primitives (transfer functions, clipping, reslicing, isosurface extraction, pickers, scalar bars, axes) map one-to-one onto R3D-02…R3D-08.

### 3.2 three.js r187 + React Three Fiber — MIT

* Versions: `three` 0.187.0 (released 2026-10-30; the GitHub releases page and the homepage badge both show r187), `@react-three/fiber` 9.8.2, `@react-three/drei` 10.7.9, `@react-three/postprocessing` 3.2.2.
* **Example catalogue** (accessed `files.json`): `webgl_texture3d` (float volume rendering with MIP and isosurface modes via `VolumeRenderShader1`), `webgl_volume_cloud`/`perlin`, `webgl_clipping`/`clipping_stencil`/`clipping_intersection`, `webgl_geometry_terrain`, instancing and points examples, a rich post-processing set (unreal bloom, SMAA, DOF, GTAO, SSR, TAA) and WebGPU/TSL compute particles (`webgpu_compute_particles`, `webgpu_tsl_procedural_terrain`).
* **Volume shader facts** (source inspected): uniforms `u_size`, `u_renderstyle` (0 = MIP, 1 = ISO), `u_renderthreshold`, `u_clim`, `u_data` (sampler3D), `u_cmdata`. Ray stepping is one voxel (`relative_step_size = 1.0`) with `MAX_STEPS = 887`, and the camera is transformed into object space, so any camera works.
* **R3F performance guidance** (accessed): on-demand rendering (`frameloop="demand"` + `invalidate()`), `<PerformanceMonitor>` to adapt DPR (`onIncline` / `onDecline` / `onFallback`), `<Detailed>` level of detail, instancing (each mesh is a draw call; "no more than 1000 as the very maximum, and optimally a few hundred or less"), and never calling `setState` inside `useFrame` (mutate refs instead).
* **Scientific gaps** for KUAN's workspace: no built-in transfer-function model or editor; no isosurface *mesh* extraction for arbitrary anisotropic grids (the `MarchingCubes` addon targets metaball-style fields); no scalar bar, cube axes or measurement widgets; and volume clipping needs custom shader work, because `VolumeRenderShader1` has no clip-plane support.
* **Fit**: excellent for R3D-11 (art direction, materials, particles, post-processing, camera choreography). Possible but costly for R3D-04…R3D-08.

### 3.3 CesiumJS — `cesium` 1.147.0, Apache-2.0

* A high-precision WGS84 globe with 3D Tiles, terrain and clipping polygons (platform page and quickstart accessed).
* **Runtime dependency**: the quickstart begins with "Create an account and get a token" for Cesium ion global imagery and 3D content. Default use therefore depends on an external runtime service, which conflicts with the Render-only rule unless all terrain and imagery are self-hosted.
* **Fit**: a km-scale cluster does not need a globe. There is no native subsurface volume rendering. **Rejected** for the core workspace; it remains an option for future regional context with self-hosted tiles.

### 3.4 deck.gl — 9.4.2, MIT

* `OrbitView` provides "a 3D camera that rotates around a target position… usually used for… non-geospatial use cases". The layer catalogue includes PointCloud, SimpleMesh, Column, Path, Polygon, Terrain, Contour (2D aggregation) and others.
* WebGPU support "remains experimental and is not yet recommended for production" (v9.4 release notes). v9.4 "is expected to be the final release in the v9 series".
* **Fit**: very strong for large point and path data on maps. There is no volume rendering, volume slicing or isosurface extraction. **Rejected** for the 3D workspace. Not needed for the 2D map, which uses VTK.js image views and SVG overlays ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §10).

### 3.5 Other approaches considered

| Option | Facts | Decision |
|---|---|---|
| Plotly.js 3D (`plotly.js-dist-min` 4.3.1, MIT) | Volume, isosurface and surface traces; `dist-min` unpacked size 6.18 MB (registry); limited control over scene composition and styling | Rejected for 3D and for 2D charts ([ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) ADR-009) |
| ParaView/trame remote rendering | Server-side VTK rendering streamed to the browser; needs server GPU or OSMesa; adds latency and per-user server compute | Rejected: Render web services have no GPU; the cost and latency are unsuitable |
| itk-wasm (`itk-wasm` 1.0.0-b.201, beta) | Image I/O and processing in WebAssembly | Not needed; KUAN ships its own simple binary format |
| PyVista (0.49.3, MIT) server-side | Mesh generation and VTK file writing in Python | Optional for offline export; not on the runtime path |

## 4. Isolated benchmark summary (CPU software rendering)

Full table, protocol and raw files: [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §2.

**Environment**: cloud container, Intel Xeon @ 2.30 GHz, 4 vCPU, 16 GB RAM, Linux 6.18.44, Node 22.23.5, Playwright 1.63.0, HeadlessChrome 158.0.8127.36, WebGL2 through **ANGLE SwiftShader (software Vulkan; no GPU)**, WebGPU unavailable. Canvas 960 × 540 at DPR 1. The field is a deterministic, synthetic smooth radial field normalised to [0, 1] (not a groundwater model). Both engines sample one step per voxel in index space. Each figure is the mean frame time over 6–10 rotated frames after 2 warm-up frames, synchronised with `readPixels`.

| Grid (voxels) | three.js MIP | vtk.js MIP | three.js ISO (raymarched) | vtk.js composite | vtk.js MIP + clip plane | Slices: three / vtk |
|---|---|---|---|---|---|---|
| 64×64×32 (131k) | 16.1 ms | 24.0 ms | 48.2 ms | 49.7 ms | 23.5 ms | 1.7 / 6.6 ms |
| 128×128×48 (786k) | 21.4 ms (repeats 25.8–28.1) | 38.0 ms (repeats 38.1–40.8) | 73.5 ms | 69.1 ms | 25.5 ms | 2.0 / 5.7 ms |
| 192×192×64 (2.36M) | 46.8 ms | 49.5 ms | 90.5 ms | 104.9 ms | 40.1 ms | 1.7 / 6.8 ms |
| 256×256×96 (6.29M) | 73.5 ms (repeats 82.7–84.5) | 75.4 ms (repeats 84.6–86.0) | 160.6 ms | 138.9 ms | 47.1 ms | 2.8 / 6.4 ms |
| 384×384×128 (18.9M; stress) | 148.1 ms | 160.6 ms | – | – | – | – |

Additional results:

* **Isosurface mesh extraction (vtk.js `ImageMarchingCubes`, CPU)**: 38.7 / 113.0 / 257.9 / 408.0 ms for the four grids, producing 14,548 / 53,581 / 117,429 / 218,277 triangles. three.js has no equivalent built-in for arbitrary grids.
* **Picking (50 well cylinders, 200 random picks)**: three.js `Raycaster` 0.07–0.09 ms mean; vtk.js `CellPicker` 1.3–2.1 ms mean (p95 3.9–5.9 ms). Both are well under interactive thresholds.
* **JS heap after load**: three.js 5.8 → 29.9 MB, vtk.js 10.3 → 33.5 MB from the smallest to the 6.3M grid (77.6 vs 81.2 MB at 18.9M).
* **Context switch** (landing → workspace simulation): three.js rendered, then disposed (`dispose()` + `forceContextLoss()`, with the context-lost event observed), then vtk.js initialised and rendered. One canvas remained in the DOM, with no errors. Heap 14.8 → 13.3 → 20.1 MB.
* **Library payload** (registry tarballs, before tree-shaking): `three.module.js` + `three.core.js` = 2.13 MB raw / 0.42 MB gzip; vtk.js UMD (all modules) = 2.54 MB raw / 0.67 MB gzip. ESM with profile imports will be smaller, to be measured in the first Vite build (B-3D-07).

**Interpretation.**

1. Under identical sampling, raymarching cost is **comparable**. three.js is faster on small grids (simpler shader); the two converge above about 2M voxels. Run-to-run variation is about ±15%.
2. vtk.js delivers the **scientific feature set natively**: transfer-function compositing, clip planes on volumes, isosurface extraction, pickers, widgets, scalar bars and axes. three.js would need custom shader and tooling work for each, which is avoidable risk.
3. Software rendering exaggerates fill-rate costs. Absolute numbers are **not** representative of laptop GPUs, and only the relative ordering is informative.
4. Switching rendering contexts between routes is clean when the first context is disposed explicitly.

## 5. Architecture options

| Option | Description |
|---|---|
| **O1** | R3F/three.js for both hero and workspace (custom scientific shaders and tooling) |
| **O2** | VTK.js for both hero and workspace |
| **O3** | **R3F hero (landing route) + VTK.js scientific workspace (app routes); one active WebGL context at a time** |
| **O4** | deck.gl/Cesium-based scene + custom extensions |

Weighted scoring (1–5; weights reflect the user's priority order):

| Criterion (weight) | O1 | O2 | O3 | O4 |
|---|---|---|---|---|
| Scientific capability: volumes, slices, isosurfaces, clipping, pickers, legends (0.25) | 2 | 5 | 5 | 2 |
| Art direction and cinematic hero quality (0.20) | 5 | 2 | 5 | 2 |
| Performance on ordinary laptops (0.15) | 4 | 4 | 4 | 4 |
| Implementation risk under a tight schedule (0.15) | 2 | 3 | 4 | 2 |
| Bundle and loading — each route loads one engine (0.10) | 4 | 3 | 4 | 2 |
| Render-only compliance / no external runtime (0.10) | 5 | 5 | 5 | 2 (Cesium ion by default) |
| Licensing (0.05) | 5 | 5 | 5 | 4 |
| **Weighted total** | **3.55** | **3.75** | **4.60** | **2.40** |

**Multiple-context cost**: running both engines *simultaneously* would duplicate GPU resources and risk browser context limits. O3 avoids this. Each engine lives in its own route chunk and is lazy-loaded, the hero context is disposed before the workspace mounts, and the transition overlay covers the swap ([LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) §6).

## 6. Data and format decisions

| Format | Pros | Cons | Use |
|---|---|---|---|
| **KFB/1 (KUAN Field Bundle)**: JSON manifest + raw little-endian Float32 arrays | Zero parsing cost (typed-array views); maps directly to `vtkImageData` (origin, spacing, dimensions, direction) and `vtkDataArray`; HTTP compression handles size | Custom; needs a schema | **Runtime format** ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §6) |
| VTK XML (`.vti` / `.vtp`) | Standard; ParaView-compatible; vtk.js readers exist | XML + base64 overhead; slower to parse | **Export** for interoperability |
| glTF | Great for meshes and art assets | No scalar-field semantics | Hero art assets only (optional) |
| NetCDF/Zarr | Scientific standards | Browser tooling heavier; unnecessary at KUAN scale | Not used at runtime |

Quantisation: Float32 by default. Uint16 quantisation (with stored scale and offset) is allowed for display-only volumes larger than 8 M voxels. Analytic values for inspection are always fetched at full precision from the API.

## 7. Volume-rendering approaches and scientific appropriateness

| Data | Appropriate rendering | Inappropriate |
|---|---|---|
| Depth-averaged drawdown (Phase 1, analytical T0/T1) | Warped potentiometric surface, filled contours, receptor glyphs; optional extruded slab **labelled "depth-averaged"** | Volume rendering implying vertical variation |
| Layered MODFLOW heads/drawdown (Phase 2–3) | Per-layer slices, isosurfaces, composite volume of drawdown magnitude, clip planes | Smooth 3D flow lines unless budgets/velocities are computed |
| Geological units per realization | Labelled volumes or surfaces with categorical colours; realization switch; section view | Continuous colormaps for categories |
| Uncertainty statistics | Std or range fields, fraction-of-realizations maps (labelled), envelopes in sections | "Probability" wording without calibration |
| Flow vectors / streamlines / particles in the workspace | Only from computed specific-discharge fields (e.g. from MODFLOW budget output), Phase 3+, labelled `modelled` | Decorative particles anywhere in the workspace |

## 8. Numerical model to renderer pipeline (summary)

`engine` produces fields with NumPy, from analytical fields on regular grids or from MODFLOW 6 `DIS` outputs via FloPy, which are already regular per layer. Fields are serialised to KFB/1 with a manifest that carries `run_id`, `scenario_id`, model version, seed and data class. Artifacts are stored in the artifact store, served by the API with ETags, and rendered by the VTK.js `SceneController`. `DISV`/unstructured grids map to `vtkPolyData`/`vtkUnstructuredGrid` later; that remains open (question Q-3D-02).

## 9. Hardware and performance considerations

* **Texture limits**: `MAX_3D_TEXTURE_SIZE` reported 2048 in the test browser. KUAN grids stay at or below 256 per axis for display.
* **Memory budget** (Balanced profile): at most 64 MB of resident field data on the GPU (for example a 256×256×96 Float32 volume, 25.2 MB, plus 4 time steps cached as needed). Time series stream on demand.
* **Interaction**: vtk.js supports reduced sampling during interaction. KUAN uses a coarser `sampleDistance` and image sample distance while dragging, and full quality at rest.
* **DPR caps**: 1.0 (low), 1.5 (balanced), 2.0 (high).
* **On-demand rendering**: the workspace renders only on change. The hero uses an active loop only while visible (IntersectionObserver) and pauses when the tab is hidden.

## 10. Selected architecture

**O3: R3F/three.js r187 landing hero + VTK.js 38.1.0 scientific workspace**, integrated through an imperative `SceneController` inside React (official vtk.js pattern), with one active WebGL2 context at a time and KFB/1 field bundles produced only by the scientific engine. The selection is **provisional pending B-3D-01…B-3D-06 on real hardware** (laptop integrated GPU and a mid-range phone). Acceptance thresholds are in [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §3. Recorded as ADR-004 in [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md).

**Rejected**: O1 (scientific tooling rebuild risk), O2 (weak art direction for the hero), O4 (no volume rendering; Cesium ion runtime dependency), trame (server GPU and latency), Plotly 3D (size and control).

## 11. Risks and mitigations

| Risk | Mitigation |
|---|---|
| vtk.js ESM bundle larger than expected | Profile imports, route-level lazy loading, B-3D-07 budget check |
| Integrated GPUs struggle with composite volumes | Default to surfaces and slices; volume rendering is opt-in in High profile; adaptive sampling |
| Two engines raise maintenance load | Strict separation: the hero is static artwork with no data coupling; the workspace owns all scientific code |
| WebGL context loss | Context-loss handlers, automatic rebuild from cached bundles, user notice |
| Misleading visuals | Provenance styling and labels enforced by the scene registry ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §8) |

## 12. Sources and access status

| Source | Status |
|---|---|
| kitware.github.io/vtk-js — docs index, React usage, WebGPU, rendering profiles, ES6 dependency, examples index | **Accessed** (text) |
| raw README Kitware/vtk-js; Kitware/react-vtk-js | Accessed |
| threejs.org/examples/files.json; threejs.org homepage (screenshot) | Accessed |
| three.js `VolumeShader.js` source in the r187 npm tarball | Accessed (local inspection) |
| github.com/mrdoob/three.js/releases (r187 "Latest") | Accessed via fetch tool |
| r3f.docs.pmnd.rs — scaling performance, pitfalls | Accessed |
| cesium.com — CesiumJS platform, quickstart | Accessed |
| deck.gl — OrbitView, layer catalogue, what's new | Accessed |
| npm registry / PyPI (versions, licences, sizes) | Accessed |
| Isolated benchmarks (this project) | Executed; results in doc 24 |
| threejs.org/docs (SPA shell) | Reachable; content not studied in depth |
| WebGPU behaviour, real-GPU performance, mobile | **Not tested** |

## Related documents

[3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) · [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) · [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) · [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) · [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) · [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md)
