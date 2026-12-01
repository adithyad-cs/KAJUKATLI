# 16 — Landing Page and Motion Specification

| Field | Value |
|---|---|
| Document | `docs/LANDING_PAGE_AND_MOTION_SPEC.md` (16 of 34) |
| Status | v0.2 — **implemented in M1 (local, 2026-11-30)**; the implementation record and deviations are in §12. §13 describes the approved ambient background |
| Last updated | 2026-11-29 |
| Owner (role) | UI/UX lead + frontend/visualization lead |
| Depends on | [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md), [UI_UX_REFERENCE_RESEARCH.md](UI_UX_REFERENCE_RESEARCH.md), [3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) (R3F selected for the hero) |

## 1. Goals and honesty constraint

1. Create curiosity in the first five seconds: a cinematic, interactive **conceptual aquifer cutaway** with editorial typography.
2. Move users into the real application through a working **ENTER KUAN** transition.
3. Stay fast, accessible and honest. **The hero is conceptual artwork, not a simulation.** It is captioned as such and never reuses workspace data styling ([DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) §3, class `conceptual`).

> **Amendment (2026-11-30, ADR-024)**: at the team leader's instruction, the hero now shows the **synthetic demonstration cluster**, built from exported engine outputs rather than free-form artwork. It is still not a simulation: layering is `conceptual`, wells and receptors are `synthetic`, drawdown is `modelled` (exaggerated for display), motion is illustrative, and every value carries its unit and data class. It still never reuses the workspace's data styling.

## 2. Information architecture of the landing route (`/`)

| Order | Section | Purpose | Notes |
|---|---|---|---|
| 1 | **Hero** (100 svh) | Identity, proposition, cutaway, ENTER KUAN | §3–§5 |
| 2 | **The problem** | Hard-rock heterogeneity; proximity ≠ connectivity; individual plans conflict | Editorial two-column text with one annotated cross-section figure (FIG. 02, conceptual) [D1 p.3–4] |
| 3 | **How KUAN decides** | Evidence → Hydrogeology → Spatial uncertainty → Hydraulic response → Robust allocation → Value of information | One horizontal pipeline diagram with hover detail. **No three-card grid** |
| 4 | **Product truth** | A real workspace preview (synthetic demo cluster) | Screenshot or lightweight preview with the SYNTHETIC tag; links into `/app/aquifer` |
| 5 | **What KUAN will not claim** | Credibility: no guarantees, no pump control, no measured savings [D1 p.15] | A short list in `label-mono` style |
| 6 | **Footer** | Team KAJU KATLI, IDEATION 2026 (Agri Tech), sources link, licence notes | No tracking scripts |

## 3. Hero composition and copy

