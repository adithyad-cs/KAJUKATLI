// Imperative VTK.js scene for the Aquifer 3D workspace (ADR-004; docs/3D_SIMULATION_SPECIFICATION.md).
// Every rendered layer comes from an API artifact (KFB/1 field or feature list) carrying data_class and provenance.
import "@kitware/vtk.js/Rendering/Profiles/Geometry";

import vtkDataArray from "@kitware/vtk.js/Common/Core/DataArray";
import vtkPlane from "@kitware/vtk.js/Common/DataModel/Plane";
import vtkPolyData from "@kitware/vtk.js/Common/DataModel/PolyData";
import vtkCylinderSource from "@kitware/vtk.js/Filters/Sources/CylinderSource";
import vtkSphereSource from "@kitware/vtk.js/Filters/Sources/SphereSource";
import vtkOrientationMarkerWidget from "@kitware/vtk.js/Interaction/Widgets/OrientationMarkerWidget";
import vtkActor from "@kitware/vtk.js/Rendering/Core/Actor";
import vtkAxesActor from "@kitware/vtk.js/Rendering/Core/AxesActor";
import vtkCellPicker from "@kitware/vtk.js/Rendering/Core/CellPicker";
import vtkColorTransferFunction from "@kitware/vtk.js/Rendering/Core/ColorTransferFunction";
import vtkMapper from "@kitware/vtk.js/Rendering/Core/Mapper";
import vtkGenericRenderWindow from "@kitware/vtk.js/Rendering/Misc/GenericRenderWindow";

import { CIVIDIS, DIVERGING, hexToRgb, LAYER_COLORS, TOKENS } from "../../lib/colors";
import type { DecodedField } from "../../lib/kfb";
import { sampleAt } from "../../lib/kfb";
import type { Borehole, ReceptorStatus, Receptor, Well } from "../../lib/types";

export type FieldKind = "drawdown-surface" | "drawdown-envelope" | "difference" | "none";
export type LayerId = "terrain" | "conceptual-layers" | "water-table" | "wells" | "boreholes" | "water-strikes" | "receptors";

export interface SceneData {
  layers: DecodedField;
  fields: Partial<Record<Exclude<FieldKind, "none">, DecodedField>>;
  wells: Well[];
  boreholes: Borehole[];
  receptors: (Receptor & Partial<ReceptorStatus>)[];
}

export interface PickInfo {
  layer: string;
  title: string;
  rows: [string, string][];
  provenance?: Record<string, unknown>;
}

export interface Label {
  id: string;
  text: string;
  x: number;
  y: number;
  visible: boolean;
  tone: "well" | "within" | "binding" | "violated" | "unchecked";
}

export interface ViewState {
  ve: number;
  warp: number;
  field: FieldKind;
  visible: Record<LayerId, boolean>;
  section: { axis: "x" | "y"; value: number } | null;
  pixelRatioCap: number;
  decimate: number;
}

type Actor = ReturnType<typeof vtkActor.newInstance>;

function lut(map: [number, number, number, number][], lo: number, hi: number) {
  const ctf = vtkColorTransferFunction.newInstance();
  for (const [t, r, g, b] of map) ctf.addRGBPoint(lo + t * (hi - lo), r, g, b);
  return ctf;
}

export class AquiferScene {
  private readonly grw: ReturnType<typeof vtkGenericRenderWindow.newInstance>;
  private readonly picker = vtkCellPicker.newInstance();
  private readonly marker: ReturnType<typeof vtkOrientationMarkerWidget.newInstance>;
  private actors: { actor: Actor; layer: string; meta?: unknown }[] = [];
  private data: SceneData | null = null;
  private state: ViewState;
  private zRef = 0;
  private raf = 0;
  private lastCameraKey = "";
  private frameTimes: number[] = [];
  private samplesSinceReport = 0;
  private lastFrame = 0;
  private downAt: [number, number] | null = null;
  private readonly cleanups: (() => void)[] = [];

