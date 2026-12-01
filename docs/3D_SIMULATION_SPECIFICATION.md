# 13 — 3D Simulation Specification (Aquifer 3D workspace)

| Field | Value |
|---|---|
| Document | `docs/3D_SIMULATION_SPECIFICATION.md` (13 of 34) |
| Status | Draft v0.1 — specification. **Partly implemented locally (M1)**: the VTK.js workspace (drawdown surface, scenario envelope, plan difference, conceptual layers, synthetic boreholes, provenance inspector, 2D fallback) and the R3F landing hero; see [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §2. Phase 2–3 geological and temporal layers are not implemented |
| Last updated | 2026-12-01 |
| Owner (role) | Frontend/visualization lead; scientific review by hydrogeology lead |
| Decision basis | [3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) (selected O3: VTK.js workspace + R3F hero) |

## 1. Purpose and principles

The Aquifer 3D workspace is KUAN's scientific visualization surface. It must **communicate real model outputs**, not decorate the app.

* **P1 Model-driven**: every non-conceptual object comes from the scientific engine through the API as a versioned artifact. The frontend never invents scientific values, flow lines or connections.
* **P2 Provenance-visible**: every object displays its data class (measured, interpreted, modelled, simulated, synthetic, conceptual) through consistent styling and an inspector ([DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) §3).
* **P3 Viewport-dominant**: the 3D canvas takes most of the screen. Controls are progressive and collapsible.
* **P4 Decision-relevant**: the default view answers decision questions — which receptor is binding, how drawdown compares with the limit, how scenarios differ — rather than acting as a generic 3D viewer.
* **P5 Every visible control works**: no placeholder buttons. Features unavailable in the current phase are hidden or shown disabled with a reason.

## 2. Technology and integration

| Concern | Decision |
|---|---|
| Rendering engine | `@kitware/vtk.js` 38.1.0, WebGL2 backend; profiles `Rendering/Profiles/Geometry` + `Rendering/Profiles/Volume` |
| React integration | Imperative `SceneController` class owned by `<AquiferViewport>` via `useRef`/`useEffect` (official pattern); the React tree never re-creates vtk objects on render |
| UI state | Zustand 5 store slices: `scene`, `selection`, `scenario`, `time`, `quality`, `layers` |
| Server state | TanStack Query 5: artifact manifests, entity lists and runs, with caching by ETag |
| Rendering loop | On demand: render after state changes and during interaction only |
| Workers | Web Worker for decompression (fflate) and difference-field arithmetic on large arrays |
| Code location | `apps/web/src/features/aquifer-3d/` ([SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) §8) |

`SceneController` public interface (TypeScript, illustrative):

```ts
interface SceneController {
  mount(container: HTMLElement, profile: QualityProfile): void;
  dispose(): void;                                   // releases GL resources, removes listeners
  loadScene(manifest: SceneManifest): Promise<void>; // builds layers from KFB/1 bundles
  setLayerVisibility(layerId: LayerId, visible: boolean): void;
  setLayerOpacity(layerId: LayerId, opacity: number): void;
  setScenario(scenarioId: string, mode: 'single' | 'compare-swap' | 'compare-diff'): Promise<void>;
  setTimeIndex(index: number): void;                 // Phase 3
  setClipPlane(plane: { origin: Vec3; normal: Vec3 } | null): void;
  setVerticalExaggeration(factor: number): void;
  pick(screenX: number, screenY: number): PickResult | null;
  resetCamera(view?: 'home' | 'plan' | 'section-x' | 'section-y'): void;
  snapshot(opts: { legend: boolean; provenanceFooter: boolean }): Promise<Blob>;
  on(event: 'selection' | 'contextlost' | 'perf', cb: (e: unknown) => void): () => void;
}
```

## 3. World frame, units and vertical exaggeration

* World units are **metres** in the cluster frame: x east, y north, z up as elevation (m above datum). Synthetic clusters use `KUAN-LOCAL-SYNTH`. Real clusters use EPSG:32643 offset to a local origin, stored in the manifest, to keep float precision.
* **Vertical exaggeration (VE)**: default ×5, adjustable ×1–×20. A cluster is about 2–3 km wide against about 100 m of depth, so VE 1 makes the subsurface unreadable. VE always shows in the scale bar ("VE ×5"), and every measurement, pick and tooltip reports true, un-exaggerated values.
* Depth references: a depth ruler on boreholes (m below ground) plus an elevation axis (m above datum).

## 4. Layer catalogue

Each layer is registered with metadata `{id, kind, data_class, source_artifact, legend, default_visibility, phase}`. The scene registry **refuses** to add a non-conceptual layer without a `source_artifact` and `data_class`.

| Layer ID | Content | vtk.js implementation | Data class | Phase |
|---|---|---|---|---|
| `terrain` | Ground surface (DEM or synthetic) | Warped `PlaneSource`/image → `PolyData` + lighting | measured / synthetic | 1 |
| `contours` | Elevation contours | `ImageMarchingSquares` on DEM | derived (same class as DEM) | 1 |
| `boundary` | Cluster boundary | Polyline actor draped on terrain | measured/synthetic | 1 |
| `wells` | Participating wells: casing, open interval, pump depth | Tubes per segment + `Glyph3DMapper` heads | measured/synthetic | 1 |
| `receptors` | Protected receptors with limit ring and status colour | Glyph + annular ring; HTML label overlay | measured/synthetic | 1 |
| `boreholes` | Interval tubes coloured by lithology or weathering | `TubeFilter` on segmented polylines, cell data codes | interpreted (+ measured depths) | 2 |
| `water-strikes` | Water-strike markers at depth | Glyphs | measured/interpreted | 2 |
| `fractures` | Fracture observations with orientation | Oriented disc glyphs | interpreted | 2 |
| `units` | Geological unit surfaces or labelled volume for the selected realization | Surfaces: `PolyData`; volume: `ImageMapper` slices of the label image | simulated / interpreted / synthetic | 2 |
| `drawdown-surface` | Depth-averaged drawdown as a warped potentiometric surface, filled by drawdown | `WarpScalar` on image → surface + LUT | modelled / synthetic | 1 |
| `drawdown-contours` | Contours at protected-limit-relevant levels | `ImageMarchingSquares` | modelled / synthetic | 1 |
| `field-slices` | Orthogonal or arbitrary slices of a 3D field (head, drawdown, property, statistic) | `ImageResliceMapper` / `ImageMapper` | modelled / simulated | 2 |
| `isosurfaces` | Drawdown or property isosurfaces at chosen values | `ImageMarchingCubes` (computed in a Web Worker or by the engine for large grids) | modelled / simulated | 2 |
| `volume` | Composite or MIP volume of a 3D field (opt-in, High profile) | `VolumeMapper` + transfer functions | modelled / simulated | 2 |
| `uncertainty` | Statistic fields (std, P10/P90 range, fraction of realizations) | Same mappers; diverging/sequential LUTs | simulated | 2 |
| `difference` | Scenario A − B field | Image arithmetic in a worker → mapper | modelled | 1 (surfaces), 2 (3D) |
| `section` | Vertical cross-section along a polyline | Reslice along a curved path (2D panel) + plane in 3D | per source | 2 |
| `clip` | Interactive clip plane applied to selected layers | `ImplicitPlaneWidget` + mapper clipping planes | – | 1 |
| `axes`, `scale-bar`, `orientation`, `legend` | Cube axes with units, scale bar with VE, orientation cube, legends | `CubeAxes`, custom HTML scale bar, `OrientationMarkerWidget`, HTML legends | – | 1 |
| `conceptual-cutaway` | Optional conceptual illustration in onboarding only | Clearly captioned | conceptual | 1 |

**Forbidden in the workspace**: decorative particles, synthetic "flow" animations, random fracture networks shown as connections, and streamlines without a computed velocity field. Streamlines become admissible only from MODFLOW budget-derived specific discharge (Phase 3+), labelled `modelled` ([3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) §7).

## 5. Scientific fields by phase

| Phase | Field kinds | Generator | Grid |
|---|---|---|---|
| 1 | `drawdown_surface` for a plan × scenario; `drawdown_envelope` (min/max over the ensemble); `difference_surface` (plan A − plan B) | Analytical response operator T0/T1 ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §9) | 128 × 128 over the cluster window (≈ 15–25 m cells) |
| 2 | `unit_label_volume`, `interface_surface`, `property_field` (log K), `statistic_field`, `head_layered` / `drawdown_layered` | Spatial engine; MODFLOW 6 | x–y 128 × 128 (max 256²), z by layer (3–24 sublayers for display) |
| 3 | `drawdown_timeseries` (weekly frames over the horizon), `recovery` frames; `specific_discharge` (optional) | Kernels / MODFLOW transient | Same as above × T frames (lazy) |

