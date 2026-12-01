# 03 — Functional and Non-Functional Requirements

| Field | Value |
|---|---|
| Document | `docs/FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md` (03 of 34) |
| Status | Draft v0.1. Requirements are specified here; their implementation status is tracked in [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §2 and §10. Implemented locally: the M1 P0 core, P-POLY (FR-P1-029), parts of FR-P2-002/003/009 (boreholes, intervals, sufficiency gate) and parts of FR-P3-005…011 (EVSI preview) |
| Last updated | 2026-12-01 |
| Owner (role) | Product/coordination lead with the engine, backend, frontend and 3D leads |
| Summary | [PRD.md](PRD.md) (epics E1–E22, acceptance criteria AC-01…08) |

## 1. Conventions

* **IDs**:
  * Phase 1 core: `FR-P1-nnn`.
  * Aquifer 3D: `FR-3D-nnn`.
  * Landing: `FR-LP-nnn`.
  * Auth, roles and consent: `FR-SEC-nnn`.
  * Phase 2: `FR-P2-nnn`.
  * Phase 3: `FR-P3-nnn`.
  * Non-functional: `NFR-<AREA>-nnn`.

  IDs are never reused. A withdrawn requirement keeps its ID with status "withdrawn".
* **Priority** (as in [PRD.md](PRD.md) §4):
  * **P0**: needed for the Competition Vertical Slice (M1).
  * **P1**: must-have for the phase.
  * **P2**: should-have.
  * **P3**: could-have.
* **Verification** names the test, benchmark or review that proves the requirement:
  * engine tests T-MATH, T-RESP, T-EVAL, T-SP and T-VOI, and journeys J1–J5 ([VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md));
  * acceptance tests AT-3D ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md)), AT-LP ([LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md)) and AT-UX ([APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md));
  * validation rules V-* ([DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) §7);
  * benchmarks B-* ([BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md));
  * smoke checks S1–S10 ([RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §5).
* **Source**: dossier pages, the user directive [USR], or an engineering decision (ADR).
* A requirement is "done" only when its verification passes in CI or on the stated hardware **and** the documentation is updated [D1 p.10].

## 2. Functional requirements

### 2.1 Phase 1 — KUAN Core

#### E1 Cluster and well registry

| ID | Requirement | Pri | Source | Verification |
|---|---|---|---|---|
| FR-P1-001 | Create and edit clusters with name, CRS (EPSG code, or `KUAN-LOCAL-SYNTH` for synthetic data), synthetic flag and planning-week convention | P0 | [D1 p.11], ADR-018 | API integration tests; AT-UX-01 |
| FR-P1-002 | Register participants by display alias; contact details stored separately in the `pii` schema and visible only to authorised roles | P1 | [D1 p.14] | Privacy tests (non-admin responses contain aliases only) |
| FR-P1-003 | Register wells: original coordinates + EPSG (computed in EPSG:32643), depth, casing and open interval where known, owner alias, status; deletion is a soft archive | P0 (demo) / P1 |, ADR-018 | V-CRS-01; API tests |
| FR-P1-004 | Pumps per well: rated discharge (m³/h) and allowed hours per week (h/week); capacity $Q^{\max}$ (m³/week) is **derived**, never typed | P0 | R4 [D1 p.18 App. B] | Unit test reproduces [CALC-01] caps 490/588/392/539/441 m³/week |
| FR-P1-005 | Protected receptors: type, location, baseline drawdown $s^0$ (m), protected limit $s^{\max}$ (m), `threshold_source`; a receptor may coincide with a well | P0 | [D1 p.7–8] | AC-02; V-REC-01 |
| FR-P1-006 | A receptor threshold becomes active only with a `threshold_source`; in non-synthetic clusters it also needs hydrogeologist approval | P1 | – | API test: 422 without a source; approval required |
| FR-P1-007 | One idempotent action instantiates the synthetic five-well demo cluster with the [CALC-01] inputs, labelled synthetic | P0 | [D1 p.11] | Smoke S5; T-MATH-11 |
| FR-P1-008 | Every registry change creates a new version (author, time, reason); history viewable | P1 | [D1 p.13] | DB tests; audit event emitted |

#### E2 Demand and observations

| ID | Requirement | Pri | Source | Verification |
|---|---|---|---|---|
| FR-P1-009 | Usable crop-stage irrigation demand per well and week (m³/week) with source and data class; delivery factor $\eta$ with $0 < \eta \le 1$ | P0 | – | V-RANGE-01; unit tests |
| FR-P1-010 | Participants may propose their own demand; facilitators approve; only approved demand enters a planning scenario | P1 | – | Role-matrix tests |
| FR-P1-011 | Water-level observations with datum (`_mbgl` or `_masl`), method, time (ISO 8601 UTC) and data class | P1 | – | V-TIME-01; V-UNIT-01 |
| FR-P1-012 | Baseline drawdown per receptor and period, entered with method and data class; a missing baseline makes the receptor **unchecked** (shown, never treated as protected) | P0 | [D1 p.9] | AC-02 |

#### E3 Validation and provenance

| ID | Requirement | Pri | Source | Verification |
|---|---|---|---|---|
| FR-P1-013 | Rule engine with V-UNIT, V-RANGE, V-CRS, V-TIME, V-DUP, V-REC, V-RESP, V-CONS and V-INT rules; severities blocker / warning / info | P0 | – | One unit test per rule ID |
| FR-P1-014 | Validation report naming record, field, rule and fix; blockers prevent runs (HTTP 422 with problem types) | P0 | [D1 p.6, p.11] | API tests; J2 |
| FR-P1-015 | Data-completeness score: share of required fields backed by measurement or explicit assumption | P0 | [D1 p.13] | T-EVAL-01 hand-built case |
| FR-P1-016 | Every stored value carries a data class (measured, interpreted, modelled, simulated, synthetic, conceptual) and a provenance block | P0 |, ADR-018 | Schema validation; AT-UX-04 |
| FR-P1-017 | Successful validation freezes an `input_snapshot_hash`; later edits create a new draft scenario | P0 | [D1 p.11] | API test; AT-UX-06 |
| FR-P1-018 | CSV import templates (wells, pumps, demand, levels, interaction bounds, receptors) with mandatory unit declarations; accepted/rejected rows report | P1 | [D1 App. B] | J2; import tests incl. the m³/day versus m³/week case |

#### E4 Response coefficients and uncertainty sets

| ID | Requirement | Pri | Source | Verification |
|---|---|---|---|---|
| FR-P1-019 | Response coefficients $\alpha_{j,i}$ stored with mandatory unit `m_per_m3_per_week`, non-negative, horizon declared, and the full interface fields ([PRD.md](PRD.md) §6) | P0 |, [USR] | V-RESP-01; T-MATH-09 |
| FR-P1-020 | T0 synthetic Theis generator over a (T, S, hypothesis) pattern, output labelled `synthetic` | P0 | [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §5 | T-RESP-01/02; reproduces [CALC-01] nominal α |
| FR-P1-021 | Finite scenario sets (≥ 2 scenarios, documented IDs); scenario weights are never presented as probabilities | P0 | – | API tests; copy review |
| FR-P1-022 | Box sets from coefficient-wise bounds | P0 | [D1 p.9] | T-MATH-11 (box plan 69.01%) |
| FR-P1-023 | Polyhedral sets $\{\alpha \ge 0 : D\alpha \le g\}$ with non-empty and bounded pre-checks | P1 | [D1 p.7–8] | T-MATH-03/04 |
| FR-P1-024 | Budgeted (Bertsimas–Sim) sets with nominal, deviation and integer or fractional $\Gamma_j$ | P1 | [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §5 | T-MATH-05; AC-07 |
| FR-P1-025 | Set diagnostics: containment of documented scenarios, ensemble-violation preview; no 90%/95% confidence labels unless established | P1 | [D1 p.9] | Copy review; API tests |

#### E5 Optimization

| ID | Requirement | Pri | Source | Verification |
|---|---|---|---|---|
| FR-P1-026 | P-DET deterministic LP | P0 | [D1 p.7] | T-MATH-01, T-MATH-11 |
| FR-P1-027 | P-SCN scenario-robust LP (default robust mode) | P0 |, ADR-012 | T-MATH-06, T-MATH-11 (73.59%) |
| FR-P1-028 | P-BOX coefficient-wise worst case | P0 | ADR-012 | T-MATH-11 |
| FR-P1-029 | P-POLY dual reformulation | P1 | [D1 p.8] | T-MATH-03 |
| FR-P1-030 | P-BUD budgeted robust LP | P1 | [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §5 | T-MATH-05; AC-07 (79.94%, 5/18 violations) |
| FR-P1-031 | HiGHS via SciPy (primary) and highspy (cross-check); status mapped to optimal, feasible, infeasible, unbounded, time_limit, numerical_issue, error; time limit configurable | P0 |, ADR-011 | T-MATH-10; status-mapping tests |
| FR-P1-032 | Every returned schedule is independently re-checked against all enforced constraints (tolerance 1e-6) before display | P0 | – | Property test ([VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) §3.3) |
| FR-P1-033 | Objective weights $w$, optional cost $c$ (₹/m³) with trade-off $\lambda$ (m³/₹); objective unit displayed as m³-equivalent | P1 | [D1 p.7] | Unit tests; UI copy review |

#### E6 Fairness and sensitivity

| ID | Requirement | Pri | Source | Verification |
|---|---|---|---|---|
| FR-P1-034 | F1 normalized-shortage report on every plan (per participant, max, spread) | P0 | [D1 p.8] | T-EVAL-01 |
| FR-P1-035 | F4 fairness frontier over $\tau_{\text{cap}}$ (default 1.0, 0.9, 0.8, 0.7, $\tau^\star$) | P0 | [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §6 | AC-06 |
| FR-P1-036 | F2 min–max and F3 lexicographic fairness plans | P1 | same | T-MATH-07 |
| FR-P1-037 | Bound-width sensitivity $\kappa$ (the dossier's "slider"), labelled as not a probability | P1 | [D1 p.6, p.9] | Property test (wider ⇒ fulfilment does not increase) |
| FR-P1-038 | $\Gamma$ sensitivity for budgeted sets | P1 | – | Sweep tests |
| FR-P1-039 | Shadow prices of drawdown rows (m³ per m) with finite-difference confirmation | P1 | [D1 p.8] | Unit tests: [CALC-01] R1 ≈ 1,288.8; R2 ≈ 105.5 |
| FR-P1-040 | Price of robustness reported for every robust plan against P-DET on identical inputs | P0 | – | T-MATH-11 (26.41%) |

#### E7 Infeasibility and explanations

| ID | Requirement | Pri | Source | Verification |
|---|---|---|---|---|
| FR-P1-041 | Infeasible runs complete with status `infeasible`, name the conflicting constraints and block schedule export | P0 | [D1 p.8–9, p.17] | AC-03; AT-UX-05; T-MATH-08 |
| FR-P1-042 | P-ELASTIC diagnostic, labelled "diagnostic — not a plan"; protected rows are never relaxed in a plan | P1 | [D1 p.9] | T-MATH-08 |
| FR-P1-043 | Template-based plain-language explanations generated from solver outputs (binding rows, curtailed participants, margins); each sentence links to its data | P0 | [D1 p.6] | Explanation-mapping tests ([MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §12) |
| FR-P1-044 | Outcome `not_assessable` with reasons when evidence is insufficient (e.g. no response information for an active receptor) | P1 | – | API tests |

#### E8 Evaluation and comparison

| ID | Requirement | Pri | Source | Verification |
|---|---|---|---|---|
| FR-P1-045 | Scenario evaluator computes all metrics ([MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §11) for any plan on any evaluation set | P0 | [D1 p.13] | T-EVAL-01 |
| FR-P1-046 | Hold-out and out-of-set stress scenarios. Each result is labelled **in-sample** (evaluation set = optimization set), **hold-out** or **stress**. The robust plan's 0/18 in [CALC-01] is in-sample, by construction | P0 | [D1 p.13] | T-EVAL-02; copy review |
| FR-P1-047 | Comparison only between runs with identical input hashes (fair comparison rule) | P0 | – | AT-UX-06 |
| FR-P1-048 | Comparison export (CSV/JSON) with run IDs and metric definitions | P1 | [D1 p.13] | Export tests |

#### E9 Runs, reproducibility and reports

| ID | Requirement | Pri | Source | Verification |
|---|---|---|---|---|
| FR-P1-049 | Immutable run manifest: input hash, engine, solver and schema versions, formulation, options, seeds, timestamps, output hash | P0 | [D1 p.11] | T-MATH-13; manifest schema validation |
| FR-P1-050 | Re-run from a manifest with a reproducibility delta | P1 | [D1 p.13] | J8 (manual script) |
| FR-P1-051 | Reports (HTML and PDF in P0; CSV and JSON in P1) with watermark, assumptions, limitations, data-class summary and the line "The software proposes; people decide" | P0 / P1 | [D1 p.6] | J1 export step; snapshot tests |
| FR-P1-052 | Cluster history timeline (runs, reviews, data changes) | P1 | – | API tests |
| FR-P1-053 | Review decisions on runs: approval or override with a mandatory reason | P1 | – | API tests; audit event |

### 2.2 Aquifer 3D workspace

Phase 1 (E10; FR-3D-001…020) and Phase 2–3 (E18 and E19; FR-3D-021…030). Specification: [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md).

| ID | Requirement | Pri | Verification |
|---|---|---|---|
| FR-3D-001 | `/app/aquifer` lazy-loads the VTK.js workspace; only one WebGL context exists at a time | P0 | AT-LP-08; B-3D-07 |
| FR-3D-002 | World frame in local metres, Z up; vertical exaggeration default ×5 with an always-visible VE indicator and scale bar | P0 | AT-3D tests (doc 13 §3) |
| FR-3D-003 | The layer registry rejects any non-conceptual layer without `data_class` and `source_artifact` | P0 | AT-3D-22 |
| FR-3D-004 | Terrain layer (synthetic DEM in the demo) | P0 | Visual snapshot AT-3D-24 |
| FR-3D-005 | Wells layer (casing, open interval, pump depth) with picking | P0 | AT-3D (doc 13 §7) |
| FR-3D-006 | Receptors with limit ring, status colour **plus** icon and text, and labels | P0 | AT-3D; NFR-A11Y-006 |
| FR-3D-007 | Depth-averaged drawdown surface for the selected plan and scenario from KFB/1 fields (T0/T1), cividis legend with units | P0 | T-RESP-04; AT-3D-20 |
| FR-3D-008 | Drawdown envelope (min/max over the ensemble) | P0 | Field tests |
| FR-3D-009 | Plan A − plan B difference surface with the validated diverging map | P0 | UX-T07; AT-3D |
| FR-3D-010 | Drawdown contours at protected-limit-relevant levels | P1 | AT-3D |
| FR-3D-011 | Interactive clip plane on selected layers | P1 | AT-3D |
| FR-3D-012 | Picking opens an inspector with value, units, data class and provenance (run, scenario, model version, seed) | P0 | AT-3D (doc 13 §7) |
| FR-3D-013 | Orbit, pan and zoom; keyboard camera (I-01…I-03) | P0 | AT-3D-01…03 |
| FR-3D-014 | Legends, axes with units, orientation marker, scale bar with VE | P0 | AT-3D |
| FR-3D-015 | Plan and scenario selectors synchronised with Optimization and Compare state (`scene_key`) | P0 | J1 |
| FR-3D-016 | Field–receptor consistency check before display; failure blocks the layer with an explanation | P0 | AT-3D-20; T-RESP-04 |
| FR-3D-017 | Provenance styling: SYNTHETIC watermark; "depth-averaged, analytical" label on Phase 1 surfaces; captions on conceptual layers | P0 | AT-3D-21 |
| FR-3D-018 | Quality profiles (Low-power, Balanced, High) with auto-detection and override | P1 | B-3D-01…05 |
| FR-3D-019 | Without WebGL2, a 2D map and charts with a message; WebGL context loss recovers | P0 | AT-3D-23 |
| FR-3D-020 | PNG snapshot export (watermark and caption) and VTI field export | P1 | Export tests |
| FR-3D-021 | Boreholes by lithology or weathering, water strikes, fracture discs (interpreted) | P1 (Ph 2) | AT-3D (Phase 2 set) |
| FR-3D-022 | Unit surfaces or label volume for a selected realization; realization browser | P1 (Ph 2) | AT-3D |
| FR-3D-023 | Orthogonal and arbitrary field slices | P1 (Ph 2) | AT-3D |
| FR-3D-024 | Isosurfaces (Web Worker or engine-side for large grids) | P1 (Ph 2) | B-3D-02 |
| FR-3D-025 | Opt-in volume rendering (composite or MIP) with legend and transfer-function control, High profile only | P2 (Ph 2) | B-3D-02 |
| FR-3D-026 | Uncertainty statistic fields (std, P10–P90 range, fraction of N realizations), worded per the uncertainty-language rule | P1 (Ph 2) | Copy review; AT-3D |
| FR-3D-027 | Vertical section along a polyline (2D panel and plane in 3D) | P1 (Ph 2) | AT-3D |
| FR-3D-028 | Layered head and drawdown from MODFLOW (T2) with a layer selector | P2 (Ph 2, M4) | B-MF-01 |
| FR-3D-029 | Time slider for drawdown and recovery frames (lazy loading) | P1 (Ph 3) | AT-3D |
| FR-3D-030 | Specific-discharge glyphs or streamlines **only** from a computed velocity field; otherwise forbidden | P3 | Registry rule test |

### 2.3 Landing page and ENTER KUAN (E11)

Specification: [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md).

| ID | Requirement | Pri | Verification |
|---|---|---|---|
| FR-LP-001 | Hero with eyebrow, headline, subhead, ENTER KUAN, secondary link and the figure caption from the copy deck | P0 | AT-LP-02 |
| FR-LP-002 | R3F conceptual cutaway (weathered/saprolite, fissured layer, basement, wells), captioned as illustrative | P0 | AT-LP-01, AT-LP-02 |
| FR-LP-003 | ENTER KUAN navigates to `/app/overview` (or an allow-listed `next`); back returns to the landing | P0 | AT-LP-03 |
| FR-LP-004 | Keyboard activation, visible focus, live-region announcement | P0 | AT-LP-04 |
| FR-LP-005 | Reduced motion: no camera animation; crossfade ≤ 160 ms | P0 | AT-LP-05 |
| FR-LP-006 | Poster fallback without WebGL; the CTA still works | P0 | AT-LP-06 |
| FR-LP-007 | Mobile layout (375 × 812) without horizontal scroll | P0 | AT-LP-07 |
| FR-LP-008 | The hero WebGL context is disposed before the workspace mounts | P0 | AT-LP-08 |
| FR-LP-009 | Sections below the hero: problem, method pipeline (no three-card grid), product-truth preview of real synthetic output, "what KUAN will not claim", footer | P1 | Visual review against §2 |
| FR-LP-010 | Chunk-load failure shows a retry state; poster is shown first and the hero streams in | P0 | AT-LP-12 |
| FR-LP-011 | No requests to hosts other than the KUAN static site and API | P0 | AT-LP-10 |
| FR-LP-012 | Title, description (with tagline), self-hosted Open Graph image; no analytics or trackers | P1 | AT-LP-10; manual review |

### 2.4 Authentication, roles and consent (E12)

Specification: [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §3–§9.

| ID | Requirement | Pri | Verification |
|---|---|---|---|
| FR-SEC-001 | Password login with argon2id, minimum 12 characters, local common-password list | P0 (admin) / P1 | Security tests (doc 23 §9) |
| FR-SEC-002 | Login protection: 5 failures per 15 minutes per account and IP, then exponential delay; generic errors | P1 | Security tests |
| FR-SEC-003 | Session transport per ADR-014: same-origin `HttpOnly; Secure; SameSite=Lax` cookies if SPIKE-01 passes, otherwise the fallback option; idle 60 min, absolute 12 h for staff, rotation on login and privilege change | P0 | B-DEP-01; security tests |
| FR-SEC-004 | CSRF double-submit token plus `Origin` check on unsafe methods (cookie mode) | P0 (cookie mode) | Security tests |
| FR-SEC-005 | Capability matrix enforced on every route | P0 | AT-UX-01; role-matrix tests |
| FR-SEC-006 | Public demo mode: `public_viewer` reads the synthetic cluster and starts rate-limited demo runs; no PII exists in the demo | P0 | J1; rate-limit tests |
| FR-SEC-007 | Consent capture per scope (`registry`, `water_levels`, `pump_data`, `share_with_group`, `research`) with method, timestamp and recorder | P1 | API tests |
| FR-SEC-008 | Consent withdrawal stops use in new runs, deletes PII within 30 days and anonymises linked evidence | P1 | J9; retention job test |
| FR-SEC-009 | Append-only audit log of the listed events; read access for auditors and admins | P1 | Audit tests |
| FR-SEC-010 | Secure uploads: type allow-list, 50 MB limit, magic-byte check, SHA-256 immutable storage, `attachment` downloads | P1 | Upload abuse tests |

### 2.5 Phase 2 — StrataBound Integration

| ID | Requirement | Epic | Pri | Verification |
|---|---|---|---|---|
| FR-P2-001 | Asynchronous evidence upload creates an evidence source (hash, type, confidentiality, linked records) | E14 | P1 | J3 |
| FR-P2-002 | Boreholes: collar coordinates + EPSG, elevation, depth, drilling method and date, data class | E14 | P1 | V-CRS-01 |
| FR-P2-003 | Intervals keep the raw description **and** the versioned interpretation (unit, weathering grade); water strikes; fractures with orientation where recorded | E14 | P1 | V-INT-01; DB tests |
| FR-P2-004 | Versioned interpretation rules map raw descriptions to the unit catalogue; hydrogeologist approval | E15 | P1 | J3 |
| FR-P2-005 | Pumping tests: pumping and observation wells, rate, duration, pre-test trend, drawdown and recovery series as time-series artifacts | E14 | P1 |; import tests |
| FR-P2-006 | Editable unit catalogue consistent with [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) | E15 | P1 | Review |
| FR-P2-007 | Conceptual-model completeness and consistency report | E15 | P1 | API tests |
| FR-P2-008 | 2D strip logs and cross-sections from boreholes | E15 | P1 | Visual tests |
| FR-P2-009 | Sufficiency report before any spatial fit (thresholds A-S01); reviewer approval required | E16 | P1 | T-SP-01 |
| FR-P2-010 | Experimental and directional variograms, anisotropy, model fit, cross-validation diagnostics | E16 | P1 | B-SP-02 |
| FR-P2-011 | Kriging estimate and variance for supported variables | E16 | P1 | B-SP-02 |
| FR-P2-012 | Seeded conditional realizations (default N = 100, stabilisation rule A-S03); thickness stacking preserves order | E16 | P1 | T-SP-02…04 |
| FR-P2-013 | Expert-scenario route when gates fail | E16 | P1 | J3 edge path |
| FR-P2-014 | Spatial models require approval with reasons; unapproved models cannot feed response sets | E16 | P1 | API tests |
| FR-P2-015 | T1 analytical pumping-test fits with hold-out residuals | E17 | P1 | Hold-out tests |
| FR-P2-016 | Response scenario sets from realizations (T1 per realization) carrying the full contract | E17 | P1 | Contract schema validation |
| FR-P2-017 | T2 MODFLOW 6.8.2 via FloPy 3.12: unit-pulse runs → kernels, with superposition check (threshold A-H07) | E17 | P2 | B-MF-01/02; T-RESP-05 |
| FR-P2-018 | Scenario reduction for optimization; evaluation always on the full ensemble | E17 | P1 | Evaluation tests |
| FR-P2-019 | Response sets need hydrogeologist approval; contracts with missing fields are rejected | E17 | P1 | V-RESP-01 |

### 2.6 Phase 3 — Decision Intelligence

| ID | Requirement | Epic | Pri | Verification |
|---|---|---|---|---|
| FR-P3-001 | Pulse-response kernels $h(n)$ with $h(0) = \alpha$; P-MP over a multi-week horizon | E19 | P1 | T-RESP-03; T-MATH-12 |
| FR-P3-002 | Delayed drawdown and recovery enter protected constraints; cumulative trajectories reported | E19 | P1 | P-MP tests |
| FR-P3-003 | Rolling horizon: weekly re-plan with updated observations; only the first week is committed | E19 | P1 | J6 (manual) |
| FR-P3-004 | Timeline view linked to the 3D time slider (FR-3D-029) | E19 | P1 | AT-3D |
| FR-P3-005 | Candidate investigation generation (pumping tests, observation periods, boreholes) with cost, feasibility and duration | E20 | P1 | J4 |
| FR-P3-006 | Observation models per action (Gaussian, default σ = 0.02 m, A-V01) | E20 | P1 | T-VOI-02 |
| FR-P3-007 | Preposterior EVSI with the credible-subset rule (κ = 1/20, A-V02), loss = shortage + ρ·exceedance (A-V03), N noise draws (A-V04), seed recorded | E20 | P1 | T-VOI-03 golden [CALC-02] |
| FR-P3-008 | EVPI shown as an upper reference; EVSI ≤ EVPI check for the Bayesian rule | E20 | P1 | T-VOI-01 |
| FR-P3-009 | Heuristic priority score (HPS) when priors are unsupported, always labelled "heuristic", never called EVSI | E20 | P1 | Copy review |
| FR-P3-010 | EVSI and cost shown side by side; net value only when units are commensurate (R7) | E20 | P1 | Copy and unit review |
| FR-P3-011 | Per-candidate explanation: which scenarios it discriminates and which allocations change | E20 | P1 | Explanation tests |
| FR-P3-012 | Hydrogeologist approval of rankings; decision record | E20 | P1 | J4 |
| FR-P3-013 | Group-agreed fairness policies stored per cluster and applied by default | E21 | P1 | API tests |
| FR-P3-014 | Decision-loss comparison across fairness policies | E21 | P1 | Evaluation tests |
| FR-P3-015 | Review and override records with reasons on any recommendation | E21 | P1 | Audit tests |
| FR-P3-016 | Recharge scenario dimension (scenario inputs, not predictions; A-H09) | E22 | P2 | Sensitivity tests |
| FR-P3-017 | Demand uncertainty dimension | E22 | P2 | Sensitivity tests |
| FR-P3-018 | Pump-rate uncertainty dimension | E22 | P2 | Sensitivity tests |

## 3. Non-functional requirements

### 3.1 Scientific integrity (NFR-SCI)

| ID | Requirement | Measure / verification |
|---|---|---|
| NFR-SCI-001 | No fabricated output: every displayed metric traces to a stored record or run | AT-UX-03; code review |
| NFR-SCI-002 | Canonical SI units internally; unit-suffixed field names; conversion only at boundaries | V-UNIT-01; T-MATH-09 |
| NFR-SCI-003 | Data class visible on every value, layer and export | AT-UX-04; AT-3D-21/22 |
| NFR-SCI-004 | Robust results always carry the conditional-guarantee statement; no probability or confidence labels without an established probability model | Copy review checklist |
| NFR-SCI-005 | Synthetic watermark on screens, exports and 3D | AT-UX-04; AT-3D-21 |
| NFR-SCI-006 | Same manifest ⇒ identical outputs within solver tolerance; all seeds recorded | T-MATH-13; T-SP-04 |
| NFR-SCI-007 | Golden regressions [CALC-01] and [CALC-02] run in CI | T-MATH-11; T-VOI-03 |
| NFR-SCI-008 | Field–coefficient consistency ≤ 1e-6 m | T-RESP-04; AT-3D-20 |
| NFR-SCI-009 | Evaluation results labelled in-sample, hold-out or stress | FR-P1-046 review |
| NFR-SCI-010 | Graceful refusal: insufficient evidence ⇒ `not_assessable` or the expert-scenario route; never silent defaults | API tests |

### 3.2 Performance (NFR-PERF)

| ID | Requirement | Measure / verification |
|---|---|---|
| NFR-PERF-001 | 3D Balanced profile: p95 frame time ≤ 33 ms (≥ 30 fps) at 1920×1080 on a laptop integrated GPU, 128×128×48 scene | B-3D-01 |
| NFR-PERF-002 | 3D High profile volume: p95 ≤ 50 ms | B-3D-02 |
| NFR-PERF-003 | Picking feedback ≤ 100 ms end to end | B-3D-03 |
| NFR-PERF-004 | Workspace first meaningful render ≤ 2.5 s at 20 Mbps | B-3D-04 |
| NFR-PERF-005 | Mid-range Android, Low-power profile: p95 ≤ 50 ms; no crash in 5 min | B-3D-05 |
| NFR-PERF-006 | Initial landing JS ≤ 600 KB gzip; workspace route chunk ≤ 900 KB gzip | B-3D-07 |
| NFR-PERF-007 | Landing: LCP ≤ 2.5 s, CLS ≤ 0.1, INP ≤ 200 ms | B-LP-01; AT-LP-09 |
| NFR-PERF-008 | Demo optimization (5 wells, 2 receptors, 18 scenarios) plus evaluation ≤ 2 s server time on the demo plan; random instances up to 50 wells, 30 receptors and 500 scenarios p95 ≤ 2 s on `1c-2g` | B-API-01; B-OPT-01 |
| NFR-PERF-009 | `/health/ready` answers within 2 s | Smoke S2 |

### 3.3 Operations and deployment (NFR-OPS)

| ID | Requirement | Measure / verification |
|---|---|---|
| NFR-OPS-001 | All deployed runtime infrastructure on Render (ADR-002); no external runtime services, CDNs, fonts or analytics | AT-LP-10; Blueprint review |
| NFR-OPS-002 | Infrastructure as code in `render.yaml`, validated in CI | `render blueprints validate` |
| NFR-OPS-003 | Health endpoints `live` and `ready`; Render health check uses `ready` | Smoke S1–S2 |
| NFR-OPS-004 | The live demo runs on paid instances (no spin-down); free plans only for the static site | Configuration review ([RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §8.3) |
| NFR-OPS-005 | Smoke suite S1–S10 green after every deploy | Runbook (doc 21) §5 |
| NFR-OPS-006 | Local Docker stack and snapshot build rehearsed with Wi-Fi disabled at T−24 h | Runbook (doc 21) §11 |
| NFR-OPS-007 | PITR on the paid database, weekly logical export, one restore drill before the competition | Runbook (doc 21) §8–§9 |
| NFR-OPS-008 | Structured JSON logs with request IDs and no PII; version endpoint; job metrics | Log review; smoke S3 |

### 3.4 Reliability (NFR-REL)

| ID | Requirement | Measure / verification |
|---|---|---|
| NFR-REL-001 | Queued jobs survive worker restarts (lease and reaper) | Integration test: kill the worker mid-job ⇒ job re-queued |
| NFR-REL-002 | Demo seeding and job submission are idempotent | API tests |
| NFR-REL-003 | Migrations follow expand → migrate → contract; a failed pre-deploy aborts the deploy | Migration tests on staging |
| NFR-REL-004 | Application rollback possible from the Render dashboard without schema rollback | Runbook (doc 21) §6 drill |

### 3.5 Security and privacy (NFR-SEC)

| ID | Requirement | Measure / verification |
|---|---|---|
| NFR-SEC-001 | HTTPS only; CSP and security headers as specified | Smoke S10; CSP check during J1 |
| NFR-SEC-002 | No secrets or confidential documents in the repository; secret scanning; `.env.example` holds placeholders only | CI secret scan; team-leader review before commit |
| NFR-SEC-003 | PII isolated in the `pii` schema; logs carry IDs and roles only | Privacy tests; log review |
| NFR-SEC-004 | Unconsented views generalise private wells to a 250 m grid | Privacy tests |
| NFR-SEC-005 | Dependency audits (pip-audit, npm audit) in CI; critical findings block release | CI |
| NFR-SEC-006 | Retention schedule enforced ([SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §9) | Retention job tests |
| NFR-SEC-007 | Real-world use only after gates G-GOV-1/2, G-SCI-1, G-SEC-1/2 and G-OPS-1 | [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) |

### 3.6 Accessibility (NFR-A11Y)

| ID | Requirement | Measure / verification |
|---|---|---|
| NFR-A11Y-001 | WCAG 2.2 AA conformance target | axe in Playwright: 0 critical or serious violations; manual audit |
| NFR-A11Y-002 | Every journey completable by keyboard, including 3D camera control | AT-UX-07; AT-3D-02 |
| NFR-A11Y-003 | Text contrast ≥ 4.5:1 (≥ 3:1 for large text and non-text); token pairs as verified in [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §2 | Token contrast tests |
| NFR-A11Y-004 | `prefers-reduced-motion` respected, with an in-app override | AT-LP-05; motion tests |
| NFR-A11Y-005 | Live regions for job status and transitions; every chart has a data-table alternative | Screen-reader checks |
| NFR-A11Y-006 | Colour never the only carrier of status; CVD-safe colour maps | UX-T07; visual review |
| NFR-A11Y-007 | Target size ≥ 24 × 24 CSS px (WCAG 2.2 SC 2.5.8) | Automated check |

### 3.7 Design quality (NFR-UX)

| ID | Requirement | Measure / verification |
|---|---|---|
| NFR-UX-001 | Only design tokens for colour, type, space and motion (no ad-hoc values) | Lint rule; review |
| NFR-UX-002 | Anti-vibe-code rules ([DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §11) enforced in review | PR checklist |
| NFR-UX-003 | No visible control without a working handler | AT-UX-02 |
| NFR-UX-004 | Loading, empty, error, offline, infeasible and not-assessable states designed for every screen | [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) §17 review |
| NFR-UX-005 | Responsive layouts at 1440, 1280, 1024, 768 and 375 px | AT-UX-10 |
| NFR-UX-006 | Instrument Serif for display only, Instrument Sans for UI, IBM Plex Mono with tabular numerals for data | Visual review |

### 3.8 Maintainability (NFR-MNT)

| ID | Requirement | Measure / verification |
|---|---|---|
| NFR-MNT-001 | Modular monolith boundaries: `kuan_engine` imports no web or database code | Import-boundary check in CI (tool chosen at implementation) |
| NFR-MNT-002 | Typed contracts: OpenAPI → TypeScript types; JSON Schemas for KFB/1, scenes, response scenarios and manifests | Contract tests (100% of test responses validate) |
| NFR-MNT-003 | Coverage: engine ≥ 90% lines; API ≥ 80%; web feature logic ≥ 70% | CI coverage gates |
| NFR-MNT-004 | ruff, mypy (strict for the engine), ESLint and TypeScript strict mode: 0 errors | CI |
| NFR-MNT-005 | Significant decisions recorded as ADRs; documentation updated in the same change | PR checklist |
| NFR-MNT-006 | Version pins re-verified at implementation start; lockfiles committed | M1 kickoff checklist |

### 3.9 Portability and offline (NFR-PORT)

| ID | Requirement | Measure / verification |
|---|---|---|
| NFR-PORT-001 | `docker compose` stack mirrors the Render topology (PostGIS, API, worker, web) | Local smoke run |
| NFR-PORT-002 | Snapshot build serves the demo offline from any static server | Runbook (doc 21) §11 rehearsal |
| NFR-PORT-003 | Latest two major versions of Chrome, Edge, Firefox and Safari with WebGL2; graceful fallback otherwise | B-3D-06; AT-3D-23 |

### 3.10 Localisation (NFR-I18N)

| ID | Requirement | Measure / verification |
|---|---|---|
| NFR-I18N-001 | All UI strings in a catalogue; no hard-coded user-facing strings | Lint rule |
| NFR-I18N-002 | Participant view and consent text in Kannada, reviewed by a native speaker, **before any pilot** (not required for M1) | Review record; usability test |
| NFR-I18N-003 | Storage in UTC; display in Asia/Kolkata; locale-aware number and date formatting that never drops units | Unit tests |

## 4. Traceability summary

| Epic | Requirements | Main verification | Specification |
|---|---|---|---|
| E1–E3 | FR-P1-001…018 | V-* rules, J2 | [DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) |
| E4–E8 | FR-P1-019…048 | T-MATH, T-RESP, T-EVAL; golden [CALC-01] | [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md), [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) |
| E9 | FR-P1-049…053 | T-MATH-13, J8 | [API_SPECIFICATION.md](API_SPECIFICATION.md) §9 |
| E10, E18 | FR-3D-001…030 | AT-3D, B-3D | [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) |
| E11 | FR-LP-001…012 | AT-LP, B-LP-01 | [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) |
| E12 | FR-SEC-001…010 | Security tests, J5, J9 | [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) |
| E13 | NFR-OPS-001…008 | Smoke S1–S10 | [RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) |
| E14–E17 | FR-P2-001…019 | T-SP, B-SP, B-MF, J3 | [SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md), [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) |
| E19–E22 | FR-P3-001…018 | T-VOI, golden [CALC-02], J4 | [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) |

## 5. Change control

Changes to P0 requirements after M1 kickoff require team-leader approval and an entry in the decision log ([PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §5). Requirements that touch scientific claims also need the scientific-integrity reviewer's sign-off.

## Related documents

[PRD.md](PRD.md) · [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md) · [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) · [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) · [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md)
