# 01 — Product Requirements Document (PRD)

| Field | Value |
|---|---|
| Document | `docs/PRD.md` (01 of 34) |
| Status | Draft v0.1 — requirements baseline for all three phases. Partly implemented locally (M1 core, P-POLY, borehole foundation, EVSI preview); see [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §2 |
| Last updated | 2026-12-01 |
| Owner (role) | Product/coordination lead; approved by team leader |
| Detailed requirements | [FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md](FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md) (IDs, acceptance tests) |

## 1. Product summary

KUAN helps a participating farmer group and its facilitator **plan weekly groundwater pumping across a cluster of borewells when the hydraulic influence between wells is uncertain**. It does this by linking evidence to a hydrogeological model, spatial uncertainty, hydraulic response, robust optimization, validation and value of information, in a premium scientific interface with a model-driven 3D aquifer workspace.

One-sentence proposition: build an evidence-linked hydrogeological uncertainty model from available borehole and pumping-test data, translate it into plausible well-to-well drawdown response scenarios, then use robust optimisation to generate explainable weekly pumping plans and recommend the next most useful measurement or test.

## 2. Users and jobs to be done

| User | Job to be done | Key screens |
|---|---|---|
| Facilitator | "Help our group agree on a weekly pumping plan that keeps drinking-water wells safe and shares shortages fairly." | Overview, Wells, Scenario Builder, Optimization, Compare, Reports |
| Participant farmer | "Know how much I can pump this week, why, and what assumptions affect me." | Participant view |
| Hydrogeologist | "Make sure the model and its uncertainty reflect the evidence, and decide what to measure next." | Evidence, Hydrogeology, Spatial, Response, VOI |
| Auditor / reviewer | "Verify how a recommendation was produced." | Reports & History |
| Jury / public viewer | "Understand the idea and see it work credibly in five minutes." | Landing, demo cluster |

Personas and journeys: [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md).

## 3. Product principles

1. **The software proposes; people decide** [D1 p.6].
2. **Expose uncertainty; never hide it in a single assumption** [D1 p.2].
3. **Robustness is conditional on the declared set**.
4. **Protected domestic water is a hard constraint** [D1 p.8].
5. **Graceful refusal** when evidence is insufficient.
6. **Model-driven visuals only**; conceptual art is labelled ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §1).
7. **Premium, restrained design**; no vibe-coded patterns ([DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §11).

## 4. Priority scheme

| Priority | Meaning |
|---|---|
| **P0** | Competition Vertical Slice (M1) — needed for the IDEATION 2026 demo |
| **P1** | Must-have for the phase to be complete |
| **P2** | Should-have |
| **P3** | Could-have / research |

**P0-stretch** items are attempted in M1 only if every P0 item is green by the stretch cut-off ([IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) §3.2).

## 5. Epics by phase

### Phase 1 — KUAN Core

| Epic | Description | Priority | Key requirements |
|---|---|---|---|
| E1 Cluster & well registry | Clusters, participants (alias plus PII split), wells, pumps (rate × hours), receptors with threshold provenance | P0 (demo cluster) / P1 (full CRUD) | FR-P1-001…008 |
| E2 Demand & observations | Crop-stage usable demand (m³/week), delivery factor, water levels with datum | P0 (demo) / P1 | FR-P1-009…012 |
| E3 Validation & provenance | Unit, range, CRS, time, duplicate rules; completeness score; data classes; CSV import | P0 / P1 (CSV import) | FR-P1-013…018 |
| E4 Response coefficients & uncertainty sets | Synthetic T0 generator; scenario, box, polyhedral and budgeted sets with checks | P0 (T0, scenario, box) / P1 (poly, budget) | FR-P1-019…025 |
| E5 Optimization | P-DET, P-SCN, P-BOX, P-POLY, P-BUD on HiGHS; solver status taxonomy | P0 (DET, SCN, BOX) / P1 | FR-P1-026…033 |
| E6 Fairness & sensitivity | Normalized shortage reporting; min-max; lexicographic; frontier; κ slider; Γ; shadow prices; price of robustness | P0 (report + frontier) / P1 | FR-P1-034…040 |
| E7 Infeasibility & explanations | Honest infeasible state; elastic diagnostic; plain-language explanations | P0 (explanations) / P1 (diagnostic) | FR-P1-041…044 |
| E8 Evaluation & comparison | Hold-out and out-of-set evaluation; fair comparison | P0 | FR-P1-045…048 |
| E9 Runs, reproducibility, reports | Immutable manifests; re-run; exports | P0 (manifest; HTML/PDF report) / P1 (re-run, other formats, history, reviews) | FR-P1-049…053 |
| E10 Aquifer 3D (Phase 1 layers) | Terrain, wells, receptors, analytical drawdown surfaces, envelope, A−B difference, clip, picking, legends, provenance | **P0** (core layers) / P1 (contours, clip, quality profiles, exports) | FR-3D-001…020 |
| E11 Landing & ENTER KUAN | Cinematic conceptual hero; working transition; fallbacks; accessibility | **P0** / P1 (below-hero sections, metadata) | FR-LP-001…012 |
| E12 Auth, roles, consent | Sessions, RBAC, consent scopes, public demo | P0 (public demo + admin) / P1 | FR-SEC-001…010 |
| E13 Deployment & fallback | Render demo configuration; smoke tests; offline snapshot | **P0** | NFR-OPS-001…008 |

### Phase 2 — StrataBound Integration

| Epic | Description | Priority |
|---|---|---|
| E14 Evidence manager & borehole ingestion | Uploads, parsing, raw versus interpreted intervals, water strikes, fractures, CRS validation | P1 |
| E15 Hydrogeology workspace | Unit catalogue, interpretation rules, strip logs, sections, review | P1 |
| E16 Spatial uncertainty | Sufficiency gates, variograms (directional), anisotropy, kriging, conditional realizations, diagnostics, expert-scenario route | P1 |
| E17 Response calibration & MODFLOW | T1 pumping-test fits with hold-out; T2 MODFLOW 6 kernels per realization; superposition checks; scenario reduction | P1 (T1) / P2 (T2) |
| E18 Advanced geological 3D | Boreholes, units, layered fields, slices, isosurfaces, volume (opt-in), realization browser, uncertainty statistics, sections | P1 |

### Phase 3 — Decision Intelligence

| Epic | Description | Priority |
|---|---|---|
| E19 Multi-period planning | Kernels; delayed drawdown; recovery; cumulative effects; rolling horizon; timeline in 3D | P1 |
| E20 VOI & investigations | Candidate generation; observation models; EVSI (preposterior) and heuristic score; costs and feasibility; explanations; review | P1 (P0-stretch: two-candidate preview on the demo ensemble, AC-08) |
| E21 Fairness optimization & decision records | Agreed policies; max-normalized-shortage constraints; decision-loss comparison; review and override records | P1 |
| E22 Additional uncertainty sources | Recharge, demand, pump-rate scenario dimensions when evidence supports them | P2 |

## 6. Model interface requirements (user directive §9)

Every response scenario passed to optimization or visualization must carry the following ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §10):