**Consistency rule**: receptor values sampled from any drawdown field must equal the optimizer's coefficient-based receptor drawdown for the same plan and scenario (tolerance 1e-6 m analytical). An automated test enforces this ([VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) §5).

## 6. Data contract: KFB/1 field bundle

Each field is a manifest plus binary arrays. Example manifest (`application/vnd.kuan.kfb+json`):

```json
{
  "kfb_version": "1.0",
  "field_id": "fld_01JD8Z3Q4M2N7K9X5V6B8C0D1E",
  "kind": "drawdown_surface",
  "data_class": "synthetic",
  "geometry": { "type": "image", "dimensions": [128, 128, 1], "origin": [-400.0, -600.0, 612.0],
                "spacing": [12.5, 12.5, 1.0], "direction": [1,0,0, 0,1,0, 0,0,1], "crs": "KUAN-LOCAL-SYNTH" },
  "arrays": [ { "name": "drawdown_m", "dtype": "float32", "components": 1, "units": "m",
                "byte_offset": 0, "byte_length": 65536, "range": [0.0, 0.62], "sha256": "…" } ],
  "binary_url": "/api/v1/fields/fld_01JD8Z3Q4M2N7K9X5V6B8C0D1E/data",
  "provenance": { "run_id": "run_…", "scenario_id": "scn_…", "plan_id": "run_…", "response_method": "theis_t0",
                  "model_version": "0.1.0", "random_seed": null, "engine_version": "0.1.0",
                  "labels": ["depth-averaged", "synthetic"], "limitations": ["no temporal carry-over"] },
  "legend": { "colormap": "cividis", "units": "m", "ticks": [0, 0.15, 0.3, 0.45, 0.6], "reference_lines": [{"value": 0.45, "label": "R2 limit"}] }
}
```

