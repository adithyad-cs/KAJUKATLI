// The landing hero's three.js scene: a cutaway block of the CALC-01 software-test benchmark cluster, built from the engine's
// exported surfaces, wells and modelled drawdown (heroData.ts). Plain class: React only mounts it (HeroScene.tsx).
// Layering is conceptual; wells and receptors are software-test values; drawdown is modelled (exaggerated for display); all motion
// (shimmer, pumping pulses, particles drifting to the pumping well) is illustrative and captioned as such.
import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";

import type { QualityProfile } from "../../lib/capabilities";
import { TOKENS } from "../../lib/colors";
import {
  columnAt,
  CUT,
  displayedWaterLevel,
  elevationToSceneY,
  fromScene,
  inCut,
  isExposed,
  isPumping,
  LAYERS,
  receptorId,
  SCALE,
  toScene,
  VERTICAL_EXAGGERATION,
  wellId,
  type HeroObjectId,
  type HeroReceptor,
  type HeroSceneData,
  type HeroWell,
  type LayerId,
} from "./heroData";
import { bumpTexture, grainTexture, plotsTexture, waterNormalTexture } from "./heroTextures";
import { easeOutBack, smoothstep, staggerProgress, TIMELINE, windowProgress } from "./heroTimeline";

const X0 = -150;
const X1 = 850;
const Y0 = -380;
const Y1 = 620;
const VS = SCALE * VERTICAL_EXAGGERATION; // scene units per vertical metre

type V2 = [number, number];
interface Face {
  a: V2;
  b: V2;
  normal: V2; // scene x/z
}

const L_FACES: Face[] = [
  { a: [X0, Y0], b: [X1, Y0], normal: [0, 1] }, // south
  { a: [X1, Y0], b: [X1, CUT.minY], normal: [1, 0] }, // east, below the cut
  { a: [X0, Y1], b: [CUT.minX, Y1], normal: [0, -1] }, // north, west of the cut
  { a: [X0, Y0], b: [X0, Y1], normal: [-1, 0] }, // west
  { a: [CUT.minX, CUT.minY], b: [CUT.minX, Y1], normal: [1, 0] }, // cut face looking east
  { a: [CUT.minX, CUT.minY], b: [X1, CUT.minY], normal: [0, -1] }, // cut face looking north
];
const Q_FACES: Face[] = [
  { a: [X1, CUT.minY], b: [X1, Y1], normal: [1, 0] },
  { a: [CUT.minX, Y1], b: [X1, Y1], normal: [0, -1] },
  { a: [CUT.minX, CUT.minY], b: [CUT.minX, Y1], normal: [-1, 0] },
  { a: [CUT.minX, CUT.minY], b: [X1, CUT.minY], normal: [0, 1] },
];

const STRATA: LayerId[] = ["soil", "saprolite", "fissured", "basement"];

const color = (hex: string) => new THREE.Color(hex);
const PALETTE = {
  soil: color(TOKENS.saprolite400).lerp(color(TOKENS.ink950), 0.55),
  saprolite: color(TOKENS.saprolite400),
  fissured: color(TOKENS.fissure400),
  basement: color(TOKENS.basement400).lerp(color(TOKENS.ink950), 0.2),
  water: color(TOKENS.aquifer400),
  waterLight: color(TOKENS.aquifer300),
  waterDeep: color(TOKENS.aquifer500),
  highlight: color(TOKENS.aquifer300),
  line: color(TOKENS.slate700),
  steel: color(TOKENS.mineral100),
  steelDark: color(TOKENS.slate500),
  pump: color(TOKENS.slate300),
  marker: color(TOKENS.mineral50),
  fracture: color(TOKENS.ink950),
  dark: color(TOKENS.ink950),
};

function rng(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), a | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const noRaycast = () => undefined;
const damp = (c: number, g: number, l: number, dt: number) => g + (c - g) * Math.exp(-l * dt);

interface Buf {
  pos: number[];
  nor: number[];
  uv: number[];
  idx: number[];
  extra?: number[]; // per-vertex aDd (drawdown display offset, scene units)
}
const newBuf = (extra = false): Buf => ({ pos: [], nor: [], uv: [], idx: [], ...(extra ? { extra: [] } : {}) });

function toGeometry(b: Buf): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(b.pos, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(b.nor, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(b.uv, 2));
  if (b.extra) g.setAttribute("aDd", new THREE.Float32BufferAttribute(b.extra, 1));
  g.setIndex(b.idx);
  g.computeBoundingSphere();
  return g;
}

/** Shader patch: vertices move down by aDd × uDd (the robust plan's drawdown, animated in during the intro). */
function patchDrawdown(m: THREE.Material, uDd: { value: number }, ripple?: Record<string, { value: unknown }>) {
  m.onBeforeCompile = (shader) => {
    shader.uniforms.uDd = uDd;
    if (ripple) Object.assign(shader.uniforms, ripple);
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nattribute float aDd;\nuniform float uDd;\nvarying vec3 vWPos;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\ntransformed.y -= aDd * uDd;\nvWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;");
    if (ripple) {
      shader.fragmentShader = shader.fragmentShader
        .replace("#include <common>", "#include <common>\nvarying vec3 vWPos;\nuniform vec3 uPointer;\nuniform float uRippleT;\nuniform float uRippleOn;")
        .replace(
          "#include <emissivemap_fragment>",
          [
            "#include <emissivemap_fragment>",
            "float rd = distance(vWPos.xz, uPointer.xz);",
            "float rr = uRippleT * 0.85;",
            "float ring = uRippleOn * exp(-uRippleT * 1.7) * smoothstep(0.07, 0.0, abs(rd - rr));",
            "totalEmissiveRadiance += vec3(0.50, 0.82, 0.78) * ring * 1.3;",
          ].join("\n"),
        );
    }
  };
  m.customProgramCacheKey = () => (ripple ? "kuan-dd-ripple" : "kuan-dd");
}

/** Orient a vertical strip so its triangles face `normal`. */
function stripIndices(b: Buf, start: number, n: number, flip: boolean) {
  for (let i = 0; i < n; i++) {
    const p0 = start + i * 2;
    const q0 = p0 + 1;
    const p1 = p0 + 2;
    const q1 = p0 + 3;
    if (!flip) b.idx.push(p0, q0, p1, p1, q0, q1);
    else b.idx.push(p0, p1, q0, p1, q1, q0);
  }
}

function faceFlip(face: Face): boolean {
  // (down) × (along) must point along the outward normal
  const along = new THREE.Vector3(face.b[0] - face.a[0], 0, -(face.b[1] - face.a[1])).normalize();
  const n = new THREE.Vector3(0, -1, 0).cross(along);
  return n.dot(new THREE.Vector3(face.normal[0], 0, face.normal[1])) < 0;
}

