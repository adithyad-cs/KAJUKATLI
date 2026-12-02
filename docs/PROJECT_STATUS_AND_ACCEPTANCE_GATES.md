# 32 — Project Status and Acceptance Gates

| Field | Value |
|---|---|
| Document | `docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md` (32 of 34) |
| Status | **Authoritative status record.** Update it whenever anything is implemented, verified, approved or deployed |
| Last updated | 2026-12-01 (post-M1 record: M1 acceptance, Ambient Aquifer v2, M2 P-POLY and borehole foundation, Phase 3 EVSI preview, Q-G02 audit; §10) |
| Owner (role) | Team leader (decisions); research/QA lead (maintenance) |
| Related | [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) · [RISK_REGISTER.md](RISK_REGISTER.md) · [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md) |

## 1. Summary (as of 2026-12-01)

| Item | Status |
|---|---|
| Phase | **M1 complete locally** (with acceptance fixes), the **Ambient Aquifer v2** landing background approved, **M2 items delivered locally** (P-POLY and the Phase 2 borehole/CRS foundation) and a **Phase 3 EVSI preview** with the Evidence workspace. Everything is local: **not pushed, not deployed**. The team leader's reviews G-M0 and G-M1 are still recorded as pending; Q-G02 was audited on 2026-12-01 (§10.3) |
| Application code | Engine (`engine/kuan_engine`), API (`services/api`), web app (`apps/web`), tests, scripts and a CI workflow, **committed on local branches** (§10.1) |
| Repository | `adithyad-cs/KAJUKATLI` (public). Local branches: `savepoint/kuan-approved-landing-2026-11-30` (approved landing baseline), `experiment/kuan-ambient-background`, `feat/m2-polyhedral-and-hydrogeology`; a local `main` is created at the merged state after the documentation commit (§10.1). **Nothing has been pushed** |
| GitHub operations | Local commits, branches, merges and tags only, each with the team leader's approval for that action (§5). No push, pull request or visibility change; the CI workflow has never run on GitHub |
| Deployments | **None.** No Render workspace, service, database or object store; no paid service; nothing provisioned |
| Data | Synthetic only: the five-well demo cluster `clu_demo_synthetic` in `KUAN-LOCAL-SYNTH` coordinates, with five synthetic borehole logs sampled from the conceptual layering. Clusters with an EPSG CRS can be created, but no field data has been loaded. No personal data |
| Confidential sources | D1, D2 and P1 stay outside the repository. Code, UI copy and data contain no D1/D2/P1 citations or wording. Public documents carry no D2 page citations, quotations or ownership framing (Q-G02 audit, [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) §2.4) |

## 2. Implementation status by component

**What may be claimed today**:
> "KUAN runs as an integrated local prototype on a synthetic five-well cluster: the Phase 1 robust allocation core, a polyhedral robust formulation, a borehole-evidence foundation and a value-of-information preview. A tested engine reproduces both documented worked examples ([CALC-01], [CALC-02]), a FastAPI service stores reproducible runs, and a web app with a model-driven 3D workspace and an evidence screen uses the real API. It has not been deployed, reviewed by a hydrogeologist or used with field data."

| Component | Status | Evidence |
|---|---|---|
| Engine: units and validation rules; Theis T0 response scenarios; P-DET, P-SCN, P-BOX, P-BUD, P-FAIR (F2/F3 and frontier); evaluation with set labels; κ and limit sweeps; finite-difference and LP-dual shadow prices; P-ELASTIC diagnostic; explanations | **Implemented and verified (local)** | Engine tests including T-MATH-11 ([CALC-01] golden); §9.2 |
| P-POLY (FR-P1-029): polyhedral uncertainty sets by LP duality, mandatory pre-solve gate (V-POLY-01…04), default ensemble box + pairwise coupling caps, primal worst-case re-check, vertex enumeration, optional λ·Σc·q tie-breaker | **Implemented and verified (local)** | 21 engine tests (box rows ≡ P-BOX to < 1e-8; pairwise caps: 0 of 182 vertices above a limit, in-sample); API and UI; §10.2 |
| Phase 2 foundation: boreholes and logged intervals (lithology, weathering, fractures, water strikes, provenance), EPSG CRS and vertical-datum rules without silent reprojection, sample-density gate (N ≥ 30, spread, coverage), clusters with an EPSG CRS | **Implemented and verified (local; SQLite and PostgreSQL)** | Geology engine tests; API tests; migrations `0002`, `0003`; §10.2 |
| Phase 3 preview: preposterior EVSI ("what to measure next") under the P-SCN credible-subset rule; pumping-test and observation-period observation models; EVPI; ranking and a recommendation pending hydrogeologist review | **Implemented and verified (local)** | 26 engine tests incl. T-VOI-01/02/03 ([CALC-02] reproduced exactly); `POST /optimization-runs/{id}/voi`; Evidence screen; B-VOI-01 (§10.2) |
| P-MP (kernels $h_{j,i}(n)$, delayed drawdown, recovery), rolling horizon, Γ sweep, heuristic priority score, Bayesian VOI rule, borehole/geophysics observation models, review records, variograms, kriging and conditional realizations | Not implemented | – |
| Fields (KFB/1): drawdown surface, 18-scenario envelope, plan difference, synthetic terrain and conceptual layers, synthetic boreholes | **Implemented and verified (local)** | T-RESP-04 in the engine (float64 and float32), the API scene manifest and the browser: max error 3.9 × 10⁻⁹ m |
| API: 36 handlers under `/api/v1`: the M1 subset (RFC 9457 problems, idempotent run creation, provenance manifests, re-runs, comparisons, scenes, exports) plus clusters with an EPSG CRS, boreholes, interpolation readiness and VOI | **Implemented and verified (local; SQLite and PostgreSQL 16)** | 63 API tests at `8cba17a` (30 on SQLite, 30 on PostgreSQL, 3 without a database); smoke suite. Deviations in §9.4 and §10.4 |
| Web: cinematic, interactive landing (automatic intro built from engine outputs, raycast hover and selection, orbit and zoom, touch, keyboard legend, ENTER KUAN dive) over the local Ambient Aquifer v2 background video; Overview, Scenarios, Optimization (including P-POLY with a pairwise-coupling-caps preset), Compare, Aquifer 3D with 2D fallback, Evidence & next measurement; offline snapshot mode | **Implemented and verified (local, headless Chromium, software WebGL)** | 33 Playwright tests and 40 unit tests at `8cba17a`; the 4 M2 journeys also pass on the snapshot build (§10.2) |
| 3D and landing on real GPUs, phones and tablets; screen-reader pass; colour-vision check of the difference map | Implemented, not fully verified | Only CPU software rendering measured; B-3D-01…07, B-LP-01, UX-T06, UX-T07 open |
| Authentication, sessions, CSRF, roles, consent records | Not implemented (M1 is an unauthenticated synthetic demo) | G-SEC-1 open |
| Background worker, job queue, object storage, `docker compose` | Not implemented | ADR-023; §9.4 |
| CI workflow | Implemented, not verified on GitHub (never pushed) | `.github/workflows/ci.yml`; its commands pass locally |
| Render deployment | **Blocked**: needs AP-3…AP-5 | SPIKE-01, DEP-T01…T03, DEP-T06 open |
| Hydrogeology review | Not done | G-SCI-1 open |