* Binary: little-endian Float32 (or Uint16 with `scale` and `offset` for display-only volumes larger than 8 M voxels), served with `Content-Encoding: gzip`/`br` and `ETag = sha256`.
* Polydata bundles (`kind: "boreholes"`) carry `points`, `lines` (segment index pairs), `cell_data.lithology_code` and per-interval provenance IDs. Wells and receptors arrive as JSON features (small).
* Scene manifests (`GET /api/v1/clusters/{cluster_id}/scenes/{scene_key}`) list the layers and their field IDs for a given context (plan, scenario, realization, time).
* Export: `GET /api/v1/fields/{id}/export?format=vti` for ParaView interoperability.

Schema files: `shared/contracts/kfb-1.0.schema.json`, `shared/contracts/scene-manifest.schema.json` ([API_SPECIFICATION.md](API_SPECIFICATION.md) §5).

## 7. Interaction specification

| # | Interaction | Behaviour | Data / API | Acceptance test |
|---|---|---|---|---|
| I-01 | Orbit / pan / zoom | Trackball-style orbit (left drag), pan (right or shift-drag), zoom (wheel or pinch); damped | – | AT-3D-01: 60 interaction events produce no errors; camera stays within bounds |
| I-02 | Keyboard camera | Arrows orbit, `+`/`-` zoom, `R` reset, `P` plan view, `X`/`Y` section views | – | AT-3D-02: all keys work when the viewport has focus |
| I-03 | Reset camera | Home view framing the cluster with VE | – | AT-3D-03: after any interaction, reset restores the home camera within 1e-6 of the stored pose |
| I-04 | Select well / receptor / borehole | Click picks (hardware selector or cell picker); hover highlight; right inspector opens; entity list syncs | Entity JSON + provenance | AT-3D-04: picking a known screen position returns the expected ID |
| I-05 | Layer toggles and opacity | Left panel checkboxes and sliders; state persisted per user | – | AT-3D-05: toggling or changing opacity updates the view and the legend, and survives a reload |
| I-06 | Scenario select | Toolbar dropdown; loads the scene manifest for the scenario; shows its data class and calibration status | `GET …/scenes/{key}` | AT-3D-06: the receptor tooltip value changes to the scenario's computed value |
| I-07 | A/B compare | Modes: swap (toggle), difference (A − B diverging LUT), split (two renderers in one GL context) | Difference computed in a worker or fetched | AT-3D-07: difference at a receptor equals A − B |
| I-08 | Clip plane | Toggle a plane widget; drag or enter numeric origin and normal; snap to axes; applies to geology and fields | – | AT-3D-08: numeric origin and normal are applied exactly; clipped layers hide geometry on the positive side only |
| I-09 | Cross-section | Draw a polyline in plan view or choose two wells; a 2D section panel opens with units, layers and field | `POST /api/v1/fields/{id}/section` (engine resample) | AT-3D-09: section values match the field at sampled points |
| I-10 | Depth measurement | Pick two points; shows true distance, horizontal distance and depth difference (VE-corrected) | – | AT-3D-10: measuring two known points returns their true distances (VE removed) within 0.01 m |
| I-11 | Timeline (Phase 3) | Play, pause, step, scrub weekly frames; label "Week n of N"; frames lazy-loaded | `GET /api/v1/fields/{id}?t=` | AT-3D-11: frame n shows week n's field; receptor values match the kernel trajectory |
| I-12 | Realization browser (Phase 2) | Step through realizations; pin up to 3 for comparison; statistics view | Realization manifests | AT-3D-12: stepping shows each realization's seed and ID; pinned views stay synchronised |
| I-13 | Provenance inspection | Inspector tab shows the lineage chain ([DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) §9) with links | `GET /api/v1/provenance/{object_id}` | AT-3D-13: every picked entity shows a complete lineage chain ending at an evidence record or a synthetic generator |
| I-14 | Legends | Auto-generated from layer LUTs with units, ticks, reference lines (limits), data class badge | Manifest `legend` | AT-3D-14: every visible colormapped layer has a legend with units |
| I-15 | Export view | PNG snapshot at 2× with legends, scale bar, VE, provenance footer and SYNTHETIC watermark when applicable; field export (VTI) | – | AT-3D-15: the exported PNG contains legend, scale bar, VE and provenance footer; the VTI file reloads with identical arrays |
| I-16 | Quality profile switch | Settings or automatic downgrade notice | – | AT-3D-16: switching profile changes the render settings without reloading data; automatic downgrades are announced |

