# 14 — UI/UX Reference Research

| Field | Value |
|---|---|
| Document | `docs/UI_UX_REFERENCE_RESEARCH.md` (14 of 34) |
| Status | Research complete for the documentation phase (2026-11-29) |
| Last updated | 2026-11-29 |
| Owner (role) | UI/UX lead |
| Feeds | [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md), [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md), [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) |

## 1. Method and evidence standard

* Sites were opened in headless Chromium (Playwright) through the session proxy at 1440 × 900 and captured at the top of the page and after one scroll step. The screenshots were then **viewed and analysed**. Text content was also fetched where useful.
* Network access was limited to an allowlist. On request, the environment owner approved two allowlist changes: research hosts, then the image and style CDN hosts the galleries depend on. Some sites still blocked automated browsing.
* **Evidence classes** used below:
  * **Visually inspected**: the page rendered with its styles and images, and the screenshots were reviewed.
  * **Partially accessed**: HTML loaded but images or styles were blocked, or content sits behind a login.
  * **Inaccessible**: blocked or failed.
  * **Text only**: documentation read as text, with no visual analysis.
* **Limitation**: static screenshots do not show motion. Animation behaviour is noted only where the page structure makes it evident (for example a particle canvas), and is otherwise marked *motion not observed*.
* Screenshots are kept in the session scratchpad (not in the repository): `shots/`, `shots/v2/`, `shots/v3/`.
* Originality: references are studied for principles only. KUAN copies no layout, code, brand asset, logo, illustration or proprietary template ([§6](#6-originality-and-licensing-rules)).

## 2. Access summary

| # | Resource | URL | Evidence class |
|---|---|---|---|
| 1 | Linear (landing + product UI preview) | https://linear.app/ | **Visually inspected** (after CDN allowlisting; unstyled on first attempt) |
| 2 | Motion (landing) | https://motion.dev/ | **Visually inspected** |
| 3 | GSAP (landing) | https://gsap.com/ | **Visually inspected** |
| 4 | three.js homepage + examples (`webgl_texture3d`, `webgl_clipping_stencil`) | https://threejs.org/ | **Visually inspected** |
| 5 | earth :: nullschool | https://earth.nullschool.net/ | **Visually inspected** (data layer rendered after its data host was allowlisted) |
| 6 | Seequent Leapfrog Works — features | https://www.seequent.com/products-solutions/leapfrog-works/features/ | **Visually inspected** (marketing page with product UI screenshot) |
| 7 | Kitware Glance (app entry) | https://kitware.github.io/glance/app/ | **Visually inspected** (app landing state; sample data not loaded) |
| 8 | VTK.js VolumeViewer example | https://kitware.github.io/vtk-js/examples/VolumeViewer.html | Visually inspected (file-drop state only) |
| 9 | Framer Marketplace — templates, SaaS and AI categories | https://www.framer.com/marketplace/templates/ | **Visually inspected** (template thumbnails; preview videos blocked) |
| 10 | One Page Love — home, templates (SaaS, Experimental) | https://onepagelove.com/ | **Visually inspected** (after CDN allowlisting) |
| 11 | Recent.design | https://recent.design/ | Partially accessed (some thumbnails blocked) |
| 12 | Webflow Templates | https://webflow.com/templates | Visually inspected (category cards and thumbnails) |
| 13 | Figma Community | https://www.figma.com/community | Partially accessed (hero and featured banner; feeds blank) |
| 14 | Mobbin | https://mobbin.com/ | Partially accessed (marketing page; app-screen library requires login) |
| 15 | Land-book | https://land-book.com/ | Partially accessed (page and filters load; thumbnails refused by its CDN to the automated client) |
| 16 | Awwwards (home, `/websites/animation/`) | https://www.awwwards.com/ | **Inaccessible** (HTTP 502 in the browser; connection failure via curl) |
| 17 | SiteInspire | https://www.siteinspire.com/ | **Inaccessible** (Vercel Security Checkpoint, HTTP 429) |
| 18 | R3F docs, Motion docs, GSAP docs, Cesium, deck.gl | various | Text only (used in [3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) and [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md)) |

Coverage against the brief: 10+ references studied; premium landing pages (Linear, Motion, GSAP); production application interfaces (Linear's product UI, Seequent Leapfrog Works, Kitware Glance); scientific and 3D references (earth.nullschool, three.js volume example, Leapfrog 3D model, Glance sample renders).

## 3. Reference studies

### 3.1 Linear — premium landing with product truth (visually inspected)

* **Visual**: near-black canvas; a very large, tightly tracked sans-serif headline, left-aligned, on two lines ("The product development system for teams and agents"); a muted one-line subhead; the real product UI (app shell with left navigation, issue detail and a properties panel) as the hero image directly below. On scroll: a customer logo row, then a statement paragraph with a **two-tone headline** (white lead sentence, grey continuation), then three thin-line isometric technical drawings labelled `FIG 0.1`, `FIG 0.2`, `FIG 0.3` in small monospace capitals.
* **Typography**: one grotesque family at large scale with tight tracking; small monospace capitals for labels and captions.
* **Layout**: generous negative space; left-aligned editorial column; full-width product frame.
* **Navigation**: minimal top bar (Product, Resources, Customers, Pricing, Now, Contact), sign-in, and one high-contrast pill CTA.
* **Motion**: not observed (static capture).
* **Lessons for KUAN**: show the *real* workspace early (product truth over illustration); scientific-paper cues (figure numbering, monospace captions) suit a scientific product; restraint creates premium feel.
* **Adapt**: figure-label system for KUAN visuals ("FIG. 01 — CONCEPTUAL CUTAWAY"), two-tone statement typography, and a real workspace preview below the hero.
* **Avoid**: imitating Linear's exact composition or illustrations; dark-only monotony across the whole app.

### 3.2 Motion — particle hero and editorial composition (visually inspected)

* **Visual**: black canvas with a dense **particle sphere** (thousands of points, warm amber band through the centre); the headline sits bottom-left ("The animation library loved by humans and agents alike."); a supporting line below; a code-install field and a saturated yellow CTA bottom-right; uppercase monospace navigation with generous letter spacing.
* **Layout**: asymmetric. The visual dominates the centre-right, the text anchors bottom-left, and the CTA sits on the opposite corner, creating a diagonal reading path.
* **Motion**: the particle canvas implies animation, but motion was not observed in the static capture.
* **Lessons**: a single strong generative visual can carry a hero without cards; bottom-left anchoring leaves the visual unobstructed.
* **Adapt**: bottom-left headline block, CTA on the opposite axis, and a conceptual particle layer in the hero that is clearly decorative and confined to the landing page.
* **Avoid**: promotional banners and saturated yellow; particles in the scientific workspace (forbidden unless data-driven, [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §4).

### 3.3 GSAP — expressive typography (visually inspected)

* **Visual**: near-black with cream type; gigantic display wordmark-style headline ("Animate anything") broken across two lines with playful inserted 3D shapes; a bracketed descriptor; an outlined green pill CTA; a bright green announcement bar.
* **Lessons**: type itself can be the hero; strong brand personality.
* **Adapt**: confidence in scale contrast (huge display versus small captions).
* **Avoid**: playful objects, neon green banners and novelty letterforms, which clash with KUAN's scientific credibility. GSAP's licence is proprietary ("Standard No Charge"), which is one reason KUAN prefers Motion ([ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) ADR-010).

### 3.4 earth :: nullschool — data as the hero (visually inspected)

* **Visual**: a full-bleed globe on black with **animated wind particles derived from real model data**, in a blue-to-green palette with thin white coastlines. The UI chrome is a single "earth ≡" menu at bottom-left. When the data host was blocked, the page showed only coastlines and the error "Data download failed", which shows the visual is entirely data-driven.
* **Lessons**: when the data is good, minimal chrome lets it speak. Particle motion is legitimate **because it encodes computed vectors**.
* **Adapt**: viewport dominance and minimal persistent chrome in the Aquifer 3D workspace; an explicit, honest error state when data fails.
* **Avoid**: hiding all controls (KUAN users need visible layer and scenario controls).

### 3.5 Seequent Leapfrog Works — geological modelling workstation (visually inspected)

* **Visual**: a light marketing page framing a product screenshot. The 3D viewport shows a terrain block with coloured geological units and design objects; a **scene list** below has a visibility eye icon, object name, property dropdown (layer colour, lithology), colour swatch and **opacity slider** per row; a top toolbar holds view tools; tabs cover Projects, Scene View and Scene Files.
* **Lessons**: professional geoscience tools rely on a layer list with visibility, styling and opacity per object, and a dominant viewport. Such tools already exist, so KUAN's differentiation is the decision workflow, not 3D viewing.
* **Adapt**: layer rows with eye toggle, swatch or legend chip, opacity slider and data-class badge (KUAN addition); scene-list ergonomics.
* **Avoid**: dense desktop-era toolbars and small icons; a saturated "rainbow" unit palette without legend discipline.

### 3.6 Kitware Glance — VTK.js scientific viewer (visually inspected)

* **Visual**: a Material-style app landing with an "Open a file" drop zone and a sample-data gallery: a CT slice, a CAD part, a molecule, volume renderings and a LiDAR point cloud coloured by elevation.
* **Lessons**: VTK.js can deliver high-quality volume and point-cloud rendering in the browser. The generic UI shows that rendering quality alone does not make a premium product.
* **Adapt**: VTK.js rendering capability, with KUAN's own design system on top.
* **Avoid**: default Material styling and generic gallery tiles.

### 3.7 three.js examples — volume rendering and clipping (visually inspected)

* **`webgl_texture3d`**: a float volume rendered with MIP or isosurface style in viridis, with a lil-gui panel (clim1, clim2, colormap, renderstyle, isothreshold).
* **`webgl_clipping_stencil`**: solid geometry clipped by three planes with stencil-capped cross-sections. The FPS meter read 3–4 fps under software rendering, confirming the benchmark caveats ([BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §2.5).
* **Homepage**: the showcase grid includes diorama-like terrain in a glass block, an aesthetic close to geological **block diagrams**.
* **Adapt**: the block-diagram cutaway idea for the landing hero (conceptual); capped cross-sections as a visual metaphor in the hero.
* **Avoid**: debug-GUI aesthetics in the product.

### 3.8 Framer Marketplace — template landscape (visually inspected)

* **Visual**: a dark marketplace; category taxonomy (Software › AI, Apps, Fintech, SaaS); template thumbnails.
  * *SaaS*: "Metrivo — Untangle" (deep green field with a thin-line node network — restrained and technical), "Platform" (dark with orange accent and vertical type), "Dreelio" and "Zenvix" (light gradients plus dashboard screenshots).
  * *AI*: predominantly glowing gradients, glassy cards and generic "AI platform" heroes (Kyma, Fantom, Knotch, Artify, LanX and others).
* **Lessons**: the market is saturated with interchangeable gradient heroes. Restraint and domain specificity stand out (Metrivo).
* **Adapt**: thin-line diagrammatic illustration on a deep, desaturated field.
* **Avoid**: the dominant AI-template formula (giant gradient hero, glow, glass cards, three-feature grid). This is the "vibe-coded" look the brief prohibits.

### 3.9 One Page Love — editorial gallery (visually inspected)

* **Visual**: warm off-white paper-textured background; dark brown sans-serif headline with hand-drawn red underlines; tags in monospace (Portfolio, Service); site cards with real screenshots. The *Experimental* templates filter showed a terminal-style green-on-black template ("Phosphor").
* **Lessons**: a warm neutral ground plus monospace tags reads editorial and calm.
* **Adapt**: mineral off-white as KUAN's light-surface base; monospace metadata tags.
* **Avoid**: novelty terminal aesthetics.

### 3.10 Recent.design, Webflow Templates, Figma Community, Mobbin, Land-book (partial)

* **Recent.design**: a masonry gallery with a left navigation rail (Design, Launch Videos, Websites, OG Images) and filter chips (All, Web, Interface, Branding, Motion…). One thumbnail showed a 3D landscape. Lesson: chip filters plus masonry for browsing **evidence files** in KUAN's Evidence Manager.
* **Webflow Templates**: a centred headline, large search, and category cards with stacked thumbnails. Lesson: category cards for scenario templates ("Synthetic 5-well demo", "Blank cluster").
* **Figma Community**: a light, airy hero with a centred search; a featured carousel. Lesson: search-first discovery for large registries (wells and boreholes).
* **Mobbin**: a bold headline with inline app-icon tiles; the app-screen library requires login, so no application screens could be studied there.
* **Land-book**: category tiles (Websites, Sections, Mobile, Motion, OG Images, Headlines) and filter chips (Landing, Portfolio, Pricing…); thumbnails were not retrievable by the automated client.

### 3.11 The IDEATION submission deck style (team-provided)

The uploaded deck uses the organiser-style template: a dark circuit-board background with neon cyan and magenta outlines, and BIET and IDEATION logos [P1 s.1–7]. The deck must respect the official structure. **The KUAN product UI deliberately does not inherit the neon circuit aesthetic**, which the brief lists under "avoid excessive neon". KUAN's own visuals inside slides use the product's restrained palette ([HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) §4).

## 4. Synthesis: KUAN's design direction

| Principle | Evidence | KUAN application |
|---|---|---|
| Product truth beats decoration | Linear | The landing shows a real workspace preview after the hero; demo screens use real engine output (synthetic but computed) |
| Scientific-publication cues | Linear (FIG labels), One Page Love (mono tags) | Figure numbering, captions, data-class badges, units everywhere |
| Data as hero, minimal chrome | earth.nullschool | Viewport-dominant workspace; collapsible panels |
| Professional layer ergonomics | Leapfrog Works | Layer rows: eye, swatch, opacity, badge, legend |
| Asymmetric editorial hero | Motion | Bottom-left headline, ENTER KUAN on the opposite axis, conceptual cutaway centre-right |
| Restraint signals premium | Linear, Framer outliers | Two neutrals, one accent hue family, amber reserved for warnings |
| Differentiate from template saturation | Framer AI category | No glow gradients, no glass cards, no generic three-card features grid |

**Visual language name**: "Mineral & Water". Mineral off-white and basalt graphite as grounds, saprolite clay and fissure sage as geological accents, groundwater teal as the single interactive accent, and amber and red reserved strictly for warnings and violations. Details are in [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md).

## 5. Anti-patterns register (from this research)

| Anti-pattern | Seen in | Rule |
|---|---|---|
| Giant gradient hero + three feature cards | Framer AI templates | Prohibited |
| Neon outlines on dark tech backgrounds | Competition template | Not used in product UI |
| Glassmorphism everywhere | AI templates | Allowed only for transient overlays over 3D (legend backdrop), with ≥ 4.5:1 text contrast |
| Decorative particles implying data | Generic 3D sites | Landing only, labelled conceptual; workspace particles only from computed vectors |
| Cookie and promo clutter over the hero | Several | No promo bars; consent UI only if analytics are ever added (none planned) |
| Emoji or icon tiles inside headlines | Mobbin | Not used; tone is scientific |

## 6. Originality and licensing rules

* No copying of brand identities, logos, illustrations, layouts, template code or proprietary assets. Paid templates are not purchased (none required).
* Fonts are OFL-licensed and self-hosted ([DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §3). No third-party font CDN at runtime (Render-only rule).
* Hero geometry is procedural (generated in code) or created by the team. Third-party 3D assets require a recorded licence (CC0 preferred) in [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md).

## 7. Follow-ups

* Re-attempt Awwwards and SiteInspire from a normal desktop browser (team task). Record findings here as **visually inspected by a team member**, with date and initials.
* Capture motion behaviour (screen recordings) of Motion and GSAP showcase pages on a real machine to calibrate easing and durations in [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md).

## Related documents

[DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) · [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) · [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) · [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) · [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md)
