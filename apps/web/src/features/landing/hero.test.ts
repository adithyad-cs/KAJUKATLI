import * as THREE from "three";
import { describe, expect, it } from "vitest";

import { fitDistance, HeroCamera, SIDE_FRAMING, viewOffset, zoomStep } from "./heroCamera";
import {
  columnAt,
  CUT,
  displayedWaterLevel,
  fromScene,
  HERO,
  hoverLine,
  infoFor,
  isExposed,
  isPumping,
  sample,
  toScene,
} from "./heroData";
import { isDrag } from "./heroGesture";
import { INTRO_END, phaseAt, staggerProgress, TIMELINE, windowProgress } from "./heroTimeline";

describe("hero data (exported by the engine; nothing recomputed in the browser)", () => {
  it("contains the CALC-01 benchmark cluster with the robust plan's trade-off", () => {
    expect(HERO.format).toBe("kuan-hero-scene/1");
    expect(HERO.wells.map((w) => w.name)).toEqual(["W1", "W2", "W3", "W4", "W5"]);
    const w2 = HERO.wells[1]!;
    expect(isPumping(w2)).toBe(false);
    expect(w2.robust_limited_by).toBe("curtailed");
    expect(HERO.wells.filter(isExposed).map((w) => w.name)).toEqual(["W2", "W4"]); // inside the cut-away quarter
    expect(isExposed(HERO.receptors[1]!)).toBe(true); // R2
  });

  it("maps engine and scene coordinates both ways", () => {
    const p = toScene(640, 140, 595);
    const back = fromScene(...p);
    expect(back.x).toBeCloseTo(640, 9);
    expect(back.y).toBeCloseTo(140, 9);
    expect(back.z).toBeCloseTo(595, 9);
    expect(toScene(CUT.minX, CUT.minY, 600)).toEqual([0, 0, -0]);
  });

  it("samples grids bilinearly and reproduces nodes exactly", () => {
    const g = HERO.grid;
    const i = 7;
    const j = 11;
    const x = g.origin_x_m + i * g.spacing_m;
    const y = g.origin_y_m + j * g.spacing_m;
    expect(sample(HERO, "ground_masl", x, y)).toBeCloseTo(HERO.layers.ground_masl[j * g.nx + i]!, 9);
    // receptor R2: grid interpolation agrees with the optimizer's nominal drawdown within 2 mm (same check as the engine test)
    const r2 = HERO.receptors[1]!;
    expect(Math.abs(sample(HERO, "drawdown_m", r2.x_m, r2.y_m) - r2.robust_nominal_drawdown_m!)).toBeLessThan(0.002);
  });

  it("never draws the exaggerated water level below the saprolite base", () => {
    for (const w of HERO.wells) {
      const c = columnAt(HERO, w.x_m, w.y_m);
      const wl = displayedWaterLevel(c);
      expect(wl).toBeLessThanOrEqual(c.waterTable);
      expect(wl).toBeGreaterThan(c.baseSaprolite);
    }
  });

  it("labels every value with its unit and data class", () => {
    const well = infoFor("well:wel_W4")!;
    expect(well.dataClass).toBe("software_test");
    expect(well.facts.find(([k]) => k === "Total depth")?.[1]).toBe("101 m");
    const aquifer = infoFor("aquifer", { x: 650, y: 400 })!;
    expect(aquifer.dataClass).toBe("modelled");
    expect(aquifer.facts.some(([, v]) => / m$/.test(v))).toBe(true);
    expect(aquifer.note).toMatch(/does not run a simulation/);
    expect(infoFor("fissured", { x: 350, y: 400 })!.dataClass).toBe("conceptual");
    expect(hoverLine("well:wel_W2")!.line).toContain("(curtailed)");
  });
});

describe("hero timeline", () => {
  it("orders the cinematic scenes", () => {
    expect(phaseAt(0)).toBe("arrival");
    expect(phaseAt(TIMELINE.cut[0])).toBe("reveal");
    expect(phaseAt(TIMELINE.water[0])).toBe("living");
    expect(phaseAt(TIMELINE.wells[0])).toBe("wells");
    expect(phaseAt(INTRO_END)).toBe("composed");
  });

  it("produces monotone 0→1 progress, staggered per item", () => {
    expect(windowProgress(TIMELINE.water[0] - 1, TIMELINE.water)).toBe(0);
    expect(windowProgress(TIMELINE.water[1] + 1, TIMELINE.water)).toBe(1);
    const t = (TIMELINE.wells[0] + TIMELINE.wells[1]) / 2;
    expect(staggerProgress(t, TIMELINE.wells, 0, 5)).toBeGreaterThan(staggerProgress(t, TIMELINE.wells, 4, 5));
  });
});

describe("hero camera", () => {
  it("separates clicks from drags", () => {
    expect(isDrag(3, 3)).toBe(false);
    expect(isDrag(6, 0)).toBe(true);
  });

  it("zooms in on wheel up and hands wheel down back to the page at the default framing", () => {
    expect(zoomStep(1, 120)).toEqual({ zoom: 1, consumed: false }); // page scrolls
    const zin = zoomStep(1, -120);
    expect(zin.consumed).toBe(true);
    expect(zin.zoom).toBeLessThan(1);
    const zout = zoomStep(zin.zoom, 400);
    expect(zout.consumed).toBe(true);
    expect(zout.zoom).toBeLessThanOrEqual(1);
  });

  it("puts the camera axis where the framing asks and fits the block", () => {
    const vo = viewOffset(1440, 900, 0.69, 0.5);
    expect(vo.fullW).toBeCloseTo(2 * 0.69 * 1440);
    expect(vo.x).toBe(0);
    expect((vo.fullW / 2 - vo.x) / 1440).toBeCloseTo(0.69);
    const top = viewOffset(390, 844, 0.5, 0.27);
    expect((top.fullH / 2 - top.y) / 844).toBeCloseTo(0.27);
    expect(fitDistance(SIDE_FRAMING.radius, 1440, 900, SIDE_FRAMING)).toBeGreaterThan(15);
  });

  it("clamps orbit and completes the ENTER KUAN dive", () => {
    const cam = new THREE.PerspectiveCamera();
    const rig = new HeroCamera();
    rig.orbitBy(100000, -100000);
    rig.update(cam, 0.016, 0, 1440, 900, { introT: INTRO_END + 1, drift: false, parallax: false });
    expect(Number.isFinite(cam.position.x)).toBe(true);
    rig.startDive(new THREE.Vector3(3, -0.5, -3), new THREE.Vector3(3, -2, -3));
    let done = false;
    for (let i = 0; i < 200 && !done; i++) done = rig.update(cam, 0.016, i * 0.016, 1440, 900, { introT: INTRO_END + 1, drift: false, parallax: false });
    expect(done).toBe(true);
    expect(cam.position.y).toBeLessThan(0); // the camera ends below the ground, in the aquifer
  });
});