interface WellView {
  data: HeroWell;
  id: HeroObjectId;
  exposed: boolean;
  pumping: boolean;
  head: THREE.Mesh;
  headMat: THREE.MeshStandardMaterial;
  column: THREE.Group | null;
  columnMats: THREE.MeshStandardMaterial[];
  xray: THREE.Mesh;
  xrayMat: THREE.MeshBasicMaterial;
  pulse: THREE.Mesh | null;
  pulseMat: THREE.MeshBasicMaterial | null;
  glow: number;
  xrayOpacity: number;
}

interface ReceptorView {
  data: HeroReceptor;
  id: HeroObjectId;
  mat: THREE.MeshStandardMaterial;
  glow: number;
}

export interface HeroAnchor {
  key: string;
  position: THREE.Vector3;
  normal?: THREE.Vector3;
}

export interface WorldUpdate {
  t: number;
  dt: number;
  introT: number;
  animate: boolean; // autoplay motion (off when paused or reduced motion)
  reduced: boolean;
  diveK: number;
}

export class HeroWorld {
  readonly root = new THREE.Group();
  /** Everything but the lights: hidden until its shaders have compiled (HeroRuntime). */
  readonly content = new THREE.Group();
  readonly anchors: HeroAnchor[] = [];
  readonly divePoint: THREE.Vector3;
  readonly diveDeep: THREE.Vector3;

  private readonly data: HeroSceneData;
  private readonly textures: THREE.Texture[] = [];
  private readonly layerMats = new Map<LayerId, THREE.MeshStandardMaterial>();
  private readonly layerGlow = new Map<LayerId, number>();
  private readonly interfaceMats: THREE.MeshBasicMaterial[] = [];
  private readonly quadrant = new THREE.Group();
  private readonly quadrantMats: THREE.MeshStandardMaterial[] = [];
  private readonly terrainMat: THREE.MeshStandardMaterial;
  private readonly fractureMat: THREE.LineBasicMaterial;
  private readonly ghostMat: THREE.LineDashedMaterial;
  private readonly sheetGroup = new THREE.Group();
  private readonly sheetMat: THREE.MeshStandardMaterial;
  private readonly volumeMat: THREE.MeshBasicMaterial;
  private readonly ribbonMat: THREE.MeshBasicMaterial;
  private readonly tintMat: THREE.MeshBasicMaterial;
  private readonly uDd = { value: 0 };
  private readonly ripple = { uPointer: { value: new THREE.Vector3() }, uRippleT: { value: 10 }, uRippleOn: { value: 0 } };
  private readonly waterNormal: THREE.Texture;
  private readonly wells: WellView[] = [];
  private readonly receptors: ReceptorView[] = [];
  private readonly particles: { points: THREE.Points; mat: THREE.PointsMaterial; pos: Float32Array; vel: Float32Array; age: Float32Array } | null = null;
  private readonly segTop: THREE.Vector3;
  private readonly segBottom: THREE.Vector3;
  private readonly focusLight: THREE.PointLight | null = null;
  private readonly keyLight: THREE.DirectionalLight;
  private hover: HeroObjectId | null = null;
  private hoverPoint: THREE.Vector3 | null = null;
  private highlight: HeroObjectId | null = null;
  private selected: HeroObjectId | null = null;
  private aquiferGlow = 0;
  private terrainGlow = 0;
  private settleFrames = 0;
  fogDensity = 0.06;

