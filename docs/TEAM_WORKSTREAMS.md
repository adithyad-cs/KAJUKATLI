# 26 — Team Workstreams

| Field | Value |
|---|---|
| Document | `docs/TEAM_WORKSTREAMS.md` (26 of 34) |
| Status | Draft v0.1. Assignments are **to be filled in by the team leader** |
| Last updated | 2026-11-29 |
| Owner (role) | Team leader (ADITHYA D) |
| Related | [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) · [HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) |

## 1. Team facts

* Team **KAJU KATLI**; team leader **ADITHYA D** [P1 s.1], [D1 p.1].
* Team size 3–4 members [USR]. **The other members' names, skills and availability are not recorded in any source.** None are invented here. Assignments use placeholders (Member B, C, D) for the team leader to fill in.

## 2. Workstreams

Merged from the dossiers' workstream tables ([D1 p.15–16]: hydrogeology/data, optimization, backend/integration, UI/UX, research/presentation: adds spatial uncertainty and QA/research) and the user's priority order (3D, premium UI, cinematic landing).

| ID | Workstream | Responsibilities | Key outputs | M1 load |
|---|---|---|---|---|
| WS-1 | Engine and optimization | Units, T0 generator, P-DET/P-SCN/P-BOX, evaluator, fairness, explanations, field generator (KFB/1); later P-POLY, P-BUD, P-MP, VOI | `kuan_engine` with golden tests T-MATH-11, T-RESP-04 | High |
| WS-2 | Hydrogeology, data and scientific QA | Data dictionary, demo dataset, assumptions log, claims review, advisor liaison; later evidence, interpretation and spatial models | Demo bundle; [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md) kept current | Medium |
| WS-3 | Backend, integration and DevOps | API v1 subset, database, manifests, jobs, security, Render Blueprint, smoke tests, snapshot build | Running API; deploy and fallback procedures | High |
| WS-4 | Frontend application and design system | Tokens, components, app shell, Overview, Scenario Builder, Optimization, Compare, Reports; accessibility | Application screens passing AT-UX P0 tests | High |
| WS-5 | 3D and landing | VTK.js workspace (P0 layers), R3F hero, ENTER KUAN transition, fallbacks, performance | Aquifer 3D and landing passing AT-3D and AT-LP P0 tests | High |
| WS-6 | Research, presentation and QA | Deck alignment, demo script, jury preparation, source register, test reports, honest status | Final deck; rehearsed demo; [JURY_QUESTIONS_AND_ANSWERS.md](JURY_QUESTIONS_AND_ANSWERS.md) | Medium |

## 3. Suggested allocation

These are suggestions only. The team leader assigns people according to actual skills.

### 3.1 Four members

| Member | Primary | Secondary | Rationale |
|---|---|---|---|
| A — team leader (ADITHYA D) | WS-6 coordination and presentation | WS-2 scientific QA; J1 acceptance testing | Owns decisions, claims and the narrative |
| B | WS-1 engine | Field generator for WS-5 | Critical path starts in the engine |
| C | WS-3 backend and DevOps | WS-4 screens once the API subset is stable | Integration owner |
| D | WS-5 3D and landing | WS-4 design-system components | Highest-visibility user priorities |

### 3.2 Three members

| Member | Primary | Secondary |
|---|---|---|
| A — team leader (ADITHYA D) | WS-6 + WS-2 | WS-4 screen copy, claims review, J1 testing |
| B | WS-1 engine | WS-3 API (engine-facing endpoints) |
| C | WS-5 3D and landing + WS-4 shell | WS-3 deploy and snapshot build |

With three members, P0-stretch items ([IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) §3.2) are cut first.

## 4. Interfaces between workstreams (contract owners)

| Contract | Owner | Consumers | Freeze point |
|---|---|---|---|
| Canonical notation and units ([MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §2, ADR-018) | WS-1 | All | Frozen in M0 |
| Response-scenario contract ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §10) | WS-1 | WS-3, WS-5 | Before API work starts |
| OpenAPI v1 subset ([API_SPECIFICATION.md](API_SPECIFICATION.md)) | WS-3 | WS-4, WS-5 | After the engine golden test passes |
| KFB/1 field bundle schema ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §6) | WS-5 with WS-1 | WS-3 | Before the field generator is written |
| Design tokens ([DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §2) | WS-4 | WS-5 | Frozen in M0 |
| Demo dataset ([CALC-01] inputs) | WS-2 | WS-1, WS-3 | Frozen in M0 |

A contract change after its freeze point needs agreement from all consumers and a note in the decision log.

## 5. Working rhythm during M1

* A 15-minute sync at the start of each working block: blockers, critical-path status, cut decisions.
* Integration checkpoints:
  1. Engine golden test green.
  2. API returns real runs.
  3. Screens show real runs.
  4. 3D shows real fields.
  5. J1 end to end.
  6. Snapshot built.
* At least three full demo rehearsals, one of them in fallback mode.
* A single integration branch policy applies once commits are approved. Until then, work stays local.

## 6. Event-day roles

| Role | Duty | Four members | Three members |
|---|---|---|---|
| Presenter | Slides and narrative (five minutes) | A | A |
| Demo driver | Runs J1 live | D | C |
| Health monitor and fallback operator | Watches the health endpoint; switches to snapshot mode if needed | C | B |
| Science Q&A | Hydrogeology, uncertainty, limits | A (with B) | A |
| Technical Q&A | Optimization, architecture, 3D | B (with D) | B |

## 7. Continuity (bus factor)

Every critical-path item has a named backup who has run it at least once: the engine golden test, the API start, the demo seed, the snapshot build and the fallback switch. The runbook and the snapshot procedure are rehearsed by someone other than their author.

## 8. AI-assistance declaration

The template checklist observed in the deck asks for "AI tools, libraries and sources declared" [P1 slide 8 XML]. The current deck declares "AI assistance: ChatGPT" [P1 s.7]. The documentation in this repository was drafted with Claude Code (Anthropic), so the declaration should be updated to include it, plus any AI tools used during implementation. Owner: WS-6.

## Related documents

[IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) · [PROJECT_CHARTER.md](PROJECT_CHARTER.md) · [HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) · [RISK_REGISTER.md](RISK_REGISTER.md)