  constructor(
    private readonly container: HTMLElement,
    initial: ViewState,
    private readonly cb: {
      onPick: (p: PickInfo | null) => void;
      onLabels: (labels: Label[]) => void;
      onFrameStats: (s: { p95_ms: number; mean_ms: number; frames: number }) => void;
      onContextLost: (lost: boolean) => void;
    },
  ) {
    this.state = initial;
    this.grw = vtkGenericRenderWindow.newInstance({ background: [...hexToRgb(TOKENS.ink950), 1] as [number, number, number, number], listenWindowResize: false });
    this.grw.setContainer(container);
    this.resize();
    this.picker.setTolerance(0.004);
    const axes = vtkAxesActor.newInstance();
    this.marker = vtkOrientationMarkerWidget.newInstance({ actor: axes, interactor: this.grw.getInteractor() });
    this.marker.setViewportCorner(vtkOrientationMarkerWidget.Corners.BOTTOM_LEFT);
    this.marker.setViewportSize(0.12);
    this.marker.setEnabled(true);
    const canvas = container.querySelector("canvas");
    if (canvas) {
      const lost = (e: Event) => {
        e.preventDefault();
        this.cb.onContextLost(true);
      };
      const restored = () => {
        this.cb.onContextLost(false);
        this.rebuild();
      };
      canvas.addEventListener("webglcontextlost", lost);
      canvas.addEventListener("webglcontextrestored", restored);
      this.cleanups.push(() => {
        canvas.removeEventListener("webglcontextlost", lost);
        canvas.removeEventListener("webglcontextrestored", restored);
      });
    }
    const down = (e: PointerEvent) => (this.downAt = [e.clientX, e.clientY]);
    const up = (e: PointerEvent) => {
      if (this.downAt && Math.hypot(e.clientX - this.downAt[0], e.clientY - this.downAt[1]) < 4) this.pickAt(e.clientX, e.clientY);
      this.downAt = null;
    };
    container.addEventListener("pointerdown", down);
    container.addEventListener("pointerup", up);
    const ro = new ResizeObserver(() => this.resize());
    ro.observe(container);
    this.cleanups.push(() => {
      container.removeEventListener("pointerdown", down);
      container.removeEventListener("pointerup", up);
      ro.disconnect();
    });
    const loop = (t: number) => {
      this.raf = requestAnimationFrame(loop);
      this.tick(t);
    };
    this.raf = requestAnimationFrame(loop);
  }

  private get renderer() {
    return this.grw.getRenderer();
  }

  private render() {
    this.grw.getRenderWindow().render();
  }