  constructor(data: HeroSceneData, quality: QualityProfile) {
    this.data = data;
    performance.mark("kuan:hero-textures:start");
    const grain = grainTexture();
    const bump = bumpTexture();
    const plots = plotsTexture();
    const terrainBump = bump.clone();
    terrainBump.repeat.set(10, 10);
    terrainBump.needsUpdate = true;
    this.waterNormal = waterNormalTexture();
    this.waterNormal.repeat.set(3, 3);
    this.textures.push(grain, bump, plots, terrainBump, this.waterNormal);
    performance.measure("kuan:hero-textures", "kuan:hero-textures:start");

    const shadows = quality !== "low";
    const faceSamples = quality === "low" ? 20 : 40; // per 500 m

    // ------------------------------------------------------------------ lights
    const hemi = new THREE.HemisphereLight(0xdfe7ea, 0x20262c, 0.55);
    this.keyLight = new THREE.DirectionalLight(0xfff3e4, 2.3);
    this.keyLight.position.set(8, 14, 8);
    this.keyLight.castShadow = shadows;
    if (shadows) {
      const s = this.keyLight.shadow;
      s.mapSize.set(quality === "high" ? 2048 : 1024, quality === "high" ? 2048 : 1024);
      Object.assign(s.camera, { left: -10, right: 10, top: 10, bottom: -10, near: 1, far: 50 });
      s.camera.updateProjectionMatrix();
      s.bias = -0.0004;
      s.normalBias = 0.03;
    }
    const rim = new THREE.DirectionalLight(0x9fc7d6, 0.65);
    rim.position.set(-10, 5, 10);
    const fill = new THREE.DirectionalLight(0xcfd8dc, 0.4);
    fill.position.set(7, 3, -11);
    this.root.add(hemi, this.keyLight, rim, fill);
    if (quality !== "low") {
      this.focusLight = new THREE.PointLight(0xf4efe4, 0, 3.6, 2);
      this.root.add(this.focusLight);
    }

    // ------------------------------------------------------------------ terrain top (L block + cut quarter)
    this.terrainMat = new THREE.MeshStandardMaterial({ map: plots, bumpMap: terrainBump, bumpScale: 0.5, roughness: 0.95, metalness: 0 });
    const n = quality === "low" ? 41 : 81;
    const terrainL = new THREE.Mesh(this.terrainGeometry(n, false), this.terrainMat);
    terrainL.receiveShadow = shadows;
    terrainL.userData.heroId = "ground";
    this.root.add(terrainL);

    // ------------------------------------------------------------------ strata faces of the L block
    const bufs = new Map<LayerId, Buf>(STRATA.map((id) => [id, newBuf()]));
    const interfaces = [0, 1, 2, 3, 4].map(() => newBuf());
    const ribbon = newBuf(true);
    const tint = newBuf(true);
    for (const face of L_FACES) this.addFace(face, faceSamples, bufs, interfaces, ribbon, tint);
    for (const id of STRATA) {
      const meta = LAYERS.find((l) => l.id === id)!;
      const mat = new THREE.MeshStandardMaterial({ color: PALETTE[id as keyof typeof PALETTE].clone(), map: grain, bumpMap: bump, bumpScale: 0.6, roughness: id === "basement" ? 0.82 : 0.92, metalness: 0 });
      mat.userData.base = PALETTE[id as keyof typeof PALETTE].clone();
      this.layerMats.set(id, mat);
      this.layerGlow.set(id, 0);
      const mesh = new THREE.Mesh(toGeometry(bufs.get(id)!), mat);
      mesh.receiveShadow = shadows;
      mesh.castShadow = shadows;
      mesh.userData.heroId = meta.id;
      this.root.add(mesh);
    }
    this.layerGlow.set("ground", 0);
    interfaces.forEach((b) => {
      const mat = new THREE.MeshBasicMaterial({ color: PALETTE.line.clone(), transparent: true, opacity: 0, depthWrite: false });
      this.interfaceMats.push(mat);
      const mesh = new THREE.Mesh(toGeometry(b), mat);
      mesh.raycast = noRaycast;
      this.root.add(mesh);
    });
    this.ribbonMat = new THREE.MeshBasicMaterial({ color: PALETTE.waterLight.clone(), transparent: true, opacity: 0, depthWrite: false });
    patchDrawdown(this.ribbonMat, this.uDd);
    const ribbonMesh = new THREE.Mesh(toGeometry(ribbon), this.ribbonMat);
    ribbonMesh.raycast = noRaycast;
    this.tintMat = new THREE.MeshBasicMaterial({ color: PALETTE.waterDeep.clone(), transparent: true, opacity: 0, depthWrite: false });
    patchDrawdown(this.tintMat, this.uDd);
    const tintMesh = new THREE.Mesh(toGeometry(tint), this.tintMat);
    tintMesh.raycast = noRaycast;
    this.root.add(ribbonMesh, tintMesh);

    // ------------------------------------------------------------------ conceptual fracture line work
    this.fractureMat = new THREE.LineBasicMaterial({ color: PALETTE.fracture.clone(), transparent: true, opacity: 0 });
    const fractures = new THREE.LineSegments(this.fractureGeometry(quality === "low" ? 50 : 95), this.fractureMat);
    fractures.raycast = noRaycast;
    this.root.add(fractures);

    // ------------------------------------------------------------------ the quarter that lifts away (intro B)
    const qbufs = new Map<LayerId, Buf>(STRATA.map((id) => [id, newBuf()]));
    for (const face of Q_FACES) this.addFace(face, faceSamples, qbufs, null, null, null);
    for (const id of STRATA) {
      const mat = this.layerMats.get(id)!.clone();
      this.quadrantMats.push(mat);
      const mesh = new THREE.Mesh(toGeometry(qbufs.get(id)!), mat);
      mesh.castShadow = shadows;
      mesh.raycast = noRaycast;
      this.quadrant.add(mesh);
    }
    const qTop = this.terrainMat.clone();
    this.quadrantMats.push(qTop);
    const terrainQ = new THREE.Mesh(this.terrainGeometry(n, true), qTop);
    terrainQ.castShadow = shadows;
    terrainQ.raycast = noRaycast;
    const qBottomMat = this.layerMats.get("basement")!.clone();
    this.quadrantMats.push(qBottomMat);
    const qBottom = new THREE.Mesh(this.flatGeometry(CUT.minX, X1, CUT.minY, Y1, data.layers.bottom_masl), qBottomMat);
    qBottom.raycast = noRaycast;
    this.quadrant.add(terrainQ, qBottom);
    this.root.add(this.quadrant);

    // dashed outline of the removed quarter (cutaway convention), shown once it has lifted away
    const ghostPts: THREE.Vector3[] = [];
    const polyline = (pts: [number, number, number][]) => {
      for (let i = 0; i < pts.length - 1; i++) ghostPts.push(new THREE.Vector3(...toScene(...pts[i]!)), new THREE.Vector3(...toScene(...pts[i + 1]!)));
    };
    const along = (a: V2, b: V2, z: (x: number, y: number) => number) =>
      polyline(
        Array.from({ length: 21 }, (_, i) => {
          const x = a[0] + ((b[0] - a[0]) * i) / 20;
          const y = a[1] + ((b[1] - a[1]) * i) / 20;
          return [x, y, z(x, y)] as [number, number, number];
        }),
      );
    const ground = (x: number, y: number) => columnAt(data, x, y).ground;
    const bottom = () => data.layers.bottom_masl;
    along([X1, CUT.minY], [X1, Y1], ground);
    along([CUT.minX, Y1], [X1, Y1], ground);
    along([X1, CUT.minY], [X1, Y1], bottom);
    along([CUT.minX, Y1], [X1, Y1], bottom);
    polyline([
      [X1, Y1, ground(X1, Y1)],
      [X1, Y1, data.layers.bottom_masl],
    ]);
    this.ghostMat = new THREE.LineDashedMaterial({ color: PALETTE.pump.clone(), dashSize: 0.09, gapSize: 0.07, transparent: true, opacity: 0, depthWrite: false });
    const ghost = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(ghostPts), this.ghostMat);
    ghost.computeLineDistances();
    ghost.raycast = noRaycast;
    this.root.add(ghost);

    // ------------------------------------------------------------------ water table sheet and aquifer volume (cut)
    this.sheetMat = new THREE.MeshStandardMaterial({
      color: PALETTE.water.clone(),
      transparent: true,
      opacity: 0,
      roughness: 0.2,
      metalness: 0,
      normalMap: this.waterNormal,
      normalScale: new THREE.Vector2(0.35, 0.35),
      side: THREE.DoubleSide,
      emissive: PALETTE.highlight.clone(),
      emissiveIntensity: 0,
    });
    patchDrawdown(this.sheetMat, this.uDd, this.ripple);
    const sheet = new THREE.Mesh(this.sheetGeometry(quality === "low" ? 21 : 41), this.sheetMat);
    sheet.userData.heroId = "aquifer";
    sheet.renderOrder = 3;
    this.volumeMat = new THREE.MeshBasicMaterial({ color: PALETTE.waterLight.clone(), transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide });
    patchDrawdown(this.volumeMat, this.uDd);
    const volume = new THREE.Mesh(this.volumeGeometry(quality === "low" ? 21 : 41), this.volumeMat);
    volume.raycast = noRaycast;
    volume.renderOrder = 2;
    this.sheetGroup.add(volume, sheet);
    this.root.add(this.sheetGroup);

    // ------------------------------------------------------------------ wells and receptors
    for (const w of data.wells) this.wells.push(this.buildWell(w, shadows));
    for (const r of data.receptors) this.receptors.push(this.buildReceptor(r));

