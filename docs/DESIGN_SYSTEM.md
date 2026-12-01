# 15 — Design System ("Mineral & Water")

| Field | Value |
|---|---|
| Document | `docs/DESIGN_SYSTEM.md` (15 of 34) |
| Status | Draft v0.1 — token and component specification. The "Mineral & Water" tokens and the core components are implemented in the web app (M1, local; `apps/web/src/styles/tokens.css`, `apps/web/src/components/ui.tsx`) |
| Last updated | 2026-11-29 |
| Owner (role) | UI/UX lead |
| Evidence | [UI_UX_REFERENCE_RESEARCH.md](UI_UX_REFERENCE_RESEARCH.md) §4 |

## 1. Design intent

KUAN should read as a **premium scientific engineering workstation**: calm, precise and trustworthy, with editorial typography and a few deliberate accents. The visual language, "Mineral & Water", takes its palette from the subject:

* weathered rock and saprolite (warm clay neutrals);
* basalt and graphite (dark grounds);
* groundwater teal (the single interactive accent);
* amber and red, reserved for warnings and protected-limit violations.

Five principles:

1. **Truth first**: units, data classes and provenance are visible design elements, not footnotes.
2. **Hierarchy through typography and space**, not through boxes and glow.
3. **One accent hue family**. Colour is information, never decoration.
4. **Viewport and data dominate**. Chrome recedes.
5. **Every control does something**. Disabled states explain why.

## 2. Colour tokens

### 2.1 Core palette

| Token | Hex | Role |
|---|---|---|
| `ink-950` | `#0B0E11` | Darkest ground; text on light |
| `basalt-900` | `#12171C` | Dark surface 1 |
| `basalt-800` | `#1A2128` | Dark surface 2 (panels) |
| `slate-700` | `#2B353F` | Dark borders; text on light (secondary) |
| `slate-500` | `#5D6B78` | Muted text on light; non-text UI on dark |
| `slate-300` | `#A7B3BD` | Secondary text on dark |
| `mineral-100` | `#EDEAE2` | Primary text on dark; light surface 2 |
| `mineral-50` | `#F6F4EF` | Light ground |
| `aquifer-700` | `#1B6B63` | Accent on light (links, primary button bg) |
| `aquifer-500` | `#2E9E93` | Accent mid (charts, selection fills) |
| `aquifer-400` | `#45B8AC` | Accent on dark (links, focus, primary button bg) |
| `aquifer-300` | `#7FD1C7` | Accent highlight on dark |
| `signal-amber-700` | `#8A5A10` | Warning text on light |
| `signal-amber-400` | `#E8AE45` | Warning on dark; "binding constraint" |
| `critical-700` | `#A3332D` | Violation/error text on light |
| `critical-500` | `#E0564F` | Violation/error on dark |
| `saprolite-400` | `#C9A27A` | Geology: saprolite |
| `fissure-400` | `#7FA88C` | Geology: fissured layer |
| `basement-400` | `#9C8F7E` | Geology: fresh basement |

### 2.2 Verified contrast ratios (WCAG 2.x relative luminance; computed 2026-11-29)

| Foreground on background | Ratio | Allowed use |
|---|---|---|
| `mineral-50` on `ink-950` | 17.61 | All text |
| `mineral-100` on `basalt-900` | 14.99 | All text |
| `slate-300` on `basalt-900` | 8.43 | All text (secondary) |
| `slate-500` on `basalt-900` | **3.30** | Large text (≥ 24 px / 18.66 px bold) and non-text UI only — **never body text** |
| `aquifer-400` on `basalt-900` | 7.47 | Links, focus rings, accent text |
| `aquifer-300` on `basalt-900` | 10.17 | Highlights |
| `signal-amber-400` on `basalt-900` | 9.07 | Warning text and icons |
| `critical-500` on `basalt-900` | 4.82 | Error text (AA) |
| `ink-950` on `mineral-50` | 17.61 | All text |
| `slate-700` on `mineral-50` | 11.35 | Secondary text |
| `slate-500` on `mineral-50` | 4.98 | Tertiary text (AA) |
| `aquifer-700` on `mineral-50` | 5.74 | Links, accent text |
| `signal-amber-700` on `mineral-50` | 5.38 | Warning text |
| `critical-700` on `mineral-50` | 6.23 | Error text |
| `ink-950` on `aquifer-400` | 8.02 | Primary button label (dark theme) |
| `ink-950` on `signal-amber-400` | 9.74 | Warning badge label |
| `mineral-50` on `aquifer-700` | 5.74 | Primary button label (light theme) |
| `saprolite-400` / `fissure-400` / `basement-400` on `basalt-900` | 7.67 / 6.77 / 5.70 | Geology swatches with labels |

