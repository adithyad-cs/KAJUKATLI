// Landing route `/` (docs/LANDING_PAGE_AND_MOTION_SPEC.md). Interactive cutaway of the CALC-01 software-test benchmark cluster →
// ENTER KUAN (camera dive into the aquifer) → the real application at /app/overview.
import { AnimatePresence, motion, type Transition } from "motion/react";
import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type MouseEvent,
  type PointerEvent,
} from "react";
import { Link, useNavigate, useSearchParams } from "react-router";

import { ErrorBoundary } from "../app/ErrorBoundary";
import { AmbientBackground } from "../features/landing/AmbientBackground";
import { HeroControls, HeroInfoPanel, HeroLabels, HeroLegend, HeroTooltip } from "../features/landing/HeroOverlay";
import type { DragState, HeroController } from "../features/landing/HeroRuntime";
import { isDrag } from "../features/landing/heroGesture";
import { LabelRegistry, useHero } from "../features/landing/heroStore";
import { phaseReached } from "../features/landing/heroTimeline";
import { Poster } from "../features/landing/Poster";
import { ProductTruth } from "../features/landing/ProductTruth";
import { hasWebGL2, initialProfile, prefersReducedMotion, type QualityProfile } from "../lib/capabilities";
import { loadOverview } from "./loaders";

const HeroScene = lazy(() => import("../features/landing/HeroScene"));
const prefetchWorkspace = loadOverview; // retryable: the "Retry" overlay below really re-requests a failed chunk

const ALLOWED_NEXT = /^\/app\/(overview|aquifer|scenarios|optimization|compare)$/;
const QUALITIES: QualityProfile[] = ["low", "balanced", "high"];
const EASE: Transition["ease"] = [0.3, 0, 0, 1];

const PIPELINE = [
  ["Evidence", "Wells, pumps, demand, receptors and observations — each with units, data class and provenance."],
  ["Hydrogeology", "A hard-rock conceptual model: soil, weathered saprolite, fissured layer, basement."],
  ["Spatial uncertainty", "Borehole-informed variability, only where the data justify it (Phase 2)."],
  ["Hydraulic response", "Documented scenarios of how pumping at one well draws down another."],
  ["Robust allocation", "Weekly plans that keep modelled drawdown within limits in every documented scenario."],
  ["Value of information", "Which test or measurement would most improve the next decision (Phase 3)."],
];

// Per page load: returning to `/` from the app skips the intro; a reload plays it again.
let introPlayed = false;

function useMediaQuery(query: string): boolean {
  const [match, setMatch] = useState(() => typeof window !== "undefined" && window.matchMedia?.(query).matches === true);
  useEffect(() => {
    const mq = window.matchMedia?.(query);
    if (!mq) return;
    const onChange = () => setMatch(mq.matches);
    mq.addEventListener?.("change", onChange);
    return () => mq.removeEventListener?.("change", onChange);
  }, [query]);
  return match;
}