## 3. Acceptance gates

### 3.1 Milestone gates

| Gate | Condition | Status |
|---|---|---|
| G-M0 | Documentation set complete; cross-document audit passed; team-leader review and ratification of ADRs | Audit done in M0; **review pending** |
| G-M1 | CVS exit ([IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) §3.6) | **Partly met locally** (criteria 1–3 met, 4 met with partial checks, 5–6 open; §9.3); team-leader review pending |
| G-M2 | M2 exit ([IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) §4) | **In progress (local)**: P-POLY delivered, plus the items M1 delivered early (§9.4). CSV import, participant accounts and consent, Γ sweep, reports in all formats and the remaining M2 items are open |
| G-M3 | M3 exit (same) | **Started (local)**: boreholes and intervals, CRS and datum rules and the sufficiency gate are delivered; the evidence manager, hydrogeology workspace, variograms, realizations and calibration are not |
| G-M4 | M4 exit (same) | Not started |
| G-M5 | M5 exit (same) | **Preview only (local)**: EVSI with T-VOI-01…03 and B-VOI-01; J4, HPS, approvals, P-MP and the VOI method review are open |

### 3.2 Scientific gates

| Gate | Condition | Status |
|---|---|---|
| G-SCI-1 | A hydrogeologist with hard-rock and pumping-test experience reviews the conceptual model with the checklist in [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) §10, including the VOI observation models | Open (no advisor recruited) |
| G-SCI-2 | Parameter ranges used for any non-synthetic cluster come from pumping-test interpretation and advisor review, never from the synthetic demo values | Open |
| G-SCI-3 | Spatial models (sufficiency thresholds, variograms, realizations) approved by the advisor before feeding response sets | Open |

### 3.3 Governance, security and pilot gates

