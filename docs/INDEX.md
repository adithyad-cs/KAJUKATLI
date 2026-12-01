# 34 — Documentation Index

| Field | Value |
|---|---|
| Document | `docs/INDEX.md` (34 of 34) |
| Status | Documentation set: 35 documents (00–34) plus root `CLAUDE.md`, `README.md` and `.env.example`. Updated 2026-12-01: Q-G02 confidential-source audit and implementation records for M1, M2 and the Phase 3 preview ([PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §10) |
| Last updated | 2026-12-01 |
| Owner (role) | Research/QA lead |
| Implementation status | **No application code exists yet.** See [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) |

## 1. Documents

### Product

| # | Document | Purpose |
|---|---|---|
| 00 | [PROJECT_CHARTER.md](PROJECT_CHARTER.md) | Identity, problem, scope, non-goals, competition facts, governance |
| 01 | [PRD.md](PRD.md) | Epics E1–E22 across three phases, model interface fields, acceptance criteria, release plan |
| 02 | [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md) | Provisional personas, journeys J1–J9, trust and inclusion rules, Kannada localisation |
| 03 | [FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md](FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md) | FR and NFR IDs with priorities, sources and verification |

### Architecture

| # | Document | Purpose |
|---|---|---|
| 04 | [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) | Logical and physical architecture, data flows, repository structure, pinned stack |
| 05 | [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) | ADR-001…ADR-022 |

### Science and models

| # | Document | Purpose |
|---|---|---|
| 06 | [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) | Hard-rock conceptual model, assumptions A-H, reviewer checklist |
| 07 | [DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) | Entities, fields, units, data classes, validation rules V-*, missing-data policy |
| 08 | [SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md) | StrataBound-derived geostatistics with sufficiency gates and expert-scenario fallback |
| 09 | [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) | Response operator tiers T0–T3/X, MODFLOW 6, kernels, response-scenario contract |
| 10 | [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) | All LP formulations, fairness, sensitivity, metrics, worked example [CALC-01] |
| 11 | [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) | EVSI/EVPI, heuristic score, decision records, worked example [CALC-02] |

### 3D, UI and UX

| # | Document | Purpose |
|---|---|---|
| 12 | [3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) | Renderer comparison and the selected O3 architecture |
| 13 | [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) | Aquifer 3D workspace: layers, fields, KFB/1, interaction, budgets, fallbacks |
| 14 | [UI_UX_REFERENCE_RESEARCH.md](UI_UX_REFERENCE_RESEARCH.md) | 18 references with access status; synthesis; anti-patterns |
| 15 | [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) | "Mineral & Water" tokens, type, components, motion, anti-vibe-code rules |
| 16 | [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) | Cinematic landing, ENTER KUAN transition, fallbacks, acceptance AT-LP |
| 17 | [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) | 13 routes, roles per screen, states, responsive rules, acceptance AT-UX |

### Backend and deployment

| # | Document | Purpose |
|---|---|---|
| 18 | [API_SPECIFICATION.md](API_SPECIFICATION.md) | `/api/v1` endpoints, schemas, manifests, artifact streaming |
| 19 | [DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md) | PostgreSQL/PostGIS schema, job queue, artifacts, migrations |
| 20 | [RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) | Render-only services, networking, SPIKE-01, costs, Blueprint draft |
| 21 | [RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) | Approval gates, setup, deploys, migrations, smoke tests, rollback, backups, event day |
| 22 | [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) | Roles, sessions, privacy, consent, uploads, audit, retention, gates |

### Quality

| # | Document | Purpose |
|---|---|---|
| 23 | [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) | Test IDs (T-MATH, T-RESP, T-EVAL, T-SP, T-VOI), journeys J1–J5, CI, severity |
| 24 | [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) | Executed renderer benchmarks; planned B-* experiments |

### Delivery and governance

| # | Document | Purpose |
|---|---|---|
| 25 | [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) | M0–M6, CVS scope and critical path, dossier plan mapping, verification backlog |
| 26 | [TEAM_WORKSTREAMS.md](TEAM_WORKSTREAMS.md) | Workstreams WS-1…WS-6, allocation templates, event-day roles |
| 27 | [RISK_REGISTER.md](RISK_REGISTER.md) | RSK-01…RSK-37 |
| 28 | [HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) | Template checklist, slide alignment, visuals, claims discipline, fallback, demo script |
| 29 | [JURY_QUESTIONS_AND_ANSWERS.md](JURY_QUESTIONS_AND_ANSWERS.md) | JQ-01…JQ-34 |
| 30 | [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) | Sources and access status, reconciliations R1–R13, licences, internal evidence |
| 31 | [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md) | All A-… and Q-… items |
| 32 | [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) | Authoritative status, gates, approvals, decision log |
| 33 | [GLOSSARY.md](GLOSSARY.md) | Plain-language terms and abbreviations |
| 34 | INDEX.md | This page |

Root files: [`CLAUDE.md`](../CLAUDE.md) (rules for AI-assisted sessions) · [`README.md`](../README.md) · [`.env.example`](../.env.example) (placeholders only).

## 2. Reading paths

| Reader | Start here | Then |
|---|---|---|
| New team member | 00 → 01 → 32 | 04, 05, 25, 26 |
| Engine developer | 10 → 09 → 07 | 11, 08, 23 |
| Frontend / 3D developer | 15 → 17 → 13 | 16, 12, 14, 18 |
| Backend / DevOps | 04 → 18 → 19 | 20, 21, 22 |
| Hydrogeology advisor | 06 → 09 → 08 | 10 §15, 31 §3.2, 22 §11 |
| Presenter | 28 → 29 → 32 | 00 §9, 27 |
| Auditor | 30 → 32 → 05 | 23, 24 |

## 3. ID schemes

| Prefix | Meaning | Defined in |
|---|---|---|
| E1–E22 | Epics | 01 |
| FR-P1/P2/P3/3D/LP/SEC-nnn, NFR-<AREA>-nnn | Requirements | 03 |
| AC-01…08 | PRD acceptance criteria | 01 |
| PER-01…08; J1–J9 | Personas; journeys | 02 (J1–J5 also in 23) |
| ADR-001…022 | Architecture decisions | 05 |
| A-H/O/S/V/T/U/C-nn; Q-C/S/D/G/T/U-nn | Assumptions; open questions | 31 |
| V-*-nn | Validation rules | 07 |
| T-MATH/RESP/EVAL/SP/VOI-nn; S1–S4 (severity) | Tests; defect severity | 23 |
| AT-3D/LP/UX-nn; I-nn | Acceptance tests; 3D interactions | 13, 16, 17 |
| B-…; SPIKE-01 | Benchmarks and spikes | 24, 20 |
| S1–S10 (smoke) | Post-deploy smoke checks | 21 |
| DEP-T, UX-T, VER-01 | Deferred verification tasks | 25 |
| RSK-nn | Risks | 27 |
| JQ-nn | Jury questions | 29 |
| R1–R13; X1–X4 | Source reconciliations; observed discrepancies | 30 |
| G-M/SCI/GOV/SEC/OPS/PIL-n; AP-1…7 | Gates; approval gates | 32 (also 22) |
| WS-1…6 | Workstreams | 26 |
| CALC-01/02 | Worked examples | 10, 11, 30 |

Note: `S1`–`S4` (defect severity), `S1`–`S10` (smoke checks) and `[S1]`–`[S15]` (published references, listed in [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) §4.4) share a letter. Context and brackets disambiguate them: published references always appear in square brackets.

## 4. Source tags

`[D1 p.N]` original dossier · `[P1 s.N]` deck · `[USR]` user directive · `[CALC-xx]` worked examples. Access statuses (ACC, SRO, INA, CIT, NV, EXE) are defined in [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) §1.

## Related documents

[PROJECT_CHARTER.md](PROJECT_CHARTER.md) · [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) · [GLOSSARY.md](GLOSSARY.md)
