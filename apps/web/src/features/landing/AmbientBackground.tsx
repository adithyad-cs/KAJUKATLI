// Ambient background of the landing hero (docs/LANDING_PAGE_AND_MOTION_SPEC.md §13; approved 2026-12-01).
// "Ambient Aquifer": a slow, graded, seamlessly looping blend of real footage (a light shaft in a flooded rock cave plus soft water-light caustics) sits where the plain page colour was:
// video (or its still) → contrast overlays → the unchanged header, copy and 3D canvas above it. Decorative only: not data,
// not a model output, never interactive, no WebGL. Files are local (public/media/ambient, offline-snapshot compatible);
// the source and licence record sits beside them (SOURCE-AND-LICENSE.md).
import { motion } from "motion/react";
import { useEffect, useRef } from "react";

export type AmbientShape = "wide" | "tall";

const DIR = `${import.meta.env.BASE_URL}media/ambient/kuan-ambient-aquifer`;
const FILES: Record<AmbientShape, { webm: string; mp4: string; still: string }> = {
  wide: { webm: `${DIR}-1080p.webm`, mp4: `${DIR}-1080p.mp4`, still: `${DIR}-1080p.webp` },
  tall: { webm: `${DIR}-portrait.webm`, mp4: `${DIR}-portrait.mp4`, still: `${DIR}-portrait.webp` },
};

// Ink-950 at a given strength: local darkening that keeps the copy, labels and caption on a dark field.
const ink = (pct: number) => `color-mix(in srgb, var(--color-ink-950) ${pct}%, transparent)`;
const OVERLAYS: Record<AmbientShape, string[]> = {
  // side layout: the copy column (left), the legend and caption (bottom), the header strip (top)
  wide: [
    `linear-gradient(90deg, ${ink(88)} 0%, ${ink(76)} 16%, ${ink(54)} 32%, ${ink(24)} 46%, ${ink(0)} 60%)`,
    `linear-gradient(0deg, ${ink(82)} 0%, ${ink(45)} 16%, ${ink(0)} 38%)`,
    `linear-gradient(180deg, ${ink(82)} 0%, ${ink(74)} 7%, ${ink(0)} 17%)`, // header text stays ≥ 7:1
  ],
  // stacked layout (phones): the header strip, then a fade into the opaque copy panel that starts at 42svh
  tall: [`linear-gradient(180deg, ${ink(84)} 0%, ${ink(76)} 7svh, ${ink(0)} 16svh, ${ink(0)} 26svh, ${ink(100)} 41svh)`],
};

let webm: boolean | null = null;
function source(f: { webm: string; mp4: string }): string {
  if (webm === null) {
    try {
      webm = document.createElement("video").canPlayType('video/webm; codecs="vp9"') !== "";
    } catch {
      webm = false;
    }
  }
  return webm ? f.webm : f.mp4;
}

interface Props {
  shape: AmbientShape;
  /** Moving video allowed: not reduced motion, not a low-power profile, not data saver. Otherwise the still only. */
  animated: boolean;
  /** Begin loading the video (once the hero scene is ready, so it never competes with the 3D start-up). */
  start: boolean;
  /** Hero visible and motion not paused (the Pause motion control also stops the background, WCAG 2.2.2). */
  play: boolean;
  /** Fade up with the cinematic introduction (not for returning visitors or reduced motion). */
  fadeIn: boolean;
}

export function AmbientBackground({ shape, animated, start, play, fadeIn }: Props) {
  const files = FILES[shape];
  const videoHost = useRef<HTMLDivElement | null>(null);
  const video = useRef<HTMLVideoElement | null>(null);
  const src = animated && start ? source(files) : null;

  // The <video> is created imperatively so that its media lifecycle (source, decoder release) stays explicit.
  useEffect(() => {
    const host = videoHost.current;
    if (!host || !src) return;
    const v = document.createElement("video");
    v.muted = true;
    v.defaultMuted = true;
    v.loop = true;
    v.playsInline = true;
    v.preload = "auto";
    v.poster = files.still;
    v.tabIndex = -1;
    for (const a of ["muted", "playsinline", "disablepictureinpicture", "disableremoteplayback"]) v.setAttribute(a, "");
    v.setAttribute("aria-hidden", "true");
    v.className = "absolute inset-0 h-full w-full object-cover opacity-0 transition-opacity duration-700";
    const onPlaying = () => {
      v.style.opacity = "1"; // the first frame equals the still underneath, so the hand-over is invisible
      host.dataset.state = "playing";
    };
    const onPause = () => {
      host.dataset.state = "paused";
    };
    v.addEventListener("playing", onPlaying);
    v.addEventListener("pause", onPause);
    host.dataset.state = "loading";
    v.src = src;
    host.appendChild(v);
    video.current = v;
    return () => {
      v.removeEventListener("playing", onPlaying);
      v.removeEventListener("pause", onPause);
      v.pause();
      v.removeAttribute("src");
      v.load(); // releases the decoder and buffered media
      v.remove();
      if (video.current === v) video.current = null;
      delete host.dataset.state;
    };
  }, [src, files.still]);

  // Play only while the hero is on screen, motion is not paused and the page is visible.
  useEffect(() => {
    const v = video.current;
    if (!v) return;
    const sync = () => {
      if (play && !document.hidden) {
        const p = v.play();
        if (p && typeof p.catch === "function") p.catch(() => undefined); // autoplay can be refused: the still stays
      } else {
        v.pause();
      }
    };
    sync();
    document.addEventListener("visibilitychange", sync);
    return () => document.removeEventListener("visibilitychange", sync);
  }, [play, src]);

  return (
    <motion.div
      aria-hidden
      data-ambient={src ? "video" : "still"}
      data-ambient-shape={shape}
      className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-svh select-none overflow-hidden"
      initial={fadeIn ? { opacity: 0 } : false}
      animate={{ opacity: 1 }}
      transition={{ duration: 2.4, ease: [0.3, 0, 0, 1] }}
    >
      <img src={files.still} alt="" decoding="async" fetchPriority="high" draggable={false} className="absolute inset-0 h-full w-full object-cover" />
      <div ref={videoHost} className="absolute inset-0" />
      {OVERLAYS[shape].map((bg) => (
        <div key={bg} className="absolute inset-0" style={{ backgroundImage: bg }} />
      ))}
    </motion.div>
  );
}
