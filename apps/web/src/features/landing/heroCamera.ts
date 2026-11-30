// Camera rig for the landing hero: cinematic intro, gentle drift, cursor response, orbit, zoom and the ENTER KUAN dive.
// Plain TypeScript so the maths is unit-testable; it only needs a THREE.PerspectiveCamera to apply itself to.
import * as THREE from "three";

import { easeInOutCubic, INTRO_END, TIMELINE, windowProgress } from "./heroTimeline";

/** Where the block should sit inside the canvas, as fractions of the canvas size. */
export interface Framing {
  cx: number; // principal point (block centre), fraction of width from the left
  cy: number; // fraction of height from the top
  regionW: number; // region the block must fit in
  regionH: number;
  radius: number; // fitted sphere for the block: an oblique view is wider than it is tall
}

export const SIDE_FRAMING: Framing = { cx: 0.68, cy: 0.43, regionW: 0.56, regionH: 0.62, radius: 6.5 };
// Phones: the canvas is the top band of the screen (50svh) under the header.
export const STACKED_FRAMING: Framing = { cx: 0.5, cy: 0.57, regionW: 0.98, regionH: 0.76, radius: 8.4 };
// Desktop with the details panel open: the block moves left and shrinks so the panel never hides wells.
export const PANEL_FRAMING: Framing = { cx: 0.6, cy: 0.43, regionW: 0.36, regionH: 0.52, radius: 6.5 };
export const FULL_FRAMING: Framing = { cx: 0.5, cy: 0.5, regionW: 1, regionH: 1, radius: 6.5 };

export const ORBIT = { thetaRange: 1.25, phiMin: 0.42, phiMax: 1.32, zoomMin: 0.4 };
export const FOV_DEG = 30;
const DIVE_SECONDS = 1.35;

/**
 * Wheel handling with page-scroll chaining: wheel up zooms in; wheel down zooms back out to the default framing and,
 * once there, is not consumed, so the page scrolls normally.
 */
export function zoomStep(zoom: number, deltaY: number): { zoom: number; consumed: boolean } {
  if (deltaY === 0) return { zoom, consumed: false };
  if (deltaY > 0 && zoom >= 0.999) return { zoom: 1, consumed: false };
  const next = Math.min(1, Math.max(ORBIT.zoomMin, zoom * Math.exp(Math.max(-120, Math.min(120, deltaY)) * 0.0016)));
  return { zoom: next, consumed: true };
}

/** setViewOffset parameters that put the camera axis at (cx, cy) of a W × H canvas. */
export function viewOffset(w: number, h: number, cx: number, cy: number) {
  const fullW = 2 * Math.max(cx, 1 - cx) * w;
  const fullH = 2 * Math.max(cy, 1 - cy) * h;
  return { fullW, fullH, x: cx >= 0.5 ? 0 : fullW - w, y: cy >= 0.5 ? 0 : fullH - h };
}

/** Camera distance at which a sphere of `radius` fits the framing region. */
export function fitDistance(radius: number, w: number, h: number, f: Framing, fovDeg = FOV_DEG): number {
  const { fullW, fullH } = viewOffset(w, h, f.cx, f.cy);
  const tanV = Math.tan(THREE.MathUtils.degToRad(fovDeg) / 2);
  const halfV = Math.atan(tanV * ((f.regionH * h) / fullH));
  const halfH = Math.atan(tanV * (fullW / fullH) * ((f.regionW * w) / fullW));
  return radius / Math.sin(Math.max(1e-3, Math.min(halfV, halfH)));
}

const damp = (current: number, goal: number, lambda: number, dt: number) => goal + (current - goal) * Math.exp(-lambda * dt);

interface Pose {
  theta: number;
  phi: number;
  radius: number;
  target: THREE.Vector3;
  cx: number;
  cy: number;
}

