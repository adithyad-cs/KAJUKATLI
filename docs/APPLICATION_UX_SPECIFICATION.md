# 17 — Application UX Specification

| Field | Value |
|---|---|
| Document | `docs/APPLICATION_UX_SPECIFICATION.md` (17 of 34) |
| Status | Draft v0.2 — screen specification. The implemented screens and their differences from this specification are listed in §21 |
| Last updated | 2026-12-01 |
| Owner (role) | UI/UX lead with product/coordination lead |
| Depends on | [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md), [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md), [API_SPECIFICATION.md](API_SPECIFICATION.md), [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) |

## 1. Navigation and information architecture

```mermaid
flowchart LR
  L["/ Landing"] -->|ENTER KUAN| O["/app/overview"]
  O --- A["Aquifer 3D /app/aquifer"]
  O --- W["Wells & Clusters /app/wells"]
  O --- E["Evidence Manager /app/evidence"]
  O --- H["Hydrogeology /app/hydrogeology"]
  O --- S["Spatial Uncertainty /app/spatial"]
  O --- R["Hydraulic Response /app/response"]
  O --- B["Scenario Builder /app/scenarios"]
  O --- P["Optimization /app/optimization"]
  O --- C["Scenario Comparison /app/compare"]
  O --- V["Value of Information /app/voi"]
  O --- X["Reports & History /app/reports"]
  O --- T["Settings /app/settings"]
```

The left navigation rail groups items by the workflow chain:

| Group | Items |
|---|---|
| Understand | Overview · Aquifer 3D |
| Evidence | Wells & Clusters · Evidence Manager · Hydrogeology |
| Model | Spatial Uncertainty · Hydraulic Response |
| Decide | Scenario Builder · Optimization · Scenario Comparison · Value of Information |
| Record | Reports & History · Settings |

**Global shell**: cluster switcher, global search (wells, receptors, runs), job centre (background job status with progress), notifications, theme toggle, user menu. A **SYNTHETIC banner** is pinned under the top bar whenever the active cluster is synthetic. The Phase gating rule applies: items whose phase is not yet implemented are hidden in production builds ([PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md)).

## 2. Roles and access per screen

