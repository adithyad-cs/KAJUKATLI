# CLAUDE.md — Rules for AI-assisted sessions on KUAN

These rules bind every Claude Code session in this repository. The documentation in [`docs/`](docs/INDEX.md) is the source of truth. If this file and a later explicit instruction from the team leader disagree, follow the team leader and update this file (with approval).

## 1. Project identity

* **KUAN — Integrated Aquifer Intelligence & Robust Groundwater Allocation.** Tagline: *From subsurface uncertainty to explainable groundwater decisions.*
* An independent student project by team **KAJU KATLI** (team leader **ADITHYA D**) for **IDEATION 2026**, Agri Tech track (Anveshan Club, BIET Davangere; 1–2 December 2026).
* **Not** a Heloavy or HIVE Hub project or product (explicit exclusion; provenance register R1). **StrataBound** is only a source of selected internal methods (borehole-informed spatial uncertainty, value of information).
* Never invent team members, partners, sponsors, endorsements, users or pilots.

## 2. Current phase and what you may do

* **Phase (2026-12-01): M1 complete locally; M2 items (P-POLY, borehole/CRS foundation) and a Phase 3 EVSI preview delivered locally**, committed on local branches only; nothing pushed or deployed. The team leader's reviews G-M0 and G-M1 are pending. AP-1 is given per scope by the team leader; AP-2 has been given action by action for local commits, branches, merges and tags only (no push yet); AP-3…AP-5 have not been given. Status and evidence: [`docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md`](docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §9 and §10.
* **Implementation is not authorised** unless the team leader's message in the current conversation authorises a specific scope (approval gate AP-1). Check [`docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md`](docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §3.4 and §5.
* Without that authorisation you may:
  * read files and do research;
  * edit documentation locally;
  * run isolated experiments **outside** the repository.

  You may **not**:
  * write application code;
  * install dependencies into the repository;
  * create migrations;
  * deploy;
  * create paid services.
* When implementation is authorised, follow [`docs/IMPLEMENTATION_ROADMAP.md`](docs/IMPLEMENTATION_ROADMAP.md): protect the minimum demonstrable core first (§3.5).

## 3. Non-negotiable safety rules

1. **The repository is public.** Never commit, upload or paste into the repository:
   * the team's reference dossiers (D1, D2) or the submission deck (P1). D2 is marked confidential;
   * any uploaded source file;
   * secrets, `.env` files, tokens or credentials;
   * personal data, or real farm or well locations.
2. **GitHub operations need explicit approval each time**: commit, push, branch creation, merge, pull request, visibility change (AP-2). An approval in one context does not extend to the next.
3. **Deployments and Render resources need explicit approval**: creating a workspace or a paid service, connecting the repository, the first public deploy (AP-3…AP-5). **Render is the only deployed runtime platform** (ADR-002).
4. **No third-party runtime calls**: no external CDNs, analytics, trackers, hosted fonts or map tiles (ADR-016, NFR-OPS-001).
5. Confidential sources (Q-G02, audited 2026-12-01): public documents carry no D2 page citations, quotations or ownership framing. D2, Heloavy and HIVE Hub may be named only as exclusion or boundary notes in the provenance and governance registers and in this file. Any new passage derived from D2 needs the team leader's review before it is committed.
6. Secrets live only in Render environment variables. [`.env.example`](.env.example) holds placeholders only.

## 4. Scientific integrity rules

1. **Never fabricate** data, results, benchmark numbers, citations, versions or prices. Anything not executed is "untested" or "planned". Record access status for every external source ([`docs/EVIDENCE_AND_SOURCE_REGISTER.md`](docs/EVIDENCE_AND_SOURCE_REGISTER.md) §1).
2. **Every value carries a unit and a data class** (`measured`, `interpreted`, `modelled`, `simulated`, `conceptual`, `cited_prior`, `hypothetical`, `derived`, `software_test`; ADR-027). Software-test, hypothetical and cited-prior data are labelled on every screen, export and 3D view. The legacy term `synthetic` is accepted on input only and never shown.
3. **Robust guarantees are conditional** on the declared uncertainty set, the response approximation and valid thresholds. Never say a plan "protects wells" or "guarantees sustainability". No probability or confidence labels without an established probability model.
4. **Proximity is not connectivity.** Never infer fracture connections from distance, maps or imagery.
5. **Protected-water constraints are hard.** Infeasible stays infeasible. Diagnostics are labelled diagnostics and never become plans.
6. **Label evaluation sets**: in-sample, hold-out or stress. The robust plan's 0/18 in [CALC-01] is in-sample.
7. **3D shows model outputs only.** Every layer needs `data_class` and `source_artifact`. Conceptual art is captioned. The workspace has no decorative particles or "flow" animations.
8. Never claim "digital twin", "calibrated model", "MODFLOW-integrated" (before M4), "water saved", "yield increased" or "first robust groundwater optimizer".
9. Golden values ([CALC-01], [CALC-02]) must be **reproduced by the engine in tests** (T-MATH-11, T-VOI-03), never hard-coded into the UI.
10. Only describe as implemented what is integrated and tested. Update the status document the same day.

## 5. Canonical conventions (details in ADR-018 and `docs/MATHEMATICAL_OPTIMIZATION_MODEL.md` §2)

**Quantities and symbols**:

