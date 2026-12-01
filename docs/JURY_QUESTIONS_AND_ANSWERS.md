# 29 — Jury Questions and Answers

| Field | Value |
|---|---|
| Document | `docs/JURY_QUESTIONS_AND_ANSWERS.md` (29 of 34) |
| Status | Draft v0.1. Answers describe the **specified** system. At presentation time, answers about implementation must match [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §2 |
| Last updated | 2026-11-29 |
| Owner (role) | Research/presentation lead; science answers reviewed by the team leader |
| Related | [HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) · [D1 p.17–18] (12 original questions, updated here) · (mentor questions) |

**Answering rules**:
* Short first sentence, then evidence.
* Say "we don't know yet" when that is true.
* Never claim field results, guarantees or novelty that the sources do not support.
* Numbers come from [CALC-01] / [CALC-02] and are synthetic.

## A. Innovation and originality

**JQ-01 — Is robust groundwater optimization itself new?**
No. Robust and stochastic pumping optimization has prior art, for example Kalwij & Peralta (2006), Sreekanth, Moore & Wolf (2016) and Ranjbar et al. (2025) [D1 p.14–15]. Our contribution is the local, explainable, cluster-level workflow. It links subsurface evidence → uncertainty → well-to-well response scenarios → robust weekly allocation → which measurement to take next, with a stakeholder-facing interface. We do not claim to be first [D1 p.15].

**JQ-02 — What exactly is uncertain?**
Mainly the response coefficient α_{j,i}: how many metres of drawdown pumping at well i adds at protected receptor j per m³/week over the planning period. Bounds or scenarios must come from pumping tests, observations or clearly labelled assumptions. Recharge, demand and pump-rate uncertainty are acknowledged but not yet robustified [D1 p.17].

**JQ-03 — Why robust optimization and not machine learning?**
The core task is a constrained allocation decision under parameter uncertainty, not prediction. Robust optimization represents the decisions and constraints directly and gives a conditional worst-case feasibility statement for the declared set. ML could later help estimate parameters; it is not needed for the MVP [D1 p.17].

**JQ-04 — Tools like Leapfrog or MODFLOW already do 3D geology and groundwater modelling. Why KUAN?**
Those are modelling and visualisation platforms [S13]. KUAN is a decision workflow: it turns uncertain response into explainable weekly plans and investigation priorities. MODFLOW 6 is an optional engine *inside* KUAN for later phases (ADR-013). We deliberately did not "add a generic 3D viewer": our 3D shows decision outputs with provenance.

**JQ-05 — What is StrataBound and why combine it?**
StrataBound is the source of selected internal methods: borehole-informed spatial uncertainty and value of information. KUAN is the product. The bridge between them is a calibrated hydraulic response ensemble, not a 3D picture.

**JQ-06 — What does "value of information" add?**
It ranks candidate measurements by how much they are expected to improve the *decision*, not just reduce uncertainty. In our synthetic worked example, a pumping test at W2 observed at R2 has an expected value of 74.25 m³-equivalent per week, while a test at W1 observed at R1 has zero decision value because it cannot change the plan [CALC-02]. *(State this as implemented only if the VOI preview shipped; otherwise "specified, with a worked example".)*

## B. Technical complexity and execution

**JQ-07 — How does the robust constraint work?**
For each protected receptor, the worst modelled drawdown over all coefficient vectors in the uncertainty set must stay below the limit. For a polyhedral set, LP duality turns this into linear constraints [D1 p.8]. For a finite documented ensemble, we write one constraint per scenario (P-SCN). Box and budgeted sets are also available ([MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §5).

**JQ-08 — Why a finite scenario set by default?**
Where evidence comes as distinct hypotheses (parameter ranges, a possible fracture connection), a documented ensemble is more defensible and easier to explain than one polytope. The dossier's mentor questions raise exactly this choice. Polyhedral sets remain available (ADR-012).

**JQ-09 — Your robust plan has zero violations. Isn't that true by construction?** *(RSK-16)*
Yes. On the 18 scenarios it was optimised over, 0/18 is in-sample and guaranteed by the constraints. The informative facts are different:
1. The deterministic plan, which looks feasible under the nominal response, violates a protected limit in 9 of those 18 plausible scenarios.
2. Robustness costs 26.41% of usable supply here.
3. On hold-out or stress scenarios outside the set, violations can occur, and KUAN reports them [D1 p.13], FR-P1-046.

**JQ-10 — What happens if no feasible plan exists?**
KUAN reports `infeasible`, names the conflicting constraints and offers a labelled diagnostic. It never relaxes domestic-water protection to produce a schedule [D1 p.17].

**JQ-11 — Is the 3D real, or decoration?**
It is model-driven. The engine generates drawdown fields from the same response operator the optimizer uses. A test enforces that the field sampled at each receptor equals the optimizer's drawdown within 10⁻⁶ m (T-RESP-04). Every layer carries its data class and provenance. Phase 1 surfaces are labelled depth-averaged and analytical; the hero animation on the landing page is captioned as conceptual.

**JQ-12 — Why VTK.js and three.js together?**
VTK.js provides scientific primitives natively: volumes, slices, isosurfaces, clipping, picking and lookup tables. React Three Fiber gives art-directed control for the cinematic landing. We load one engine per route and keep only one WebGL context at a time. Our isolated benchmarks (CPU software rendering, so relative numbers only) showed comparable volume cost and a clean context switch ([BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §2). Real-GPU tests are pending (B-3D-01).

**JQ-13 — What is actually working today?**
Answer strictly from the status document at presentation time. As of 2026-11-29, **only documentation, isolated benchmarks and worked examples exist; no application code has been written.** Never describe a specified module as implemented [D1 p.18].

**JQ-14 — How will you validate KUAN?**
In layers:
1. Mathematical tests: analytic cases, duality, golden worked example.
2. Fair comparisons: deterministic versus robust on identical inputs, with hold-out and stress scenarios.
3. In the field: compare modelled responses with measured pumping-test and monitoring data, reviewed by a hydrogeologist [D1 p.17].

**JQ-15 — Does the model include recharge and previous weeks' pumping?**
Not in Phase 1. It is a weekly approximation. Phase 3 adds pulse-response kernels for delayed drawdown and recovery, and a rolling horizon [D1 p.17]. Recharge enters as scenarios, never as predictions (A-H09).

**JQ-16 — Is linear superposition valid in fractured rock?**
Only within a tested operating range (assumption A-H01). With a numerical model we check full-plan runs against summed unit responses and warn above a 10% error (A-H07). One known nonlinearity is the dewatering of productive fissures at low water levels. Our hydrogeology notes flag it for expert review [D1 p.14].

**JQ-17 — Where do your T and S values come from?**
They are software-test values chosen to make the trade-off visible: T ∈ {15, 30, 60} m²/day, S ∈ {0.002, 0.005, 0.01}, plus one expert-assumed connection hypothesis. They are **not** regional estimates for Davanagere. Real values come from pumping-test interpretation and advisor review (gate G-SCI-2).

**JQ-18 — How does it scale?**
The Phase 1 LPs are small: milliseconds to seconds. Our target is p95 ≤ 2 s on a 1-CPU instance for up to 50 wells, 30 receptors and 500 scenarios; this is not yet measured (B-OPT-01). Heavy work (spatial ensembles, MODFLOW runs) runs as background jobs on a worker.

**JQ-19 — Why Render, and what does it cost?**
Render-only hosting is a project constraint. The demonstration configuration costs about **$14.50/month at list prices (prorated per second)**: a static site, a 0.5-CPU API and a small Postgres. The full product configuration costs about **$106.50/month**. We do not use free instances for the live demo because they sleep after 15 minutes of inactivity. Prices were verified on 2026-11-29 ([RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §8).

## C. Practical feasibility and impact

**JQ-20 — How do you know two wells are connected?**
We don't infer it from distance. It needs controlled pumping tests, observation-well responses, recovery measurements and hydrogeological interpretation. Without evidence, the coefficient is flagged as weakly known, and KUAN either uses justified conservative bounds or blocks a field recommendation [D1 p.4, p.17].

**JQ-21 — What does the 85.65% Davanagere figure mean?**
It is the stage of groundwater extraction for the Davanagere assessment unit in the CGWB 2025 compilation (Semi-Critical; 90.23% and Critical in 2024). It is a regional resource indicator, not a measurement of any well or of well interaction [D1 p.3, p.17] [S1].

**JQ-22 — Does the robust plan guarantee sustainability?**
No. It guarantees feasibility only with respect to the modelled constraints, the declared uncertainty set and the response approximation. If reality lies outside the set, outcomes can differ [D1 p.17].

**JQ-23 — Who enforces the schedule?**
Nobody. KUAN is voluntary decision support for participating farmers and facilitators: "the software proposes; people decide". Formal allocation authority would need a separate legal and institutional basis [D1 p.6, p.17].

**JQ-24 — Why not just cut everyone's pumping by a fixed percentage?**
A uniform cut ignores differences in pump capacity, crop demand and modelled interactions. KUAN makes those differences explicit and shows which constraints drive the limits [D1 p.18].

**JQ-25 — Will farmers actually use this?**
We have not tested that yet. The design assumes an expert-assisted workflow: a facilitator or hydrogeologist sets up the cluster, and farmers see a plain-language "my well this week" view. Kannada localisation and usability tests are planned before any pilot. Discovery interviews come first ([PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md) §7).

**JQ-26 — What data do you need for a real pilot, and who pays for the tests?**
Well and pump records, crop-stage demand, water levels, receptor thresholds with their source, and at least one controlled pumping and recovery test. Who pays for tests is an open discovery question (Q-U04). VOI exists precisely to spend scarce testing money where it changes decisions.

**JQ-27 — How do you protect farmers' data?**
Through consent per scope, personal data stored separately from technical data, aliases, location generalisation without consent, role-based access and an audit trail. Real data enters only after consent forms, a data agreement and legal advice on the DPDP Act 2023 (gates G-GOV-2; Q-G01) ([SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md)).

**JQ-28 — Isn't the robust plan unfair? It shuts one well completely.**
Yes. In the worked example, the plain robust plan curtails W2 entirely because W2 has the largest interference coefficients. KUAN always reports normalized shortage and offers a fairness frontier: capping shortage at 90% costs about 5.5 points of fulfilment, and strict equality costs about 40 points [CALC-01]. Which rule to use is the group's decision.

**JQ-29 — What is the business model?**
It is outside the scope of this competition entry. We have adoption hypotheses only (farmer groups, FPOs, watershed programmes) and a list of discovery questions, for example who has a budget and what would make a weekly plan worth repeating. We make no revenue claims.

**JQ-30 — Is the cluster in your demo a real place?**
No. It is a synthetic cluster in a local coordinate frame, labelled SYNTHETIC on every screen and export. Real farm locations are never used in demos.

## D. Presentation, process and integrity

**JQ-31 — Was this built before the event? Did you use AI?**
Answer factually. The research, architecture and documentation were prepared before the event with AI assistance (Claude Code), and the deck declares AI tools as the template requires. State exactly which software parts were pre-built and which were built at the event, according to the competition conditions (Q-C01).

**JQ-32 — What if the internet fails during the demo?**
We have a local deployment and an offline snapshot of real engine runs, both rehearsed with Wi-Fi off. The snapshot banner shows when and by which run it was computed ([HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) §6).

**JQ-33 — Is 26% "price of robustness" acceptable?**
That depends on the group's tolerance for risk to protected water. It is not a universal number: it depends on the uncertainty set, the limits and the demand. KUAN shows the trade-off so the group can choose a set they can justify.

**JQ-34 — Is your demo cluster one hydrogeological unit? (mentor question)**
For the synthetic case, it is by construction. For a real site, this is the first question for the hydrogeologist (G-SCI-1). KUAN's conceptual model supports units and domains and will refuse a single spatial model across distinct domains.

## Related documents

[HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) · [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) · [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) · [RISK_REGISTER.md](RISK_REGISTER.md) · [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md)