Roles from [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §3. Legend: **E** edit, **R** read, **O** own records only, **–** no access.

| Screen | public_viewer (demo) | participant | facilitator | hydrogeologist | auditor | admin |
|---|---|---|---|---|---|---|
| Overview | R (demo) | O | E | R | R | E |
| Aquifer 3D | R (demo) | O (own well + public context) | R | R | R | R |
| Wells & Clusters | R (demo) | O | E | R | R | E |
| Evidence Manager | – | O (own uploads) | E | E (interpretations) | R | E |
| Hydrogeology | R (demo) | – | R | E | R | R |
| Spatial Uncertainty | R (demo) | – | R | E + approve | R | R |
| Hydraulic Response | R (demo) | – | R | E + approve | R | R |
| Scenario Builder | R (demo) | – | E | E | R | E |
| Optimization | R + run on demo | O (own plan) | E (run) | E (run) | R | E |
| Scenario Comparison | R (demo) | O | E | E | R | E |
| Value of Information | R (demo) | – | R | E + approve | R | R |
| Reports & History | R (demo) | O | E | E | R | E |
| Settings | – | own profile | cluster settings | own profile | – | E |

## 3. Two experience modes

Following the adoption principle (an expert-assisted workflow; farmers are never expected to configure variograms):

* **Participant view** (mobile-first, plain language, Kannada-ready): "My well this week" (planned volume, expected shortfall, why), "What the group agreed" (fairness rule), "Assumptions that affect me", consent controls, and feedback. Available as the participant role's home.
* **Workstation view** (facilitators and hydrogeologists): the full navigation. Expert controls (variograms, uncertainty sets) appear only for the hydrogeologist role or in "expert mode" for facilitators.

## 4. Overview (`/app/overview`)

* **Purpose**: the cluster at a glance, with the next action.
* **Questions answered**: Which wells and receptors are in scope? How complete is the evidence? What was the latest plan, and is any protected receptor binding or unchecked? What should I do next?
* **Layout**: a 12-column grid.
  * Left 8 columns: a compact plan map (2D, from the same scene data) with wells and receptors coloured by status, and a "latest run" summary strip (fulfilment, worst margin, violations on the evaluation set, solver status, run time and ID).
  * Right 4 columns: a data-completeness gauge (from validation), a protected receptors list (checked, binding, unchecked), the job centre summary, and **Next steps** (generated from validation and run state, e.g. "R3 has no baseline — add a water-level observation").
* **Rule**: every number has a source run or record ID on hover. There are no static KPIs and no invented trends.
* **States**: empty ("No cluster yet — Create cluster" or "Load synthetic demo"); loading (skeletons); error (problem detail with retry).
* **Phase**: 1.

## 5. Aquifer 3D (`/app/aquifer`)

The full specification is [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md). UX highlights:

* **Default view**: the latest plan in the robust scenario that binds, with drawdown surface, receptor rings coloured by margin, wells sized by planned volume and the legend showing limits. A text summary in the inspector states binding receptors.
* **Context bar** (top): cluster, scenario A/B selection, model status (data class + calibration status), week selector (Phase 3), export.
* **Left panel tabs**: Layers (eye, swatch, opacity, badge), Wells, Boreholes, Receptors, Variables, Realizations.
* **Right panel tabs**: Selected entity, Hydraulic data (coefficients to and from this entity, with ranges), Uncertainty, Provenance.
* **Bottom panel**: timeline (Phase 3) · pumping schedule bar chart (current plan) · receptor margin chart across scenarios.
* **Participant restriction**: other participants' wells are shown as anonymised context points (`display_alias`) unless consent allows more ([SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §5).

## 6. Wells & Clusters (`/app/wells`)

* **Purpose**: manage the cluster boundary, participants, wells, pumps, receptors and demand.
* **Layout**: a registry table (wells) with a map toggle. A detail drawer has tabs Well, Pump, Demand, Water levels and Consent. A separate receptors table carries threshold provenance.
* **Key forms**:
  * **Pump**: discharge (m³/h) + allowed hours/week, with capacity derived and displayed as m³/week. A provided `capacity` from legacy templates is shown as declared with its period (R4).
  * **Demand**: crop, area (ha), growth stage, usable demand (m³/week), delivery factor (0–1), status declared/approved.
  * **Receptor**: type, location, baseline drawdown (m) and source, limit (m), **threshold source (required to activate)**, reviewer.
* **Validation**: inline rule IDs (V-UNIT-01, V-RANGE-01…). A save with blockers is prevented; warnings are allowed with an acknowledgement ([DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) §7).
* **Bulk import**: CSV templates (§5 of the data dictionary) with a preview, unit declaration step and a per-row accept/reject report.
* **Empty state**: "Add the first well" plus "Import CSV" plus "Use synthetic five-well demo".
* **Phase**: 1.

## 7. Evidence Manager (`/app/evidence`)

*Implementation status: see §21.*

* **Purpose**: upload and track evidence files and records (borehole logs, pumping-test series, water-level sheets, documents), with provenance.
* **Layout**: a masonry or list toggle of evidence items with filter chips (type, data class, review status, well), pattern adapted from gallery filter chips ([UI_UX_REFERENCE_RESEARCH.md](UI_UX_REFERENCE_RESEARCH.md) §3.10). The detail view shows a file preview, extracted records, the SHA-256 hash, the uploader, confidentiality and linked records.
* **Actions**: upload (asynchronous validation job with progress), map to entities, mark conflicts, adjudicate duplicates (raw preserved), submit for review.
* **Security**: file type allow-list, size limits and antivirus-style content checks are specified in [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §7.
* **Phase**: 1 (water levels, pump data) and 2 (borehole logs, tests).

## 8. Hydrogeology (`/app/hydrogeology`)

* **Purpose**: the hydrogeologist's conceptual model workspace.
* **Layout**:
  * Left: unit catalogue (codes, colours, order) and interpretation rules (versioned).
  * Centre: borehole log viewer — a strip log per borehole showing raw text beside the interpreted units, water strikes and fractures — plus a section builder (select boreholes along a line, then a cross-section with interpreted surfaces and confidence).
  * Right: review panel (approve, reject, comment).
* **Questions answered**: Are logs consistent? Where are interfaces? What is interpreted versus measured?
* **Phase**: 2.

## 9. Spatial Uncertainty (`/app/spatial`)

* **Purpose**: fit, diagnose and approve spatial models, and browse realizations ([SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md)).
* **Flow**: choose variable → **sufficiency report** (gates pass or fail, with reasons) → if passed: experimental variograms (omnidirectional + directional), model fitting, anisotropy rose, cross-validation scatter and residual map → simulate (job) → realization browser and statistics → approve or reject. If the gates fail: "Create expert scenarios" route.
* **Charts**: variogram plots (Observable Plot) with pair counts per bin; cross-validation plots; histogram reproduction.
* **Labels**: "Fraction of N realizations — not a calibrated probability".
* **Phase**: 2.

## 10. Hydraulic Response (`/app/response`)

* **Purpose**: build and review response scenarios (α and kernels) and uncertainty sets ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md)).
* **Layout**:
  * A coefficient matrix view (receptors × wells): each cell shows nominal value, range bar and calibration status badge; clicking opens the evidence and method.
  * Pumping-test analysis (Phase 2): drawdown and recovery curve fits with residuals and hold-out results.
  * Kernel plots (Phase 3).
  * Uncertainty-set builder: choose formulation (scenario, box, polyhedral, budgeted) → automatic checks (non-empty, bounded, containment of documented scenarios, budget ensemble-violation count) shown as pass/fail.
