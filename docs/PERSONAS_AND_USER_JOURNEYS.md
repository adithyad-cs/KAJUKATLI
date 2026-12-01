# 02 — Personas and User Journeys

| Field | Value |
|---|---|
| Document | `docs/PERSONAS_AND_USER_JOURNEYS.md` (02 of 34) |
| Status | Draft v0.1. Personas are **provisional archetypes (hypotheses)**; no user interviews have been conducted |
| Last updated | 2026-11-29 |
| Owner (role) | UX lead; validated through discovery interviews before any pilot |
| Related | [PRD.md](PRD.md) · [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) · [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) |

## 1. Method and evidence status

* Personas are derived from:
  * the user tables [D1 p.5] and
  * the adoption principle: start as an expert-assisted planning workflow and never expect farmers to configure variograms or uncertainty sets
  * the discovery questions and mentor questions
  * the role model in [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §3.
* **No real people are described.** Personas are role labels, not invented identities. Statements about context are assumptions (IDs `A-U…` in [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md)) until validated.
* Validation plan: semi-structured interviews with farmer groups, facilitators and a hydrogeologist, using the discovery questions (Q-U01…Q-U08) once consent procedures exist (gate G-GOV-2). Findings update this document. Personas that fail validation are revised, not defended.

## 2. Personas

### PER-01 — Participating farmer / well owner (role `participant`)

| Aspect | Description |
|---|---|
| Context | Irrigates from one or more borewells in weathered and fractured hard rock; pumping hours are limited by power supply or agreement (A-O02); neighbours' pumping may affect their well, and theirs may affect a drinking-water source [D1 p.2–4] |
| Goals | Know how much to pump this week and why; be treated fairly; keep the village drinking-water source safe; keep personal data private |
| Pain points | Plans that look safe under one assumption fail under another [P1 s.2]; distrust of opaque "model says so" advice; uniform cuts that ignore differences in pumps and crops [D1 p.18] |
| Device and access | Smartphone with intermittent data is assumed (A-U01); limited time during the cropping season |
| Language | **Kannada is assumed to be the preferred language for most participants in the Davanagere region (A-U03).** KUAN launches in English with an i18n-ready string catalogue. **Kannada localisation is a planned workstream**: UI strings, plain-language explanations and consent text, translated and reviewed by a native speaker, and usability-tested with participants before any pilot ([DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §10, [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §6). Numbers keep their units in every language; Kannada numerals versus Western digits is an open question (Q-U09) |
| Needs from KUAN | "My well this week" (planned volume, expected shortfall, reason), "What the group agreed" (fairness rule), "Assumptions that affect me", consent controls, feedback |
| Must not see | Expert controls, other participants' exact data without their consent, probability-sounding labels |
| Success signal | Understands the plan and the main reason for it in under two minutes; would use it again next week (to validate) |

### PER-02 — Farmer group or FPO representative (role `facilitator` or `participant`)

| Aspect | Description |
|---|---|
| Context | Convenes or represents the group (who convenes is open: Q-U01) [D1 p.5] |
| Goals | Reach a voluntary group agreement; compare options openly; record what was decided |
| Pain points | Conflicts over perceived unfairness; no shared picture of interference |
| Needs | Side-by-side plans, the fairness frontier, a printable or shareable plan summary, decision records |
| Success signal | The group adopts or adapts a plan with a recorded reason |

### PER-03 — Local facilitator (role `facilitator`), primary operator

| Aspect | Description |
|---|---|
| Context | Trained field worker or volunteer (FPO, NGO or watershed programme) running weekly planning sessions [D1 p.5]; uses a laptop in sessions (A-U02) |
| Goals | Enter or import data correctly; run consistent cycles; explain trade-offs without overclaiming; handle "no feasible plan" weeks |
| Pain points | Messy units (rate versus volume, day versus week); missing baselines; group pressure to relax protections |
| Needs | Validation with fixable messages, CSV templates, deterministic versus robust comparison, explanations in plain language, an infeasible state that cannot be bypassed, an exportable report |
| Expert mode | Optional; uncertainty-set controls only after training |
| Success signal | Completes a weekly cycle (validate → run → compare → record) in one session; no unit errors reach a run |

### PER-04 — Hydrogeologist / technical reviewer (role `hydrogeologist`)

| Aspect | Description |
|---|---|
| Context | Hard-rock and pumping-test experience; part-time advisor (recruitment pending, gate G-SCI-1) |
| Goals | Make sure interpretations, spatial models, response sets and receptor thresholds reflect evidence; choose the next most useful test |
| Pain points | Tools that hide assumptions; 3D viewers that look certain; proximity treated as connectivity [D1 p.4] |
| Needs | Evidence lineage, raw versus interpreted intervals, sufficiency reports, variogram and cross-validation diagnostics, superposition checks, uncertainty statistics, approve/reject with reasons, VOI ranking with explanations |
| Success signal | Can approve or reject every model artifact with a recorded reason; no unreviewed artifact can feed a field recommendation |

### PER-05 — Auditor / independent reviewer (role `auditor`)

| Aspect | Description |
|---|---|
| Goals | Verify how any recommendation was produced and whether it can be reproduced |
| Needs | Immutable run manifests, input hashes, re-run with reproducibility delta, audit log, provenance chain |
| Success signal | Reproduces a historical run from its manifest within solver tolerance (T-MATH-13) |

### PER-06 — Administrator (role `admin`)

| Aspect | Description |
|---|---|
| Context | A team member operating the deployment |
| Needs | User and role management, demo seeding, settings, backups and restore drills, secret rotation ([RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md)) |

### PER-07 — Competition jury member / public viewer (role `public_viewer`)

| Aspect | Description |
|---|---|
| Context | Evaluates many teams quickly; judging weights are 25% each for innovation, technical execution, feasibility and impact, and presentation and live demo [USR] |
| Goals | Understand the problem and the idea in seconds; see a real, working computation; judge credibility |
| Pain points | Vibe-coded demos with fake numbers; claims without evidence |
| Needs | Cinematic but honest landing, a working ENTER KUAN transition, the deterministic versus robust comparison (9 versus 0 violations [CALC-01]), the model-driven 3D drawdown view, clear synthetic labelling, honest limits |
| Success signal | Can restate the value proposition and the main limitation after the demo |

### PER-08 — Programme officer (NGO, watershed programme, public body). Secondary; later

Adoption and budget hypotheses only (Q-U07). Not designed for in the competition release.

## 3. Persona → role → home → journeys

| Persona | System role | Home screen | Primary journeys |
|---|---|---|---|
| PER-01 | participant | Participant view ("My well this week") | J5, J9 |
| PER-02 | facilitator or participant | Overview / Compare | J6 |
| PER-03 | facilitator | Overview | J2, J6, J7 |
| PER-04 | hydrogeologist | Evidence / Hydrogeology | J3, J4 |
| PER-05 | auditor | Reports & History | J8 |
| PER-06 | admin | Settings | operations ([RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md)) |
| PER-07 | public_viewer | Landing → Overview (demo) | J1 |

## 4. User journeys

J1–J5 match the automated end-to-end journeys in [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) §7. J6–J9 are specified here; until automated, they run as manual test scripts.

### J1 — Jury demo (PER-07; Phase 1; P0)

| Step | User action | System response | Trust moment |
|---|---|---|---|
| 1 | Opens `/` | Conceptual hero cutaway captioned "FIG. 01 — CONCEPTUAL CUTAWAY. ILLUSTRATIVE ONLY; NOT A MODEL OF ANY REAL SITE." ([LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) §3); headline and ENTER KUAN | Honesty from the first second |
| 2 | Activates ENTER KUAN (mouse, touch or keyboard) | Transition (crossfade under reduced motion) → `/app/overview` with the SYNTHETIC banner | Transition is functional, not decorative |
| 3 | Opens Scenario Builder with the demo bundle | Validation report: completeness, data classes, unchecked receptors (none in the demo) | Data quality is visible before any optimization |
| 4 | Runs deterministic and scenario-robust plans | Solver status `optimal` for both; fulfilment 100.00% versus 73.59% | Real computation |
| 5 | Opens Compare | 9 of 18 scenarios violate a protected limit under the deterministic plan versus 0 under the robust plan; price of robustness 26.41%; fairness frontier | The core insight |
| 6 | Opens Aquifer 3D difference view | Analytical drawdown surfaces (depth-averaged, synthetic) for both plans; receptor rings; provenance panel | 3D carries decision information |
| 7 | Exports the report | PDF/HTML with watermark, run IDs, assumptions | Traceability |

Failure handling: if the API is unreachable, the snapshot build shows "Offline snapshot — computed {timestamp} by run {run_id}" ([HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) §6).

### J2 — Facilitator sets up a cluster and runs a first plan (PER-03; Phase 1)

1. Creates a cluster (local CRS or EPSG), then adds participants (alias plus separately protected contact details) and records consent scopes.
2. Adds wells and pumps (rate m³/h × allowed hours/week ⇒ capacity m³/week), crop-stage demand and receptors with a threshold source. Fixable validation messages are shown inline (e.g. V-UNIT-01: a unit is missing or cannot be converted).
3. Alternatively, imports CSV templates. An accepted/rejected rows report follows.
4. Validates the planning scenario, which freezes the input hash, then runs deterministic and robust plans.
5. **Edge states**: a receptor without a baseline is listed as unchecked and not protected (AC-02); coefficients with the wrong unit are rejected (V-RESP-01).

### J3 — Hydrogeologist builds the evidence and uncertainty chain (PER-04; Phase 2)

Upload synthetic borehole logs → map raw descriptions to the unit catalogue (versioned interpretation rules) → sufficiency report → if passing, fit directional variograms and cross-validate; otherwise take the expert-scenario route → simulate conditional realizations (seeded) → review diagnostics and approve with reasons → generate response scenarios (T1 analytical calibrated, or T2 MODFLOW in M4) → build the uncertainty set → facilitator runs the robust plan on the approved ensemble.

**Edge states**: gates fail (expected for sparse hard-rock data; graceful refusal); superposition warning; field–coefficient consistency failure blocks the 3D layer.

### J4 — Next-investigation ranking (PER-04; Phase 3)

Generate candidate actions (pumping tests, observation periods, boreholes) → EVSI analysis (or the labelled heuristic score when priors are unsupported) → explanation per candidate ("this test discriminates scenarios that change W2's allocation") → hydrogeologist approves the ranking → decision record. Golden case: the W2→R2 test ranks first, and W1→R1 has zero decision value [CALC-02].

### J5 — Participant views their plan (PER-01; Phase 1–2)

Log in on mobile → "My well this week": planned volume, expected shortfall, the reason in one sentence, and "assumptions that affect me" → "What the group agreed" → manage consent (view, change, withdraw) → send feedback. Only their own well's details plus anonymised context are shown (AT-UX-09).

### J6 — Weekly re-planning session (PER-02, PER-03; Phase 1, rolling horizon in Phase 3)

Update demand and observed levels → re-validate → run the robust plan and the fairness options → discuss the frontier with the group → record the agreed plan or an override with its reason (review decision) → share participant views. In Phase 3, the rolling-horizon plan carries delayed drawdown and recovery forward.

### J7 — Infeasible week (PER-03; Phase 1; P0 behaviour)

The protected limit cannot be met even with zero pumping (e.g. baseline above the limit). KUAN shows `infeasible`, names the conflicting constraint, offers the elastic diagnostic clearly labelled as a diagnostic, blocks schedule export, and **does not relax protected rows** (AC-03, AT-UX-05) [D1 p.8–9, p.17]. Suggested next steps: verify the baseline, check the threshold source, consult the reviewer.

### J8 — Audit and reproduction (PER-05)

Open a historical run → view the manifest (input hash, versions, seed, solver options) → re-run → reproducibility delta shown → export the audit trail. A non-zero delta beyond tolerance is a defect (S1 if decision-changing).

### J9 — Consent withdrawal (PER-01, PER-03)

The participant withdraws `share_with_group` consent → their exact data disappears from other participants' views; facilitator views keep aggregate effects; the action is audited ([SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §6, §9).

## 5. Trust and comprehension design rules (from the personas)

1. Every number has a unit and a data-class badge; synthetic data is watermarked everywhere.
2. Uncertainty language: "in 9 of 18 documented scenarios" or "fraction of N realizations", never "probability" unless a probability model exists [D1 p.9].
3. "The software proposes; people decide" appears in recommendations and exports [D1 p.6].
4. Explanations name the binding constraint and the receptor (for example, "R1's protected limit is binding in the worst documented scenario").
5. Robust guarantees are stated as conditional on the documented set.
6. Participant language is plain; technical detail is one tap away, never forced.

## 6. Accessibility and inclusion

* WCAG 2.2 AA across the product; keyboard paths for all journeys, including 3D ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §12).
* Low bandwidth: the participant view must not load the 3D engine; images are compressed; the field-bundle download is lazy.
* Colour-vision deficiency: cividis for sequential drawdown; the diverging map is validated with a CVD simulator (UX-T07).
* Literacy: icons are always paired with text; short sentences; voice or SMS channels are an open question (Q-U10).

## 7. Open questions for discovery (summary)

Q-U01…Q-U10 in [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md) §4: who convenes the group; real interference evidence; existing use of borehole logs and tests; who pays for tests; who approves data sharing; what makes a weekly plan worth repeating; who has a budget; what causes rejection of a recommendation; numeral and script conventions; non-smartphone channels.

## Related documents

[PRD.md](PRD.md) · [FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md](FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md) · [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) · [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) · [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) · [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md)
