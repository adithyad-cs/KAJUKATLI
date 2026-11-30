// Frame loop and interaction logic of the landing hero, outside React (the component in HeroScene.tsx only hosts it).
import type { RootState, ThreeEvent } from "@react-three/fiber";
import type { RefObject } from "react";
import * as THREE from "three";

import type { QualityProfile } from "../../lib/capabilities";
import type { HeroObjectId, HeroSceneData } from "./heroData";
import { HeroCamera, PANEL_FRAMING, SIDE_FRAMING, STACKED_FRAMING } from "./heroCamera";
import { DRAG_THRESHOLD_PX } from "./heroGesture";
import { useHero, type LabelRegistry } from "./heroStore";
import { INTRO_END, phaseAt } from "./heroTimeline";
import { HeroWorld } from "./HeroWorld";

export interface HeroController {
  orbitBy: (dxPx: number, dyPx: number) => void;
  wheel: (deltaY: number) => boolean;
  zoomBy: (factor: number) => void;
  reset: () => void;
  setParallax: (nx: number, ny: number) => void;
  skipIntro: () => void;
}

export interface DragState {
  active: boolean; // a pointer is down on the scene
  dragged: boolean; // it moved beyond the click threshold
}

export interface HeroSceneProps {
  quality: QualityProfile;
  autoQuality: boolean;
  reduced: boolean;
  layout: "side" | "stacked";
  visible: boolean;
  entering: boolean;
  dispose: boolean;
  skipIntro: boolean;
  controllerRef: RefObject<HeroController | null>;
  dragRef: RefObject<DragState>;
  labels: LabelRegistry;
  statsRef: RefObject<HTMLElement | null>;
  onReady: () => void;
  onDiveDone: () => void;
  onContextLost: () => void;
}

const LOWER: Record<QualityProfile, QualityProfile> = { high: "balanced", balanced: "low", low: "low" };

export class HeroRuntime {
  readonly world: HeroWorld;
  readonly rig = new HeroCamera();
  private props: HeroSceneProps;
  private t = 0;
  private intro: number;
  private phase = "";
  private ready = false;
  private diveStarted = false;
  private diveDone = false;
  private disposedContext = false;
  private statT = 0;
  private frames = 0;
  private sum = 0;
  private slow = 0;
  private pending: { id: HeroObjectId | null; point: THREE.Vector3 | null; clientX: number; clientY: number } | null = null;
  private readonly v = new THREE.Vector3();
  private gl: THREE.WebGLRenderer | null = null;
  private invalidate: () => void = () => undefined;
  private compile: "pending" | "running" | "done" = "pending";

  constructor(data: HeroSceneData, props: HeroSceneProps) {
    this.props = props;
    performance.mark("kuan:hero-world:start");
    this.world = new HeroWorld(data, props.quality);
    performance.measure("kuan:hero-world", "kuan:hero-world:start"); // diagnostics (User Timing)
    this.intro = props.skipIntro || props.reduced ? INTRO_END + 1 : 0;
    this.rig.setFraming(this.framing(props.layout), true);
  }

  private framing(layout: "side" | "stacked") {
    if (layout === "stacked") return STACKED_FRAMING;
    return useHero.getState().selected ? PANEL_FRAMING : SIDE_FRAMING;
  }

  setProps(p: HeroSceneProps) {
    const prev = this.props;
    this.props = p;
    if (p.layout !== prev.layout) this.rig.setFraming(this.framing(p.layout));
    if (p.entering && !this.diveStarted) {
      this.diveStarted = true;
      this.intro = Math.max(this.intro, INTRO_END + 1);
      this.rig.startDive(this.world.divePoint, this.world.diveDeep);
    }
    if (p.dispose && this.gl && !this.disposedContext) {
      this.disposedContext = true;
      this.gl.dispose();
      this.gl.forceContextLoss(); // release the hero context before the workspace creates its own (AT-LP-08)
    }
    this.invalidate();
  }

  private skip() {
    if (this.intro < INTRO_END) this.intro = INTRO_END + 1;
  }

  /** Connect to the renderer, the store and the controller ref; returns the cleanup. */
  attach(gl: THREE.WebGLRenderer, invalidate: () => void): () => void {
    this.gl = gl;
    this.invalidate = invalidate;
    const el = gl.domElement;
    el.style.cursor = "grab";
    const lost = (e: Event) => {
      e.preventDefault();
      this.props.onContextLost();
    };
    el.addEventListener("webglcontextlost", lost);
    const unsubscribe = useHero.subscribe((s, prev) => {
      if (s.highlight !== prev.highlight) this.world.setHighlight(s.highlight);
      if (s.selected !== prev.selected) {
        this.world.setSelected(s.selected);
        this.rig.setFraming(this.framing(this.props.layout));
      }
      if (s.command && s.command !== prev.command) {
        if (s.command.type === "reset") this.rig.reset();
        if (s.command.type === "zoomIn") this.rig.zoomBy(0.8);
        if (s.command.type === "zoomOut") this.rig.zoomBy(1.25);
      }
      if (s.paused && !prev.paused) this.skip();
      invalidate();
    });
    const s = useHero.getState();
    this.world.setHighlight(s.highlight);
    this.world.setSelected(s.selected);
    this.props.controllerRef.current = {
      orbitBy: (dx, dy) => {
        this.skip();
        this.rig.orbitBy(dx, dy);
        invalidate();
      },
      wheel: (dy) => {
        const used = this.rig.wheel(dy);
        if (used) {
          this.skip();
          invalidate();
        }
        return used;
      },
      zoomBy: (f) => {
        this.skip();
        this.rig.zoomBy(f);
        invalidate();
      },
      reset: () => {
        this.rig.reset();
        invalidate();
      },
      setParallax: (nx, ny) => {
        this.rig.setParallax(nx, ny);
        invalidate();
      },
      skipIntro: () => {
        this.skip();
        invalidate();
      },
    };
    return () => {
      el.removeEventListener("webglcontextlost", lost);
      unsubscribe();
      this.props.controllerRef.current = null;
      this.world.dispose();
    };
  }