* **Rules**: the matrix never shows a coefficient without units and status. The unit is shown in the header as `m per (m³/week)`, and values are scaled for display (×10⁻⁴) with a note.
* **Phase**: 1 (synthetic scenarios and sets) and 2–3 (calibration, kernels).

## 11. Scenario Builder (`/app/scenarios`)

* **Purpose**: assemble an optimization input bundle (planning scenario).
* **Steps** (stepper):
  1. Period & wells (select participating wells; inherits pump and demand; overrides with reason).
  2. Receptors (active, unchecked with reasons).
  3. Uncertainty (choose a set; width multiplier κ).
  4. Objective & fairness (weights; λ only if costs are supplied; fairness rule F1–F4 with the agreed cap).
  5. Validate (data-quality report and completeness score; blockers prevent run creation).
  6. Review summary (everything that will go into the run manifest).
* **Output**: `planning_scenario` saved with `input_snapshot_hash`; buttons "Run deterministic", "Run robust", "Run both + evaluate".
* **Phase**: 1.

## 12. Optimization (`/app/optimization`)

*Implementation status: see §21.*

* **Purpose**: run plans and understand them.
* **Layout**:
  * Top: run selector and status chip (solver status taxonomy), duration, run ID and manifest link.
  * Main left: **well-wise schedule table** (q m³/week, unmet m³/week, normalized shortage, binding constraints, explanation text).
  * Main right: **receptor panel** (nominal and worst-case drawdown against the limit, margins, binding scenario name) and the **fairness panel** (normalized shortage bars sorted, cap line; frontier chart for F4).
  * Bottom: sensitivity tools — uncertainty width slider κ (labelled "uncertainty width ×κ, not a confidence level"), protected-limit what-if (model sensitivity, clearly marked not a recommendation to relax), and Γ for budgeted sets with the ensemble violation count.
