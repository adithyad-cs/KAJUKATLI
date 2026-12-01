# 31 — Assumptions and Open Questions

| Field | Value |
|---|---|
| Document | `docs/ASSUMPTIONS_AND_OPEN_QUESTIONS.md` (31 of 34) |
| Status | Draft v0.1. Every `A-…` and `Q-…` ID used in the documentation is defined here |
| Last updated | 2026-12-01 |
| Owner (role) | Research/QA lead; scientific items owned by the hydrogeologist role once recruited |
| Related | [RISK_REGISTER.md](RISK_REGISTER.md) · [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) |

## 1. Conventions

* **Assumption (`A-…`)**: something the design relies on but that is not established. Each has a validation route.
* **Open question (`Q-…`)**: a decision or fact that must be obtained from someone (organisers, advisor, users, legal adviser, team leader).
* **Status**: Open · Confirmed · Rejected · Superseded. All entries are **Open** as of 2026-11-29 unless stated otherwise.
* When an item is resolved, record the date, the answer, the source and the affected documents in §5. Never delete an entry.

## 2. Assumptions

### 2.1 Hydrogeology (A-H) — detailed in [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) §7

| ID | Assumption | Validation route |
|---|---|---|
| A-H01 | Linear superposition holds over the operating range | Superposition test against full numerical runs |
| A-H02 | An equivalent-porous-medium representation is adequate at cluster scale (Phase 2+) | Hold-out pumping-test fit; expert review |
| A-H03 | One planning period; no carry-over except the baseline (Phase 1) | Replaced by kernels in Phase 3 |
| A-H04 | Baseline drawdown $s^0$ is known per receptor | Missing ⇒ receptor unchecked |
| A-H05 | Large-diameter well storage is negligible for interference at receptors | Test interpretation |
| A-H06 | The water-level state at calibration is representative | State-comparison warning |
| A-H07 | Superposition error threshold of 10% | Advisor to confirm |
| A-H08 | Numerical model boundaries are far enough not to affect weekly responses | Domain-size sensitivity |
| A-H09 | Recharge and other pumping are scenario inputs, not predictions | Sensitivity tests |

### 2.2 Optimization and operations (A-O)

| ID | Assumption | Validation route |
|---|---|---|
| A-O01 | A 7-day planning period is adequate for Phase 1 decisions [D1 p.8] | Facilitator feedback; Phase 3 kernels |
| A-O02 | Allowed pumping hours per week (power supply or agreement) are known per well; they define $Q^{\max}$ with the pump rate | Facilitator confirms each week; actual supply hours vary and must be entered, not assumed |
| A-O03 | The delivery factor $\eta$ is known or defaulted per well. The demo value 0.85 is synthetic | Field estimate or expert value, labelled |
| A-O04 | Demand is entered as usable irrigation demand at the well (m³/week). Crop-water calculations happen upstream | Data dictionary review |
| A-O05 | Shortfall weights are equal ($w = 1$) and the cost term is off unless the group agrees otherwise | Recorded per planning scenario |
| A-O06 | Solver tolerances (1e-7 relative optimality; 1e-6 constraint re-check) are adequate | T-MATH-02, T-MATH-10 |

### 2.3 Spatial uncertainty (A-S)

| ID | Assumption | Validation route |
|---|---|---|
| A-S01 | Default sufficiency thresholds (≥ 30 data for an exploratory variogram, ≥ 50 for an anisotropic one, ≥ 30 pairs per lag bin, …) follow common geostatistical practice. The textbook values were **not re-verified** in M0 | Advisor confirms (G-SCI-3) |
| A-S02 | Transformations follow a standard method table: log for K/T; Gaussian simulation after a normal-score transform for thickness; categorical or indicator methods for lithology | Diagnostics; expert review |
| A-S03 | Ensemble size: default 100 realizations, increased until the 5th and 95th percentile drawdowns at binding receptors change by less than 2% when the ensemble is doubled | B-SP-01; convergence check per run |

### 2.4 Value of information (A-V)