## 8. Provenance-aware styling (mandatory)

| Data class | Geometry style | Colour treatment | Badge | Caption rule |
|---|---|---|---|---|
| measured | Solid | Full saturation | M | Source and date in tooltip |
| interpreted | Solid + dashed outline (sections) / stippled tube rings | Full saturation | I | Interpreter and confidence |
| modelled | Smooth surfaces | Scientific LUT | MOD | Method, version, calibration status |
| simulated | Smooth + realization tag | Scientific LUT | SIM | Realization ID, seed |
| synthetic | Normal geometry + **diagonal hatch watermark "SYNTHETIC" across the viewport** | Normal | SYN | Persistent banner: "Synthetic demonstration data — not field measurements" |
| conceptual | Stylised | Desaturated | C | "Conceptual illustration — not model output" |

Additional mandatory labels: "Depth-averaged (analytical model)" on Phase 1 drawdown surfaces; "Fraction of N realizations — not a calibrated probability" on ensemble fraction maps; "Expert-assumed connection scenario" on X-tier scenarios.

## 9. Performance budgets and quality profiles

| Setting | Low-power | Balanced (default) | High |
|---|---|---|---|
| Device pixel ratio cap | 1.0 | 1.5 | 2.0 |
| Max resident field data (GPU) | 16 MB | 64 MB | 192 MB |
| Volume rendering | Off | Off (opt-in per session) | On allowed |
| Isosurfaces | 1 | 2 | 4 |
| Max display grid per volume | 128×128×24 | 192×192×48 | 256×256×96 |
| Interactive sample distance | 2.0 voxels | 1.5 | 1.0 |
| Terrain mesh | 128² | 256² | 512² |
| Antialiasing | Off | Context MSAA if available | MSAA |

**Selection logic**: no WebGL2 ⇒ 2D fallback. `navigator.deviceMemory` ≤ 4 or `hardwareConcurrency` ≤ 4 ⇒ start Low-power. Otherwise Balanced. A runtime frame-time monitor (95th percentile over 3 s) downgrades one level if interaction frames exceed 50 ms (below about 20 fps) and notifies the user. The user's choice is remembered locally.

**Targets** (to be verified on reference hardware, B-3D-01…06): Balanced profile on a laptop integrated GPU at 1920×1080 — interaction at or above 30 fps for surfaces, slices and boreholes on a 128×128×48 scene; at or above 20 fps with a composite volume in High profile; selection feedback within 100 ms; first scene render within 2.5 s after workspace route load on a 20 Mbps connection.