  resize() {
    this.grw.resize();
    const { width, height } = this.container.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, this.state.pixelRatioCap);
    const view = this.grw.getApiSpecificRenderWindow() as unknown as { setSize: (w: number, h: number) => void };
    view.setSize(Math.max(1, Math.floor(width * dpr)), Math.max(1, Math.floor(height * dpr)));
    this.render();
  }

  setData(data: SceneData) {
    this.data = data;
    const base = data.layers.arrays.base_fissured_masl;
    let min = Infinity;
    base?.forEach((v) => (min = Math.min(min, v)));
    this.zRef = Math.floor(min - 20);
    this.rebuild();
    this.home();
  }

  update(patch: Partial<ViewState>) {
    const geometryChanged = ["ve", "warp", "decimate"].some((k) => k in patch && patch[k as keyof ViewState] !== this.state[k as keyof ViewState]);
    this.state = { ...this.state, ...patch };
    if ("pixelRatioCap" in patch) this.resize();
    if (geometryChanged || "field" in patch || "section" in patch) this.rebuild();
    else this.applyVisibility();
    this.render();
  }

  private z(masl: number) {
    return (masl - this.zRef) * this.state.ve;
  }

  private surface(field: DecodedField, z: Float32Array | ((i: number) => number), scalars?: Float32Array) {
    const { nx, ny } = field;
    const step = Math.max(1, this.state.decimate);
    const [ox, oy] = field.manifest.geometry.origin;
    const [sx, sy] = field.manifest.geometry.spacing;
    const cols: number[] = [];
    for (let i = 0; i < nx; i += step) cols.push(i);
    if (cols[cols.length - 1] !== nx - 1) cols.push(nx - 1);
    const rows: number[] = [];
    for (let j = 0; j < ny; j += step) rows.push(j);
    if (rows[rows.length - 1] !== ny - 1) rows.push(ny - 1);
    const pts = new Float32Array(cols.length * rows.length * 3);
    const sc = scalars ? new Float32Array(cols.length * rows.length) : null;
    let k = 0;
    rows.forEach((j) =>
      cols.forEach((i) => {
        const idx = j * nx + i;
        const zv = typeof z === "function" ? z(idx) : (z[idx] ?? 0);
        pts[3 * k] = ox + i * sx;
        pts[3 * k + 1] = oy + j * sy;
        pts[3 * k + 2] = this.z(zv);
        if (sc && scalars) sc[k] = scalars[idx] ?? 0;
        k++;
      }),
    );
    const w = cols.length;
    const polys = new Uint32Array((w - 1) * (rows.length - 1) * 5);
    let p = 0;
    for (let r = 0; r < rows.length - 1; r++)
      for (let c = 0; c < w - 1; c++) {
        const a = r * w + c;
        polys.set([4, a, a + 1, a + w + 1, a + w], p);
        p += 5;
      }
    const pd = vtkPolyData.newInstance();
    pd.getPoints().setData(pts, 3);
    pd.getPolys().setData(polys);
    if (sc) pd.getPointData().setScalars(vtkDataArray.newInstance({ name: "values", values: sc, numberOfComponents: 1 }));
    return pd;
  }

  private add(layer: string, pd: ReturnType<typeof vtkPolyData.newInstance>, opts: { color?: string; opacity?: number; lut?: ReturnType<typeof lut>; clip?: boolean; meta?: unknown; lighting?: boolean }) {
    const mapper = vtkMapper.newInstance();
    mapper.setInputData(pd);
    if (opts.lut) {
      mapper.setLookupTable(opts.lut);
      mapper.setUseLookupTableScalarRange(true);
      mapper.setScalarVisibility(true);
      mapper.setInterpolateScalarsBeforeMapping(true);
    } else mapper.setScalarVisibility(false);
    if (opts.clip && this.state.section) mapper.addClippingPlane(this.sectionPlane(this.state.section));
    const actor = vtkActor.newInstance();
    actor.setMapper(mapper);
    const prop = actor.getProperty();
    if (opts.color) prop.setColor(...hexToRgb(opts.color));
    prop.setOpacity(opts.opacity ?? 1);
    prop.setAmbient(opts.lighting === false ? 1 : 0.25);
    prop.setDiffuse(opts.lighting === false ? 0 : 0.8);
    this.renderer.addActor(actor);
    this.actors.push({ actor, layer, meta: opts.meta });
    return actor;
  }

  private sectionPlane(section: { axis: "x" | "y"; value: number }) {
    // keeps the half with coordinate ≤ value (the cut face looks towards +axis)
    return vtkPlane.newInstance({
      origin: section.axis === "x" ? [section.value, 0, 0] : [0, section.value, 0],
      normal: section.axis === "x" ? [-1, 0, 0] : [0, -1, 0],
    });
  }

  private cylinder(x: number, y: number, zTop: number, zBot: number, radius: number) {
    const src = vtkCylinderSource.newInstance({ resolution: 18, capping: true });
    src.setCenter(x, y, (this.z(zTop) + this.z(zBot)) / 2);
    src.setDirection(0, 0, 1);
    src.setHeight(Math.max(0.01, this.z(zTop) - this.z(zBot)));
    src.setRadius(radius);
    return src.getOutputData();
  }

  private sphere(x: number, y: number, zMasl: number, radius: number) {
    const s = vtkSphereSource.newInstance({ center: [x, y, this.z(zMasl)], radius, thetaResolution: 18, phiResolution: 12 });
    return s.getOutputData();
  }

  rebuild() {
    if (!this.data) return;
    for (const a of this.actors) this.renderer.removeActor(a.actor);
    this.actors = [];
    const { layers, fields, wells, boreholes, receptors } = this.data;
    const L = layers.arrays;
    const bottom = new Float32Array(L.ground_masl!.length).fill(this.zRef);
    // conceptual layer interfaces (conceptual orientation surfaces)
    this.add("terrain", this.surface(layers, L.ground_masl!), { color: TOKENS.basement400, opacity: 0.22, clip: true, meta: { field: layers, array: "ground_masl" } });
    this.add("conceptual-layers", this.surface(layers, L.base_saprolite_masl!), { color: TOKENS.saprolite400, opacity: 0.4, clip: true, meta: { field: layers, array: "base_saprolite_masl" } });
    this.add("conceptual-layers", this.surface(layers, L.base_fissured_masl!), { color: TOKENS.fissure400, opacity: 0.4, clip: true, meta: { field: layers, array: "base_fissured_masl" } });
    this.add("conceptual-layers", this.surface(layers, bottom), { color: TOKENS.basement400, opacity: 0.35, clip: true });
    if (this.state.field === "none") this.add("water-table", this.surface(layers, L.water_table_masl!), { color: TOKENS.aquifer500, opacity: 0.45, clip: true, meta: { field: layers, array: "water_table_masl" } });

    // modelled field: potentiometric surface depressed by warp × drawdown, coloured by the value
    const fk = this.state.field;
    const f = fk !== "none" ? fields[fk] : undefined;
    if (f) {
      const name = f.manifest.display_array;
      const values = f.arrays[name]!;
      const range = f.manifest.legend?.display_range ?? [0, 1];
      const map = fk === "difference" ? DIVERGING : CIVIDIS;
      const wt = L.water_table_masl!;
      const warp = this.state.warp;
      const zfun = (i: number) => (wt[i] ?? 0) - warp * Math.min(Math.max(values[i] ?? 0, fk === "difference" ? -range[1] : 0), range[1]);
      this.add(fk, this.surface(f, zfun, values), { lut: lut(map, range[0], range[1]), clip: true, meta: { field: f, array: name } });
    }

    // section curtain through the conceptual layering (true vertical section of the orientation model)
    if (this.state.section) this.curtain(this.state.section);

    // wells, boreholes, water strikes
    const holeById = new Map(boreholes.map((b) => [b.well_id, b]));
    for (const w of wells) {
      const bh = holeById.get(w.well_id);
      const collar = bh?.collar_masl ?? w.ground_elevation_masl ?? 0;
      this.add("wells", this.cylinder(w.x_m, w.y_m, collar + 6, collar, 9), { color: TOKENS.mineral100, meta: { well: w } });
      this.add("wells", this.cylinder(w.x_m, w.y_m, collar, collar - (w.casing_depth_m ?? 15), 3.2), { color: TOKENS.mineral100, meta: { well: w } });
      this.add("wells", this.cylinder(w.x_m, w.y_m, collar - (w.casing_depth_m ?? 15), collar - (w.total_depth_m ?? 80), 2.2), { color: TOKENS.slate300, meta: { well: w } });
      if (w.pump_depth_m) this.add("wells", this.sphere(w.x_m, w.y_m, collar - w.pump_depth_m, 6), { color: TOKENS.aquifer300, meta: { well: w } });
      if (bh) {
        for (const iv of bh.intervals)
          this.add("boreholes", this.cylinder(w.x_m + 14, w.y_m, collar - iv.from_mbgl, collar - iv.to_mbgl, 5), { color: LAYER_COLORS[iv.unit_code] ?? TOKENS.slate500, meta: { borehole: bh, interval: iv } });
        for (const s of bh.water_strikes) this.add("water-strikes", this.sphere(w.x_m + 14, w.y_m, collar - s.depth_mbgl, 7), { color: TOKENS.aquifer400, meta: { borehole: bh, strike: s } });
      }
    }
    // receptors: marker at ground and status ring at the water table
    for (const r of receptors) {
      const ground = sampleAt(layers, "ground_masl", r.x_m, r.y_m) ?? 600;
      const wt = sampleAt(layers, "water_table_masl", r.x_m, r.y_m) ?? ground - 10;
      const tone = r.status === "violated" ? TOKENS.critical500 : r.status === "binding" ? TOKENS.amber400 : r.status === "unchecked" ? TOKENS.slate300 : TOKENS.aquifer400;
      this.add("receptors", this.sphere(r.x_m, r.y_m, ground + 2, 11), { color: tone, meta: { receptor: r } });
      this.add("receptors", this.cylinder(r.x_m, r.y_m, wt + 0.2, wt - 0.2, 34), { color: tone, opacity: 0.85, meta: { receptor: r } });
      this.add("receptors", this.cylinder(r.x_m, r.y_m, ground, wt, 1.5), { color: tone, meta: { receptor: r } });
    }
    this.applyVisibility();
    this.renderer.resetCameraClippingRange();
    this.render();
  }

  private curtain(section: { axis: "x" | "y"; value: number }) {
    const f = this.data!.layers;
    const { nx, ny } = f;
    const [ox, oy] = f.manifest.geometry.origin;
    const [sx, sy] = f.manifest.geometry.spacing;
    const L = f.arrays;
    const fixed = section.axis === "x" ? Math.round((section.value - ox) / sx) : Math.round((section.value - oy) / sy);
    const n = section.axis === "x" ? ny : nx;
    const idx = (k: number) => (section.axis === "x" ? k * nx + fixed : fixed * nx + k);
    const coord = (k: number): [number, number] => (section.axis === "x" ? [ox + fixed * sx, oy + k * sy] : [ox + k * sx, oy + fixed * sy]);
    const band = (top: (i: number) => number, bot: (i: number) => number, color: string, code: string) => {
      const pts = new Float32Array(n * 2 * 3);
      for (let k = 0; k < n; k++) {
        const [x, y] = coord(k);
        const i = idx(k);
        pts.set([x, y, this.z(top(i)), x, y, this.z(bot(i))], k * 6);
      }
      const polys = new Uint32Array((n - 1) * 5);
      for (let k = 0; k < n - 1; k++) polys.set([4, 2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1], k * 5);
      const pd = vtkPolyData.newInstance();
      pd.getPoints().setData(pts, 3);
      pd.getPolys().setData(polys);
      this.add("conceptual-layers", pd, { color, opacity: 1, lighting: false, meta: { section: code } });
    };
    band((i) => L.ground_masl![i]!, (i) => L.base_saprolite_masl![i]!, TOKENS.saprolite400, "SAP");
    band((i) => L.base_saprolite_masl![i]!, (i) => L.base_fissured_masl![i]!, TOKENS.fissure400, "FIS");
    band((i) => L.base_fissured_masl![i]!, () => this.zRef, TOKENS.basement400, "BAS");
    // water table / depressed head line on the section
    const fk = this.state.field;
    const fld = fk !== "none" ? this.data!.fields[fk] : undefined;
    const vals = fld?.arrays[fld.manifest.display_array];
    const pts = new Float32Array(n * 3);
    for (let k = 0; k < n; k++) {
      const [x, y] = coord(k);
      const i = idx(k);
      const dd = fk === "difference" ? 0 : (vals?.[i] ?? 0);
      pts.set([x, y, this.z((L.water_table_masl![i] ?? 0) - this.state.warp * Math.min(dd, 5)) + 0.5], 3 * k);
    }
    const line = vtkPolyData.newInstance();
    line.getPoints().setData(pts, 3);
    const lines = new Uint32Array(n + 1);
    lines[0] = n;
    for (let k = 0; k < n; k++) lines[k + 1] = k;
    line.getLines().setData(lines);
    this.add("conceptual-layers", line, { color: TOKENS.aquifer300, lighting: false });
  }

  private applyVisibility() {
    const fieldLayers = ["drawdown-surface", "drawdown-envelope", "difference"];
    for (const a of this.actors) {
      const vis = fieldLayers.includes(a.layer) ? true : this.state.visible[a.layer as LayerId] ?? true;
      a.actor.setVisibility(vis);
    }
  }

  private pickAt(clientX: number, clientY: number) {
    const rect = this.container.getBoundingClientRect();
    const view = this.grw.getApiSpecificRenderWindow() as unknown as { getSize: () => [number, number] };
    const [w, h] = view.getSize();
    const x = ((clientX - rect.left) / rect.width) * w;
    const y = h - ((clientY - rect.top) / rect.height) * h;
    this.picker.pick([x, y, 0], this.renderer);
    const hit = this.picker.getActors()[0];
    if (!hit) return this.cb.onPick(null);
    const entry = this.actors.find((a) => a.actor === hit);
    const pos = this.picker.getPickPosition();
    this.cb.onPick(entry ? describe(entry.layer, entry.meta, pos as [number, number, number], this.zRef, this.state.ve) : null);
  }

  // ----- camera
  home() {
    const cam = this.renderer.getActiveCamera();
    this.renderer.resetCamera();
    cam.setViewUp(0, 0, 1);
    const fp = cam.getFocalPoint();
    const d = cam.getDistance();
    cam.setPosition(fp[0] + d * 0.55, fp[1] - d * 0.75, fp[2] + d * 0.55);
    cam.orthogonalizeViewUp();
    this.renderer.resetCamera();
    cam.zoom(1.25);
    this.renderer.resetCameraClippingRange();
    this.render();
  }

  view(kind: "plan" | "south" | "east") {
    const cam = this.renderer.getActiveCamera();
    this.renderer.resetCamera();
    const fp = cam.getFocalPoint();
    const d = cam.getDistance();
    if (kind === "plan") {
      cam.setPosition(fp[0], fp[1], fp[2] + d);
      cam.setViewUp(0, 1, 0);
    } else if (kind === "south") {
      cam.setPosition(fp[0], fp[1] - d, fp[2]);
      cam.setViewUp(0, 0, 1);
    } else {
      cam.setPosition(fp[0] + d, fp[1], fp[2]);
      cam.setViewUp(0, 0, 1);
    }
    this.renderer.resetCamera();
    this.renderer.resetCameraClippingRange();
    this.render();
  }

  key(k: string): boolean {
    const cam = this.renderer.getActiveCamera();
    const map: Record<string, () => void> = {
      ArrowLeft: () => cam.azimuth(-6),
      ArrowRight: () => cam.azimuth(6),
      ArrowUp: () => {
        cam.elevation(5);
        cam.orthogonalizeViewUp();
      },
      ArrowDown: () => {
        cam.elevation(-5);
        cam.orthogonalizeViewUp();
      },
      "+": () => cam.zoom(1.12),
      "=": () => cam.zoom(1.12),
      "-": () => cam.zoom(1 / 1.12),
      r: () => this.home(),
      p: () => this.view("plan"),
      x: () => this.view("south"),
      y: () => this.view("east"),
    };
    const fn = map[k] ?? map[k.toLowerCase()];
    if (!fn) return false;
    fn();
    this.renderer.resetCameraClippingRange();
    this.render();
    return true;
  }

  // ----- per-frame: labels and frame statistics
  private tick(t: number) {
    if (!this.data) return;
    const cam = this.renderer.getActiveCamera();
    const key = `${cam.getPosition().join(",")}|${cam.getFocalPoint().join(",")}|${this.container.clientWidth}x${this.container.clientHeight}|${this.state.ve}`;
    const prev = this.lastFrame;
    this.lastFrame = t;
    if (key !== this.lastCameraKey) {
      // interval between this animation frame and the previous one, sampled only while the view is changing
      if (prev && this.lastCameraKey) {
        this.frameTimes.push(t - prev);
        if (this.frameTimes.length > 180) this.frameTimes.shift();
        this.samplesSinceReport++;
      }
      this.lastCameraKey = key;
      this.projectLabels();
      if (this.frameTimes.length >= 10 && this.samplesSinceReport >= 10) {
        this.samplesSinceReport = 0;
        const sorted = [...this.frameTimes].sort((a, b) => a - b);
        this.cb.onFrameStats({
          p95_ms: sorted[Math.floor(0.95 * (sorted.length - 1))] ?? 0,
          mean_ms: sorted.reduce((a, b) => a + b, 0) / sorted.length,
          frames: sorted.length,
        });
      }
    }
  }

  private projectLabels() {
    if (!this.data) return;
    const { width, height } = this.container.getBoundingClientRect();
    const aspect = width / Math.max(1, height);
    const out: Label[] = [];
    const push = (id: string, text: string, x: number, y: number, zMasl: number, tone: Label["tone"], visible: boolean) => {
      const [nx, ny, nz] = this.renderer.worldToNormalizedDisplay(x, y, this.z(zMasl), aspect);
      out.push({ id, text, x: (nx ?? 0) * width, y: (1 - (ny ?? 0)) * height, visible: visible && (nz ?? 2) < 1 && (nz ?? -2) > -1 && (nx ?? -1) >= 0 && (nx ?? 2) <= 1, tone });
    };
    const holes = new Map(this.data.boreholes.map((b) => [b.well_id, b]));
    for (const w of this.data.wells) push(w.well_id, w.name, w.x_m, w.y_m, (holes.get(w.well_id)?.collar_masl ?? 600) + 14, "well", this.state.visible.wells);
    for (const r of this.data.receptors) {
      const ground = sampleAt(this.data.layers, "ground_masl", r.x_m, r.y_m) ?? 600;
      const tone = (r.status ?? "within") as Label["tone"];
      push(r.receptor_id, `${r.name}${r.status ? ` · ${r.status}` : ""}`, r.x_m, r.y_m, ground + 16, tone, this.state.visible.receptors);
    }
    this.cb.onLabels(out);
  }

  dispose() {
    cancelAnimationFrame(this.raf);
    this.cleanups.forEach((c) => c());
    this.marker.setEnabled(false);
    // vtk.js deletes its objects but leaves the WebGL context to garbage collection; release it explicitly so only one
    // context exists at a time (ADR-004) and repeated visits cannot accumulate contexts.
    const view = this.grw.getApiSpecificRenderWindow() as unknown as { getCanvas?: () => HTMLCanvasElement | null };
    const canvas = view.getCanvas?.() ?? null;
    const gl = (canvas?.getContext("webgl2") ?? null) as WebGL2RenderingContext | null;
    this.grw.delete();
    gl?.getExtension("WEBGL_lose_context")?.loseContext();
  }
}

