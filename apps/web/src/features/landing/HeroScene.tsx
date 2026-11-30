// React Three Fiber host for the landing hero (docs/LANDING_PAGE_AND_MOTION_SPEC.md §4–§5). The WebGL canvas lives
// here; HeroRuntime drives the scene (HeroWorld) and camera (HeroCamera) from the frame loop.
import { Canvas, useFrame, useThree, type ThreeEvent } from "@react-three/fiber";
import { useEffect, useState } from "react";
import * as THREE from "three";

import type { QualityProfile } from "../../lib/capabilities";
import { TOKENS } from "../../lib/colors";
import { HERO } from "./heroData";
import { HeroRuntime, type HeroSceneProps } from "./HeroRuntime";
import { useHero } from "./heroStore";

export type { DragState, HeroController, HeroSceneProps } from "./HeroRuntime";

const DPR: Record<QualityProfile, [number, number]> = { low: [1, 1], balanced: [1, 1.5], high: [1, 1.75] };

function Host(p: HeroSceneProps) {
  const gl = useThree((s) => s.gl);
  const invalidate = useThree((s) => s.invalidate);
  const [rt] = useState(() => new HeroRuntime(HERO, p));
  useEffect(() => rt.attach(gl, invalidate), [rt, gl, invalidate]);
  useEffect(() => {
    rt.setProps(p);
  });
  useFrame((state, delta) => rt.frame(state, delta));
  return <primitive object={rt.world.root} onPointerMove={(e: ThreeEvent<PointerEvent>) => rt.pointerMove(e)} onPointerOut={(e: ThreeEvent<PointerEvent>) => rt.pointerOut(e)} onClick={(e: ThreeEvent<MouseEvent>) => rt.click(e)} />;
}

export default function HeroScene(p: HeroSceneProps) {
  const paused = useHero((s) => s.paused);
  const phase = useHero((s) => s.phase);
  const idle = (paused || p.reduced) && phase === "composed" && !p.entering;
  const frameloop = !p.visible && !p.entering ? "never" : idle ? "demand" : "always";
  return (
    <Canvas
      frameloop={frameloop}
      dpr={DPR[p.quality]}
      shadows={p.quality === "low" ? false : "percentage"}
      camera={{ fov: 30, near: 0.1, far: 250, position: [16, 9, -16], manual: true }}
      gl={{ antialias: p.quality !== "low", powerPreference: "high-performance", alpha: true }}
      onCreated={({ gl }) => gl.setClearColor(new THREE.Color(TOKENS.ink950), 0)}
      onPointerMissed={(e) => {
        if (e.type === "click" && !p.dragRef.current.dragged) useHero.getState().select(null);
      }}
      aria-hidden="true"
    >
      <fogExp2 attach="fog" args={[TOKENS.ink950, 0.06]} />
      <Host {...p} />
    </Canvas>
  );
}