  frame(state: RootState, delta: number) {
    const p = this.props;
    const dt = Math.min(delta, 0.1);
    this.t += dt;
    const { paused } = useHero.getState();
    const animate = !paused && !p.reduced;
    // Compile every shader before the first visible frame: with KHR_parallel_shader_compile this happens off the main
    // thread, so the landing does not freeze while the scene appears. Fallback: show the scene after 3 s regardless.
    if (this.compile === "pending") {
      this.compile = "running";
      this.world.content.visible = false;
      const show = () => {
        if (this.compile === "done") return;
        this.compile = "done";
        this.world.content.visible = true;
        this.invalidate();
      };
      state.gl
        .compileAsync(this.world.content, state.camera, state.scene)
        .then(show)
        .catch(show);
      window.setTimeout(show, 3000);
    }
    const shown = this.compile === "done";
    if (shown && this.intro <= INTRO_END) this.intro += dt;

    if (this.pending) {
      const h = this.pending;
      this.pending = null;
      this.world.setHover(h.id, h.point);
      useHero.getState().setHover(h.id ? { id: h.id, clientX: h.clientX, clientY: h.clientY, at: h.point ? HeroWorld.engineXY(h.point) : undefined } : null);
      state.gl.domElement.style.cursor = h.id ? "pointer" : "grab";
    }

    const { width, height } = state.size;
    const done = this.rig.update(state.camera as THREE.PerspectiveCamera, dt, this.t, width, height, {
      introT: this.intro,
      drift: animate && this.intro >= INTRO_END,
      parallax: !p.reduced,
    });
    this.world.update({ t: this.t, dt, introT: this.intro, animate, reduced: p.reduced, diveK: this.rig.diveProgress });
    if (state.scene.fog instanceof THREE.FogExp2) {
      // the same haze at any framing: a far, width-limited phone view must not look darker than the desktop view
      const scale = this.rig.diving ? 1 : Math.min(1.2, 26 / Math.max(this.rig.distance, 1));
      state.scene.fog.density = this.world.fogDensity * scale;
    }

    const ph = phaseAt(this.intro);
    if (ph !== this.phase) {
      this.phase = ph;
      useHero.getState().setPhase(ph);
    }

    // DOM labels follow their 3D anchors
    const cam = state.camera;
    for (const a of this.world.anchors) {
      const el = p.labels.get(a.key);
      if (!el) continue;
      this.v.copy(a.position).project(cam);
      let on = this.v.z < 1 && Math.abs(this.v.x) < 1.02 && Math.abs(this.v.y) < 1.02;
      if (on && a.normal) on = a.normal.dot(cam.position.clone().sub(a.position)) > 0;
      el.style.transform = `translate3d(${(((this.v.x + 1) / 2) * width).toFixed(1)}px, ${(((1 - this.v.y) / 2) * height).toFixed(1)}px, 0)`;
      el.dataset.onscreen = on && !this.rig.diving ? "1" : "0";
    }

    if (!this.ready && shown) {
      this.ready = true;
      p.onReady();
    }
    if (done && !this.diveDone) {
      this.diveDone = true;
      p.onDiveDone();
    }

    // frame statistics (exposed as data attributes) and automatic quality step-down when frames stay slow
    this.statT += delta;
    this.frames += 1;
    this.sum += delta;
    if (this.statT >= 1) {
      const avg = (this.sum / this.frames) * 1000;
      const el = p.statsRef.current;
      if (el) {
        el.dataset.frameMs = avg.toFixed(1);
        el.dataset.fps = (this.frames / this.statT).toFixed(1);
      }
      if (p.autoQuality && this.intro >= INTRO_END && state.frameloop === "always") {
        this.slow = avg > 50 ? this.slow + 1 : 0;
        if (this.slow >= 3 && p.quality !== "low") {
          this.slow = 0;
          useHero.getState().setQuality(LOWER[p.quality]);
        }
      }
      this.statT = 0;
      this.frames = 0;
      this.sum = 0;
    }

    if (state.frameloop === "demand" && !(this.rig.settled && this.world.settled)) state.invalidate();
  }

  private queue(e: ThreeEvent<PointerEvent> | null, id: HeroObjectId | null) {
    this.pending = { id, point: e && id ? e.point.clone() : null, clientX: e?.nativeEvent.clientX ?? 0, clientY: e?.nativeEvent.clientY ?? 0 };
    this.invalidate();
  }

  pointerMove(e: ThreeEvent<PointerEvent>) {
    if (this.props.dragRef.current.dragged || e.nativeEvent.pointerType !== "mouse") return;
    e.stopPropagation();
    this.queue(e, this.world.objectIdOf(e.object));
  }

  pointerOut(e: ThreeEvent<PointerEvent>) {
    if (e.nativeEvent.pointerType !== "mouse") return;
    this.queue(null, null);
  }

  click(e: ThreeEvent<MouseEvent>) {
    if (e.delta > DRAG_THRESHOLD_PX || this.props.dragRef.current.dragged) return;
    e.stopPropagation();
    const id = this.world.objectIdOf(e.object);
    if (!id) return;
    const s = useHero.getState();
    const at = id.startsWith("well:") || id.startsWith("receptor:") ? null : HeroWorld.engineXY(e.point);
    s.select(s.selected === id && !at ? null : id, at);
    this.skip();
    this.invalidate();
  }
}