Defined in [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §10:

| Gate | Condition | Status |
|---|---|---|
| G-GOV-1 | Written ownership and contribution agreement before private records | Open (Q-G04) |
| G-GOV-2 | Consent forms (English and Kannada) and a data-use agreement | Open |
| G-SEC-1 | Security baseline implemented and tested; secrets rotated | Open |
| G-SEC-2 | Malware scanning for external uploads | Open |
| G-OPS-1 | Named stop authority; incident response defined | Open |
| G-PIL-1 | Voluntary small pilot with monitoring and independent review | Open; requires all gates above |

### 3.4 Approval gates (team leader; recorded in §5 before the action)

| Gate | Action that needs explicit approval | Status |
|---|---|---|
| AP-1 | Start implementation (any application code) | **Given 2026-11-30 for local M1 implementation only** (§5) |
| AP-2 | Any GitHub operation: commit, push, branch, merge, visibility change | **Given per action for local commits, branches, merges and tags** (2026-11-30 … 2026-12-01, §5). **Push, pull requests and visibility changes not given**; a push waits for the team leader's explicit approval |
| AP-3 | Creating or upgrading a Render workspace; adding a payment method; creating any paid service | Not given |
| AP-4 | Connecting the repository to Render | Not given |
| AP-5 | First public deployment | Not given |
| AP-6 | Loading any non-synthetic data | Not given (also needs G-GOV-2) |
| AP-7 | Creating any external paid service outside Render (none planned; Render-only, ADR-002) | Not applicable |

## 4. Phase gating in the product

* Routes and features whose phase is not implemented are **hidden in production builds**. Development builds show them behind an "in development" flag ([APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) §1).
* A feature appears in production only when its requirements are verified (§2 updated) and its tests pass.
* Synthetic clusters always show the SYNTHETIC banner and watermark.

## 5. Decision log

| Date | Decision | By | Reference |
|---|---|---|---|
| 2026-11-29 | Project identity: independent student project; ownership framing in source material excluded; StrataBound as a source of selected methods only | User directive | R1; Charter §1 |
| 2026-11-29 | Scope: all three phases; priorities 3D → premium UI/UX → cinematic landing | User directive | PRD |
| 2026-11-29 | Documentation-first; no implementation, commits, pushes, branches, merges, visibility changes or deployments without explicit approval | User directive | AP-1…AP-5 |
| 2026-11-29 | Render-only deployed runtime infrastructure | User directive | ADR-002 |
| 2026-11-29 | No dependency installation during M0; benchmarks only outside the repository | User directive | [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §1 |
| 2026-11-29 | A personal cloud research environment with allow-listed hosts was approved for M0 research | User (approval prompts) | Session environment; not part of the product |
| 2026-11-29 | Architecture baseline ADR-001…ADR-022 documented ("Accepted" or "Accepted (provisional)") | M0 documentation | **Ratification by the team leader pending (G-M0)** |
| 2026-11-29 | Source reconciliations R1–R13 adopted | M0 documentation | [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) §2 |
| 2026-11-30 | **AP-1 given for local M1 implementation only**: local files, local dependency installation, local servers and tests, synthetic data, local builds and screenshots. Commits, pushes, merges, releases, deployments, Render resources, payments, external accounts and publication of unreviewed material stay prohibited without separate approval | Team leader | §3.4 |
| 2026-11-30 | [CALC-01] table corrected for double rounding (1.247 → 1.246, 0.221 → 0.220, 0.657 → 0.656, 0.438 → 0.437); the engine reproduces the corrected values; the raw M0 output is kept in `experiments/m0/worked-examples/worked_example.json` | M1 implementation | [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §13.2; review pending |
| 2026-11-30 | ADR-023: local SQLite fallback when `DATABASE_URL` is unset; PostgreSQL for every deployed environment | M1 implementation | [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md); ratification pending |
| 2026-11-30 | `VITE_API_BASE_URL` is the API origin, or unset with the same-origin rewrite (the documented `/api` value would have produced `/api/api/v1/…`) | M1 implementation | [RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §4.1; review pending |
| 2026-11-30 | Planned but unimplemented settings (`JOB_EXECUTOR=postgres`, `ARTIFACT_BACKEND=s3`) are rejected at startup instead of being ignored | M1 implementation | `test_unimplemented_backends_are_rejected` |
| 2026-11-30 | Master implementation instruction: local M1 re-authorised (AP-1, local only) with a cinematic, interactive 3D landing; GitHub, Render and paid infrastructure still not authorised | Team leader | §3.4 |
| 2026-11-30 | ADR-024: the landing hero renders the synthetic demonstration cluster from exported engine outputs | M1 implementation | [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md); ratification pending |
| 2026-11-30 | The VTK.js workspace releases its WebGL context on unmount (one context at a time, ADR-004) | M1 implementation | `apps/web/e2e/hero.spec.ts` round-trip test |
| 2026-12-01 | M1 acceptance fixes committed locally (`ffe9441`); savepoint branch, annotated tag and offline bundle created; no push | Team leader (AP-2, local only) | §10.1 |
| 2026-12-01 | Ambient Aquifer v2 landing background approved; merged into the savepoint branch (`d5a75ab`); tag moved | Team leader | [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) §13 |
| 2026-12-01 | Track B authorised locally: P-POLY and the borehole/CRS foundation on `feat/m2-polyhedral-and-hydrogeology` (`a73b754`) | Team leader | §10 |
| 2026-12-01 | Phase 3 EVSI preview and the Evidence workspace authorised locally (`8cba17a`); VOI exposed as `POST /optimization-runs/{id}/voi` as instructed | Team leader | ADR-026; §10.4 |
| 2026-12-01 | ADR-025 (P-POLY default set and pre-solve gate) and ADR-026 (run-scoped, stateless VOI preview) | M2 implementation | [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md); ratification pending |
| 2026-12-01 | Packer tests are not offered as VOI candidates: no observation model is specified for them, and inventing one would break the no-fabrication rule | M2 implementation | §10.4; [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) §4 |
| 2026-12-01 | Q-G02 audit: D2 and its organisation framing named only as boundary notes in the provenance and governance registers and `CLAUDE.md`; documentation then committed locally | Team leader (instruction) | [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) §2.4 |
| 2026-12-01 | Local consolidation: `feat/m2-polyhedral-and-hydrogeology` merged into a new local `main`; baseline tag moved; offline bundle exported; **push only after the team leader's explicit "PUSH"** | Team leader | §10.1 |
| 2026-12-01 | `main` pushed to `origin` after the team leader's "PUSH" (the tag push was refused by this session's proxy) | Team leader | §10.1 |
| 2026-12-01 | **Static web hosting on Vercel** (`https://kajukatli-three.vercel.app`) at the team leader's direction, with the API on Render. This departs from ADR-002 (Render as the only deployed runtime) and needs an ADR and a `CLAUDE.md` update once approved. The client gains an `auto` data mode (live when an API is configured and reachable, otherwise the offline snapshot), the snapshot data become tracked in `apps/web/public/snapshot/`, `apps/web/vercel.json` adds the SPA rewrite, and the API accepts `CORS_ALLOWED_ORIGINS` (aliases `KUAN_CORS_ORIGINS`, `CORS_ORIGINS`) as a comma-separated list or a JSON array | Team leader | §10.8 |

New entries record date, decision, decision-maker, alternatives considered (if any) and links. Approvals for AP-gates are recorded **before** the action.

## 6. Open verification items (summary)

Items in [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) §6:

* **Closed in M1 (local)**:
  * VER-01: every pinned version in [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) §9 that M1 uses resolved from PyPI or npm and matches its pin. `@react-three/drei` and `openapi-typescript` are not used; `fflate` is present only as a transitive dependency.
  * UX-T01: the three Fontsource packages (5.3.0) declare OFL-1.1.
  * B-OPT-03: golden regression (T-MATH-11) green.
  * B-VOI-01 (run early, 2026-12-01): EVSI convergence measured (§10.2).
* **Partly done**:
  * UX-T03: an automated scan of UI, engine and API strings found only negated uses of the claims to avoid; the human copy review is pending.
  * B-API-01 and B-LP-01: measured on localhost only ([BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §7), not on Render or real hardware.
* **Not applicable in M1**: UX-T02 (no icon library is used).
* **Open**: SPIKE-01 / B-DEP-01, DEP-T01…T06, UX-T04…T07, B-3D-01…07, B-OPT-01/02, B-MF-01/02 and B-SP-01/02.

## 7. Update procedure

1. When something is implemented, record its verification evidence (test ID, CI run, benchmark result) in §2 the same day.
2. When a gate passes, record the date, the evidence and who signed off.
3. Before the presentation, the presenter copies the "what may be claimed" statement from §2 (updated) into the speaker notes ([HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) §5).

## 8. M0 documentation audit (2026-11-29)

**Scope**: 35 documents plus `CLAUDE.md`, `README.md` and `.env.example`.

**Automated checks** (a scratchpad script, not in the repository):

| Check | Result |
|---|---|
| Document headers and numbering | Consistent (00–34) |
| Internal links | 653 links; all resolve |
| Explicit cross-document section references | 237; all resolve |
| Referenced IDs | 521 distinct; all defined |
| Key numbers | Consistent across documents: [CALC-01] and [CALC-02] values, Render prices and plans |
| Versions | Consistent across documents |
| Secrets, e-mail addresses, upload or scratchpad paths, AI model identifiers | None found |
| Wording scan ("guarantee", "probability", "digital twin", "water saved", "first", "implemented") | Only negated or procedural uses |

**Manual review**: the directive's audit checklist covers product architecture, science, 3D, UI/UX, deployment and documentation. Results are reported to the team leader with the M0 deliverable.

**Fixes made during the audit**:

| Area | Fix |
|---|---|
| Acceptance tests | A range in the test strategy that implied non-existent 3D tests numbered 17–19 corrected; explicit pass criteria added to nine AT-3D tests |
| Accessibility | Thresholds aligned: 0 critical or serious violations |
| Priorities | PRD epic priorities reconciled with requirement priorities |
| VOI | Placed as an M1 stretch item; CVS exit criteria made conditional on it |
| Section references | Corrected |
| Wording | Illustrative counts replaced with computed ones |
| Headers | Missing header fields added |

**Open after the audit**:
* The team leader's review (G-M0). D2-derived text: Q-G02 audited on 2026-12-01 (§10.3).
* ADR ratification.

## 9. M1 local implementation record (2026-11-30)

**Scope**: AP-1 for local implementation only (§5). Nothing was committed, pushed, deployed or provisioned.

**Environment**: a cloud container (Intel Xeon @ 2.10 GHz, 4 vCPU, no GPU), Python 3.13.18, Node 22, local PostgreSQL 16, and headless Chromium from the pre-installed Playwright build.

### 9.1 Verification commands and results

| Command (repository root unless noted) | Result |
|---|---|
| `uv run ruff check engine services scripts` | All checks passed |
| `uv run ruff format --check engine services scripts` | 36 files already formatted |
| `uv run mypy engine/kuan_engine services/api/kuan_api` | No issues found in 27 source files |
| `KUAN_TEST_DATABASE_URL=postgresql://… uv run pytest` | **74 passed**, 0 failed, 0 skipped, in about 10 s. Breakdown: 49 engine (including 4 hero-data tests); 11 API on SQLite and the same 11 on PostgreSQL; 1 rate-limit; 2 configuration. **1 warning**: Starlette deprecates `httpx` in its TestClient. Without the variable, the 11 PostgreSQL cases are skipped |
| `uv run python scripts/export_hero_scene.py --check` | `hero-scene.json` is current |
| `npm run lint -w apps/web` and `npm run typecheck -w apps/web` | Clean |
| `npm run test -w apps/web` | 6 files, 22 tests passed |
| `npm run build -w apps/web` | Built; gzip sizes in [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §7 |
| `scripts/dev.sh` (no `DATABASE_URL`; fresh SQLite file) | Dependencies installed, migrations applied, API on :8000 and web on :5173 |
| `scripts/smoke.sh` (against `scripts/dev.sh`) | 7 pass, 2 partial, 1 skip, 0 fail. S4 checks the HTML only (rendering is covered by J1); S10 found no web CSP locally (set by the Render headers); S8 needs the worker |
| `cd apps/web && PW_CHROMIUM_PATH=… npx playwright test --trace off` | **20 passed** (SQLite dev stack): hero (10 — intro, cursor, axe on the composed hero with a panel open, wheel, keyboard, ENTER KUAN, WebGL round trips, reduced motion, no WebGL, phone touch), resilience (2 — API failure and Retry, deep-link refresh), J1, J7 and axe on 6 routes |
| Same, with `KUAN_E2E_BASE_URL` pointing at the snapshot build | J1 and axe passed. J7 is not a snapshot test: it calls the API through the preview proxy |
| `scripts/snapshot.sh`, then `npm run preview -w apps/web -- --mode snapshot --outDir dist-snapshot` | 219 responses and 91 fields exported (16.7 MB); the snapshot site made 0 API requests; the hero composes and its legend works offline |
| External-request check (scratchpad Playwright script, all routes) | 0 non-localhost requests: live stack (296 requests) and snapshot build (79) |
| Security scan of all 143 commit candidates (`git ls-files --others --exclude-standard`) | No keys, tokens, passwords, e-mail addresses, local paths, AI model identifiers, real coordinates or D1/D2/P1 citations in code, UI or data |

Test IDs exercised by the repository tests: T-MATH-01/02/05/06/07/08/09/10/11/13, T-EVAL-01/02, T-RESP-01/02/04, AT-UX-04/05/08, AT-LP-02/03/05/06/07/08/11 and AT-3D-22. AT-LP-09 (CLS) and AT-3D-23 (frame time) were measured with scratchpad scripts. AT-LP-01 (frame-time budget on the reference laptop), AT-LP-04 (keyboard activation of ENTER KUAN) and AT-LP-12 (chunk-load failure) are not covered by tests.

### 9.2 [CALC-01] reproduced by the engine (T-MATH-11)

Every value below is **computed by the engine** and compared with the documented table; nothing is hard-coded in the UI. All data are synthetic.

| Plan | Fulfilment | Unmet (m³/week) | Scenarios with a violation (of 18) | Worst-case drawdown R1 / R2 (m) |
|---|---|---|---|---|
| P-DET (nominal) | 100.00 % | 0.0 | 9 (partly in-sample) | 1.109 / 1.246 |
| P-SCN | 73.59 % | 509.7 | 0 (in-sample) | 0.550 / 0.450 |
| P-BOX | 69.01 % | 598.1 | 0 (in-sample) | 0.515 / 0.422 |
| P-BUD (Γ = 2) | 79.94 % | 387.2 | 5 (in-sample) | 0.656 / 0.559 |
| P-FAIR (F3) | 33.43 % | 1284.8 | 0 (in-sample) | 0.437 / 0.450 |

* Price of robustness: 26.41 %.
* τ* = 0.6657, and bisection agrees.
* Fairness frontier: 73.59 / 68.11 / 60.97 / 50.65 / 33.46 %.
* Stress set (4 scenarios, labelled stress): P-DET violates in 4, P-SCN in 2.
* Shadow prices (m³/week of usable supply per m of limit):
  * finite difference: R1 1288.8, R2 105.5;
  * LP duals: R1 1288.8, R2 1545.6.

  The R2 dual differs because the vertex is degenerate; the UI shows both, labelled.

### 9.3 M1 exit criteria ([IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) §3.6)

| # | Criterion | Status |
|---|---|---|
| 1 | All S1/S2 defects closed | Met: no S1/S2 defect is open after local testing; the defects found are listed in §9.5 |
| 2 | T-MATH-11 green (T-VOI-03 only if VOI ships) | Met. VOI did not ship in M1; since `8cba17a` T-VOI-03 is also green (§10.2) |
| 3 | J1 green on the local stack and the snapshot build (no Render deployment approved) | Met (Playwright J1 on both) |
| 4 | Smoke suite S1–S10 green on the demo target | Met with partial checks: no failure; S4 and S10 partial; S8 not applicable without a worker |
| 5 | Offline fallback rehearsed with Wi-Fi disabled | **Open**: needs the demo laptop. Supporting evidence: 0 non-localhost requests |
| 6 | Deck claims match what is implemented | **Open**: needs the team leader (P1 is outside the repository); use the statement in §2 |

### 9.4 Deviations from the specification (for review)

| Area | Specified | M1 behaviour |
|---|---|---|
| Database | PostgreSQL + PostGIS (ADR-006) | SQLite when `DATABASE_URL` is unset (ADR-023); no PostGIS columns yet |
| Jobs | Postgres queue + worker; `202` + job for fields and reports | Everything runs synchronously in the API; `JOB_EXECUTOR=postgres` is rejected |
| Scenes | `GET /clusters/{id}/scenes/{scene_key}` | `GET /clusters/{id}/scenes/{run_id}?compare_run_id=…&scenario_id=…`; the response carries `scene_key` |
| Fields | `POST /fields` → cached id or `202`; gzip/br and `Range`; `immutable` caching; `POST /fields/{id}/section` | Synchronous `201`; gzip only, no `Range`; `max-age=3600`; sections drawn in the client from the conceptual layers; no section endpoint |
| Reports | `POST /reports` (PDF, HTML, CSV, JSON; asynchronous) | `GET /optimization-runs/{id}/report` (HTML; PDF through the browser's print) |
| Concurrency | `ETag` + `If-Match` on PATCH/DELETE (`412`) | Not implemented |
| Idempotency | `Idempotency-Key` required for run creation; kept 24 h | Optional; a replay returns the stored response; no expiry |
| Authentication | Sessions, CSRF, roles | None: public synthetic demo only |
| Rate limiting | `429` problem type | In memory, per process (not shared across instances) |
| Client types | Generated with `openapi-typescript` | Hand-written TypeScript types |
| Hero 3D | `@react-three/drei` listed | Plain React Three Fiber |
| Landing hero | Conceptual artwork without values; poster on low-power devices and phones; particles in the fissured band; CTA bottom-right | Synthetic demo cluster from engine outputs (ADR-024); 3D at the Low-power profile everywhere WebGL2 works; particles only around W4; CTA under the subhead. Full list: [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) §12 |
| Local setup | `docker compose up` ([RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §11) | `scripts/dev.sh`; no compose file (no Docker daemon was available) |

M1 also delivers items that [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) schedules for M2: P-BUD, F2/F3, the κ sweep, shadow prices, the elastic diagnostic, re-runs and an HTML report.

### 9.5 Defects found and fixed during M1

| Defect | Fix |
|---|---|
| [CALC-01] table double-rounded | Corrected with a footnote (§5) |
| P-BOX and P-BUD evaluations labelled hold-out | Plans record `source_scenario_ids`; evaluations on those scenarios are in-sample |
| Landing labelled precomputed snapshot data "LIVE" | The label now says "precomputed engine output (offline snapshot)" in snapshot mode |
| Desktop CLS 0.1008 from the display-font swap | Render after the self-hosted fonts load (800 ms cap): CLS 0 |
| Scene cache computed fields before the lookup (674 ms when cached) | Lazy field factories: 45 ms when cached |
| 3D frame-time statistics never reported | Sampling rewritten |
| Axe `scrollable-region-focusable` on tables | Scrollable regions are focusable and labelled |
| `.gitignore` would have excluded `apps/web/.env.snapshot` | Exception added |
| A confidential-dossier page citation in a code comment | Replaced with a reference to the API specification |
| Unimplemented settings silently accepted | Rejected at startup (§5) |
| Documented `VITE_API_BASE_URL=/api` would have broken API calls | Documentation corrected (§5) |
| The Compare violation matrix gave R1-only and R2-only exceedances the same colour | Colour now encodes how many limits are exceeded, and each cell names the receptors (information not carried by colour alone) |
| Section buttons in the 3D workspace overflowed their labels | Shorter labels inside the labelled group; buttons wrap instead of overflowing |
| Mobile landing (375 px): logo ran into the event line; hero copy over the bright cutaway | Header gap; the cutaway is dimmed behind the copy while idle (full opacity during the dive). Superseded by the rebuilt hero |
| The VTK.js workspace left its WebGL context to garbage collection (vtk.js only decrements a counter on delete) | The context is released with `WEBGL_lose_context` on unmount; the round-trip test shows 2 live contexts without the fix, 1 with it |
| A small helper import pulled three.js into the landing's initial bundle (169 → 301 KB gzip) | Gesture helpers moved to a module without three.js: 197 KB |
| Hero labels: an inline opacity overrode the "anchor not facing the camera" rule | Visibility driven by data attributes only |
| The open details panel hid wells and swallowed clicks on them | The camera re-frames the block beside the panel |
| Phone hero: block cropped, darker than desktop (distance fog), headline below the fold, panel over the scene | Per-framing fit radius, fog scaled by camera distance, copy first, panel below the scene band |
| A scrolling panel over the WebGL canvas made full-page captures drop the canvas (headless software compositing) | The phone canvas covers only the scene band; the desktop panel never scrolls |

### 9.6 Known limitations

* All data are synthetic. The Theis T0 response is a homogeneous-aquifer approximation: not calibrated and not reviewed by a hydrogeologist.
* Robust results hold only for the documented scenarios and the response approximation; the stress set shows what lies outside them.
* 3D frame times were measured only with CPU software rendering: workspace 85–155 ms; landing hero 36 ms (Low) to 125 ms (High) at 1440×900. Real-GPU performance is unknown.
* Shader compilation blocks the main thread for about 0.4 s here because the software renderer lacks `KHR_parallel_shader_compile`; `compileAsync` should move it off the main thread on GPUs that have the extension (not verified).
* The landing's LCP is 1.3–1.5 s because the headline animates in (budget 2.5 s). The hero's intro runs on frame time capped at 0.1 s per frame, so on renderers below 10 fps it lasts longer than 8.4 s.
* Web vitals were measured on localhost without throttling.
* `HEAD` requests to the API return `405`; only `GET` is supported.
* The pytest run shows a Starlette deprecation warning for `httpx` in the TestClient; review the replacement before upgrading Starlette or FastAPI.
* The offline snapshot (17.2 MB on 2026-12-01) is regenerated with `uv run python scripts/export_snapshot.py`. Since 2026-12-01 it is tracked in `apps/web/public/snapshot/` so that static deployments ship it (§10.8).

### 9.7 Documentation changed during M1 (review before publication)

| Document | Change |
|---|---|
| [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §13.2 | [CALC-01] rounding corrected (footnote ¹) |
| [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) | ADR-023 and ADR-024 added |
| [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) | Status line, §1 amendment (original sentence kept) and §12 implementation record with deviations |
| [DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) §7 | Rules V-RANGE-04/05/06 and V-RESP-02 added |
| [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §7–§8 | M1 and landing hero measurements |
| [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) §2 | M1 status |
| [RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §4.1 and the Blueprint draft | `VITE_API_BASE_URL` semantics |
| This document | §1–§3, §5, §6 and §9 |
| `README.md`, `CLAUDE.md` (§2 status line and §9 commands only), `.env.example` | M1 status, verified commands (including the hero data export), configuration notes |

The confidential-source point left open in M0 (Q-G02) was closed by the 2026-12-01 audit (§10.3).

## 10. Post-M1 record (2026-12-01)

**Scope**: local work approved by the team leader action by action (§5). Nothing was pushed, deployed or provisioned. **Environment**: the same kind of cloud container as §9 (4 vCPU Intel Xeon, no GPU), Python 3.13.18, Node 22, local PostgreSQL 16, headless Chromium.

### 10.1 Commits and branches (local)

| Commit | Branch | Scope | Verification evidence |
|---|---|---|---|
| `ffe9441` | `savepoint/kuan-approved-landing-2026-11-30` | **M1 acceptance**: error boundaries with retry for lazy routes and the landing 3D chunk, Space activates ENTER KUAN, a local `og:image` poster | Re-run on 2026-12-01 in a detached worktree: `pytest` **74 passed** (PostgreSQL cases included); Vitest **28 passed** (8 files). Its 25 Playwright tests (4 files) are unchanged and passed again at `8cba17a` |
| `d5a75ab` | same (merge of `e5d1f07` from `experiment/kuan-ambient-background`) | **Ambient Aquifer v2** landing background: local muted video loop (WebM/MP4, landscape and portrait) with a still for reduced motion and low-power profiles; no third-party requests | Re-run: `pytest` **74 passed**; Vitest **32 passed** (9 files); 29 Playwright tests listed (adds 4 ambient tests); all passed again at `8cba17a` |
| `a73b754` | `feat/m2-polyhedral-and-hydrogeology` | **M2**: P-POLY by LP duality with the pre-solve gate; borehole and interval schema (migration `0002_m2_borehole_geology`); CRS, datum and sample-density rules; UTC offsets on API timestamps | Re-run: `pytest` **149 passed** (PostgreSQL cases included); Vitest **32 passed** |
| `8cba17a` | same | **M2B / Phase 3 preview**: `kuan_engine/voi.py` (EVSI), `POST /optimization-runs/{id}/voi`, `POST /clusters` with EPSG CRS and vertical datum (migration `0003_m2_cluster_frame`), borehole responses with the gate status, synthetic demo logs, P-POLY in the UI with a vertex check, Evidence & next measurement screen, snapshot additions | §10.2 |

The documentation audited under Q-G02 is committed on top of `8cba17a`. The branch is then merged into a local `main`, the baseline tag `kuan-approved-baseline-20261130` is moved to that state (the tag message lists the earlier targets) and an offline Git bundle is exported outside the repository. **No push** until the team leader replies "PUSH".

### 10.2 Verification at `8cba17a` (2026-12-01)

| Command (repository root unless noted) | Result |
|---|---|
| `uv run ruff check …`, `uv run ruff format --check …`, `uv run mypy …` | Clean (46 files formatted; 34 source files type-checked) |
| `KUAN_TEST_DATABASE_URL=postgresql://… uv run pytest -v` | **209 passed**, 0 skipped, 0 failed: 146 engine (21 P-POLY, 50 geology, 26 VOI, plus the M1 suites); 63 API (30 on SQLite, 30 on PostgreSQL, 3 without a database). 1 warning (Starlette `httpx` deprecation, §9.6) |
| `uv run python scripts/export_hero_scene.py --check` | `hero-scene.json` is current |
| `npm run lint/typecheck/test/build -w apps/web` | Clean; Vitest **40 passed** (11 files); build succeeds |
| `npx playwright test --trace off` (SQLite dev stack) | **33 passed**: the 29 earlier tests plus 4 M2 journeys (P-POLY run and comparison with P-SCN and P-BOX; Evidence with the N < 30 gate and the EVSI ranking; 0 third-party requests on all 7 routes; axe on `/app/evidence`) |
| Same 4 M2 journeys against the snapshot build | **4 passed** (snapshot: 253 responses, including the P-POLY run, the VOI analysis, the boreholes and the gate) |
| `scripts/smoke.sh` | 7 pass, 2 partial, 1 skip, 0 fail (same reasons as §9.1) |
| Migrations | `0003 → 0002 → 0001 → head` round trip on SQLite; the PostgreSQL test schema is rebuilt from scratch on every run |

**[CALC-02] reproduced by the engine (T-VOI-03)**, synthetic, seed 20261129, 200 noise draws per scenario, equal prior weights (an assumption):

| Quantity | Engine value |
|---|---|
| $V_0$ (P-SCN over all 18 scenarios) | 509.70 m³-eq/week |
| EVPI | 342.27 m³-eq/week |
| EVSI(A1: test W2, observe R2) | **74.25 ± 4.04** (one standard error); mean credible subset 10.13 of 18 |
| EVSI(A2: test W1, observe R1) | **0.00**; mean credible subset 17.92 of 18 |
| Distinct LP solves | 47 (as documented) |

With the binding-constraint candidates the engine also generates, the default demo ranking is: a one-week logger at R1 under the current plan 305.25 ± 0.59; a logger at R2 298.82 ± 0.34; a pumping test at W2 observed at R1 196.23 ± 1.89; A1 74.25 ± 4.04; A2 0.00. The logger readings observe the constrained quantity through the same response model, so their EVSI is a within-model estimate (§10.6).

**P-POLY on the demo** (synthetic, in-sample): fulfilment 72.26 % (P-SCN 73.59 %, P-BOX 69.01 %); worst case over $U_j$: R1 0.5500 m (limit 0.55 m), R2 0.4473 m (limit 0.45 m); 84 + 98 vertices enumerated, 0 above a limit; 0 of 18 documented scenarios exceed a limit.

**B-VOI-01 (EVSI convergence)**, all five default candidates, five seeds per setting:

| Noise draws per scenario | EVSI(A1), seed 20261129 | EVSI(A1) range over 5 seeds | Mean standard error | Distinct rankings | Mean time |
|---|---|---|---|---|---|
| 50 | 81.36 ± 4.37 | 56.23–85.96 | 6.76 | 1 | 0.14 s |
| 200 | 74.25 ± 4.04 | 70.83–80.35 | 3.66 | 1 | 0.18 s |
| 1000 | 76.13 ± 1.36 | 73.20–76.13 | 1.46 | 1 | 0.33 s |

The ranking was identical in all 15 runs. Times are single analyses on the 4-vCPU container, not on Render.

### 10.3 Q-G02 confidential-source audit

Done on 2026-12-01 before the first documentation commit; the method and counts are in [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) §2.4. In short: 291 D2 page citations removed, 44 prose mentions reworded or removed, verbatim D2 wording paraphrased; D2 and its organisation framing remain only as exclusion or boundary notes in the provenance and governance registers and `CLAUDE.md`. A scan of all Markdown files found no e-mail addresses, phone numbers, secrets, local paths, AI model identifiers or real coordinates. Pre-audit copies are kept privately outside the repository.

### 10.4 Deviations from the specification (for review)

| Area | Specified | Delivered |
|---|---|---|
| VOI endpoint | `POST /voi-analyses` with stored analyses ([API_SPECIFICATION.md](API_SPECIFICATION.md)) | `POST /optimization-runs/{id}/voi` as instructed; stateless and deterministic for a seed; only an audit event is stored (ADR-026) |
| VOI action types | Pumping test, recovery monitoring, observation period / logger, borehole, geophysics, water-level campaign | Pumping test and observation period (one end-of-week reading). Others, including packer tests, have no observation model yet |
| VOI rules and scores | Credible-subset rule and the Bayesian rule for comparison; HPS when priors are unsupported | Credible-subset rule only; no HPS; explicit prior weights accepted only with a rationale |
| Candidate generation | Binding-constraint, uncertainty and spatial attribution; human additions | Binding-constraint analysis (largest coefficient range × upper bound at each binding receptor) plus user-supplied candidates |
| Review records | Hydrogeologist approval and overrides stored | Recommendations are labelled "pending hydrogeologist review"; no review record yet |
| Costs | User-entered, in their own unit | As specified; the demo candidates carry no cost; a net value is computed only with a stated conversion in the same unit |
| Borehole intervals | Raw description plus versioned interpretation; fracture orientation; drilling method and date | Controlled lithology and ISRM weathering codes, fracture observed yes/no, water strike, source type, confidence and interpreter; no raw description, orientation or drilling metadata yet |
| Sufficiency | Report plus reviewer approval before any spatial fit | Automatic gate (N ≥ 30 distinct locations, spread σ₂/σ₁ ≥ 0.10, coverage ≥ 50 %); no interpolation exists, so nothing is approved |
| Clusters with an EPSG CRS | Imports of wells, receptors and response sets | The cluster frame and boreholes only; hydraulic inputs are imported in a later phase |
| P-POLY | Uncertainty sets stored per receptor and period | Single weekly period ($\lvert T\rvert = 1$); explicit sets travel with the run request and manifest; vertex enumeration only up to 500 000 candidate active sets |

### 10.5 Defects found and fixed after M1

| Defect | Fix |
|---|---|
| The P-POLY primal re-check ignored what-if limit offsets (finite-difference shadow prices would have been flagged `numerical_issue`) | The re-check uses the same effective limits as the LP |
| A negative λ passed silently; P-FAIR ignored the cost tie-breaker | Costs and λ are validated on every solve; P-FAIR stage 2 applies the tie-breaker |
| SQLite returned timestamps without their UTC offset | All API timestamps end in `+00:00` |
| `polyhedral_sets` sent with another formulation were ignored | 422 validation error |
| Exceedances of about 1e-17 m at binding rows counted in the VOI loss | Below 1e-9 m counted as zero; real exceedances unchanged |
| A negative zero ("-0.0") in the shadow-price display | Values that round to zero are shown as 0 |
| Compare requests depended on the order plans were ticked (offline snapshot misses) | Plans are kept in canonical order |
| The ambient e2e check failed when the clip looped during its wait | Elapsed playback measured modulo the clip length |
| The WebGL round-trip e2e test waited only Playwright's default 5 s for the hero canvas to re-mount; it flaked once in a full run on `main` with software WebGL (it passed 3/3 alone) | Both canvas re-appearance assertions wait up to 20 s |

### 10.6 Known limitations (in addition to §9.6)

* EVSI depends on the assumed equal prior over 18 synthetic expert scenarios, the illustrative ρ = 10 000 m³-eq per metre, and observation models that share the plan's response model. It is a within-model value per planning week, not an economic value.
* Every EVSI is reported with its Monte Carlo standard error. Under the credible-subset rule EVSI can be negative (for example κ = 0.9); the engine reports it as computed.
* P-POLY is robust only for the declared polyhedra; the default polyhedra are built from the same 18 scenarios they are checked against (in-sample).
* The sample-density gate blocks interpolation on the demo (5 synthetic logs); no variogram, kriging or realization code exists.
* All borehole logs in the demo are synthetic, sampled from the conceptual layering. Their confidence field is shown as "n/a".

### 10.7 Documentation changed on 2026-12-01

The Q-G02 audit touched 30 documents (register §2.4). Content updates: this document (§1–§6, §9.3, §10); [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) (P-POLY as implemented); [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) and [API_SPECIFICATION.md](API_SPECIFICATION.md) (boreholes, CRS and datum rules, the gate, new endpoints); [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) (implementation record); [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) (ADR-025, ADR-026); [DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md), [DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md), [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md), [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md), [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md), [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md), [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md), [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md), [HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md), `README.md` and `CLAUDE.md` (status and commands).

### 10.8 Static deployment and data-mode fallback (2026-12-01)

| Item | Behaviour |
|---|---|
| Data mode (`apps/web/src/lib/api.ts`) | `VITE_DATA_MODE` = `auto` (default), `live` or `snapshot`. In `auto`, a production build without `VITE_API_BASE_URL` uses the offline snapshot and never calls `/api`; with a base URL, a health probe (10 s) decides once per page load, and a later network or CORS failure, or a host that answers without API data (404/5xx/HTML), switches the session to the snapshot. Real API answers (problem+json) are never masked. Live run IDs are forgotten when the session switches |
| Snapshot data | `scripts/export_snapshot.py` writes to `apps/web/public/snapshot/` (tracked; 253 responses, 91 fields); every build ships it |
| SPA routing | `apps/web/vercel.json` rewrites every path except `/api/`, `/snapshot/` and `/assets/` to `/index.html`, so deep links work on refresh and a missing API or snapshot file is a real 404 |
| CORS | `CORS_ALLOWED_ORIGINS` (aliases `KUAN_CORS_ORIGINS`, `CORS_ORIGINS`), comma-separated or a JSON array; origins normalised, `*` and invalid entries ignored and logged |
| Verification | 11 settings tests and 4 client tests; full `pytest` 220 passed (PostgreSQL included); Vitest 44; Playwright 33/33 on the dev stack; the 4 M2 journeys on a Vercel-style static build without an API; a local static server applying `vercel.json`: no `/api` request and no failed response without an API, snapshot fallback with an unreachable API, live mode through CORS with the JSON-array value. The real Vercel site could not be reached from this session (network policy) |

## 11. Davanagere hybrid scenario cluster and provenance vocabulary (2026-12-01)

**Scope** (team leader's instruction, local commit on `main`, **no push**): data classes `cited_prior`, `hypothetical`, `derived` and `software_test` replace "synthetic" (ADR-027); new cluster `davanagere-hybrid-01` ([data/davanagere/PROVENANCE.md](../data/davanagere/PROVENANCE.md)), seeded by `POST /api/v1/clusters/davanagere-hybrid` and the web default; CALC-01 moved to `clu_calc01_benchmark` and stays selectable in the header's cluster switcher; migration `0004_provenance_vocabulary`; engine 0.2.0; offline snapshot regenerated for both clusters (507 responses, 182 fields, 34.7 MB). Nothing here is observed data or a field pilot.

### 11.1 Live results on `davanagere-hybrid-01` (dev API, 2026-12-01)

Planning scenario `psc_davanagere_week`, ensemble `rss_davanagere_priors` (18 scenarios, **in-sample**); stress set T = 10 m²/day (4 scenarios). Total hypothetical demand 1,658.7 m³/week. All values are **derived** from cited priors on a hypothetical layout; not calibrated to any well.

| Formulation | Solver | Fulfilment % | Pumping m³/week | Unmet m³/week | Price of robustness % | Exceeding a limit (of 18) | Stress exceeding (of 4) | R1 worst / limit (m) | R2 worst / limit (m) |
|---|---|---|---|---|---|---|---|---|---|
| P-DET | optimal | 98.81 | 1928.1 | 19.8 | – | 4 (overlap: nominal enforced) | 2 | 0.906 / 0.55 | 1.003 / 0.45 |
| P-SCN | optimal | 69.64 | 1359.0 | 503.5 | 29.52 | 0 (in-sample) | 0 | 0.550 / 0.55 | 0.450 / 0.45 |
| P-BOX | optimal | 69.52 | 1356.7 | 505.5 | 29.64 | 0 (in-sample) | 0 | 0.550 / 0.55 | 0.444 / 0.45 |
| P-POLY (pairwise caps) | optimal | 69.64 | 1359.0 | 503.5 | 29.52 | 0 (in-sample) | 0 | 0.550 / 0.55 | 0.450 / 0.45 |

P-POLY vertex check: R1 verified, 0 of 32 vertices exceed (max 0.550 m); R2 verified, 0 of 54 (max 0.450 m). EVSI on the P-SCN run (seeded, 18 scenarios, pending hydrogeologist review): prior expected loss 503.54 m³-eq/week, EVPI 406.24; ranking: logger at R1 402.83 (99.2 % of EVPI), logger at R2 399.79 (98.4 %), pumping test W1→R1 300.88 (74.1 %), documented test D1 W2→R2 195.82 (48.2 %).

### 11.2 Verification

| Check | Result |
|---|---|
| `pytest -v` (PostgreSQL 16 via `KUAN_TEST_DATABASE_URL`) | **252 passed**, 0 skipped (160 engine, 92 API; 39 PostgreSQL-parametrised cases; migration 0004 tested from a legacy 0003 database on SQLite and PostgreSQL) |
| CALC-01 / CALC-02 | Reproduced unchanged (T-MATH-11, T-VOI-03, API golden tests; hero scene: label diffs only) |
| ruff check / format, mypy | clean |
| Vitest | **47 passed** (12 files) |
| tsc, ESLint, `npm run build` | 0 errors |
| Playwright (dev stack; dev database migrated from a pre-0004 copy) | **37 passed** (adds `davanagere.spec.ts`: default cluster banner, priors, live plans, 3D consistency, hypothetical logs, EVSI, zero "synthetic" on every route of both clusters) |
| Smoke S1–S10 | 7 pass, 2 partial, 1 skip, 0 fail (as before) |
| "synthetic" in `apps/web/src`, `apps/web/dist`, `apps/web/public/snapshot` | 0 |

### 11.3 Known limitations

* The cited priors are **CIT**: the CGWB/NAQUIM portal was unreachable from this environment; title, year and page must be checked against the originals before external use. Two stage-of-extraction assessments (85.65 % and 91 %) are shown side by side.
* Specific yield is used as an effective storativity prior; T0 assumptions are violated by hard rock.
* Records stored before migration 0004 keep their original text; the API reads their labels in today's terms. Downgrading 0004 deletes `hypothetical` borehole intervals (not representable before it).
* The snapshot roughly doubled in size (18 → 34.7 MB).

## Related documents

[IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) · [FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md](FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md) · [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) · [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) · [RISK_REGISTER.md](RISK_REGISTER.md) · [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md)