| Symbol | Meaning | Unit |
|---|---|---|
| $q_{i,t}$ | Pumping | m³/week |
| $u_{i,t}$ | Unmet usable demand (not `s`) | m³/week |
| $d_{i,t}$ | Demand | m³/week |
| $\eta_i$ | Delivery factor | – |
| $Q^{\max}$ | Capacity = pump rate (m³/h) × allowed hours (h/week); derived, never typed | m³/week |
| $s^0_j$, $s^{\max}_j$ | Baseline drawdown and protected limit | m |
| $\alpha_{j,i}$ | Response coefficient | m per (m³/week); field unit `m_per_m3_per_week` |
| $h_{j,i}(n)$ | Kernel, with $h(0) = \alpha$ | m per (m³/week) |

**Field suffixes**: `_m`, `_mbgl`, `_masl`, `_m3`, `_m3_per_week`, `_m3_per_h`, `_m2_per_day`, `_h_per_week`, `_pct`, `_inr`.

**Time**: ISO 8601 in UTC, displayed in Asia/Kolkata.

**CRS**: store the original coordinates + EPSG, compute in EPSG:32643, and use `KUAN-LOCAL-SYNTH` for software-test clusters.

**Status values**:
* Solver status: `optimal`, `feasible`, `infeasible`, `unbounded`, `time_limit`, `numerical_issue`, `error`; run outcome `not_assessable`.
* Calibration status: `measured`, `calibrated`, `inferred`, `expert_assumed`, `cited_prior`, `software_test`.

**Default robust formulation**: P-SCN (finite documented scenarios).

## 6. Architecture and stack

* Modular monolith plus background worker (ADR-001). Repository layout in [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md) §8: `apps/web`, `services/api`, `services/worker`, `engine/kuan_engine` (pure; no web or database imports), `shared/contracts`, `data/synthetic`, `tests`, `infra/render`, `scripts`.
* Render services: `kuan-web` (static), `kuan-api` (web, Python), `kuan-worker` (Docker; MODFLOW 6.8.2 in later phases), `kuan-db` (Postgres 18 + PostGIS), `kuan-objects` (Versity S3 Gateway; full configuration only). Region: Singapore.
* Solver: HiGHS via SciPy (primary) and highspy (cross-check). Pyomo is optional (ADR-011).
* 3D: R3F/three.js r187 for the landing hero; VTK.js 38.1.0 for the workspace; **one WebGL context at a time**; fields as KFB/1 bundles (ADR-004, ADR-005).
* Motion library, not GSAP (licence). Observable Plot, not Plotly. Zustand + TanStack Query. React Router 8 SPA on a static site.
* Pins (Python 3.13, Node 22, TypeScript 6.0.3, …) are in [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md) §9. **Re-verify them against the registries before first use** (VER-01). Do not upgrade TypeScript to 7.x until typescript-eslint supports it.

## 7. Design rules

* Use the "Mineral & Water" tokens only ([`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md) §2): one interactive accent (aquifer teal); amber and red reserved for warnings and violations.
* Fonts are self-hosted: Instrument Serif (display only), Instrument Sans (UI), IBM Plex Mono (data, tabular numerals).
* Follow the anti-vibe-code rules ([`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md) §11):
  * no glow gradients, glass cards or generic three-card grids;
  * no fake metrics or placeholder text in shipped screens;
  * no control without a working handler.
* Meet WCAG 2.2 AA, with full keyboard paths (including 3D) and reduced motion respected.

## 8. Working agreements

* Docs and code change together. Record significant decisions as ADRs. IDs (FR, NFR, ADR, RSK, A, Q, …) are never reused.
* A task is done only when its verification passes and [`docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md`](docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) is updated honestly.
* If something is uncertain, ask the team leader, or record it as an assumption or open question in [`docs/ASSUMPTIONS_AND_OPEN_QUESTIONS.md`](docs/ASSUMPTIONS_AND_OPEN_QUESTIONS.md). Do not guess.
* Do not include AI model identifiers in commits, code comments or documents.

## 9. Commands

Verified on 2026-12-01 (repository root). Add a command here only after it has run successfully. Do not invent commands.

| Purpose | Command |
|---|---|
| Run API (:8000) and web (:5173) | `scripts/dev.sh` (SQLite in `.kuan-local/` unless `DATABASE_URL` is exported) |
| Python lint and format | `uv run ruff check engine services scripts` · `uv run ruff format --check engine services scripts` |
| Python types | `uv run mypy engine/kuan_engine services/api/kuan_api` |
| Python tests | `uv run pytest` (set `KUAN_TEST_DATABASE_URL` to a disposable PostgreSQL database to add the PostgreSQL cases; its `public` schema is dropped) |
| Web checks | `npm run lint -w apps/web` · `npm run typecheck -w apps/web` · `npm run test -w apps/web` · `npm run build -w apps/web` |
| End-to-end (stack running) | `cd apps/web && PW_CHROMIUM_PATH=<chromium binary> npx playwright test --trace off` |
| Smoke suite S1–S10 (stack running) | `scripts/smoke.sh` |
| Landing hero data (engine export) | `uv run python scripts/export_hero_scene.py` (`--check` verifies the committed JSON) |
| Offline snapshot | `scripts/snapshot.sh`, then `npm run preview -w apps/web -- --mode snapshot --outDir dist-snapshot` |

## 10. Where to look

[`docs/INDEX.md`](docs/INDEX.md) (all documents and reading paths) · [`docs/PROJECT_CHARTER.md`](docs/PROJECT_CHARTER.md) · [`docs/FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md`](docs/FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md) · [`docs/IMPLEMENTATION_ROADMAP.md`](docs/IMPLEMENTATION_ROADMAP.md) · [`docs/VALIDATION_AND_TEST_STRATEGY.md`](docs/VALIDATION_AND_TEST_STRATEGY.md) · [`docs/RENDER_DEPLOYMENT_RUNBOOK.md`](docs/RENDER_DEPLOYMENT_RUNBOOK.md)