export class HeroCamera {
  readonly theta0 = -Math.PI / 4; // looking south-west into the cut-away north-east quarter
  readonly phi0 = 1.1;
  readonly target0 = new THREE.Vector3(0.2, -1.55, -0.2);

  framing: Framing = SIDE_FRAMING;
  // user input (goals)
  private userTheta = 0;
  private userPhi = 0;
  private zoom = 1;
  private parallaxX = 0;
  private parallaxY = 0;
  // smoothed values
  private sTheta = 0;
  private sPhi = 0;
  private sZoom = 1;
  private sParX = 0;
  private sParY = 0;
  private sCx = SIDE_FRAMING.cx;
  private sCy = SIDE_FRAMING.cy;
  private diveFrom: Pose | null = null;
  private diveTo: { target: THREE.Vector3; deep: THREE.Vector3 } | null = null;
  private diveT = 0;
  private current: Pose = { theta: 0, phi: 0, radius: 30, target: new THREE.Vector3(), cx: 0.5, cy: 0.5 };
  private settledFrames = 0;

  get zoomLevel() {
    return this.zoom;
  }
  get diving() {
    return this.diveTo !== null;
  }
  /** Current camera distance from its target (scene units). */
  get distance() {
    return this.current.radius;
  }
  get diveProgress() {
    return this.diveTo ? Math.min(1, this.diveT / DIVE_SECONDS) : 0;
  }
  /** True when nothing is moving any more (lets a demand-driven frame loop stop). */
  get settled() {
    return this.settledFrames > 8;
  }

  setFraming(f: Framing, immediate = false) {
    this.framing = f;
    if (immediate) {
      this.sCx = f.cx;
      this.sCy = f.cy;
    }
  }

  orbitBy(dxPx: number, dyPx: number) {
    this.userTheta = Math.max(-ORBIT.thetaRange, Math.min(ORBIT.thetaRange, this.userTheta + dxPx * 0.006));
    this.userPhi = Math.max(ORBIT.phiMin - this.phi0, Math.min(ORBIT.phiMax - this.phi0, this.userPhi - dyPx * 0.004));
    this.settledFrames = 0;
  }

  /** Returns true when the wheel event was used for zooming (the caller then prevents page scrolling). */
  wheel(deltaY: number): boolean {
    const r = zoomStep(this.zoom, deltaY);
    this.zoom = r.zoom;
    if (r.consumed) this.settledFrames = 0;
    return r.consumed;
  }

  zoomBy(factor: number) {
    this.zoom = Math.min(1, Math.max(ORBIT.zoomMin, this.zoom * factor));
    this.settledFrames = 0;
  }

  setParallax(nx: number, ny: number) {
    this.parallaxX = Math.max(-1, Math.min(1, nx));
    this.parallaxY = Math.max(-1, Math.min(1, ny));
    this.settledFrames = 0;
  }

  reset() {
    this.userTheta = 0;
    this.userPhi = 0;
    this.zoom = 1;
    this.settledFrames = 0;
  }

  /** Start the ENTER KUAN dive towards `wellTop` (on the water table) and down to `deep` (in the fissured layer). */
  startDive(wellTop: THREE.Vector3, deep: THREE.Vector3) {
    if (this.diveTo) return;
    this.diveFrom = { ...this.current, target: this.current.target.clone() };
    this.diveTo = { target: wellTop.clone(), deep: deep.clone() };
    this.diveT = 0;
    this.settledFrames = 0;
  }

