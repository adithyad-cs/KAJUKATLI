# 25 — Implementation Roadmap

| Field | Value |
|---|---|
| Document | `docs/IMPLEMENTATION_ROADMAP.md` (25 of 34) |
| Status | Draft v0.2. M1 implemented locally; parts of M2, M3 and M5 delivered locally ahead of plan (§2). Every implementation step needs the team leader's explicit authorisation |
| Last updated | 2026-12-01 |
| Owner (role) | Product/coordination lead |
| Related | [PRD.md](PRD.md) §10 · [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) · [TEAM_WORKSTREAMS.md](TEAM_WORKSTREAMS.md) |

## 1. Planning principles

1. **Documentation first**: M0 fixes the decisions; implementation starts only after authorisation.
2. **Vertical slices**: each slice runs end to end (data → engine → API → UI → 3D → deploy) before features are widened.
3. **Exit on verification, not on the calendar**: a milestone closes when its tests, benchmarks and reviews pass.
4. **Software milestones never imply field readiness.** Scientific and governance gates are separate (§4, M6) [D1 p.12].
5. **Approval gates**: commits, pushes, Render resources, paid services and deployments each need explicit approval from the team leader ([RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §0).

## 2. Milestone overview

| ID | Name | Scope | Exit criteria (summary) | Status |
|---|---|---|---|---|
| **M0** | Documentation | 35 docs, `CLAUDE.md`, `README.md`, `.env.example`; isolated benchmarks; quality audit | Cross-document audit passes; team-leader review | **Complete pending review** |
| **M1** | Competition Vertical Slice (CVS) | All **P0** requirements (§3) | [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) §12 release exit; smoke suite; offline fallback rehearsed | **Local slice implemented and tested (2026-11-30); acceptance fixes committed locally (`ffe9441`, 2026-12-01)**; Render deployment not authorised; see [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §9–§10 |
| M2 | Phase 1 complete | Remaining Phase 1 **P1** items (FR-P1, FR-3D-010/011/018/020, FR-LP-009/012, FR-SEC P1) | J2 and J5 green; security controls of [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §3–§8 tested | **In progress (local)**: P-POLY (FR-P1-029) delivered (`a73b754`), plus items delivered early in M1; the rest open (status §3.1) |
| M3 | Phase 2: evidence, spatial uncertainty, analytical calibration | E14–E16; E17 T1 (FR-P2-015/016/018/019); E18 3D layers FR-3D-021…027 | J3 green on the synthetic-truth dataset; B-SP-01/02 done; G-SCI-1 review requested | **Started (local)**: boreholes and intervals, CRS and datum rules, sample-density gate (`a73b754`, `8cba17a`); spatial models and calibration not started |
| M4 | Phase 2: MODFLOW bridge | FR-P2-017 (T2), FR-3D-028; worker image with MODFLOW 6.8.2 | B-MF-01/02 measured; T-RESP-05 green; worker plan chosen | Planned |
| M5 | Phase 3: temporal planning and VOI | E19–E22; FR-P3-001…018; FR-3D-029 | J4 green; T-VOI-01…03 green; method review of VOI by the advisor | **Preview (local)**: EVSI with T-VOI-01…03 and B-VOI-01 (`8cba17a`); P-MP, HPS, approvals, J4 and the advisor's method review open |
| M6 | Pilot-readiness gate (outside software) | Governance, consent, expert review, localisation, legal advice | Gates G-GOV-1/2, G-SCI-1…3, G-SEC-1/2, G-OPS-1 passed before G-PIL-1 | Not started |

**Indicative durations after the competition** (estimates; they depend on team capacity and advisor availability): M2 2–3 weeks; M3 about 4 weeks; M4 2–4 weeks; M5 about 4 weeks. Together these follow the order of the earlier 12-week sequence (problem lock → core → API and dashboard → stress testing → bridge prototype → response calibration → VOI proof and pilot discovery).

## 3. M1 — Competition Vertical Slice

### 3.1 P0 scope

| Area | Requirements | Notes |
|---|---|---|
| Demo data | FR-P1-001, 003, 004, 005, 007, 009, 012 | Synthetic five-well cluster with [CALC-01] inputs; local CRS `KUAN-LOCAL-SYNTH` |
| Validation and provenance | FR-P1-013…017 | Rule engine with the rules the demo needs; data classes; snapshot hash |
| Response and sets | FR-P1-019…022 | T0 Theis generator; 18-scenario set; box set |
| Optimization | FR-P1-026…028, 031, 032 | P-DET, P-SCN, P-BOX on SciPy-HiGHS; status taxonomy; independent re-check |
| Fairness and explanations | FR-P1-034, 035, 040, 041, 043 | Normalized shortage, frontier, price of robustness, infeasible state, explanations |
| Evaluation and runs | FR-P1-045…047, 049, 051 (HTML/PDF) | In-sample labelling; manifests; report export |
| Aquifer 3D | FR-3D-001…009, 012…017, 019 | Phase 1 analytical surfaces with provenance and fallbacks |
| Landing | FR-LP-001…008, 010, 011 | Cinematic conceptual hero, working ENTER KUAN, fallbacks |
| Access | FR-SEC-001 (admin), 003, 004, 005, 006 | Public read-only demo plus admin; ADR-014 option per SPIKE-01 |
| Operations | NFR-OPS-001…008 | Render demo configuration (if approved) or local + snapshot |
| Quality | NFR-SCI-001…010; NFR-A11Y-001…004; NFR-UX-001…005 | Applied to the P0 surface |

### 3.2 P0-stretch (only if every P0 item is green by the stretch cut-off)

| Item | Requirements | Fallback if cut |
|---|---|---|
| VOI preview on the demo ensemble (two candidate tests; [CALC-02]) | AC-08; subset of FR-P3-005…011 | The deck presents VOI as "specified, not yet implemented" |
| Budgeted robust plan with Γ sensitivity | FR-P1-024, 030; AC-07 | Mentioned verbally as specified |
| Drawdown contours and clip plane | FR-3D-010, 011 | Omitted |
| Shadow prices panel | FR-P1-039 | Values explained from the specification only, clearly labelled |

### 3.3 Explicitly deferred from M1

CSV import (FR-P1-018) · participant accounts and consent flows (FR-SEC-007/008; the demo has no PII) · P-POLY (FR-P1-029) · Kannada localisation (NFR-I18N-002) · all Phase 2 and Phase 3 features except the VOI stretch item.

### 3.4 Critical path

```mermaid
flowchart LR
  A[Authorisation] --> B[Scaffold monorepo + CI]
  B --> C[kuan_engine: units, T0 generator, P-DET/P-SCN/P-BOX, evaluator]
  C --> D[Golden test T-MATH-11 green]
  D --> E[API v1 subset + demo seeding + manifests]
  B --> F[Web shell, tokens, landing + ENTER KUAN]
  E --> G[Scenario Builder, Optimization, Compare screens]
  C --> H[Field generator KFB/1 + T-RESP-04]
  H --> I[Aquifer 3D workspace P0 layers]
  F --> I
  G --> J[J1 end to end]
  I --> J
  J --> K{Render approved?}
  K -- yes --> L[Staging deploy + SPIKE-01 + smoke]
  K -- no --> M[Local stack + snapshot build]
  L --> N[Production deploy + snapshot + rehearsal]
  M --> N
```

The longest chain is engine → golden test → API → screens → J1. The 3D field generator depends only on the engine, so it can run in parallel with the API.

### 3.5 Time plan

Today is 2026-11-29. The event is on 1–2 December 2026, 24 hours offline [USR]. Pre-built projects are reported as allowed, but **the precise conditions are unverified** (Q-C01). Two windows are therefore planned:

| Window | Content | Condition |
|---|---|---|
| **A: before the event** (from authorisation to event start) | Engine, golden tests, API subset, web shell, landing, 3D P0 layers, local stack, snapshot build; staging deploy if approved | Only within what the competition conditions allow; work is declared as pre-built in the deck if required |
| **B: the 24-hour event** | Integration, hardening, demo rehearsal, stretch items. Mirrors D1's sprint windows [D1 p.12]: 0–4 h scenario and data; 4–10 h optimization; 10–18 h dashboard and API; 18–24 h validation and rehearsal | If Window A was not possible, Window B carries the P0 scope alone and stretch items are cut at once |

**Cut-off rules**:
* Stretch work stops at T−18 h before the presentation slot if any P0 item is red.
* Deploy freeze at T−12 h ([RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §3).
* Snapshot build and two-laptop copy at T−24 h, repeated after the last deploy ([RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §10).

**Feasibility caveat**: the P0 scope is ambitious for the available time. The schedule risk is RSK-01 in [RISK_REGISTER.md](RISK_REGISTER.md). Its mitigation is the minimum demonstrable core below, which must be protected before anything else:

> **Minimum demonstrable core**: landing + ENTER KUAN → Overview → deterministic versus scenario-robust comparison computed by the engine (9 versus 0 violations, in-sample, on the 18-scenario set) → Aquifer 3D drawdown surfaces for both plans with provenance → snapshot fallback.

### 3.6 M1 exit criteria

1. All S1 and S2 defects closed ([VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) §12).
2. T-MATH-11 golden test green; T-VOI-03 green if the VOI stretch item ships.
3. J1 green on staging and production, or on the local stack and the snapshot build if a Render deployment is not approved.
4. Smoke suite S1–S10 green on the target used for the demo.
5. Offline fallback rehearsed with Wi-Fi disabled.
6. Deck claims match what is implemented ([HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) §5).

## 4. Milestones M2–M6

| Milestone | Key deliverables | Entry | Exit and gates |
|---|---|---|---|
| M2 Phase 1 complete | CSV import; participant accounts, consent and participant view; P-POLY; P-BUD; F2/F3; κ and Γ sweeps; shadow prices; elastic diagnostic; re-run; reports in all formats; contours, clip, quality profiles, exports; landing below-hero sections | M1 closed | All Phase 1 FR verified; J2 and J5 green; B-OPT-01/02, B-3D-01…07 and B-LP-01 measured on reference hardware |
| M3 Phase 2 evidence and spatial | Evidence manager; boreholes and intervals; interpretation rules; hydrogeology workspace; sufficiency gates; variograms; kriging; conditional realizations; expert-scenario route; T1 calibration with hold-out; response sets from realizations; Phase 2 3D layers | M2; synthetic-truth dataset ([SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md) §9) | J3 green; B-SP-01/02; G-SCI-1 review requested with the checklist ([HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) §10) |
| M4 MODFLOW bridge | Worker image with MODFLOW 6.8.2 + FloPy 3.12; unit-pulse runs; kernels; superposition checks; layered fields | M3 | B-MF-01/02; T-RESP-05; worker sizing decision (possibly `2c-4g`) recorded as an ADR |
| M5 Phase 3 | P-MP kernels; delayed drawdown and recovery; rolling horizon; VOI candidates, EVSI, HPS, explanations, approvals; fairness policies; decision records; time slider | M3 (M4 for MODFLOW kernels) | J4 green; T-VOI-01…03; B-VOI-01; VOI method reviewed by the advisor |
| M6 Pilot readiness | Ownership and contribution agreement; consent forms (English and Kannada); data-use agreement; advisor sign-off; security baseline; upload scanning; stop authority; DPDP Act advice | M2 minimum; M3 for evidence-based pilots | G-GOV-1/2, G-SCI-1…3, G-SEC-1/2, G-OPS-1 → then G-PIL-1 ([PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §3) |

## 5. Mapping to the dossiers' plans

| Dossier plan | Item | KUAN milestone |
|---|---|---|
| D1 roadmap [D1 p.15] | 0 Problem and model lock | M0 |
| | 1 Synthetic MVP | M1 (and M2) |
| | 2 Technical validation (multiple scenarios, independent matrices, hydrogeologist review) | M2 (stress and out-of-set tests), G-SCI-1 |
| | 3 Field data partnership | M6 prerequisites (G-GOV-1/2, G-SCI-1); real data enters M3/M4 workflows |
| | 4 Controlled pilot | G-PIL-1 (after M6) |
| | 5 Scale decision | After the pilot; outside this roadmap |
| Earlier build order | 1 Robust LP | M1–M2 |
| | 2 Evidence + pumping-test calibration | M3 (T1) |
| | 3 Spatial ensemble where justified | M3 |
| | 4 Scenario → robust interface | Contract fields from M1 ([PRD.md](PRD.md) §6); ensembles in M3 |
| | 5 VOI | M5 (M1 stretch preview) |
| | 6 Pilot | M6 → G-PIL-1 |
| Earlier 12-week sequence | Week 1 lock; 2–3 core; 4 API and dashboard; 5–6 stress testing; 7–8 bridge prototype; 9–10 response calibration; 11–12 VOI and pilot discovery | M0; M1; M1; M2; M3; M3–M4; M5 + discovery interviews |
| User directive [USR] | Phase 1 / Phase 2 / Phase 3 | M1–M2 / M3–M4 / M5 |

## 6. Deferred verification tasks

Items that could not be verified in M0 and must be closed at the stated milestone. Results are recorded in [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) or in the decision log.

| ID | Task | Milestone | Owner (role) |
|---|---|---|---|
| SPIKE-01 / B-DEP-01 | Static-site `/api/*` rewrite: POST bodies, `Set-Cookie`, headers, large binaries, timeouts | M1 (staging) | DevOps |
| DEP-T01 | Create the Render workspace, choose plans, add a payment method (approval required) | M1 | Team leader |
| DEP-T02 | Validate `render.yaml` with the Render CLI or the JSON schema | M1 | DevOps |
| DEP-T03 | uv detection with `rootDir` in a uv workspace, and whether `.python-version` is read from the repository root or from `rootDir`; fallback: an exported requirements file and the `PYTHON_VERSION` variable (fully qualified, e.g. 3.13.x) | M1 | DevOps |
| DEP-T04 | Worker Docker image with the MODFLOW 6.8.2 binary: download source, checksum, licence notice | M4 | Hydraulics engineer |
| DEP-T05 | Versity S3 Gateway v1.11.0 flags and credential format | M2 (full configuration) | DevOps |
| DEP-T06 | PostGIS extension availability and version on Render Postgres 18 | M1 | Backend |
| UX-T01 | Re-verify font licences (SIL OFL 1.1 expected) and Fontsource versions | M1 | Frontend |
| UX-T02 | Icon set (Lucide candidate): licence and version | M1 | Frontend |
| UX-T03 | Copy review against the claims-to-avoid list [D1 p.15] | M1 | Research/QA |
| UX-T04 | Kannada localisation workstream: translator and reviewer, technical glossary, participant usability test | M2 start → M6 | UX lead |
| UX-T05 | Usability sessions with facilitators and participants (after consent procedures) | M2 → M6 | UX lead |
| UX-T06 | Hero and motion tuning on reference hardware | M1 | 3D/landing |
| UX-T07 | Colour-vision-deficiency validation of the diverging difference map | M1 | Frontend |
| VER-01 | Re-verify all version pins and licences against the registries at implementation start | M1 kickoff | All leads |
| B-3D-01…07, B-LP-01 | Renderer and landing performance on real hardware | M1 (B-3D-01/04/07, B-LP-01), M2 (rest) | 3D lead |
| B-API-01 | API latency and cold start on Render plans | M1 (if deployed) | DevOps |
| B-OPT-01…03 | Solver scaling, backend agreement, golden regression | M1 (B-OPT-03), M2 | Engine lead |
| B-MF-01/02 | MODFLOW runtime and superposition error | M4 | Hydraulics engineer |
| B-SP-01/02 | Spatial simulation cost and synthetic-truth recovery | M3 | Spatial engineer |
| B-VOI-01 | EVSI convergence | M5 (executed early, 2026-12-01; [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §9) | Engine lead |

## 7. Definition of done (every item)

1. Code, tests and documentation in the same change. Acceptance verification passes in CI or on the stated hardware.
2. No new S1 or S2 defects. Accessibility scan clean on affected routes.
3. Scientific outputs carry data class, units and provenance. Claims reviewed against [PROJECT_CHARTER.md](PROJECT_CHARTER.md) §7.
4. Status in [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) updated honestly. Nothing is reported as implemented before integration and test [D1 p.10].

## 8. Repository workflow (future, after approval)

Short-lived feature branches with pull requests into `main`. CI must be green before merge. No direct pushes to `main`. Merges and pushes happen only with the team leader's approval while the repository is public. Confidential source documents are never committed ([SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §12).

## Related documents

[PRD.md](PRD.md) · [FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md](FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md) · [TEAM_WORKSTREAMS.md](TEAM_WORKSTREAMS.md) · [RISK_REGISTER.md](RISK_REGISTER.md) · [HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) · [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md)