| Required field | Contract field |
|---|---|
| Scenario ID | `scenario_id` |
| Model version | `model_version` |
| Well ID | `coefficients[].pumping_well_id` |
| Receptor ID | `coefficients[].receptor_id` |
| Response coefficient or time-dependent kernel | `coefficients[].value/lower/upper` or `kernels[]` |
| Units | `unit: "m_per_m3_per_week"` (mandatory) |
| Planning horizon | `planning_horizon` |
| Evidence references | `evidence_refs[]` |
| Calibration status | `calibration_status` |
| Uncertainty method | `uncertainty_method` |
| Random seed | `random_seed` |
| Limitations | `limitations[]` |

## 7. Key acceptance criteria (excerpt)

| ID | Given / When / Then |
|---|---|
| AC-01 | **Given** the synthetic demo cluster, **when** the facilitator runs deterministic and scenario-robust plans with evaluation on the 18-scenario set, **then** the comparison shows 9 versus 0 violations and fulfilment 100.00% versus 73.59% ([CALC-01]). |
| AC-02 | **Given** a receptor without a baseline, **when** the scenario is validated, **then** the receptor is listed as unchecked and is not treated as protected. |
| AC-03 | **Given** a protected limit below the baseline, **when** a run is requested, **then** the run completes with `solver_status: infeasible`, a diagnostic is available, and no schedule export is possible. |
| AC-04 | **Given** a robust plan, **when** the user opens Aquifer 3D, **then** receptor values in the drawdown field equal the optimizer's receptor drawdown (≤ 1e-6 m) and the view is labelled synthetic and depth-averaged. |
| AC-05 | **Given** the landing page, **when** the user activates ENTER KUAN by mouse or keyboard, **then** the workspace opens at `/app/overview` with a transition (or a crossfade under reduced motion). |
| AC-06 | **Given** the scenario-robust plan curtails one participant fully, **when** the fairness frontier is requested, **then** fulfilment at caps 0.9 / 0.8 / 0.7 is shown (68.11% / 60.97% / 50.65% in the demo). |
| AC-07 | **Given** a budgeted set with Γ = 2 on the demo, **when** it is evaluated on the ensemble, **then** the UI displays the 5-scenario violation count prominently. |
| AC-08 | **Given** two pumping-test candidates on the demo ensemble, **when** EVSI is computed with the documented settings, **then** the W2→R2 test ranks first (74.25 m³-eq/week) and W1→R1 shows zero decision value ([CALC-02]). |

