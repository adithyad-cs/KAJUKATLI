# 00 — Project Charter

| Field | Value |
|---|---|
| Document | `docs/PROJECT_CHARTER.md` (00 of 34) |
| Status | Draft v0.1 for team-leader approval |
| Last updated | 2026-11-29 |
| Owner (role) | Team leader — ADITHYA D (team KAJU KATLI); sponsor and decision owner |
| Implementation status | **Not started.** Documentation phase only; implementation requires explicit authorisation |

## 1. Identity

**KUAN — Integrated Aquifer Intelligence & Robust Groundwater Allocation**
*From subsurface uncertainty to explainable groundwater decisions.*

KUAN is an **independent student hackathon project** by team **KAJU KATLI** (team leader **ADITHYA D**) for **IDEATION 2026**, **Agri Tech** track. It is not a commercial product of, or an assignment from, any company; ownership and source boundaries are recorded in the provenance register ([EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md), R1). **StrataBound** is the source of selected internal methods (borehole-informed uncertainty modelling and value-of-information planning), not a second product or an external owner.

The deck title used for submission, "KUAN — Robust weekly pumping plans for uncertain aquifers" [P1 s.1], and the original dossier title, "Uncertainty-aware groundwater allocation for Karnataka's hard-rock aquifers" [D1 p.1], describe the Phase 1 core. The integrated title above is the product identity for all three phases.

## 2. Problem statement

In Karnataka's weathered and fractured hard-rock aquifers, nearby borewells may or may not share connected water-bearing fractures. Where connections exist, pumping at one well adds drawdown at another, and the strength of that interaction is rarely known precisely [D1 p.2–4], [P1 s.2]. Farmers plan pumping well by well. Plans that look safe under one assumed aquifer response can fail under another plausible response, threatening irrigation and essential domestic-water sources. Regional indicators (for example the CGWB 2025 classification of the Davanagere assessment unit as Semi-Critical at 85.65% stage of extraction) show why planning matters, but they are not well-level evidence [D1 p.3].

## 3. Mission and vision

* **Mission**: give a participating farmer group and its facilitator an explainable, evidence-linked way to coordinate weekly pumping when well-to-well interference is uncertain, and to see which investigation would most improve the next decision.
* **Vision**: a premium scientific decision-support platform that connects subsurface evidence → hydrogeological model → spatial uncertainty → hydraulic response → robust allocation → validation → value of information, with every step visible, auditable and honest about its limits.

## 4. Scope

| Phase | Name | Core capability | Reference |
|---|---|---|---|
| 1 | KUAN Core | Weekly robust groundwater allocation: registry, validation, response coefficients, uncertainty sets, deterministic and robust LP, fairness, sensitivity, infeasibility reporting, comparison, reproducible runs, reports | [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) |
| 2 | StrataBound Integration | Borehole intelligence, hydrogeological conceptual model, spatial uncertainty (variograms, anisotropy, conditional realizations where justified), response mapping, advanced geological 3D | [SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md), [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) |
| 3 | Decision Intelligence | Multi-period response (delayed drawdown, recovery), rolling horizon, VOI and next-investigation ranking, fairness optimization, decision records | [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) |

Cross-cutting first-class requirements (user priority order): (1) advanced scientific 3D groundwater visualization driven by model outputs; (2) premium UI/UX across the application; (3) cinematic animated landing page with a working ENTER KUAN transition.

## 5. Non-goals

Adopted from [D1 p.5]:

* No pump control or automated switching.
* No compulsory quotas, enforcement or legal allocation authority.
* No water-quality testing or potability guarantees.
* No prediction of fracture connectivity from maps, imagery or distance.
* No guarantee of long-term sustainability or borewell survival.
* No seasonal recharge forecasts without a calibrated hydrological model.
* No replacement for hydrogeologist judgement, pumping tests or local institutions.
* No IoT telemetry in the first release.
* No claims of measured water savings or yield gains without a valid comparison.

## 6. Users and stakeholders

| Stakeholder | Interest | Engagement |
|---|---|---|
| Participating farmers / well owners | Fair, understandable plans; privacy | Participant view; consent; feedback [D1 p.5] |
| Farmer group / FPO / water-user group | Compare collective options; agree a voluntary plan | Facilitated sessions |
| Local facilitator | Run consistent, explainable planning cycles | Primary operator |
| Hydrogeologist / technical reviewer | Sound conceptual model and bounds | Review and approval roles |
| NGOs, watershed programmes, public bodies (later) | Repeatable workflow; data priorities | Out of scope for the hackathon; adoption hypotheses only |
| Competition jury (IDEATION 2026) | Innovation, technical execution, feasibility and impact, demo quality | Five-minute presentation + live demo |