## 10. Fallbacks and failure handling

* **No WebGL2**: show the 2D Plan + Section mode, built from the same fields with Canvas/SVG (Observable Plot), and a message explaining why 3D is unavailable.
* **Context loss**: pause, show "Graphics context lost — rebuilding…", rebuild from cached bundles, restore camera and selection.
* **Artifact failure**: per-layer error state with retry; other layers continue.
* **Memory pressure**: unload hidden layers' GPU resources first, then downgrade the profile.

## 11. Workspace layout

```
┌──────────────────────────────── Top toolbar ─────────────────────────────────┐
│ Cluster ▾ │ Scenario ▾ (A) vs (B) │ Model status ● │ Week ◀ n ▶ │ Export ▾ │ ⚙ │
├──────────────┬───────────────────────────────────────────────┬───────────────┤
│ Left panel   │                                               │ Right panel   │
│ • Layers     │              3D viewport (dominant)           │ • Selected    │
│ • Wells      │   SYNTHETIC watermark (if applicable)         │   entity      │
│ • Boreholes  │   legends ▢   scale bar ▭ VE×5   orientation  │ • Hydraulic   │
│ • Receptors  │                                               │   data        │
│ • Variables  │                                               │ • Uncertainty │
│ • Realization│                                               │ • Provenance  │
├──────────────┴───────────────────────────────────────────────┴───────────────┤
│ Bottom panel: timeline │ pumping schedule (plan) │ receptor margins chart     │
└───────────────────────────────────────────────────────────────────────────────┘
```

Responsive behaviour: at 1280 px and above, all panels show (left 280 px, right 340 px, both collapsible). From 1024 to 1279 px, the panels collapse to icon rails. Below 1024 px, a single column with tabs (View · Layers · Inspector · Timeline). On phones, **view-and-inspect mode**: orbit, select and layers only; editing and cross-section drawing are disabled with an explanation. Visual specification: [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) §5 and [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md).

## 12. Accessibility

* The viewport is focusable with a visible focus ring. All camera actions have keyboard equivalents (I-02).
* The **entity list** (left panel) and **inspector** (right panel) are the accessible equivalent of picking. Selecting in the list highlights and frames the entity in 3D.
* **Text alternative per view**: an auto-generated summary (e.g. "Scenario T15/S0.002/H2: R1 modelled drawdown 0.55 m of 0.55 m limit — binding; R2 0.45 m of 0.45 m — binding") exposed via `aria-describedby` and visible on request.
* Colormaps are CVD-safe (cividis sequential; verified diverging scheme), and legends carry numeric ticks so colour is never the only channel.
* Reduced motion: no camera auto-rotation, instant camera transitions, timeline autoplay off.

## 13. Phase availability matrix

| Capability | Phase 1 (CVS) | Phase 2 | Phase 3 |
|---|---|---|---|
| Terrain, wells, receptors, axes, legends, clip, picking | ✓ | ✓ | ✓ |
| Drawdown surface / contours / envelope / A−B difference | ✓ (analytical, depth-averaged) | ✓ | ✓ |
| Boreholes, water strikes, fractures, units, sections | Synthetic sample only (labelled) | ✓ | ✓ |
| Layered fields, slices, isosurfaces, volume | – | ✓ (MODFLOW 6) | ✓ |
| Realizations and uncertainty statistics | – | ✓ | ✓ |
| Timeline, delayed drawdown, recovery | – | – | ✓ |

## 14. Acceptance tests (summary)

AT-3D-01…16 as listed in §7, plus:

* AT-3D-20: field–receptor consistency (§5).
* AT-3D-21: SYNTHETIC watermark present for synthetic clusters in the viewport and in exported PNGs.
* AT-3D-22: the registry rejects a layer without `data_class`/`source_artifact`.
* AT-3D-23: WebGL2-disabled browser shows the 2D fallback with a message.
* AT-3D-24: Playwright visual-regression snapshots (SwiftShader) of the home view within the agreed pixel tolerance.
* AT-3D-25: performance targets met on reference hardware (B-3D protocol).

## Related documents

[3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) · [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) · [SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md) · [API_SPECIFICATION.md](API_SPECIFICATION.md) · [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) · [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) · [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md)