* **Infeasible state**: a red callout "Infeasible under current constraints" with the diagnostic (elastic LP) labelled "Diagnostic — not a recommendation", listing minimal relaxations per constraint with units; schedules are not exportable.
* **not_assessable state**: an amber callout listing missing evidence.
* **Explanations**: plain-language sentences generated from binding-row metadata ([MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §12).
* **Phase**: 1 (P-DET, P-SCN, P-BOX, P-POLY, P-BUD, fairness F1–F4), 3 (P-MP multi-period with a horizon timeline).

## 13. Scenario Comparison (`/app/compare`)

* **Purpose**: compare plans fairly on the same evaluation set (including hold-out and out-of-set stress scenarios) [D1 p.13].
* **Layout**:
  * Plan columns (up to 4): fulfilment, total pumping, worst-case drawdown per receptor, margins, violation counts, max normalized shortage, price of robustness relative to deterministic.
  * A scenario-by-plan **violation matrix** (heat table with symbols, not colour alone).
  * Decision-loss distributions (Phase 3).
  * A 3D A/B link ("Open in Aquifer 3D: difference").
* **Rule**: plans built from different inputs cannot be compared. The UI blocks the comparison and explains why.
* **Phase**: 1.

## 14. Value of Information (`/app/voi`)

*Implementation status: see §21.*

* **Purpose**: rank next investigations and explain why ([PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md)).
* **Layout**:
  * Candidate list (generated + human-added) with feasibility status.
  * Settings panel: method (EVSI, or heuristic priority when priors are unsupported), ρ, σ, κ, N, decision horizon, priors with rationale.
  * Ranked results cards: EVSI or HPS with its label, cost in its unit, "what would change", method, limitations.
  * Review controls: approve or reject with reason.
* **Rules**: never call information gain "value"; show units; show "not feasible" candidates with reasons.
* **Phase**: 3 (synthetic demo of the method allowed earlier, labelled).

## 15. Reports & History (`/app/reports`)

* **Purpose**: reproducibility and governance.
* **Layout**: a timeline of runs, reviews, data changes and decisions. Selecting a run shows its manifest (inputs hash, versions, solver, seed), outputs and review decision.
* **Actions**: re-run from manifest (must reproduce within tolerance; [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) §3); export a report (PDF/HTML/CSV/JSON) with assumptions, synthetic labels and limitations; record a review decision or override with reason.
* **Phase**: 1.

## 16. Settings (`/app/settings`)

* **Profile**: language (English; Kannada planned), theme, density, 3D quality profile, reduced-motion override.
* **Cluster** (facilitator/admin): planning period, fairness policy defaults, receptor threshold authorities, data retention.
* **Users and roles** (admin): invitations, role assignments.
* **Data**: export my data, consent management (participant), deletion requests.
* **About**: versions (app, engine, solver, MODFLOW), licences, sources.

## 17. Cross-cutting states and patterns

| State | Pattern |
|---|---|
| Loading | Skeletons matching the layout; for jobs, progress percentage + stage text from the job API |
| Empty | Reason + primary next action + link to the synthetic demo |
| Error | Human message + `type` code + correlation ID + retry; never a blank screen |
| Background job | Job centre item with live status; completion notification links to the result |
| Unsaved changes | Guard on navigation |
| Offline / API unreachable | Banner "Can't reach the KUAN service" with retry. A demo snapshot mode is available ([RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §11) |

**Form validation**: validate on blur and on submit; error text names the field and the rule; numeric fields enforce units; server-side validation is authoritative (RFC 9457 problem details mapped to fields).

## 18. Responsive behaviour

* ≥ 1280: full workstation layout.
* 1024–1279: panels collapse to rails; tables gain horizontal scroll with sticky first column.
* 768–1023: single primary panel with tabs; charts reflow.
* < 768: participant view prioritised; workstation screens become read-only summaries, except Evidence uploads (camera upload of field sheets) and consent actions.

## 19. Reusable components (from the design system)

App shell, rail navigation, context bar, registry table, entity drawer, unit inputs, stepper, status chips, data-class badges, synthetic banner, callouts, coefficient matrix, chart primitives (schedule bars, margin dot plot, fairness bars, frontier line), job centre, provenance chain, review panel, export dialog.

## 20. Acceptance tests (UX)

| ID | Test |
|---|---|
| AT-UX-01 | Each of the 13 routes renders for the roles allowed in §2 and denies others (403 view) |
| AT-UX-02 | No visible control lacks a handler (automated scan + manual checklist) |
| AT-UX-03 | Every metric on Overview and Optimization links to a run or record ID |
| AT-UX-04 | Synthetic banner and watermark appear for synthetic clusters on all screens and exports |
| AT-UX-05 | Infeasible run shows the diagnostic, blocks export and does not relax protected rows |
| AT-UX-06 | Comparison is blocked for plans with different input hashes |
| AT-UX-07 | Keyboard-only completion of the Scenario Builder → Run → Compare journey |
| AT-UX-08 | Axe scan: 0 critical or serious violations on all routes |
| AT-UX-09 | Participant sees only own well details plus anonymised context |
| AT-UX-10 | Responsive layouts at 1440, 1280, 1024, 768 and 375 widths pass the visual checklist |

## 21. As implemented (local, 2026-12-01)

| Screen | Route | Implemented |
|---|---|---|
| Landing | `/` | Interactive 3D hero from engine outputs over the local Ambient Aquifer v2 background video (still image for reduced motion and low-power profiles); ENTER KUAN by click, Enter or Space; error boundary with a static cutaway fallback |
| Overview, Scenario Builder, Aquifer 3D | `/app/overview`, `/app/scenarios`, `/app/aquifer` | As recorded for M1 ([PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §9) |
| Optimization | `/app/optimization` | Six formulation cards including **Polyhedral-robust**. Selecting it shows the **Pairwise coupling caps** preset and a one-click "Run and compare with scenario- and box-robust" action; a P-POLY result adds a worst-case verification table (rows in $U$, primal worst case, limit, vertices checked, vertices above the limit, status) labelled in-sample |
| Compare | `/app/compare` | Up to six plans in canonical order; `?plans=scn,box,poly` preselects plans; a row "Worst case checked at every vertex of the uncertainty set" for P-POLY |
| **Evidence & next measurement** | `/app/evidence` (navigation group "Investigate") | Sample-density gate panel (N of 30, spread, coverage, rule IDs, diagnostic and the discrete-structural-scenarios recommendation); borehole logs as expandable tables with provenance labels in words (observed, interpreted, synthetic), lithology and weathering names, fracture, water strike and confidence ("n/a" for synthetic); the **What to measure next** table (rank, candidate, EVSI ± standard error with a bar relative to EVPI, share of EVPI, expected supply recovery, credible scenarios, signal ÷ σ, cost) with the recommendation and its "pending hydrogeologist review" status, and method, assumptions and limitations behind a disclosure |

**Differences from this specification**: the Evidence Manager (§7) and Value of Information (§14) are combined on one screen; there is no upload, interpretation editing, candidate editor, settings panel or approval workflow yet; VOI settings are the defaults (ρ = 10 000 m³-eq/m, σ = 0.02 m, κ = 1/20, N = 200, seed 20261129, equal priors). The screen has no 3D view, so the one-WebGL-context rule is unaffected. Hydrogeology, Spatial Uncertainty, Hydraulic Response, Wells & Clusters, Reports & History and Settings remain hidden (phase gating, status §4).

**Verification**: Vitest component tests for the gate panel, logs, VOI table and vertex verification; Playwright journeys for P-POLY and the Evidence screen on the live stack and the offline snapshot; axe shows no critical or serious violations on `/app/evidence`; 0 third-party requests on every route.

## Related documents

[PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md) · [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) · [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) · [API_SPECIFICATION.md](API_SPECIFICATION.md) · [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) · [FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md](FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md)