    // ------------------------------------------------------------------ dive target and particles (W4, pumping)
    const w4 = data.wells.find((w) => isExposed(w) && isPumping(w)) ?? data.wells[0]!;
    const c4 = columnAt(data, w4.x_m, w4.y_m);
    const [sx, , sz] = toScene(w4.x_m, w4.y_m, 0);
    this.divePoint = new THREE.Vector3(sx, elevationToSceneY(displayedWaterLevel(c4)) + 0.15, sz);
    this.diveDeep = new THREE.Vector3(sx + 0.25, elevationToSceneY((c4.baseSaprolite + c4.baseFissured) / 2), sz - 0.25);
    this.segTop = new THREE.Vector3(sx, elevationToSceneY(w4.collar_masl - w4.casing_depth_m), sz);
    this.segBottom = new THREE.Vector3(sx, elevationToSceneY(Math.max(c4.baseFissured, w4.collar_masl - w4.total_depth_m)), sz);
    if (quality !== "low") this.particles = this.buildParticles(quality === "high" ? 420 : 220);

    for (const o of [...this.root.children]) if (!(o as THREE.Light).isLight) this.content.add(o);
    this.root.add(this.content);

    // ------------------------------------------------------------------ label anchors
    // Layer labels sit on the cut face that looks north, next to the block's front edge, and read outwards.
    const faceX = CUT.maxX - 8;
    const cf = columnAt(data, faceX, CUT.minY);
    const mid = (a: number, b: number) => elevationToSceneY((a + b) / 2);
    const fx = toScene(faceX, CUT.minY, 0);
    const nNorth = new THREE.Vector3(0, 0, -1);
    this.anchors.push(
      { key: "layer:soil", position: new THREE.Vector3(fx[0], mid(cf.ground, cf.baseSoil), fx[2] - 0.01), normal: nNorth },
      { key: "layer:saprolite", position: new THREE.Vector3(fx[0], mid(cf.baseSoil, cf.baseSaprolite), fx[2] - 0.01), normal: nNorth },
      { key: "layer:fissured", position: new THREE.Vector3(fx[0], mid(cf.baseSaprolite, cf.baseFissured), fx[2] - 0.01), normal: nNorth },
      { key: "layer:basement", position: new THREE.Vector3(fx[0], mid(cf.baseFissured, cf.bottom), fx[2] - 0.01), normal: nNorth },
    );
    const wx = 470;
    const wy = 520;
    const cw = columnAt(data, wx, wy);
    const pw = toScene(wx, wy, displayedWaterLevel(cw));
    this.anchors.push({ key: "layer:water", position: new THREE.Vector3(...pw) });
    for (const w of data.wells) {
      const [x, y, z] = toScene(w.x_m, w.y_m, w.collar_masl);
      this.anchors.push({ key: wellId(w), position: new THREE.Vector3(x, y + 0.36, z) });
    }
    for (const r of data.receptors) {
      const c = columnAt(data, r.x_m, r.y_m);
      const [x, y, z] = toScene(r.x_m, r.y_m, c.ground);
      this.anchors.push({ key: receptorId(r), position: new THREE.Vector3(x, y + 0.36, z) });
    }
  }

  // ------------------------------------------------------------------------------------------------ geometry
  private terrainGeometry(n: number, cut: boolean): THREE.BufferGeometry {
    const b = newBuf();
    const step = (X1 - X0) / (n - 1);
    for (let j = 0; j < n; j++) {
      for (let i = 0; i < n; i++) {
        const x = X0 + i * step;
        const y = Y0 + j * step;
        const p = toScene(x, y, columnAt(this.data, x, y).ground);
        b.pos.push(...p);
        b.nor.push(0, 1, 0);
        b.uv.push(i / (n - 1), j / (n - 1));
      }
    }
    for (let j = 0; j < n - 1; j++) {
      for (let i = 0; i < n - 1; i++) {
        const xc = X0 + (i + 0.5) * step;
        const yc = Y0 + (j + 0.5) * step;
        if (inCut(xc, yc) !== cut) continue;
        const a = j * n + i;
        const bb = a + 1;
        const c = a + n;
        const d = c + 1;
        b.idx.push(a, bb, c, bb, d, c);
      }
    }
    const g = toGeometry(b);
    g.computeVertexNormals();
    return g;
  }

  private flatGeometry(xa: number, xb: number, ya: number, yb: number, z: number): THREE.BufferGeometry {
    const b = newBuf();
    for (const [x, y] of [
      [xa, ya],
      [xb, ya],
      [xa, yb],
      [xb, yb],
    ] as V2[]) {
      b.pos.push(...toScene(x, y, z));
      b.nor.push(0, -1, 0);
      b.uv.push((x - xa) / 100, (y - ya) / 100);
    }
    b.idx.push(0, 2, 1, 1, 2, 3);
    return toGeometry(b);
  }

  private addFace(face: Face, perHalfKm: number, layers: Map<LayerId, Buf>, interfaces: Buf[] | null, ribbon: Buf | null, tint: Buf | null) {
    const len = Math.hypot(face.b[0] - face.a[0], face.b[1] - face.a[1]);
    const n = Math.max(4, Math.round((len / 500) * perHalfKm));
    const flip = faceFlip(face);
    const off = (d: number): [number, number] => [face.normal[0] * d, face.normal[1] * d];
    const starts = new Map<Buf, number>();
    const all = [...layers.values(), ...(interfaces ?? []), ...(ribbon ? [ribbon] : []), ...(tint ? [tint] : [])];
    for (const b of all) starts.set(b, b.pos.length / 3);
    for (let i = 0; i <= n; i++) {
      const t = i / n;
      const x = face.a[0] + (face.b[0] - face.a[0]) * t;
      const y = face.a[1] + (face.b[1] - face.a[1]) * t;
      const c = columnAt(this.data, x, y);
      const lv = [c.ground, c.baseSoil, c.baseSaprolite, c.baseFissured, c.bottom];
      const u = (t * len) / 100;
      const push = (b: Buf, z: number, d: number, extra?: number) => {
        const [ox, oz] = off(d);
        const p = toScene(x, y, z);
        b.pos.push(p[0] + ox, p[1], p[2] + oz);
        b.nor.push(face.normal[0], 0, face.normal[1]);
        b.uv.push(u, z / 25);
        if (b.extra) b.extra.push(extra ?? 0);
      };
      STRATA.forEach((id, k) => {
        const b = layers.get(id)!;
        push(b, lv[k]!, 0);
        push(b, lv[k + 1]!, 0);
      });
      interfaces?.forEach((b, k) => {
        const z = lv[k]!;
        push(b, z + 0.3, 0.006);
        push(b, z - 0.3, 0.006);
      });
      const wl = displayedWaterLevel(c);
      const dd = (c.waterTable - wl) * VS; // display offset in scene units
      if (ribbon) {
        push(ribbon, c.waterTable + 0.32, 0.008, dd);
        push(ribbon, c.waterTable - 0.32, 0.008, dd);
      }
      if (tint) {
        push(tint, c.waterTable, 0.004, dd);
        push(tint, c.baseFissured, 0.004, 0);
      }
    }
    for (const b of all) stripIndices(b, starts.get(b)!, n, flip);
  }

  private gridOverCut(n: number, z: (c: ReturnType<typeof columnAt>) => number, dd: boolean): Buf {
    const b = newBuf(true);
    for (let j = 0; j < n; j++) {
      for (let i = 0; i < n; i++) {
        const x = CUT.minX + ((CUT.maxX - CUT.minX) * i) / (n - 1);
        const y = CUT.minY + ((CUT.maxY - CUT.minY) * j) / (n - 1);
        const c = columnAt(this.data, x, y);
        b.pos.push(...toScene(x, y, z(c)));
        b.nor.push(0, 1, 0);
        b.uv.push(i / (n - 1), j / (n - 1));
        b.extra!.push(dd ? (c.waterTable - displayedWaterLevel(c)) * VS : 0);
      }
    }
    for (let j = 0; j < n - 1; j++) {
      for (let i = 0; i < n - 1; i++) {
        const a = j * n + i;
        b.idx.push(a, a + 1, a + n, a + 1, a + n + 1, a + n);
      }
    }
    return b;
  }

  private sheetGeometry(n: number): THREE.BufferGeometry {
    const b = this.gridOverCut(n, (c) => c.waterTable, true);
    const g = toGeometry(b);
    // normals of the fully drawn-down surface
    const tmp = g.clone();
    const pos = tmp.getAttribute("position") as THREE.BufferAttribute;
    const dd = g.getAttribute("aDd") as THREE.BufferAttribute;
    for (let i = 0; i < pos.count; i++) pos.setY(i, pos.getY(i) - dd.getX(i));
    tmp.computeVertexNormals();
    g.setAttribute("normal", tmp.getAttribute("normal"));
    tmp.dispose();
    return g;
  }

  private volumeGeometry(n: number): THREE.BufferGeometry {
    const bottom = toGeometry(this.gridOverCut(n, (c) => c.baseFissured, false));
    const walls = newBuf(true);
    const faces: Face[] = [
      { a: [X1, CUT.minY], b: [X1, Y1], normal: [1, 0] },
      { a: [CUT.minX, Y1], b: [X1, Y1], normal: [0, -1] },
    ];
    for (const face of faces) {
      const start = walls.pos.length / 3;
      for (let i = 0; i < n; i++) {
        const t = i / (n - 1);
        const x = face.a[0] + (face.b[0] - face.a[0]) * t;
        const y = face.a[1] + (face.b[1] - face.a[1]) * t;
        const c = columnAt(this.data, x, y);
        const dd = (c.waterTable - displayedWaterLevel(c)) * VS;
        for (const [z, e] of [
          [c.waterTable, dd],
          [c.baseFissured, 0],
        ] as [number, number][]) {
          walls.pos.push(...toScene(x, y, z));
          walls.nor.push(face.normal[0], 0, face.normal[1]);
          walls.uv.push(t, 0);
          walls.extra!.push(e);
        }
      }
      stripIndices(walls, start, n - 1, faceFlip(face));
    }
    const g = mergeGeometries([bottom, toGeometry(walls)]);
    bottom.dispose();
    return g ?? new THREE.BufferGeometry();
  }

  private fractureGeometry(count: number): THREE.BufferGeometry {
    const r = rng(41);
    const faces = L_FACES.slice(1, 6); // the faces a viewer from the north-east can see, plus the cut faces
    const lengths = faces.map((f) => Math.hypot(f.b[0] - f.a[0], f.b[1] - f.a[1]));
    const total = lengths.reduce((a, b) => a + b, 0);
    const pts: number[] = [];
    const add = (deep: boolean) => {
      let pick = r() * total;
      let fi = 0;
      while (pick > lengths[fi]! && fi < faces.length - 1) pick -= lengths[fi++]!;
      const f = faces[fi]!;
      const len = lengths[fi]!;
      const dir: V2 = [(f.b[0] - f.a[0]) / len, (f.b[1] - f.a[1]) / len];
      let s = 0.03 * len + r() * 0.94 * len;
      const c0 = columnAt(this.data, f.a[0] + dir[0] * s, f.a[1] + dir[1] * s);
      const lo = deep ? c0.bottom + 6 : c0.baseFissured + 1;
      const hi = deep ? c0.baseFissured - 4 : c0.baseSaprolite - 1;
      let z = lo + r() * (hi - lo);
      const steep = deep || r() < 0.28;
      const segs = 1 + Math.floor(r() * 3);
      for (let k = 0; k < segs; k++) {
        const segLen = (deep ? 40 : 14) + r() * (deep ? 70 : 38);
        const dip = (steep ? 0.45 + r() * 0.6 : r() * 0.22) * (r() < 0.5 ? -1 : 1);
        const s2 = Math.min(len * 0.99, Math.max(len * 0.01, s + segLen * (r() < 0.5 ? -1 : 1)));
        const z2 = Math.min(hi, Math.max(lo, z + Math.tan(dip) * Math.abs(s2 - s)));
        const p1 = toScene(f.a[0] + dir[0] * s, f.a[1] + dir[1] * s, z);
        const p2 = toScene(f.a[0] + dir[0] * s2, f.a[1] + dir[1] * s2, z2);
        const o = 0.007;
        pts.push(p1[0] + f.normal[0] * o, p1[1], p1[2] + f.normal[1] * o, p2[0] + f.normal[0] * o, p2[1], p2[2] + f.normal[1] * o);
        s = s2;
        z = z2;
      }
    };
    for (let i = 0; i < count; i++) add(false);
    for (let i = 0; i < Math.round(count / 8); i++) add(true);
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    return g;
  }

  private buildWell(w: HeroWell, shadows: boolean): WellView {
    const id = wellId(w);
    const [x, y, z] = toScene(w.x_m, w.y_m, w.collar_masl);
    const parts = [
      new THREE.CylinderGeometry(0.15, 0.17, 0.03, 24).translate(0, 0.015, 0),
      new THREE.CylinderGeometry(0.032, 0.032, 0.17, 16).translate(0, 0.085, 0),
      new THREE.BoxGeometry(0.085, 0.06, 0.06).translate(0, 0.2, 0),
      new THREE.CylinderGeometry(0.012, 0.012, 0.1, 8).rotateZ(Math.PI / 2).translate(0.06, 0.19, 0),
    ];
    const headGeo = mergeGeometries(parts)!;
    parts.forEach((p) => p.dispose());
    const pumping = isPumping(w);
    const headMat = new THREE.MeshStandardMaterial({ color: (pumping ? PALETTE.steel : PALETTE.steelDark).clone(), roughness: 0.5, metalness: 0.25, emissive: PALETTE.highlight.clone(), emissiveIntensity: 0 });
    const head = new THREE.Mesh(headGeo, headMat);
    head.position.set(x, y, z);
    head.castShadow = shadows;
    head.userData.heroId = id;
    head.scale.setScalar(0.001);

    const d = (m: number) => m * VS;
    const cas = d(w.casing_depth_m);
    const total = d(w.total_depth_m);
    const open = total - cas;
    const casingGeo = new THREE.CylinderGeometry(0.026, 0.026, cas, 16).translate(0, -cas / 2, 0);
    const openGeo = new THREE.CylinderGeometry(0.022, 0.022, open, 16).translate(0, -cas - open / 2, 0);
    const pumpGeo = new THREE.CylinderGeometry(0.036, 0.036, 0.13, 16).translate(0, -d(w.pump_depth_m), 0);
    const exposed = isExposed(w);
    let column: THREE.Group | null = null;
    const columnMats: THREE.MeshStandardMaterial[] = [];
    if (exposed) {
      column = new THREE.Group();
      column.position.set(x, y, z);
      const casingMat = new THREE.MeshStandardMaterial({ color: PALETTE.steel.clone(), roughness: 0.32, metalness: 0.55, emissive: PALETTE.highlight.clone(), emissiveIntensity: 0 });
      const openMat = new THREE.MeshStandardMaterial({ color: PALETTE.steelDark.clone(), roughness: 0.6, metalness: 0.3, emissive: PALETTE.highlight.clone(), emissiveIntensity: 0 });
      const pumpMat = new THREE.MeshStandardMaterial({ color: PALETTE.pump.clone(), roughness: 0.45, metalness: 0.45, emissive: PALETTE.highlight.clone(), emissiveIntensity: 0 });
      columnMats.push(casingMat, openMat, pumpMat);
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.046, 0.006, 8, 28).rotateX(Math.PI / 2).translate(0, -d(w.static_water_level_mbgl), 0), new THREE.MeshBasicMaterial({ color: PALETTE.waterLight.clone() }));
      ring.raycast = noRaycast;
      const strikes = mergeGeometries(w.water_strikes.map((s) => new THREE.BoxGeometry(0.06, 0.008, 0.06).translate(0, -d(s), 0)));
      const strikeMesh = strikes ? new THREE.Mesh(strikes, new THREE.MeshBasicMaterial({ color: PALETTE.waterLight.clone(), transparent: true, opacity: 0.8 })) : null;
      if (strikeMesh) strikeMesh.raycast = noRaycast;
      const meshes = [new THREE.Mesh(casingGeo, casingMat), new THREE.Mesh(openGeo, openMat), new THREE.Mesh(pumpGeo, pumpMat)];
      meshes.forEach((m) => {
        m.castShadow = shadows;
        m.userData.heroId = id;
        column!.add(m);
      });
      column.add(ring);
      if (strikeMesh) column.add(strikeMesh);
      const hit = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, total, 8).translate(0, -total / 2, 0), new THREE.MeshBasicMaterial({ visible: false }));
      hit.userData.heroId = id;
      column.add(hit);
      column.scale.y = 0.001;
      this.root.add(column);
    }
    const xrayGeo = mergeGeometries([casingGeo.clone(), openGeo.clone(), pumpGeo.clone()])!;
    if (!exposed) {
      casingGeo.dispose();
      openGeo.dispose();
      pumpGeo.dispose();
    }
    const xrayMat = new THREE.MeshBasicMaterial({ color: PALETTE.waterLight.clone(), transparent: true, opacity: 0, depthTest: false, depthWrite: false });
    const xray = new THREE.Mesh(xrayGeo, xrayMat);
    xray.position.set(x, y, z);
    xray.renderOrder = 30;
    xray.raycast = noRaycast;
    xray.scale.y = 0.001;
    const headHit = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.5, 8).translate(0, 0.2, 0), new THREE.MeshBasicMaterial({ visible: false }));
    headHit.position.set(x, y, z);
    headHit.userData.heroId = id;
    let pulse: THREE.Mesh | null = null;
    let pulseMat: THREE.MeshBasicMaterial | null = null;
    if (pumping) {
      pulseMat = new THREE.MeshBasicMaterial({ color: PALETTE.steel.clone(), transparent: true, opacity: 0, depthWrite: false });
      pulse = new THREE.Mesh(new THREE.RingGeometry(0.1, 0.12, 40).rotateX(-Math.PI / 2), pulseMat);
      pulse.position.set(x, y + 0.035, z);
      pulse.raycast = noRaycast;
      this.root.add(pulse);
    }
    this.root.add(head, xray, headHit);
    return { data: w, id, exposed, pumping, head, headMat, column, columnMats, xray, xrayMat, pulse, pulseMat, glow: 0, xrayOpacity: 0 };
  }

  private buildReceptor(r: HeroReceptor): ReceptorView {
    const id = receptorId(r);
    const c = columnAt(this.data, r.x_m, r.y_m);
    const [x, y, z] = toScene(r.x_m, r.y_m, c.ground);
    const parts = [
      new THREE.RingGeometry(0.1, 0.135, 40).rotateX(-Math.PI / 2).translate(0, 0.03, 0),
      new THREE.CylinderGeometry(0.013, 0.013, 0.24, 8).translate(0, 0.12, 0),
      new THREE.SphereGeometry(0.03, 12, 8).translate(0, 0.25, 0),
    ];
    const geo = mergeGeometries(parts.map((p) => p.toNonIndexed()))!;
    parts.forEach((p) => p.dispose());
    const mat = new THREE.MeshStandardMaterial({ color: PALETTE.marker.clone(), roughness: 0.5, emissive: PALETTE.highlight.clone(), emissiveIntensity: 0, side: THREE.DoubleSide });
    const marker = new THREE.Mesh(geo, mat);
    marker.position.set(x, y, z);
    marker.userData.heroId = id;
    const hit = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.5, 8).translate(0, 0.2, 0), new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.set(x, y, z);
    hit.userData.heroId = id;
    this.root.add(marker, hit);
    if (isExposed(r)) {
      const wl = elevationToSceneY(displayedWaterLevel(c));
      const lineGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(x, y, z), new THREE.Vector3(x, wl, z)]);
      const line = new THREE.Line(lineGeo, new THREE.LineDashedMaterial({ color: PALETTE.marker.clone(), dashSize: 0.05, gapSize: 0.035, transparent: true, opacity: 0.85 }));
      line.computeLineDistances();
      line.raycast = noRaycast;
      const disc = new THREE.Mesh(new THREE.CircleGeometry(0.07, 28).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: PALETTE.marker.clone(), transparent: true, opacity: 0.8, side: THREE.DoubleSide }));
      disc.position.set(x, wl + 0.01, z);
      disc.raycast = noRaycast;
      this.root.add(line, disc);
    }
    return { data: r, id, mat, glow: 0 };
  }

  private buildParticles(count: number) {
    const pos = new Float32Array(count * 3);
    const vel = new Float32Array(count);
    const age = new Float32Array(count);
    const r = rng(77);
    for (let i = 0; i < count; i++) this.spawn(pos, vel, age, i, r, true);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({ color: PALETTE.waterLight.clone(), size: 2.2, sizeAttenuation: false, transparent: true, opacity: 0, depthWrite: false });
    const points = new THREE.Points(geo, mat);
    points.raycast = noRaycast;
    points.renderOrder = 1;
    points.frustumCulled = false;
    this.root.add(points);
    return { points, mat, pos, vel, age };
  }

  private spawnRng = rng(91);

  private spawn(pos: Float32Array, vel: Float32Array, age: Float32Array, i: number, r: () => number, initial = false) {
    for (let tries = 0; tries < 12; tries++) {
      const ang = r() * Math.PI * 2;
      const dist = 60 + r() * 190; // metres from the pumping well
      const w = this.data.wells.find((v) => isExposed(v) && isPumping(v))!;
      const x = w.x_m + Math.cos(ang) * dist;
      const y = w.y_m + Math.sin(ang) * dist;
      if (!inCut(x, y)) continue;
      const c = columnAt(this.data, x, y);
      const top = displayedWaterLevel(c) - 0.5;
      const z = c.baseFissured + 1 + r() * (top - c.baseFissured - 1);
      const p = toScene(x, y, z);
      pos.set(p, i * 3);
      vel[i] = 0.05 + r() * 0.06;
      age[i] = initial ? r() * 20 : 0;
      return;
    }
    pos.set([this.segTop.x, this.segTop.y, this.segTop.z], i * 3);
    vel[i] = 0;
  }

  // ------------------------------------------------------------------------------------------------ interaction
  objectIdOf(obj: THREE.Object3D | null): HeroObjectId | null {
    let o: THREE.Object3D | null = obj;
    while (o) {
      if (o.userData.heroId) return o.userData.heroId as HeroObjectId;
      o = o.parent;
    }
    return null;
  }

  setHover(id: HeroObjectId | null, point: THREE.Vector3 | null) {
    if (id !== this.hover) this.settleFrames = 0;
    this.hover = id;
    this.hoverPoint = point ? point.clone() : null;
    if (id === "aquifer" && point) {
      const last = this.ripple.uPointer.value;
      if (this.ripple.uRippleT.value > 1.1 || last.distanceTo(point) > 0.9) {
        last.copy(point);
        this.ripple.uRippleT.value = 0;
      }
    }
  }

  setHighlight(id: HeroObjectId | null) {
    if (id !== this.highlight) this.settleFrames = 0;
    this.highlight = id;
  }

  setSelected(id: HeroObjectId | null) {
    if (id !== this.selected) this.settleFrames = 0;
    this.selected = id;
  }

  /** Engine coordinates (m) of a picked scene point. */
  static engineXY(p: THREE.Vector3): { x: number; y: number } {
    const e = fromScene(p.x, p.y, p.z);
    return { x: e.x, y: e.y };
  }

  get settled() {
    return this.settleFrames > 20;
  }

  // ------------------------------------------------------------------------------------------------ animation
  update(u: WorldUpdate) {
    const dt = Math.min(u.dt, 0.1);
    const it = u.introT;
    const active = (id: HeroObjectId) => (this.selected === id ? 0.34 : this.hover === id || this.highlight === id ? 0.24 : 0);
    let moving = it < 9 || u.animate || u.diveK > 0;

    // A — terrain lights up out of the dark
    const arrive = windowProgress(it, [0.2, 2.6]);
    this.terrainGlow = damp(this.terrainGlow, active("ground"), 9, dt);
    this.terrainMat.color.setScalar(0.12 + 0.88 * arrive);
    this.terrainMat.emissive.copy(PALETTE.highlight).multiplyScalar(this.terrainGlow * 0.6);
    this.fogDensity = THREE.MathUtils.lerp(0.075, 0.012, windowProgress(it, [0, 3.2])) + 0.11 * u.diveK * u.diveK;

    // B — the north-east quarter lifts away; layers light up from the top down
    const cut = windowProgress(it, TIMELINE.cut);
    this.quadrant.visible = cut < 0.999;
    this.quadrant.position.set(0.9 * cut, 3.6 * cut * cut, -0.9 * cut);
    const qOpacity = 1 - smoothstep((cut - 0.3) / 0.7);
    this.ghostMat.opacity = 0.34 * smoothstep((cut - 0.6) / 0.4);
    for (const m of this.quadrantMats) {
      const transparent = qOpacity < 0.999;
      if (m.transparent !== transparent) {
        m.transparent = transparent;
        m.needsUpdate = true;
      }
      m.opacity = qOpacity;
    }
    STRATA.forEach((id, k) => {
      const p = staggerProgress(it, TIMELINE.layers, k, STRATA.length, 0.5);
      const mat = this.layerMats.get(id)!;
      const g = damp(this.layerGlow.get(id)!, active(id), 9, dt);
      this.layerGlow.set(id, g);
      mat.color.copy(PALETTE.dark).lerp(mat.userData.base as THREE.Color, 0.1 + 0.9 * p);
      mat.emissive.copy(PALETTE.highlight).multiplyScalar(g * 0.55);
      this.quadrantMats[k]!.color.copy(mat.color);
    });
    this.quadrantMats[4]?.color.copy(this.terrainMat.color);
    this.quadrantMats[5]?.color.copy(this.layerMats.get("basement")!.color);
    const fissured = staggerProgress(it, TIMELINE.layers, 2, STRATA.length, 0.5);
    this.fractureMat.opacity = 0.78 * fissured;
    // layer boundaries: subtle lines, bright for the hovered or selected layer
    const lit = new Set<number>();
    const target = this.selected ?? this.hover ?? this.highlight;
    const idx = target ? STRATA.indexOf(target as LayerId) : -1;
    if (idx >= 0) {
      lit.add(idx);
      lit.add(idx + 1);
    }
    if (target === "ground") lit.add(0);
    this.interfaceMats.forEach((m, k) => {
      const reveal = k === 0 ? arrive : staggerProgress(it, TIMELINE.layers, Math.min(3, k - 1), STRATA.length, 0.5);
      const on = lit.has(k);
      m.color.copy(on ? PALETTE.highlight : PALETTE.line);
      m.opacity = damp(m.opacity, on ? 1 : 0.45 * reveal, 10, dt);
    });

    // C — water table rises; aquifer appears; drawdown deepens when pumping starts
    const water = windowProgress(it, TIMELINE.water);
    const pumping = windowProgress(it, TIMELINE.pumping);
    this.sheetGroup.position.y = -0.9 * (1 - water);
    this.aquiferGlow = damp(this.aquiferGlow, active("aquifer"), 9, dt);
    this.sheetMat.opacity = 0.5 * water + 0.15 * this.aquiferGlow;
    this.sheetMat.emissiveIntensity = this.aquiferGlow * 0.5;
    this.volumeMat.opacity = water * (0.055 + 0.25 * this.aquiferGlow);
    this.ribbonMat.opacity = 0.95 * water;
    this.tintMat.opacity = 0.13 * water;
    this.uDd.value = pumping;
    if (u.animate) {
      this.waterNormal.offset.x = (this.waterNormal.offset.x + dt * 0.011) % 1;
      this.waterNormal.offset.y = (this.waterNormal.offset.y + dt * 0.006) % 1;
    }
    this.ripple.uRippleT.value += dt;
    this.ripple.uRippleOn.value = u.reduced ? 0 : 1;

    // D — borewells drill in; pumping wells pulse (illustrative)
    this.wells.forEach((w, k) => {
      const drill = staggerProgress(it, TIMELINE.wells, k, this.wells.length, 0.5);
      w.head.scale.setScalar(Math.max(0.001, easeOutBack(Math.min(1, drill * 1.6))));
      if (w.column) w.column.scale.y = Math.max(0.001, drill);
      w.xray.scale.y = Math.max(0.001, drill);
      w.glow = damp(w.glow, active(w.id), 9, dt);
      w.headMat.emissiveIntensity = w.glow * 1.4;
      for (const m of w.columnMats) m.emissiveIntensity = w.glow * 1.2;
      const drilling = drill > 0 && it < TIMELINE.wells[1] + 0.6;
      const inspect = this.selected === w.id || this.hover === w.id || this.highlight === w.id;
      const goal = drilling ? (w.exposed ? 0.4 : 0.85) : inspect && !w.exposed ? 0.8 : 0;
      w.xrayOpacity = damp(w.xrayOpacity, goal, drilling ? 20 : 7, dt);
      w.xrayMat.opacity = w.xrayOpacity;
      w.xray.visible = w.xrayOpacity > 0.01;
      if (w.pulse && w.pulseMat) {
        const ph = (u.t * 0.5 + k * 0.37) % 1;
        w.pulse.scale.setScalar(1 + 2.4 * ph);
        w.pulseMat.opacity = u.animate ? 0.42 * (1 - ph) * pumping : 0;
      }
    });
    for (const r of this.receptors) {
      r.glow = damp(r.glow, active(r.id), 9, dt);
      r.mat.emissiveIntensity = 0.12 + r.glow * 1.3;
    }

    // illustrative particles converging on the pumping well's open interval
    if (this.particles) {
      const { pos, vel, age, mat, points } = this.particles;
      mat.opacity = 0.36 * pumping * (u.reduced ? 0 : 1);
      if (u.animate && pumping > 0) {
        const seg = new THREE.Vector3();
        const p = new THREE.Vector3();
        const ab = this.segBottom.clone().sub(this.segTop);
        const abLen2 = ab.lengthSq();
        for (let i = 0; i < vel.length; i++) {
          p.fromArray(pos, i * 3);
          const t = Math.min(1, Math.max(0, p.clone().sub(this.segTop).dot(ab) / abLen2));
          seg.copy(this.segTop).addScaledVector(ab, t);
          const to = seg.sub(p);
          const dist = to.length();
          age[i] = age[i]! + dt;
          if (dist < 0.05 || age[i]! > 45) {
            this.spawn(pos, vel, age, i, this.spawnRng);
            continue;
          }
          const speed = vel[i]! * (1 + 0.9 / (dist + 0.25));
          p.addScaledVector(to.normalize(), speed * dt);
          pos[i * 3] = p.x;
          pos[i * 3 + 1] = p.y;
          pos[i * 3 + 2] = p.z;
        }
        (points.geometry.getAttribute("position") as THREE.BufferAttribute).needsUpdate = true;
      }
    }

    // focus light follows the hovered point
    if (this.focusLight) {
      const on = this.hover && this.hoverPoint ? 1 : 0;
      this.focusLight.intensity = damp(this.focusLight.intensity, on * 1.6, 6, dt);
      if (this.hoverPoint) {
        const goal = this.hoverPoint.clone().add(new THREE.Vector3(0, 0.55, 0));
        this.focusLight.position.lerp(goal, 1 - Math.exp(-10 * dt));
      }
    }

    const glowSum = this.terrainGlow + this.aquiferGlow + [...this.layerGlow.values()].reduce((a, b) => a + b, 0) + this.wells.reduce((a, w) => a + w.glow + w.xrayOpacity, 0);
    const glowGoal = target ? 0.3 : 0;
    moving = moving || Math.abs(glowSum - glowGoal) > 0.02;
    this.settleFrames = moving ? 0 : this.settleFrames + 1;
  }

  dispose() {
    this.root.traverse((o) => {
      const mesh = o as THREE.Mesh;
      mesh.geometry?.dispose();
      const m = mesh.material as THREE.Material | THREE.Material[] | undefined;
      if (Array.isArray(m)) m.forEach((x) => x.dispose());
      else m?.dispose();
    });
    for (const m of this.quadrantMats) m.dispose();
    for (const t of this.textures) t.dispose();
    this.keyLight.shadow.map?.dispose();
    // Non-destructive: three.js re-uploads disposed resources if the scene renders again (React StrictMode remounts).
  }
}
