# 27 — Risk Register

| Field | Value |
|---|---|
| Document | `docs/RISK_REGISTER.md` (27 of 34) |
| Status | Draft v0.1. Ratings are **team estimates for review**, not measurements |
| Last updated | 2026-11-29 |
| Owner (role) | Team leader; each risk has an owner role |
| Related | [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md) · [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) |

## 1. Method

* **Likelihood (L)**: 1 rare, 2 unlikely, 3 possible, 4 likely, 5 almost certain.
* **Impact (I)**: 1 negligible, 2 minor, 3 moderate, 4 major, 5 severe (demo-blocking, harmful decision or legal exposure).
* **Score** = L × I. **High** ≥ 15, **Medium** 8–14, **Low** ≤ 7.
* **Sources**: risks marked [D1 p.14] or come from the dossiers' risk tables. The others were identified in M0 research and design.
* Review cadence: daily during M1, at each milestone exit afterwards, and whenever a trigger fires.

## 2. Register

### 2.1 Project and schedule

| ID | Risk | Source | L | I | Score | Mitigation | Trigger → contingency | Owner |
|---|---|---|---|---|---|---|---|---|
| RSK-01 | The M1 scope is too large for the time before and during the event | M0 | 5 | 5 | **25 H** | Protect the minimum demonstrable core ([IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) §3.5); parallel critical path; stretch cut-off | T-MATH-11 not green 24 h after authorisation → cut all stretch items and Phase 1 P0 extras (box plan, frontier UI) to the minimum core | Team leader |
| RSK-02 | Implementation authorisation arrives late | M0 | 3 | 5 | **15 H** | Documentation complete; scaffold plan ready; minimum core defined | Authorisation after the event starts → Window B plan only | Team leader |
| RSK-03 | Conditions on pre-built work are unverified (Q-C01) | [USR] | 2 | 5 | 10 M | Confirm with the organisers; declare pre-built components and AI tools in the deck | Conditions forbid pre-built work → Window B only; present M0 documentation as preparation | Team leader |
| RSK-04 | Team skills and availability are unknown | [USR] | 3 | 4 | 12 M | Allocation by role profile; pairing; named backups ([TEAM_WORKSTREAMS.md](TEAM_WORKSTREAMS.md) §7) | A critical-path owner becomes unavailable → backup takes over; cut stretch items | Team leader |

### 2.2 Scientific and decision quality