| ID | Assumption | Validation route |
|---|---|---|
| A-V01 | Observation noise σ = 0.02 m (instrument + model error) for drawdown observations | Instrument specification and residual analysis |
| A-V02 | Credible-subset likelihood ratio κ = 1/20 | Sensitivity analysis; method review |
| A-V03 | Exceedance penalty ρ = 10,000 m³-equivalent per metre (illustrative stakeholder parameter) | Set and sensitivity-tested with the group |
| A-V04 | 200 noise draws per true scenario give stable EVSI rankings for small ensembles | B-VOI-01 — **supported on the synthetic demo** (2026-12-01): the ranking of five candidates was identical over five seeds at N = 50, 200 and 1000 ([BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §9) |
| A-V05 | The [CALC-02] test design (100 m³/day for 24 h) is illustrative | Advisor designs real tests |

### 2.5 Technology and deployment (A-T)

| ID | Assumption | Validation route |
|---|---|---|
| A-T01 | Render prices and plan IDs read on 2026-11-29 remain valid through M1 | Re-check before purchase (DEP-T01) |
| A-T02 | Typical jury and user laptops support WebGL2 | Fallbacks (AT-3D-23, AT-LP-06); B-3D-06 |
| A-T03 | The venue provides usable internet | Q-C05; offline fallbacks |
| A-T04 | `onrender.com` is treated as a public suffix, so the web and API subdomains are cross-site for cookies | SPIKE-01; drives ADR-014 |
| A-T05 | Pinned library versions remain mutually compatible at implementation start | VER-01 |

### 2.6 Users and adoption (A-U) — see [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md)

| ID | Assumption | Validation route |
|---|---|---|
| A-U01 | Participants typically use smartphones with intermittent mobile data | Discovery interviews |
| A-U02 | Facilitators use a laptop during planning sessions | Discovery interviews |
| A-U03 | Kannada is the preferred language for most participants in the Davanagere region | Discovery interviews; native-speaker review |
| A-U04 | A weekly planning cadence fits group practice | Q-U06 |
| A-U05 | Participants may share well data within the group under consent | Q-U05 |

### 2.7 Competition (A-C)

| ID | Assumption | Validation route |
|---|---|---|
| A-C01 | The demo slot is about five minutes (dossiers and deck) | Q-C02 |
| A-C02 | Pre-built work is allowed (user-provided; precise conditions unverified) | Q-C01 |
| A-C03 | Judging weights are 25% per criterion (user-provided) | Organiser confirmation |

## 3. Open questions

### 3.1 Competition (Q-C) — owner: team leader

| ID | Question |
|---|---|
| Q-C01 | What exactly may be pre-built, what must be built during the 24 hours, and how must pre-built work be declared? |
| Q-C02 | What is the slot length and its split between pitch, live demo and Q&A? Is a live demo mandatory? |
| Q-C03 | Which file format (PDF or PPTX) is accepted, and must the file name match `Teamleadername_TeamName` exactly (no `_1` suffix)? |
| Q-C04 | What is the submission deadline and upload procedure on the IDEATION website? |
| Q-C05 | Will the venue provide internet, power and a projector (resolution and connector)? |
| Q-C06 | Will judges inspect source code, or require a public repository or demo link? |

### 3.2 Science (Q-S) — owner: hydrogeologist role (advisor to be recruited)

From the mentor and hydrogeologist validation questions, plus one from the spatial model.

| ID | Question |
|---|---|
| Q-S01 | Is the selected cluster one hydrogeological unit, or does it cross distinct aquifer domains? |
| Q-S02 | Should KUAN support stochastic discrete-fracture-network generation in Phase 3, or keep explicit network scenarios constrained by tests ([SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md) §11)? |
| Q-S03 | Which geological variables are adequately sampled for a spatial model, and which must stay categorical or expert-interpreted? |
| Q-S04 | Which response model is defensible over a weekly period? Is the additive approximation acceptable for the site and operating range? |
| Q-S05 | What counts as a protected receptor, and who validates its threshold? |
| Q-S06 | Is a finite scenario ensemble more defensible than a polyhedral set for the first site? |
| Q-S07 | How should pre-test trends, other pumping and recovery be handled in test interpretation? |
| Q-S08 | What outcome would make the expert reject the model or stop a pilot? |
| Q-S09 | Which observation model should packer tests (and recovery monitoring, borehole logging, geophysics) use for VOI, so they can be ranked beside pumping tests and logger readings? KUAN offers no such candidates until an advisor specifies one (status document §10.4) |

### 3.3 Data (Q-D) — owner: data lead

| ID | Question |
|---|---|
| Q-D01 | Which real data sources (for example CGWB aquifer mapping for Harihara taluk [S15], borehole logs, test records) are available for a first cluster, and under what terms? |
| Q-D02 | What datum and survey quality exist for well elevations (needed for `_masl` conversions)? |
| Q-D03 | Should KUAN import AGS4-format borehole data [S14] in Phase 2+? |

### 3.4 Governance and legal (Q-G) — owner: team leader

| ID | Question |
|---|---|
| Q-G01 | What do the DPDP Act 2023 and its current rules require for consent notices, data-principal rights and breach notification in a real pilot? Qualified advice needed |
| Q-G02 | The technical dossier D2 is a confidential working document. Do documentation passages derived from it need redaction before any commit to the public repository? **Resolved 2026-12-01 (Q-G02 audit):** D2 page citations, quotations and ownership framing were removed from public documents; D2 and the organisation framing on its cover remain only as boundary notes in the provenance and governance registers; a pre-audit copy is kept privately outside the repository |
| Q-G03 | Where should the M0 worked-example scripts and benchmark harness (currently in an ephemeral session scratchpad) be preserved, if at all? **Resolved**: kept in `experiments/m0/` (committed locally in the savepoint `06efc2f`); the engine now reproduces both worked examples in its own tests |
| Q-G04 | Which licence should the repository carry? None is chosen yet. Also: who owns the code and data (G-GOV-1)? |

### 3.5 Technology (Q-T) — owner: relevant lead

| ID | Question | Resolved by |
|---|---|---|
| Q-T01 | Does the static-site rewrite proxy POST bodies, headers and `Set-Cookie`? | SPIKE-01 |
| Q-T02 | What is the real-GPU performance of the VTK.js workspace on target laptops? | B-3D-01…05 |
| Q-T03 | Which worker plan do MODFLOW ensembles need? | B-MF-01 |
| Q-T04 | Should Render Workflows replace the Postgres queue later (ADR-007)? | Re-evaluate at M4 |

## 4. User and adoption questions (Q-U) — owner: UX lead

Q-U01…Q-U08 are discovery questions carried over from the team's earlier work and used as user research (R12). Q-U09 and Q-U10 come from the persona work.

| ID | Question |
|---|---|
| Q-U01 | How are shared pumping decisions made today? Who convenes the group? |
| Q-U02 | Are there real instances where pumping at one well affected another? What evidence exists? |
| Q-U03 | What decisions are currently made using borehole logs, pumping tests or water-level monitoring? |
| Q-U04 | Who owns the cost of a pumping test or a new observation well? |
| Q-U05 | Who can approve sharing well locations, pump data and crop demand? |
| Q-U06 | What would make a weekly plan useful enough to repeat? |
| Q-U07 | Who has a budget: FPO, NGO, watershed programme, consultant or public body? |
| Q-U08 | What would cause the group to reject a software recommendation? |
| Q-U09 | Which numeral and script conventions suit participants (Kannada numerals versus Western digits), and which technical terms need agreed Kannada equivalents? |
| Q-U10 | Are voice, SMS or IVR channels needed for participants without smartphones? |

## 5. Resolution log

| Date | ID | Resolution | Source | Documents updated |
|---|---|---|---|---|
| – | – | No items resolved yet | – | – |

## Related documents

[RISK_REGISTER.md](RISK_REGISTER.md) · [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) · [SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md) · [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) · [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md) · [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md)