  /**
   * Advance and apply to `camera`. `introT` is the intro clock (≥ INTRO_END when the intro is over); `drift` enables
   * the autoplay sway; `parallax` enables the cursor response.
   */
  update(camera: THREE.PerspectiveCamera, dt: number, t: number, w: number, h: number, opts: { introT: number; drift: boolean; parallax: boolean }): boolean {
    const step = Math.min(dt, 0.1);
    let done = false;
    let pose: Pose;
    if (this.diveTo && this.diveFrom) {
      this.diveT += step;
      const k = Math.min(1, this.diveT / DIVE_SECONDS);
      const a = easeInOutCubic(Math.min(1, k / 0.55));
      const b = easeInOutCubic(Math.max(0, (k - 0.45) / 0.55));
      const target = this.diveFrom.target.clone().lerp(this.diveTo.target, a).lerp(this.diveTo.deep, b);
      pose = {
        theta: this.diveFrom.theta,
        phi: THREE.MathUtils.lerp(THREE.MathUtils.lerp(this.diveFrom.phi, 0.82, a), 0.5, b),
        radius: THREE.MathUtils.lerp(THREE.MathUtils.lerp(this.diveFrom.radius, 2.4, a), 0.3, b),
        target,
        cx: THREE.MathUtils.lerp(this.diveFrom.cx, FULL_FRAMING.cx, a),
        cy: THREE.MathUtils.lerp(this.diveFrom.cy, FULL_FRAMING.cy, a),
      };
      done = k >= 1;
    } else {
      this.sCx = damp(this.sCx, this.framing.cx, 4, step);
      this.sCy = damp(this.sCy, this.framing.cy, 4, step);
      const f: Framing = { ...this.framing, cx: this.sCx, cy: this.sCy };
      const r0 = fitDistance(this.framing.radius, w, h, f);
      const intro = Math.min(opts.introT, INTRO_END);
      const a = easeInOutCubic(windowProgress(intro, TIMELINE.arrival));
      const settle = windowProgress(intro, [TIMELINE.arrival[1], INTRO_END]);
      const drift = opts.drift ? 0.1 * Math.sin((2 * Math.PI * t) / 18) : 0;
      this.sTheta = damp(this.sTheta, this.userTheta, 6, step);
      this.sPhi = damp(this.sPhi, this.userPhi, 6, step);
      this.sZoom = damp(this.sZoom, this.zoom, 7, step);
      this.sParX = damp(this.sParX, opts.parallax ? this.parallaxX : 0, 3.5, step);
      this.sParY = damp(this.sParY, opts.parallax ? this.parallaxY : 0, 3.5, step);
      const phi = THREE.MathUtils.lerp(0.62, this.phi0, a) + this.sPhi + this.sParY * 0.035;
      pose = {
        theta: this.theta0 - 0.9 * (1 - a) + this.sTheta + drift - this.sParX * 0.055,
        phi: Math.max(ORBIT.phiMin, Math.min(ORBIT.phiMax, phi)),
        radius: r0 * THREE.MathUtils.lerp(2.5, 1.06 - 0.06 * settle, a) * this.sZoom,
        target: this.target0.clone().add(new THREE.Vector3(0, 2.4 * (1 - a), 0)),
        cx: this.sCx,
        cy: this.sCy,
      };
    }
    const moved =
      Math.abs(pose.theta - this.current.theta) + Math.abs(pose.phi - this.current.phi) + Math.abs(pose.radius - this.current.radius) > 1e-5;
    this.settledFrames = moved || opts.drift || opts.introT < INTRO_END ? 0 : this.settledFrames + 1;
    this.current = pose;
    this.apply(camera, pose, w, h);
    return done;
  }

  private apply(camera: THREE.PerspectiveCamera, p: Pose, w: number, h: number) {
    const s = Math.sin(p.phi);
    camera.position.set(p.target.x + p.radius * s * Math.cos(p.theta), p.target.y + p.radius * Math.cos(p.phi), p.target.z + p.radius * s * Math.sin(p.theta));
    camera.lookAt(p.target);
    const vo = viewOffset(w, h, p.cx, p.cy);
    camera.fov = FOV_DEG;
    camera.aspect = vo.fullW / vo.fullH;
    camera.setViewOffset(vo.fullW, vo.fullH, vo.x, vo.y, w, h);
    camera.updateProjectionMatrix();
  }
}