The contrast check is automated in CI: a token test fails on any text pair below 4.5:1, unless it is registered as large-text-only ([VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) §6).

### 2.3 Semantic tokens

| Semantic token | Dark theme (default) | Light theme |
|---|---|---|
| `--bg` | `ink-950` | `mineral-50` |
| `--surface-1` | `basalt-900` | `#FFFFFF` |
| `--surface-2` | `basalt-800` | `mineral-100` |
| `--border` | `slate-700` | `#D9D4C8` |
| `--text` | `mineral-100` | `ink-950` |
| `--text-secondary` | `slate-300` | `slate-700` |
| `--text-tertiary` | (none for body text; use `slate-300`) | `slate-500` |
| `--accent` | `aquifer-400` | `aquifer-700` |
| `--focus` | `aquifer-300`, 2 px ring + 2 px offset | `aquifer-700` |
| `--warning` | `signal-amber-400` | `signal-amber-700` |
| `--danger` | `critical-500` | `critical-700` |

Theme selection: respects `prefers-color-scheme`. The landing page and Aquifer 3D default to dark. The user's choice is stored per user in Settings.

### 2.4 Scientific colour maps

| Use | Map | Notes |
|---|---|---|
| Drawdown magnitude (sequential) | **cividis** | Designed for colour-vision deficiency; monotonic lightness |
| Alternative sequential (head, property) | viridis | Perceptually uniform |
| Scenario difference A − B (diverging) | KUAN diverging: `aquifer-500` ↔ neutral `#B9B5AC` ↔ `signal-amber-400` | Lightness symmetry to be validated with a CVD simulator before release (task UX-T07) |
| Categorical geology | Unit swatches (§2.1) + patterns in sections | Never a continuous map for categories |
| Uncertainty (std, range) | cividis with reduced chroma + hatch overlay above threshold | Labelled "range across N scenarios" |

Legends always show units, numeric ticks and reference lines (for example protected limits) ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §7 I-14).

## 3. Typography

All fonts are SIL OFL-licensed and **self-hosted** through Fontsource packages bundled into the static site. There is no runtime font CDN.

| Role | Family | Package (verified version) | Usage |
|---|---|---|---|
| Display / editorial | **Instrument Serif** | `@fontsource/instrument-serif` 5.3.0 | Landing headline, section openers, report titles (sparingly) |
| UI and body | **Instrument Sans** (variable) | `@fontsource-variable/instrument-sans` 5.3.0 | All interface text |
| Data, labels, code | **IBM Plex Mono** | `@fontsource/ibm-plex-mono` 5.3.0 | Numbers in tables, coordinates, IDs, figure labels, badges |

Type scale (rem; 1 rem = 16 px; tighter tracking at large sizes):

| Token | Size / line height | Weight | Tracking | Use |
|---|---|---|---|---|
| `display-xl` | 5.5 / 1.0 (clamp 3.25–5.5) | Serif 400 | −0.02 em | Landing headline |
| `display-lg` | 3.5 / 1.05 | Serif 400 | −0.015 em | Section openers |
| `h1` | 2.25 / 1.15 | Sans 600 | −0.01 em | Page titles |
| `h2` | 1.625 / 1.2 | Sans 600 | −0.005 em | Panel titles |
| `h3` | 1.25 / 1.3 | Sans 600 | 0 | Card and section heads |
| `body` | 1.0 / 1.55 | Sans 400 | 0 | Default |
| `body-sm` | 0.875 / 1.5 | Sans 400 | 0 | Dense UI |
| `caption` | 0.75 / 1.4 | Sans 500 | +0.01 em | Captions, axis labels (≥ 12 px) |
| `label-mono` | 0.75 / 1.3 | Mono 500, uppercase | +0.08 em | Figure labels (`FIG. 01`), data-class badges |
| `num` | inherit | Mono, `font-variant-numeric: tabular-nums` | 0 | Numbers in tables and inspectors |

Units and numbers:

* A thin non-breaking space separates value and unit (`0.45 m`, `541.2 m³/week`). Superscripts use real characters (m², m³).
* Physical quantities use SI and international digit grouping (`2,270.6 m³/week`).
* Currency, when shown, uses ₹ with Indian grouping (`₹1,00,000`).
* Precision is per field: drawdown to 0.01 m in UI (0.001 m in inspector), volumes to 0.1 m³, percentages to 0.1%.

## 4. Space, grid and layout

* **Spacing scale** (4 px base): 0, 2, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96, 128.
* **Breakpoints** (Tailwind 4 defaults): `sm` 640, `md` 768, `lg` 1024, `xl` 1280, `2xl` 1536.
* **Grid**: 12 columns at `xl`+ (gutter 24 px, margin 32–48 px); 8 columns at `md`–`lg`; 4 columns below `md` (gutter 16 px, margin 16 px).
* **Containers**: editorial text max 68 ch; landing content max 1280 px; app full-bleed with panel rails.
* **App shell**: left navigation rail 64 px (icons + tooltips) expanding to 232 px; top bar 56 px; content area; optional right inspector 340 px.
* **Density**: Comfortable (default) and Compact (tables and registries), switchable in Settings.

## 5. Shape, borders and elevation

* Radius: 2 px (inputs, badges), 4 px (buttons), 6 px (panels and popovers). **No large-radius "pill cards"**; pills only for status chips.
* Borders: 1 px hairlines in `--border`. Panels are separated by surface tiers and hairlines, not by shadows.
* Elevation is used only for floating layers (menus, popovers, dialogs): one shadow token `0 8px 24px rgb(0 0 0 / 0.35)` dark, `0 8px 24px rgb(20 20 20 / 0.12)` light.
* Translucency only for overlays on the 3D viewport (legend backdrop: `basalt-900` at 85% opacity, text contrast ≥ 4.5:1).

## 6. Components

| Component | Variants and states | Rules |
|---|---|---|
| Button | primary, secondary (outline), ghost, danger, link; sm/md/lg; hover, active, focus-visible, disabled (with tooltip reason), loading (spinner + label stays) | One primary per view region. Labels are verbs ("Run robust plan"). Minimum target 40 px tall (WCAG 2.2 minimum 24 px) |
| ENTER KUAN CTA | Landing-only primary (large, uppercase tracking) | [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) §5 |
| Text / number input | with unit adornment (`m³/h`), helper, error, read-only, provenance badge | Numeric inputs show units; validation inline with a field name and rule ID |
| Slider | with numeric twin input and unit | Never slider-only for scientific values |
| Select / combobox | searchable for registries | Keyboard complete |
| Toggle / checkbox | – | Labels clickable |
| Table | dense, sticky header, unit row under header, sortable, row selection, column visibility | Tabular numerals; right-aligned numbers; no zebra stripes on dark (hairlines instead) |
| Badge — data class | M · I · MOD · SIM · SYN · C | `label-mono`; colour **plus** text (never colour alone) |
| Status chip — solver/run | optimal, feasible, infeasible, unbounded, time_limit, numerical_issue, error, not_assessable, running, queued | Icon + text; infeasible uses `--danger`; not_assessable uses `--warning` |
| Callout | info, warning, danger, synthetic | Synthetic callout: hatched left texture + text "Synthetic demonstration data" |
| Tabs, segmented control | – | Segmented for A/B compare modes |
| Drawer / inspector | right side; resizable | Holds entity details and provenance |
| Dialog | confirm, form | Destructive confirmations name the object |
| Toast | success, warning, error | Auto-dismiss ≥ 6 s; errors persist until dismissed |
| Skeleton | table, chart, viewport | Reflects real layout; no shimmering gradients (static or subtle opacity pulse) |
| Empty state | per screen | States why it is empty and the next action ("Add wells or load the synthetic demo") |
| Error state | per component | Human message + technical detail toggle + retry; problem `type` code shown |
| Legend, scale bar, VE indicator | – | Units mandatory |
| Charts (Observable Plot 0.6.19) | bar, dot, line, area band, rule | Axes labelled with units; reference rules for limits; direct labels preferred over legends; no 3D charts; no pie charts for comparisons |

Icons: a single outline icon set (Lucide is the candidate; licence and version to be verified at implementation, UX-T02), 1.5 px stroke, 16 or 20 px, always paired with text in primary actions.