export default function Landing() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const next = params.get("next");
  const target = next && ALLOWED_NEXT.test(next) ? next : "/app/overview";
  const forced = params.get("quality") as QualityProfile | null;
  const forcedQuality = forced && QUALITIES.includes(forced) ? forced : null;
  const [webgl] = useState(() => hasWebGL2());
  const [reduced] = useState(() => prefersReducedMotion());
  const [returning] = useState(() => introPlayed);
  const [initialQuality] = useState<QualityProfile>(() => forcedQuality ?? initialProfile());
  const desktop = useMediaQuery("(min-width: 768px)");
  const storedQuality = useHero((s) => s.quality);
  const quality = storedQuality ?? initialQuality;
  const heroPhase = useHero((s) => s.phase);
  const paused = useHero((s) => s.paused);
  const [saveData] = useState(() => (navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData === true);
  const [ambientDue, setAmbientDue] = useState(false);
  const [visible, setVisible] = useState(true);
  const [sceneReady, setSceneReady] = useState(false);
  const [sceneFailed, setSceneFailed] = useState(false);
  const [entering, setEntering] = useState(false);
  const [overlay, setOverlay] = useState(false);
  const [dispose, setDispose] = useState(false);
  const [announce, setAnnounce] = useState("");
  const [chunkError, setChunkError] = useState(false);
  const [labels] = useState(() => new LabelRegistry());
  const controllerRef = useRef<HeroController | null>(null);
  const dragRef = useRef<DragState>({ active: false, dragged: false });
  const gesture = useRef({ x0: 0, y0: 0, x: 0, y: 0, touch: false });
  const sceneEl = useRef<HTMLDivElement | null>(null);
  const sectionEl = useRef<HTMLElement | null>(null);
  const chunk = useRef<Promise<unknown> | null>(null);
  const finished = useRef(false);

  useEffect(() => {
    document.title = "KUAN — Integrated Aquifer Intelligence";
    useHero.getState().reset({ paused: reduced, quality: initialQuality, phase: returning || reduced ? "composed" : "arrival" });
    const unsubscribe = useHero.subscribe((s) => {
      if (s.phase === "composed") introPlayed = true;
    });
    const onKey = (e: globalThis.KeyboardEvent) => {
      if (e.key === "Escape") useHero.getState().select(null);
    };
    document.addEventListener("keydown", onKey);
    return () => {
      unsubscribe();
      document.removeEventListener("keydown", onKey);
    };
  }, [reduced, initialQuality, returning]);

  useEffect(() => {
    // The background video starts once the hero scene is ready, or after 3 s if the scene is slow to start.
    const t = window.setTimeout(() => setAmbientDue(true), 3000);
    return () => window.clearTimeout(t);
  }, []);

  useEffect(() => {
    const el = sectionEl.current;
    if (!el || typeof IntersectionObserver === "undefined") return;
    const io = new IntersectionObserver(([entry]) => setVisible(entry?.isIntersecting ?? true), { threshold: 0.01 });
    io.observe(el);
    return () => io.disconnect();
  }, []);

  useEffect(() => {
    const el = sceneEl.current;
    if (!el) return;
    // Wheel up zooms in; wheel down zooms back out and then scrolls the page (handled in HeroCamera.wheel).
    const onWheel = (e: WheelEvent) => {
      const dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
      if (controllerRef.current?.wheel(dy)) e.preventDefault();
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, []);

  const finish = useCallback(async () => {
    if (finished.current) return;
    finished.current = true;
    try {
      await chunk.current;
      setDispose(true); // release the hero WebGL context before the workspace creates its own (AT-LP-08)
      requestAnimationFrame(() => navigate(target));
    } catch {
      finished.current = false;
      setChunkError(true);
      setOverlay(true);
    }
  }, [navigate, target]);

  const onReady = useCallback(() => setSceneReady(true), []);
  const onDiveDone = useCallback(() => void finish(), [finish]);
  const onContextLost = useCallback(() => setSceneFailed(true), []);

  // Links activate on Enter natively; Space gets the same behaviour (and no page scroll) through a programmatic click,
  // so keyboard, Space and pointer all run the identical ENTER flow (prefetch, dive, context release, navigation).
  const onEnterKey = (e: KeyboardEvent<HTMLAnchorElement>) => {
    if (e.key !== " " && e.code !== "Space") return;
    e.preventDefault();
    if (!e.repeat) e.currentTarget.click();
  };

  const onEnter = (e: MouseEvent<HTMLAnchorElement>) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return; // keep native link behaviour
    e.preventDefault();
    if (entering) return; // lock out repeat clicks
    introPlayed = true;
    setAnnounce("Opening the KUAN workspace");
    setChunkError(false);
    chunk.current = prefetchWorkspace();
    setEntering(true);
    useHero.getState().select(null);
    useHero.getState().setHover(null);
    const cinematic = !reduced && webgl && sceneReady && !sceneFailed;
    if (!cinematic) {
      setOverlay(true);
      window.setTimeout(() => void finish(), 160);
    } else {
      window.setTimeout(() => setOverlay(true), 950);
      window.setTimeout(() => void finish(), 2600); // safety net if the dive never reports completion
    }
  };

  const onPointerDown = (e: PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0 || entering) return;
    gesture.current = { x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, touch: e.pointerType !== "mouse" };
    dragRef.current.active = true;
    dragRef.current.dragged = false;
  };
  const onPointerMove = (e: PointerEvent<HTMLDivElement>) => {
    const g = gesture.current;
    if (!dragRef.current.active) {
      if (e.pointerType === "mouse" && !entering) {
        const r = e.currentTarget.getBoundingClientRect();
        controllerRef.current?.setParallax(((e.clientX - r.left) / r.width) * 2 - 1, ((e.clientY - r.top) / r.height) * 2 - 1);
      }
      return;
    }
    const dx = e.clientX - g.x;
    const dy = e.clientY - g.y;
    g.x = e.clientX;
    g.y = e.clientY;
    if (!dragRef.current.dragged && isDrag(e.clientX - g.x0, e.clientY - g.y0)) {
      if (g.touch && Math.abs(e.clientY - g.y0) > Math.abs(e.clientX - g.x0)) {
        dragRef.current.active = false; // vertical swipe on touch: the page scrolls
        return;
      }
      dragRef.current.dragged = true;
      e.currentTarget.setPointerCapture(e.pointerId);
      useHero.getState().setHover(null);
    }
    if (dragRef.current.dragged) controllerRef.current?.orbitBy(dx, g.touch ? 0 : dy);
  };
  const endDrag = (e: PointerEvent<HTMLDivElement>) => {
    dragRef.current.active = false;
    if (e.currentTarget.hasPointerCapture?.(e.pointerId)) e.currentTarget.releasePointerCapture(e.pointerId);
  };
  const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    const c = controllerRef.current;
    if (!c) return;
    const keys: Record<string, () => void> = {
      ArrowLeft: () => c.orbitBy(-36, 0),
      ArrowRight: () => c.orbitBy(36, 0),
      ArrowUp: () => c.orbitBy(0, -28),
      ArrowDown: () => c.orbitBy(0, 28),
      "+": () => c.zoomBy(0.8),
      "=": () => c.zoomBy(0.8),
      "-": () => c.zoomBy(1.25),
      _: () => c.zoomBy(1.25),
      r: () => c.reset(),
      R: () => c.reset(),
      Home: () => c.reset(),
    };
    const run = keys[e.key];
    if (run) {
      e.preventDefault();
      run();
    }
  };

  const showScene = webgl && !sceneFailed;
  const animateIntro = !(reduced || returning);
  const sceneUiShown = !showScene || phaseReached(heroPhase, "living");
  const reveal = (i: number) =>
    animateIntro
      ? {
          initial: { opacity: 0, y: 22, clipPath: "inset(0% 0% 100% 0%)" },
          animate: { opacity: 1, y: 0, clipPath: "inset(0% 0% 0% 0%)" },
          transition: { delay: 0.35 + i * 0.12, duration: 0.62, ease: EASE },
        }
      : { initial: false as const, animate: { opacity: 1 } };

  return (
    <div className="bg-app text-main">
      <section ref={sectionEl} className="relative isolate flex min-h-svh flex-col overflow-hidden" aria-labelledby="hero-title">
        <AmbientBackground
          shape={desktop ? "wide" : "tall"}
          animated={!reduced && !saveData && quality !== "low"}
          start={sceneReady || !showScene || ambientDue}
          play={visible && !paused}
          fadeIn={animateIntro}
        />
        <header
          className="pointer-events-none relative z-10 flex items-start justify-between gap-6 px-6 py-5 transition-opacity duration-300 md:items-center md:px-12"
          style={{ opacity: entering ? 0 : 1 }}
        >
          <span className="font-display shrink-0 text-3xl tracking-tight">KUAN</span>
          <span className="label-mono text-right text-muted">IDEATION 2026 · Agri Tech · Team KAJU KATLI</span>
        </header>

        <motion.div
          className="pointer-events-none relative z-10 mt-[42svh] grid gap-5 bg-app px-6 pb-8 pt-5 md:mt-auto md:grid-cols-[minmax(0,30rem)_1fr] md:items-end md:gap-10 md:bg-transparent md:px-12 md:pb-10 md:pt-0"
          animate={{ opacity: entering ? 0 : 1, y: entering ? 12 : 0 }}
          transition={{ duration: reduced ? 0.12 : 0.28 }}
        >
          <div className="pointer-events-auto">
            <motion.p className="label-mono text-muted" {...reveal(0)}>
              KUAN — Integrated Aquifer Intelligence
            </motion.p>
            <h1 id="hero-title" className="font-display mt-4 text-[clamp(2.6rem,6.4vw,5.5rem)] leading-[0.98] tracking-[-0.02em]">
              <motion.span className="block" {...reveal(1)}>
                Understand the aquifer.
              </motion.span>
              <motion.span className="block italic text-muted" {...reveal(2)}>
                Plan with evidence.
              </motion.span>
            </h1>
            <motion.p className="mt-5 max-w-[52ch] text-base text-muted md:text-lg" {...reveal(3)}>
              KUAN turns uncertain well-to-well interference into explainable, robust weekly pumping plans — and shows what to measure next.
            </motion.p>
            <motion.div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-3" {...reveal(4)}>
              <Link
                to={target}
                onClick={onEnter}
                onKeyDown={onEnterKey}
                onMouseEnter={() => (chunk.current ??= prefetchWorkspace())}
                onFocus={() => (chunk.current ??= prefetchWorkspace())}
                className="bg-accent inline-flex h-14 items-center rounded-sm px-8 text-base font-semibold uppercase tracking-[0.08em] text-[color:var(--on-accent)] transition-transform hover:brightness-110 active:scale-[0.98]"
                aria-describedby="enter-desc"
              >
                Enter KUAN
              </Link>
              <a href="#method" className="text-sm text-accent underline-offset-4 hover:underline">
                Explore the method →
              </a>
              <span id="enter-desc" className="sr-only">
                Opens the KUAN workspace (Davanagere hybrid cluster by default; the CALC-01 benchmark stays selectable).
              </span>
            </motion.div>
          </div>
          <div
            className="pointer-events-none flex min-w-0 flex-col gap-3 transition-opacity duration-700 md:items-end"
            style={{ opacity: sceneUiShown ? 1 : 0 }}
          >
            <div className="flex flex-col gap-2 md:items-end">
              <HeroLegend className="-mx-6 max-w-[100vw] overflow-x-auto px-6 pb-1 md:mx-0 md:max-w-[42rem] md:overflow-visible md:px-0 md:pb-0" />
              {showScene ? <HeroControls /> : null}
            </div>
            <p className="label-mono max-w-[46rem] text-[10px] leading-relaxed text-muted md:text-right">
              {showScene
                ? "FIG. 01 — CALC-01 software-test benchmark cluster, not a real site. Layering conceptual · wells and receptors software-test values · drawdown modelled by the KUAN engine (scenario-robust plan, nominal response) · vertical scale ×4, drawdown ×8 · motion illustrative."
                : "FIG. 01 — Static cutaway of the CALC-01 software-test benchmark cluster (3D unavailable on this device). Not a real site; layering conceptual."}
            </p>
          </div>
        </motion.div>

        <div
          ref={sceneEl}
          tabIndex={0}
          role="application"
          aria-roledescription="interactive 3D scene"
          aria-label="Cutaway of the CALC-01 software-test benchmark cluster"
          aria-describedby="hero-help"
          // On phones the canvas is only the top band, so the details panel below it never overlaps WebGL; the dive takes the full screen.
          className={`absolute inset-x-0 top-0 z-0 touch-pan-y select-none outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--focus)] ${entering ? "h-svh" : "h-[50svh] md:h-svh"}`}
          data-phase={heroPhase}
          data-quality={quality}
          data-ready={sceneReady ? "1" : "0"}
          data-webgl={showScene ? "1" : "0"}
          data-fallback={showScene ? "none" : sceneFailed ? "failed" : "no-webgl"}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={endDrag}
          onPointerCancel={endDrag}
          onPointerLeave={(e) => e.pointerType === "mouse" && controllerRef.current?.setParallax(0, 0)}
          onKeyDown={onKeyDown}
        >
          {showScene ? (
            // Own boundary: if the 3D chunk or WebGL start-up fails, only the scene falls back (static cutaway); the
            // headline, copy and ENTER KUAN are outside it and keep working.
            <ErrorBoundary onError={onContextLost} fallback={() => <div data-hero-fallback className="bg-app absolute inset-0" />}>
            <Suspense fallback={null}>
              <HeroScene
                quality={quality}
                autoQuality={!forcedQuality}
                reduced={reduced}
                layout={desktop ? "side" : "stacked"}
                visible={visible}
                entering={entering}
                dispose={dispose}
                skipIntro={returning}
                controllerRef={controllerRef}
                dragRef={dragRef}
                labels={labels}
                statsRef={sceneEl}
                onReady={onReady}
                onDiveDone={onDiveDone}
                onContextLost={onContextLost}
              />
            </Suspense>
            </ErrorBoundary>
          ) : (
            <Poster className="absolute inset-x-6 top-16 h-[30svh] md:left-[38%] md:right-12 md:top-20 md:h-[62svh]" />
          )}
          {showScene ? <HeroLabels registry={labels} desktop={desktop} /> : null}
        </div>
        <p id="hero-help" className="sr-only">
          Drag to orbit; scroll up to zoom in, and scroll down to return to the full view before the page scrolls. Click a layer, a well, a receptor or the water
          table for details. With the scene focused, the arrow keys orbit, plus and minus zoom and R resets the view. The legend buttons inspect each object; Escape
          closes the details.
        </p>
        {showScene ? <HeroTooltip /> : null}
        <HeroInfoPanel className="absolute inset-x-4 top-[calc(50svh+0.5rem)] z-20 max-h-[44svh] md:inset-x-auto md:right-6 md:top-20 md:max-h-none md:w-[20rem]" />

        <div aria-live="polite" className="sr-only">
          {announce}
        </div>
        <AnimatePresence>
          {overlay ? (
            <motion.div
              className="fixed inset-0 z-50 grid place-items-center bg-app"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: reduced ? 0.16 : 0.4 }}
            >
              {chunkError ? (
                <div className="text-center">
                  <p>Couldn't open the workspace.</p>
                  <button
                    type="button"
                    className="mt-3 rounded-sm border border-hair px-4 py-2"
                    onClick={() => {
                      chunk.current = prefetchWorkspace();
                      void finish();
                    }}
                  >
                    Retry
                  </button>
                </div>
              ) : null}
            </motion.div>
          ) : null}
        </AnimatePresence>
      </section>

      <section className="mx-auto grid max-w-6xl gap-10 px-6 py-24 md:grid-cols-2 md:px-12" aria-labelledby="problem-title">
        <div>
          <p className="label-mono text-muted">02 — The problem</p>
          <h2 id="problem-title" className="font-display mt-3 text-5xl leading-tight">Proximity is not connectivity.</h2>
        </div>
        <div className="space-y-4 text-muted">
          <p>
            In weathered and fractured hard-rock aquifers, neighbouring borewells may or may not share water-bearing fractures. Where they do, pumping at one
            well adds drawdown at another — including at drinking-water sources — and the strength of that interaction is rarely known.
          </p>
          <p>Plans made well by well can look safe under one assumed response and fail under another plausible one. KUAN makes that uncertainty explicit.</p>
        </div>
      </section>

      <section id="method" className="border-y border-hair bg-surface-1" aria-labelledby="method-title">
        <div className="mx-auto max-w-6xl px-6 py-24 md:px-12">
          <p className="label-mono text-muted">03 — How KUAN decides</p>
          <h2 id="method-title" className="font-display mt-3 text-5xl">From subsurface uncertainty to explainable groundwater decisions.</h2>
          <ol className="mt-12 grid gap-px overflow-hidden rounded-md border border-hair bg-[var(--border)] md:grid-cols-6">
            {PIPELINE.map(([name, text], i) => (
              <li key={name} className="bg-surface-1 p-4">
                <span className="label-mono text-accent">{String(i + 1).padStart(2, "0")}</span>
                <p className="mt-2 font-semibold">{name}</p>
                <p className="mt-2 text-sm text-muted">{text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 py-24 md:px-12" aria-labelledby="truth-title">
        <p className="label-mono text-muted">04 — Product truth</p>
        <h2 id="truth-title" className="font-display mt-3 text-5xl">One assumed aquifer, or every documented one.</h2>
        <div className="mt-10">
          <ProductTruth />
        </div>
      </section>

      <section className="border-t border-hair bg-surface-1" aria-labelledby="claims-title">
        <div className="mx-auto grid max-w-6xl gap-10 px-6 py-24 md:grid-cols-2 md:px-12">
          <div>
            <p className="label-mono text-muted">05 — Honest limits</p>
            <h2 id="claims-title" className="font-display mt-3 text-5xl">What KUAN will not claim.</h2>
          </div>
          <ul className="space-y-3 text-muted">
            {[
              "No guarantee for the real aquifer: robustness holds only for the documented scenarios and the response approximation.",
              "No pump control, quotas or enforcement. The software proposes; people decide.",
              "No measured water savings or yield gains without a valid comparison.",
              "No fracture connections inferred from distance or maps.",
              "The demonstration data are software-test values or cited regional priors on a hypothetical layout; field use needs pumping tests, consent and expert review.",
            ].map((t) => (
              <li key={t} className="border-l-2 border-hair pl-4">
                {t}
              </li>
            ))}
          </ul>
        </div>
      </section>

      <footer className="mx-auto flex max-w-6xl flex-col gap-2 px-6 py-10 text-sm text-muted md:flex-row md:justify-between md:px-12">
        <span>KUAN · Team KAJU KATLI (team leader ADITHYA D) · IDEATION 2026, Agri Tech</span>
        <span>Fonts: Instrument Serif, Instrument Sans, IBM Plex Mono (SIL OFL). No trackers or third-party scripts.</span>
      </footer>
    </div>
  );
}