function describe(layer: string, meta: unknown, pos: [number, number, number], zRef: number, ve: number): PickInfo | null {
  const m = (meta ?? {}) as Record<string, unknown>;
  const trueZ = pos[2] / ve + zRef;
  if (m.well) {
    const w = m.well as Well;
    return {
      layer,
      title: `Well ${w.name}`,
      rows: [
        ["Participant", w.owner_alias],
        ["Pump rate × hours", `${w.pump_rate_m3_per_h} m³/h × ${w.allowed_hours_per_week} h/week`],
        ["Capacity", `${w.capacity_m3_per_week} m³/week`],
        ["Casing / total depth", `${w.casing_depth_m} m / ${w.total_depth_m} m below ground`],
        ["Pump depth", `${w.pump_depth_m} m below ground`],
        ["Data class", w.data_class],
      ],
    };
  }
  if (m.borehole) {
    const b = m.borehole as Borehole;
    const iv = m.interval as Borehole["intervals"][0] | undefined;
    const st = m.strike as Borehole["water_strikes"][0] | undefined;
    return {
      layer,
      title: `Borehole log ${b.name}`,
      rows: [
        ...(iv ? ([["Interval", `${iv.from_mbgl}–${iv.to_mbgl} m below ground`], ["Unit", iv.unit_name]] as [string, string][]) : []),
        ...(st ? ([["Water strike", `${st.depth_mbgl} m below ground`], ["Note", st.note]] as [string, string][]) : []),
        ["Static water level", `${b.static_water_level_mbgl} m below ground`],
        ["Data class", `${b.data_class} (sampled from the conceptual layering; not a field record)`],
      ],
    };
  }
  if (m.receptor) {
    const r = m.receptor as Receptor & Partial<ReceptorStatus>;
    return {
      layer,
      title: `Receptor ${r.name}`,
      rows: [
        ["Status", r.status ?? "–"],
        ["Protected limit", `${r.protected_limit_m} m`],
        ["Baseline drawdown", `${r.baseline_drawdown_m} m`],
        ["Worst modelled drawdown", r.worst_drawdown_m !== undefined ? `${r.worst_drawdown_m.toFixed(3)} m` : "–"],
        ["Threshold source", r.threshold_source ?? "missing"],
        ["Data class", r.data_class],
      ],
    };
  }
  if (m.field) {
    const f = m.field as DecodedField;
    const name = (m.array as string) ?? f.manifest.display_array;
    const v = sampleAt(f, name, pos[0], pos[1]);
    const units = f.manifest.arrays.find((a) => a.name === name)?.units ?? "";
    return {
      layer,
      title: f.manifest.legend?.title ?? f.manifest.kind,
      rows: [
        ["Location (local m)", `x ${pos[0].toFixed(0)}, y ${pos[1].toFixed(0)}`],
        [name, v === null ? "–" : `${v.toFixed(units === "m" ? 4 : 2)} ${units}`],
        ["Elevation of pick (true)", `${trueZ.toFixed(1)} m asl`],
        ["Data class", f.manifest.data_class],
      ],
      provenance: f.manifest.provenance,
    };
  }
  if (m.section) return { layer, title: "Section through the conceptual layering", rows: [["Unit", String(m.section)], ["Data class", "conceptual (orientation model, not interpreted)"]] };
  return null;
}