## 7. Charts and data display rules

* Every axis has a unit. Every chart has a one-line takeaway title ("R2 is the binding receptor in 7 of 18 scenarios").
* Protected limits appear as labelled reference lines in `--warning`. Violations are marked in `--danger` with a text label.
* Distributions across scenarios use dot plots or bands, not averages alone.
* Normalized shortage uses one bar per participant, sorted, with the fairness cap line.
* Accessible equivalents: each chart has a "View as table" toggle and an `aria-label` summary.
* No decorative charts: a chart appears only if it answers a question listed in [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md).

## 8. Motion tokens

| Token | Value | Use |
|---|---|---|
| `dur-instant` | 80 ms | Hover and press feedback |
| `dur-fast` | 160 ms | Menus, tooltips |
| `dur-base` | 240 ms | Panels, tabs |
| `dur-slow` | 480 ms | Page transitions |
| `dur-cinematic` | 1200–1600 ms | Landing camera descent only |
| `ease-standard` | cubic-bezier(0.2, 0, 0, 1) | Most UI |
| `ease-emphasized` | cubic-bezier(0.3, 0, 0, 1) | Entrances |
| `ease-exit` | cubic-bezier(0.4, 0, 1, 1) | Exits |

Under `prefers-reduced-motion: reduce`, transform and layout animations are disabled and opacity crossfades (at most 160 ms) remain (Motion `MotionConfig reducedMotion="user"` behaviour, verified in docs). Details: [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) §8.

## 9. Data-class visual conventions (2D and 3D)

| Class | 2D (tables, charts, maps) | 3D | Badge |
|---|---|---|---|
| measured | Solid marks | Solid geometry | M |
| interpreted | Dashed outlines; italic labels | Dashed outlines in sections; stippled rings on tubes | I |
| modelled | Solid line + method tooltip | Scientific LUT | MOD |
| simulated | Thin lines (ensembles); realization ID | LUT + realization tag | SIM |
| synthetic | Hatched background band + "SYNTHETIC" tag | Viewport watermark | SYN |
| conceptual | Desaturated, illustrative style | Desaturated | C |

## 10. Accessibility standard

* Target: **WCAG 2.2 AA** across the app and the landing page.
* Visible focus on every interactive element. Logical tab order. Skip-to-content link. Landmark regions.
* All functionality is available by keyboard, including the 3D workspace through camera keys plus the entity list ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §12).
* Colour is never the only channel: status chips have icons and text; charts have direct labels.
* Forms: programmatic labels, error association (`aria-describedby`), no placeholder-as-label.
* Language: English at launch with an i18n-ready string catalogue. **Kannada localisation is a planned workstream** reviewed by a native speaker (impact on farmer usability; [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md) §2).
* Reduced motion honoured globally. No flashing above 3 per second.

## 11. Anti-vibe-code rules (enforced in review)

1. No gradient backgrounds on surfaces; only the landing hero's 3D lighting may produce gradients.
2. No neon glow, outer-glow borders or coloured drop shadows.
3. No glassmorphism except the 3D overlay rule (§5).
4. No "three feature cards" section anywhere.
5. No fake numbers: every displayed metric comes from an API response with a run or record ID; demo values are synthetic **and labelled**.
6. No buttons without handlers. Unfinished features are hidden or disabled with a reason.
7. No more than one accent hue family per view; amber and red only for warnings and violations.
8. No icon without text in primary actions. No emoji in UI copy.
9. No inconsistent spacing: only scale values (§4). No arbitrary Tailwind colours; use tokens only.
10. No decorative charts; every chart answers a stated question (§7).
11. No headline inflation: hierarchy comes from layout and contrast, not ever-larger headings.

## 12. Implementation notes (Tailwind CSS 4.3)

* Tokens are defined CSS-first in `apps/web/src/styles/tokens.css` via `@theme`, with semantic variables mapped per `[data-theme="dark" | "light"]`.
* Lint rule: disallow raw hex values and arbitrary colour classes outside `tokens.css`.
* Storybook-like component catalogue route (`/app/settings/design` in non-production builds) for visual QA.

## Related documents

[UI_UX_REFERENCE_RESEARCH.md](UI_UX_REFERENCE_RESEARCH.md) · [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) · [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) · [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) · [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md)