## 8. Non-functional requirements (summary)

Full list with measurable criteria in [FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md](FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md) §3.

| Area | Headline requirement |
|---|---|
| Scientific integrity | No fabricated outputs; units enforced; data classes visible; conditional guarantees stated |
| Performance | Workspace interaction ≥ 30 fps (Balanced, reference laptop); demo LP solve ≤ 2 s; landing LCP ≤ 2.5 s |
| Reliability | Live demo resilient: paid Render instances (no spin-down), smoke tests, offline snapshot fallback |
| Security and privacy | RBAC, consent scopes, PII separation, audit trail, no third-party scripts |
| Accessibility | WCAG 2.2 AA; full keyboard paths including 3D; reduced motion |
| Maintainability | Modular monolith; typed contracts; ≥ 90% engine coverage |
| Portability | Local Docker stack and snapshot mode |

## 9. Product metrics

Operating KPIs (no single "water saved" KPI):

| Group | Metric |
|---|---|
| Data readiness | Completeness and provenance coverage (% measured / interpreted / assumed / synthetic) |
| Spatial model | Cross-validation and diagnostic pass rate |
| Hydraulic response | Hold-out residuals |
| Uncertainty | Scenario envelope coverage of hold-out observations |
| Optimization | Solver success rate, solve time, infeasibility rate, worst-case margin |
| Decision quality | Fulfilment, total pumping, normalized shortage distribution |
| VOI | Expected decision improvement per unit cost of recommended actions |
| Operations | Plan review time, data-entry burden, update latency |
| Adoption (pilot) | Repeat planning cycles, reviewer acceptance, consent and opt-out rates |

## 10. Release plan and dependencies

| Release | Scope | Depends on |
|---|---|---|
| **M1 Competition Vertical Slice** (P0 only) | E1–E13 P0 items | Implementation authorisation; Render demo configuration approval; SPIKE-01 or the bearer fallback |
| M2 Phase 1 complete | Remaining Phase 1 P1 | M1 |
| M3 Phase 2 evidence and spatial | E14–E16, E17 (T1 analytical calibration), E18 (non-MODFLOW layers) | Synthetic-truth dataset; advisor review (G-SCI-1) |
| M4 Phase 2 MODFLOW bridge | E17 T2 | B-MF-01/02 |
| M5 Phase 3 | E19–E22 | M3/M4 kernels; VOI method review |
| M6 Pilot readiness (outside software) | Governance gates | Consent, expert, data agreement |

Details: [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md).

## 11. Out of scope

See [PROJECT_CHARTER.md](PROJECT_CHARTER.md) §5. In addition, the first release excludes commercial packaging and pricing (out of scope by the team leader's directive) and the farmer-facing Kannada localisation, which is planned for after the competition.

## 12. Risks, assumptions and open questions

[RISK_REGISTER.md](RISK_REGISTER.md) · [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md)

## Related documents

[PROJECT_CHARTER.md](PROJECT_CHARTER.md) · [FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md](FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md) · [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) · [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) · [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md)