Detailed personas: [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md).

## 7. Outcomes and success criteria

**Competition (software layer only, synthetic data)**:

1. Landing → ENTER KUAN → workspace works live, reliably and accessibly.
2. Deterministic versus robust plans computed by the real engine on the synthetic five-well case, reproducing [CALC-01]: 9 versus 0 violations on the 18-scenario ensemble, 26.41% price of robustness, fairness trade-off shown.
3. The 3D workspace renders model-derived drawdown fields consistent with the optimizer (field–coefficient test passing), with provenance labels.
4. Deployed on Render (or offline fallback ready), with smoke tests green.
5. Every claim in the deck is traceable to evidence or labelled as hypothesis.

**Product (post-competition, gated)**: Phase 2 and 3 milestones and the scientific gates in [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) and [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md). Field relevance requires a hydrogeology partner, consented data and controlled pumping tests [D1 p.14].

**Explicitly not success measures**: "water saved", "yield increased" or "wells protected", without valid evidence [D1 p.13].

## 8. Constraints

| Constraint | Source |
|---|---|
| Render-only deployed runtime infrastructure | User directive (ADR-002) |
| Documentation-first; no implementation without authorisation | User directive |
| Public GitHub repository; no confidential material or secrets; GitHub actions need approval | User directive |
| Synthetic data only until consent, expert review and data agreements exist | [D1 p.9] |
| Competition timing: event on 1–2 December 2026; today is 29 November 2026 | [USR] |
| Team of 3–4 members (identities other than the leader not specified; none invented) | [USR] |

## 9. Competition facts and verification status

| Fact | Status |
|---|---|
| IDEATION 2026, organised by Anveshan Club, BIET Davangere | User-provided [USR] |
| Dates 1–2 December 2026; 24-hour offline format | User-provided |
| Team size 3–4; ₹100 per team; advertised prize pool ₹1,00,000 | User-provided |
| Track: Agri Tech | User-provided; also on [P1 s.1] |
| Judging: Innovation & Originality 25%; Technical Complexity & Execution 25%; Practical Feasibility & Impact 25%; Presentation & Live Demo Quality 25% | User-provided |
| Software-only and pre-built projects allowed | User-provided; **precise conditions unverified** |
| Seven-slide presentation structure | User-provided; consistent with [D1 p.2] and [P1] |
| Template checklist observed in the uploaded deck (unlisted slide 8): "Slides 1 to 7 only", "A diagram or picture on slides 3 and 4", "AI tools, libraries and sources declared", file name "Teamleadername_TeamName", "Uploaded on the IDEATION website before the deadline" | **Observed in template material, not independently verified official rules** [P1 slide 8 XML] |
| Other rules (e.g. judging procedure, demo time limits beyond five minutes) | **Unverified — not invented** |

## 10. Governance and decision rights

* The team leader approves scope changes, implementation start, GitHub operations, paid services and deployments.
* Scientific approvals (thresholds, models, recommendations) belong to the hydrogeologist role once one is recruited. Until then, everything remains labelled synthetic or expert-assumed.
* Documentation is the source of truth. `CLAUDE.md` binds future Claude Code sessions to these rules.

## 11. Milestones (summary)

| Milestone | Content | Status |
|---|---|---|
| M0 Documentation | 35 docs + root files; quality audit | **Complete pending the team leader's review** (G-M0) |
| M1 Competition Vertical Slice | Landing + ENTER KUAN; Phase 1 engine (deterministic, scenario-robust, box, fairness); analytical 3D drawdown fields; demo cluster; Render demo configuration; offline fallback | Awaiting authorisation |
| M2–M6 | Phase 1 completion → Phase 2 evidence and spatial → MODFLOW bridge → Phase 3 temporal and VOI → pilot-readiness gate | Planned ([IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md)) |

## 12. Source traceability

Project facts trace to the team's source documents, including the team dossier D1 (19 pp, 27 Nov 2026) and the submission deck P1. What was used or excluded, and how conflicts between sources were resolved, is recorded in [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) §2. Commercial and ownership framing found in source material, and pricing hypotheses, are excluded by the team leader's directive.

## Related documents

[PRD.md](PRD.md) · [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md) · [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) · [RISK_REGISTER.md](RISK_REGISTER.md) · [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) · [INDEX.md](INDEX.md)