**Desktop (≥ 1280 px)**: the cutaway occupies the centre-right two-thirds; the headline block is anchored bottom-left; ENTER KUAN sits bottom-right, forming a diagonal reading path (pattern from Motion's site, adapted; [UI_UX_REFERENCE_RESEARCH.md](UI_UX_REFERENCE_RESEARCH.md) §3.2). A minimal top bar holds the KUAN wordmark (left), anchor links Method · Science · Team, and a small "Enter" link (right).

| Element | Copy (final candidate) | Style token |
|---|---|---|
| Eyebrow | `INTEGRATED AQUIFER INTELLIGENCE` | `label-mono`, `--text-secondary` |
| Headline | **Understand the aquifer.** *Plan with evidence.* | `display-xl` Instrument Serif; second sentence in `--text-secondary` (two-tone) |
| Subhead (≤ 2 lines) | KUAN turns uncertain well-to-well interference into explainable, robust weekly pumping plans — and shows what to measure next. | `body` 18–20 px, max 52 ch |
| Primary CTA | **ENTER KUAN** | Primary button XL; uppercase, tracking +0.08 em |
| Secondary | Read the method → | Link, scrolls to section 3 |
| Figure caption (under scene) | `FIG. 01 — CONCEPTUAL CUTAWAY. ILLUSTRATIVE ONLY; NOT A MODEL OF ANY REAL SITE.` | `label-mono`, `--text-secondary` |

The tagline "From subsurface uncertainty to explainable groundwater decisions." appears in section 3 and in metadata (`<meta name="description">`, Open Graph).

## 4. Hero scene (React Three Fiber)

**Stack**: three r187, @react-three/fiber 9.8.2, @react-three/drei 10.7.9, @react-three/postprocessing 3.2.2 (optional SMAA), maath 0.10.8 for damping. All geometry is **procedural** (generated in code). No downloaded models, so no licence or asset-size risk.

### 4.1 Scene graph

| Element | Construction | Notes |
|---|---|---|
| Block diagram | Rectangular block (≈ 4 × 3 units) with one cut corner revealing strata on two faces | Classic geological block-diagram metaphor (seen in three.js showcase dioramas) |
| Terrain top | Low-amplitude procedural heightfield (simplex noise) with a subtle **field-plot patchwork** shader (warm greens and ochres, low saturation) | Agricultural context without literal crops |
| Strata (cut faces) | Bands: soil (thin brown), **saprolite** (`saprolite-400`), **fissured layer** (`fissure-400` with thin fracture line work), **fresh basement** (`basement-400`) | Ordering from [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) §3 / [D1 p.4] figure |
| Fracture line work | Thin lines on the cut face of the fissured layer; a few sub-horizontal, a few dipping | Explicitly decorative; never shown as connected paths between wells |
| Borewells | 3–5 slender cylinders from the surface into the fissured layer; casing ring at the top | Hover highlight |
| Water table | Translucent teal sheet inside the block, intersecting the cut faces as a crisp line; gentle conceptual cones around wells | Conceptual only, no values |
| Particles | ≤ 4,000 points drifting slowly within the fissured band, gently converging toward wells (desktop High); 1,500 (Balanced); none (Low-power/mobile) | Conceptual; caption covers it |
| Depth ticks | Thin tick marks on the cut face, labelled `illustrative scale` (no metre values) | Avoids implying measured depths |
| Annotations | 3 HTML labels with leader lines: "Saprolite — storage", "Fissured layer — flow paths (where connected)", "Borewell" | drei `Html`; hidden on small screens |

### 4.2 Lighting and look

* Soft key light from the upper left, cool rim light, low ambient. ACES Filmic tone mapping. sRGB output.
* Materials: matte (roughness 0.7–0.9) for rock; satin for the water sheet (roughness 0.25, transmission avoided for performance; alpha blending instead).
* Post-processing: optional SMAA only. **No bloom or neon glow** (anti-vibe rule, [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §11).
* Background: `ink-950` with a very subtle vignette produced by lighting, not a CSS gradient.

### 4.3 Hero interactions

| Interaction | Behaviour | Reduced motion |
|---|---|---|
| Ambient camera drift | Slow orbit oscillation ±8° over 18 s | Off (static frame) |
| Cursor parallax | Camera offset up to ±3° following the pointer, damped (maath `damp3`, λ ≈ 4) | Off |
| Well hover / focus | Well highlights in `aquifer-300`; label appears | Highlight without animation |
| Layer reveal on scroll | Strata separate up to 6% vertically ("exploded view") while scrolling out of the hero | Off |
| Visibility | Render loop pauses when the hero is off-screen (IntersectionObserver) or the tab is hidden | – |

## 5. ENTER KUAN — transition specification

### 5.1 Semantics

The CTA is a real link: React Router `<Link to="/app/overview">`, rendered as an `<a href="/app/overview">`, so middle-click, copy link, open-in-new-tab and assistive technology work natively. A click handler intercepts plain left-clicks to run the transition, then navigates. It is never a fake scroll button.

Deep links: if the landing was reached with `?next=/app/aquifer` (or similar `/app/*` path, allow-listed), ENTER KUAN navigates there instead.

### 5.2 Timeline (default motion)

| t (ms) | Event |
|---|---|
| 0 | Click or keypress. Button press state (scale 0.98, 80 ms). `aria-live="polite"` announces "Opening the KUAN workspace". |
| 0 | Start `import()` of the app route chunk (already prefetched on CTA hover, focus or idle) and prefetch the demo cluster scene manifest (TanStack Query `prefetchQuery`). |
| 0–1200 | Camera dives down the nearest borewell, through the water-table sheet into the fissured layer (ease-emphasized). The headline block fades and translates 12 px down (240 ms). |
| 900–1300 | Full-screen overlay fades from transparent to `--bg` (`ink-950`) over 400 ms. |
| ≥ 1200 and chunk ready | `navigate(target, { viewTransition: true })` when the View Transitions API is supported, otherwise a plain navigate under the overlay. The landing unmounts, and the R3F renderer is disposed (`gl.dispose()`, `forceContextLoss()`) — the clean switch measured in [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §2.3. |
| +0–480 | The workspace shell fades in (overlay out); the first 3D scene renders when data arrives (skeleton viewport meanwhile). |

**Budget**: visible response within 100 ms; total time to the app shell ≤ 2.0 s on a 20 Mbps connection with the chunk prefetched (to be verified in B-LP-01).

### 5.3 Reduced motion and accessibility

* `prefers-reduced-motion: reduce`: no camera dive. A 160 ms opacity crossfade, then navigate.
* Keyboard: the CTA is in the tab order right after the headline, with a visible 2 px focus ring. Enter activates (link semantics). A visually hidden description explains the destination.
* Screen readers: the hero canvas is `aria-hidden="true"`. The headline, subhead and caption convey the content. The announcement is made via a polite live region.
* If the chunk fails to load, the overlay shows "Couldn't open the workspace — Retry" with technical detail behind a toggle. The CTA never becomes a dead end.

## 6. Performance and progressive enhancement

| Measure | Specification |
|---|---|
| First paint | Server-free static HTML/CSS hero with headline, CTA and a **poster image** (AVIF/WebP, ≤ 120 KB) of the cutaway; LCP element = headline |
| Lazy 3D | Three.js/R3F code is loaded in a separate chunk after first paint (`requestIdleCallback` or 1.5 s timeout), only if WebGL2 is available and the device passes the capability check |
| DPR | Clamp `[1, 1.75]` desktop, `[1, 1.25]` tablet; drei `PerformanceMonitor` adjusts between bounds (`onDecline` → step down; `flipflops={3}` → `onFallback` to poster) |
| Frame loop | `frameloop="always"` while visible and animating; `"demand"` when reduced motion or idle; paused when off-screen or hidden |
| Budgets | ≤ 300k triangles; ≤ 80 draw calls (instanced particles = 1 call); textures procedural; GPU memory ≤ 128 MB (estimated from buffers) |
| Payload | Landing initial JS ≤ 600 KB gzip including the hero chunk (B-3D-07) |
| Core Web Vitals | LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1 on the reference laptop (B-LP-01) |
| Fonts | Self-hosted; only Instrument Serif 400 and Instrument Sans variable subsets preloaded |

## 7. Fallbacks

| Condition | Experience |
|---|---|
| WebGL2 unavailable or context creation fails | Poster image with the same composition and caption; CTA unaffected |
| Low-power heuristics (`deviceMemory` ≤ 4, `hardwareConcurrency` ≤ 4, Save-Data) | Poster with subtle CSS parallax on pointer (disabled under reduced motion) |
| Mobile (< 768 px) | Stacked layout: poster, headline, subhead, CTA; optional "View in 3D" toggle on capable devices |
| Runtime performance collapse | `PerformanceMonitor` fallback swaps to the poster with a 240 ms crossfade |
| WebGL context lost | Swap to the poster silently |

## 8. Motion system (DOM)

* **Library**: Motion 14.14.0 (MIT; `motion/react`). App-wide `MotionConfig reducedMotion="user"`, which per the official docs disables transform and layout animations while keeping opacity and colour. The `useReducedMotion()` hook gates bespoke 3D motion.
* **Headline entrance**: lines revealed with a mask (clip-path inset), translateY 24 px → 0, 480 ms, ease-emphasized, 80 ms stagger; subhead and CTA follow (+120 ms).
* **Section reveals**: `whileInView` with opacity 0 → 1 and translateY 12 px → 0, 240 ms, once.
* **No scroll-jacking**: native scrolling; no smooth-scroll library. Parallax is limited to the hero canvas.
* **GSAP not used** (licence is proprietary "Standard No Charge" and duplicates Motion; ADR-010).

## 9. Responsive specification

| Breakpoint | Layout |
|---|---|
| ≥ 1280 | Diagonal composition (§3); scene 60–66% width; headline `display-xl` 88 px |
| 1024–1279 | Scene 55% right; headline 72 px; annotations reduced to 2 |
| 768–1023 | Scene top (60 svh), text block below; CTA full-width at 480 px max |
| < 768 | Poster (40 svh) + text + CTA; headline clamp to 44–52 px; 3D opt-in |

## 10. Metadata and privacy

`<title>KUAN — Integrated Aquifer Intelligence</title>`, description with the tagline, and a static Open Graph image (the poster plus wordmark). **No analytics, trackers or third-party scripts** (Render-only and privacy rules). All assets are served from the Render static site.

## 11. Acceptance criteria

| ID | Criterion |
|---|---|
| AT-LP-01 | The hero renders the cutaway on the reference laptop at Balanced profile with p95 frame time ≤ 33 ms |
| AT-LP-02 | Headline, subhead, caption and CTA are present and match the copy deck; caption states the conceptual nature |
| AT-LP-03 | ENTER KUAN navigates to `/app/overview` (or an allow-listed `next`) and the workspace loads; browser back returns to the landing |
| AT-LP-04 | Keyboard-only activation works; focus is visible; the live region announces the transition |
| AT-LP-05 | With reduced motion on, no camera animation occurs; a crossfade of ≤ 160 ms is used |
| AT-LP-06 | WebGL disabled ⇒ poster fallback; CTA works |
| AT-LP-07 | Mobile (375 × 812) layout passes visual review; no horizontal scroll |
| AT-LP-08 | The R3F context is disposed before the workspace context is created (only one canvas in the DOM after navigation) |
| AT-LP-09 | Lab metrics: LCP ≤ 2.5 s, CLS ≤ 0.1, INP ≤ 200 ms (B-LP-01) |
| AT-LP-10 | No requests to hosts other than the KUAN static site and API |
| AT-LP-11 | Axe automated scan: 0 critical or serious violations |
| AT-LP-12 | Chunk-load failure shows a retry state (simulated offline) |

## 12. Implementation record (M1, 2026-11-30)

**Code**: `apps/web/src/features/landing/` — `HeroScene.tsx` (React Three Fiber host), `HeroRuntime.ts` (frame loop, interaction), `HeroWorld.ts` (three.js scene), `heroCamera.ts`, `heroTimeline.ts`, `heroData.ts` + `hero-scene.json` (engine export, ADR-024), `heroTextures.ts` (procedural), `HeroOverlay.tsx` (labels, tooltip, details panel, legend, controls), `Poster.tsx` (static fallback); the route is `apps/web/src/routes/Landing.tsx`.

**Scene sequence** (automatic; times are scene-clock seconds, which stretch on renderers slower than 10 fps):

| Scene | Time | What happens |
|---|---|---|
| A — arrival | 0–3.6 | The camera approaches out of darkness; fog thins; the terrain lights up |
| B — reveal | 2.0–4.6 | The north-east quarter lifts away; the soil, saprolite, fissured and basement faces light up from the top down; conceptual fracture lines appear |
| C — living aquifer | 4.2–5.6 | The water-table sheet rises into place in the cut, with the saturated zone and the water-table line on the faces |
| D — borewells | 5.2–7.0 | The five synthetic wells drill in (X-ray columns), then settle; W2 and W4 stay exposed in the cut |
| Pumping | 6.8–8.4 | The robust plan's modelled drawdown deepens, pumping wells pulse, particles drift to W4's open interval |
| E — composed | ≥ 8.4 | The composed view holds with a slow drift; copy, legend and controls are in place |

**Interaction**: raycast hover with highlighted layer boundaries and a tooltip (layers, wells, receptors, water table, with values at the cursor); click or tap to select (details panel; the camera re-frames the block beside it); Escape, the close button or a click on empty space deselects; drag to orbit (5 px click/drag threshold, damped, clamped); wheel up zooms in and wheel down returns to the full view before the page scrolls; cursor parallax and a focus light following the hovered point; horizontal swipe orbits on touch while vertical swipes scroll; the legend inspects every object from the keyboard; arrow keys, + / − and R work on the focused scene; **Pause motion** stops all looping motion (WCAG 2.2.2).

**ENTER KUAN**: repeat clicks are ignored; the copy fades; the camera dives into the cut beside W4 and through the water table while the framing expands to the full viewport; the overlay fades to the app background at 0.95 s; the hero's WebGL context is released before navigating to `/app/overview` (a 2.6 s safety timeout completes the navigation if the dive never reports). Reduced motion, no WebGL or a scene that is not ready use the 160 ms crossfade.

**Deviations from §1–§9** (for review):

| Specified | Implemented | Why |
|---|---|---|
| Conceptual artwork without values (§1) | Synthetic demo cluster from engine outputs, every value labelled | Team leader's instruction; ADR-024 |
| CTA bottom-right in a diagonal composition (§3) | CTA and "Explore the method" under the subhead; the right side is the interactive scene, legend and controls | The scene's controls occupy the bottom-right |
| "Read the method →" (§3) | "Explore the method →" | Team leader's copy |
| drei, maath, drei `PerformanceMonitor` (§4, §6) | Plain React Three Fiber, own damping and an own frame-time monitor that steps the quality down | Fewer dependencies; the monitor needed custom rules |
| Particles ≤ 4,000 in the fissured band (§4.1) | 220 (Balanced) / 420 (High) only around the pumping well W4 in the cut; none on Low-power | Restraint; avoid "random floating particles" |
| Layer reveal on scroll (§4.3) | Not implemented; the reveal is part of the intro, and the wheel zooms with page-scroll hand-off | Scroll is kept for the page |
| Poster on low-power devices and phones (§7, §9) | 3D at the Low-power profile everywhere WebGL2 works; phones render the scene in the top 50 % of the screen; the poster is only for no WebGL or a lost context | The interactive scene is the primary experience |
| Poster image (AVIF/WebP, §6) | Inline SVG static cutaway | No raster asset needed |

**Measured** (software rendering only; see [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §8): AT-LP-01 (p95 ≤ 33 ms at Balanced on the reference laptop) is **not verified**: no GPU was available.

**Acceptance fixes (2026-12-01)**, no change to the landing's design:

* The hero scene has its own error boundary. If the 3D chunk or WebGL start-up fails, the scene falls back to the static cutaway (`data-fallback="failed"`); the headline, copy and ENTER KUAN stay outside the boundary and keep working.
* ENTER KUAN stays a native link. Space now activates it like Enter (no page scroll) through a synthetic click, so every input runs the same flow: prefetch, dive, WebGL release, navigation.
* Each `/app/*` screen loads through a retryable import with its own error boundary. A failed chunk shows a KUAN-styled message with **Retry**; Retry re-imports the failed module with an `attempt` parameter, because browsers cache a failed `import()`, so it recovers without a page reload. Errors outside a screen reach a router-level KUAN error page.
* `og:image` points to a local, self-contained `public/og-poster.svg` (1200 × 630, no remote fonts or images). Some social platforms do not render SVG previews; a PNG rendition would be needed for those.
* Tests: `e2e/resilience.spec.ts`, `src/app/retryableImport.test.ts`, `src/app/RouteBoundary.test.tsx`.


## 13. Ambient background ("Ambient Aquifer"), approved 2026-12-01

Branch `experiment/kuan-ambient-background`, worktree `../KUAN-ambient-background-experiment`, created 2026-11-30 and aligned on 2026-12-01 onto
the approved baseline `ffe9441` (tag `kuan-approved-baseline-20261130`, including the M1 acceptance fixes). **Approved by the team leader on
2026-12-01 and merged into the local baseline.** The previous baseline without it is `ffe9441` (kept in the savepoint archive).

**Concept.** The plain page colour behind the hero becomes a slow, graded loop of real footage: a flooded rock cave lit by a single shaft of
daylight that falls behind and onto the aquifer block, with soft water-light caustics drifting over the rock in the open upper and right area.
Deep ink and slate (mineral blue) in the shadows, muted aquifer teal in the light (one gradient map built from the design tokens). Decorative
only: it is not data, not a model output and not the study area (KUAN's aquifers are weathered and fractured hard rock, not caves), so it
carries no data class and is hidden from assistive technology.

**Assets.** "Underwater Cave with Stunning Light Beam" by JUN HO LEE and "Peaceful Water Ripple Reflections in Sunlight" by dumitru bumbu
(both Pexels, Pexels License: commercial use and modification permitted, attribution not required). Sources, licence check, every processing
step and the checksums are recorded beside the files in `apps/web/public/media/ambient/SOURCE-AND-LICENSE.md`.

**Layering (no foreground change).** `AmbientBackground` is the first child of the hero `<section>` (`relative isolate`), at `-z-10`:
directly above the page colour (`bg-app` on the route root) and below the header, copy, canvas, labels and panels. Video (or its still) →
contrast overlays → the unchanged hero. `pointer-events: none`, `aria-hidden`; the canvas keeps every hover, click, drag and wheel. The phone
copy panel stays opaque; the background fades into it above 42svh.

**Motion.** The light shaft runs at 0.5× (every 59.94 fps source frame shown once at 29.97 fps); the caustics run at about 0.58× with blended
frame interpolation, only their bright light network kept, softened and masked away from the copy column, the bottom band and the header strip.
A 13.11 s loop whose last 3 s crossfade into its start (the wrap step is within the ordinary frame-to-frame range). Mean brightness drifts
gently between 44 and 56 (of 255) over the loop.
No cursor effects, particles or flashes are added.

**Loading and playback.** The still (WebP, 43 KB desktop, 35 KB phone) paints with the page and fades up over 2.4 s with the introduction (no fade for
returning visitors or reduced motion). The video starts once the hero scene is ready (or after 3 s) and fades in when it is playing; its first
frame equals the still. VP9 WebM first, H.264 MP4 fallback; side layout 1920 × 1080 (4.87 MB WebM, 6.52 MB MP4), stacked layout 720 × 1280
(2.11 MB WebM, 2.20 MB MP4). Muted, looping, inline, no picture-in-picture or remote playback. It pauses when the hero is off screen, when the
page is hidden and when **Pause motion** is pressed (WCAG 2.2.2). Reduced motion, the Low-power quality profile and Save-Data show the still
only. The element is released (source removed, `load()`) on unmount, so no video survives ENTER KUAN. Local files only; the offline snapshot
copies them with the rest of `public/`.

**Contrast** (WCAG, text token against the 95th-percentile background luminance in each text box, worst of six samples across the loop):
hero copy ≥ 5.9:1 everywhere (headline ≥ 10.9:1, body ≥ 8.5:1, caption ≥ 6.1:1, header line ≥ 6.5:1); baseline 8.0–16.1:1. The header strip
and the copy column are locally darkened for this; an earlier overlay left the header line at 2.6:1 and was corrected.

**Tests.** Unit: `AmbientBackground.test.tsx` (still-only paths, lazy start, local muted looping source and its release, pause and resume).
End-to-end: `e2e/ambient.spec.ts` (plays behind the hero and stays inert to the pointer, no third-party requests, Pause motion, reduced motion
and Low-power still, portrait source on phones).

**Open for the team leader.** (1) CLAUDE.md §4.7 asks for conceptual art to be captioned; the footage is decorative and the copy was kept
unchanged on instruction, so no caption was added; a short clause in the FIG. 01 caption is possible. (2) The Pexels licence was read through
search extracts (the site blocks automated requests here); confirm it in a browser before any deployment. (3) Measured with software
rendering only; GPU and hardware video decoding are not verified.

## Related documents

[DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) · [UI_UX_REFERENCE_RESEARCH.md](UI_UX_REFERENCE_RESEARCH.md) · [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) · [3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) · [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) · [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md)