| ID | Risk | Source | L | I | Score | Mitigation | Trigger → contingency | Owner |
|---|---|---|---|---|---|---|---|---|
| RSK-05 | α values are poorly calibrated: a robust plan can be mathematically valid but physically wrong | [D1 p.14] | 4 | 5 | **20 H** | Synthetic labelling; evidence-linked bounds; hold-out validation; controlled pumping tests; G-SCI gates | Hold-out residuals exceed the agreed bounds → widen the set or block field recommendations | Hydrogeologist role |
| RSK-06 | The weekly static response omits delayed drawdown, recovery and pumping history | [D1 p.14] | 4 | 4 | **16 H** | State the horizon explicitly; P-MP kernels in Phase 3 | Monitoring shows carry-over → move to kernels before field use | Engine lead |
| RSK-07 | Nonlinear fractured flow breaks superposition | [D1 p.14] | 3 | 4 | 12 M | Superposition checks (threshold A-H07); restricted operating range; numerical model where needed | `superposition_warning` → restrict the range or use a T2 response | Hydraulics engineer |
| RSK-08 | Other uncertainties are omitted (recharge, demand, pump rates, measurement error) | [D1 p.14] | 4 | 3 | 12 M | List omissions on every result; stress scenarios; E22 dimensions when defensible | Sensitivity shows decision change → add the dimension | Engine lead |
| RSK-09 | Sparse borehole or test data leave the spatial model and α bounds underdetermined | – | 4 | 4 | **16 H** | Sufficiency gates; expert-scenario route; graceful refusal; synthetic mode for the demo | Gates fail → expert scenarios only | Spatial engineer |
| RSK-10 | Smooth 3D fields hide discrete fracture pathways | – | 3 | 4 | 12 M | 3D rules forbid random networks drawn as connections; uncertainty statistics; captions; scenario alternatives | Reviewer flags a misleading view → change or remove it | 3D lead + hydrogeologist |
| RSK-11 | Variogram or stationarity assumptions mislead | – | 3 | 4 | 12 M | Diagnostics; cross-validation; alternative models; no-model fallback | Diagnostics fail → no spatial model | Spatial engineer |
| RSK-12 | Domestic-water protection thresholds are wrong or unsupported | [D1 p.14] | 3 | 5 | **15 H** | `threshold_source` required; reviewer approval; block if absent | Missing source → receptor unchecked, with a warning | Hydrogeologist role |
| RSK-13 | No feasible schedule exists in a real week | – | 3 | 3 | 9 M | Honest infeasible state; diagnostic; human review; never relax protections | Infeasible → J7 procedure | Facilitator |
| RSK-14 | Allocation is unfair (in [CALC-01] the robust plan shuts W2 entirely) | [D1 p.14] | 4 | 4 | **16 H** | Normalized-shortage report; frontier; group-agreed fairness rules; human review | Max ν = 1 → show fairness options by default | Engine lead + facilitator |
| RSK-15 | Overclaiming: synthetic results are mistaken for field results | [D1 p.14] | 3 | 5 | **15 H** | Watermarks; copy review (UX-T03); claims-to-avoid list; honest-limits slide | Any slide claims savings or protection → remove it before presentation | Research/QA |
| RSK-16 | In-sample evaluation is misread as validation (the robust plan's 0/18 holds by construction) | M0 | 3 | 4 | 12 M | In-sample, hold-out and stress labels (FR-P1-046); add a hold-out or stress set to the demo; Q&A answer prepared | Jury asks → JQ-09 in [JURY_QUESTIONS_AND_ANSWERS.md](JURY_QUESTIONS_AND_ANSWERS.md) | Research/QA |

### 2.3 Data, privacy and governance

| ID | Risk | Source | L | I | Score | Mitigation | Trigger → contingency | Owner |
|---|---|---|---|---|---|---|---|---|
| RSK-17 | Privacy or consent breach (well locations and ownership are sensitive) | [D1 p.14] | 2 | 5 | 10 M | PII split, consent scopes, RBAC, minimisation; no real data before gates | Incident → [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §13 | Admin |
| RSK-18 | Confidential source material leaks through the public repository (the technical dossier D2 is a confidential working document) | M0 | 3 | 4 | 12 M | Uploads are never copied into the repository; Q-G02 audit before the first documentation commit (2026-12-01): no D2 page citations, quotations or ownership framing in public documents; pre-audit copies kept privately; secret scanning | Leak found → remove it, rewrite history only with approval, and notify the document owner | Team leader |
| RSK-19 | Legal obligations (DPDP Act 2023 and rules) are not confirmed | M0 | 3 | 4 | 12 M | Qualified advice before any real data (Q-G01) | Advice pending → no pilot | Team leader |
| RSK-20 | Ownership or contribution disputes | – | 2 | 4 | 8 M | Written agreement before private records (G-GOV-1) | Dispute → pause data collection | Team leader |

### 2.4 Technical, 3D and UI

| ID | Risk | Source | L | I | Score | Mitigation | Trigger → contingency | Owner |
|---|---|---|---|---|---|---|---|---|
| RSK-21 | 3D performance on ordinary laptops is unknown (M0 benchmarks used CPU software rendering) | M0 ([BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §2) | 3 | 4 | 12 M | Measure B-3D-01 early; quality profiles; Low-power default on weak GPUs; 2D fallback | p95 > 33 ms at Balanced → default to Low-power; reduce grid | 3D lead |
| RSK-22 | The vtk.js bundle exceeds the route budget | M0 (B-3D-07) | 3 | 3 | 9 M | Profile imports; route-level lazy loading | Over budget → split chunks; drop the volume profile from M1 | 3D lead |
| RSK-23 | WebGL context problems in the hero → workspace transition | M0 | 2 | 4 | 8 M | One context at a time; disposal before mount (AT-LP-08); the switch was clean in the M0 benchmark | Failure → hard navigation with poster | 3D lead |
| RSK-24 | The landing looks generic ("vibe-coded"), hurting the presentation score | [USR] | 3 | 4 | 12 M | Anti-vibe-code rules; reference-driven art direction; design review | Review fails → simplify to the poster plus typography | Frontend lead |
| RSK-25 | Dependency or version drift (pins verified 2026-11-29; TypeScript 7 versus the typescript-eslint peer range) | M0 | 3 | 2 | 6 L | VER-01 at kickoff; lockfiles; TypeScript 6.0.3 pin (ADR-015) | Breaking update → keep the pin | All leads |
| RSK-26 | Solver numerical issues or time limits on larger instances | M0 | 2 | 3 | 6 L | Status taxonomy; B-OPT-01; scaling and presolve options | `numerical_issue` → cross-check with highspy; report | Engine lead |

### 2.5 Deployment and operations (Render)

| ID | Risk | Source | L | I | Score | Mitigation | Trigger → contingency | Owner |
|---|---|---|---|---|---|---|---|---|
| RSK-27 | The static-site rewrite does not proxy POST or cookies (SPIKE-01) | M0 | 3 | 3 | 9 M | ADR-014 options 2 and 3 prepared | SPIKE-01 fails → bearer tokens (option 3) for M1 | DevOps |
| RSK-28 | Render outage or venue network failure during the demo | M0 | 2 | 5 | 10 M | Local stack, snapshot build, hotspot, two laptops ([RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §10–§11) | Health check fails → snapshot mode | DevOps |
| RSK-29 | Billing surprises (bandwidth, build minutes) or the free database expiring | M0 | 2 | 2 | 4 L | Demo configuration; teardown; never the free database for retained data | Billing alert → suspend services | Team leader |
| RSK-30 | Render plans or prices change (plan IDs were renamed on 2026-08-26) | M0 | 2 | 2 | 4 L | Re-verify before purchase; current plan IDs in the Blueprint | Mismatch → update the Blueprint | DevOps |
| RSK-31 | MODFLOW runtime too heavy for worker plans | M0 (B-MF-01) | 3 | 3 | 9 M | T1 analytical first; worker sizing ADR; precompute ensembles | Runtime too long → `2c-4g` worker or smaller templates | Hydraulics engineer |
| RSK-32 | Object-store choice (MinIO archived 2026-04-25; Versity maturity) | M0 | 2 | 3 | 6 L | Postgres artifact store for the demo; Versity for the full product; SeaweedFS as fallback | Versity issue → SeaweedFS | DevOps |

### 2.6 Adoption and presentation

| ID | Risk | Source | L | I | Score | Mitigation | Trigger → contingency | Owner |
|---|---|---|---|---|---|---|---|---|
| RSK-33 | Low adoption or trust in an opaque plan | [D1 p.14] | 3 | 4 | 12 M | Plain-language explanations; participant view; voluntary use; facilitator-led sessions | Discovery feedback negative → revise the workflow | UX lead |
| RSK-34 | Unclear who would pay for the service (commercial analysis is out of scope; kept as a discovery question) | Q-U07 | 3 | 3 | 9 M | Discovery interviews; no revenue claims | – | Team leader |
| RSK-35 | Established platforms already provide 3D geology (e.g. Leapfrog Works) | [S13] | 3 | 3 | 9 M | Differentiate on the uncertain-response-to-allocation workflow, not 3D viewing | Jury asks → JQ-04 | Research/QA |
| RSK-36 | The jury perceives the 3D as decorative | M0 | 3 | 4 | 12 M | 3D shows decision outputs (plan difference, receptor status, provenance) | Rehearsal feedback → show the difference view first | 3D lead |
| RSK-37 | No Kannada interface yet for farmers | M0 | 4 | 3 | 12 M | Facilitator-mediated sessions; UX-T04 before any pilot | – | UX lead |

## 3. Top risks (score ≥ 15)

RSK-01 (25), RSK-05 (20), RSK-06 (16), RSK-09 (16), RSK-14 (16), RSK-02 (15), RSK-12 (15), RSK-15 (15). Only RSK-01, RSK-02 and RSK-15 bear directly on the competition. The others govern field use and are controlled for the competition by synthetic-only data and honest labelling.

## 4. Closed or accepted risks

None yet. Accepting a High risk requires the team leader's sign-off in the decision log.

## Related documents

[ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md) · [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) · [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) · [RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) · [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md)
