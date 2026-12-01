# 23 — Validation and Test Strategy

| Field | Value |
|---|---|
| Document | `docs/VALIDATION_AND_TEST_STRATEGY.md` (23 of 34) |
| Status | Draft v0.2 — strategy. Implemented suites and their status are recorded in [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §9 (M1) and §10 (M2 and the Phase 3 preview); see also §3.6 |
| Last updated | 2026-12-01 |
| Owner (role) | QA/research lead; every workstream owns its suites |

## 1. Validation layers

KUAN needs three distinct kinds of validation, plus product validation:

| Layer | Question | Evidence | Owner |
|---|---|---|---|
| Mathematical / software | Does the code solve the stated problems correctly and reproducibly? | Unit, property and golden tests; duality checks; solver status handling | Optimization + backend |
| Hydrogeological / scientific | Do inputs, response scenarios and spatial models represent the site adequately? | Expert review, pumping-test residuals, hold-out validation, uncertainty coverage (when probabilistic), failure cases | Hydrogeology + spatial |
| Decision / operational | Does the output help a real group decide better? | Observed workflow, user review, fairness discussion, comparison with current practice | Product + research |
| Product | Is it usable, accessible, fast, secure and deployable? | E2E, accessibility, performance, security, deployment tests | Frontend + DevOps |

**Rule**: a synthetic demonstration validates the software layer only. Scientific and decision validity require field data and expert review [D1 p.13].

## 2. Tooling and targets

| Area | Tool (pinned candidate) | Coverage target |
|---|---|---|
| Python unit and integration | pytest 9.2.0 | `kuan_engine` ≥ 90% lines; API ≥ 80% |
| Property-based | Hypothesis 6.170.24 | Key invariants (§3.3) |
| Static analysis | ruff 0.17.6, mypy 2.4.1 (strict for `kuan_engine`) | 0 errors |
| Web unit and component | Vitest 5.1.2 + React Testing Library 16.3.3 | ≥ 70% of feature logic |
| E2E and visual | Playwright 1.65.1 (Chromium with SwiftShader in CI; real browsers manually) | Journeys J1–J5 |
| Accessibility | axe-core in Playwright | 0 critical or serious violations |
| Contract | OpenAPI snapshot diff; JSON Schema validation of KFB/1, scene, response-scenario and run manifests | 100% of responses in tests validate |

## 3. Mathematical and software tests (engine)

### 3.1 Optimization (IDs T-MATH-xx)

| ID | Test | Pass criterion |
|---|---|---|
| T-MATH-01 | Analytic 1-well and 2-well LPs (binding capacity, binding drawdown, degenerate ties) | Exact known optimum (tolerance 1e-7) |
| T-MATH-02 | Strong duality on P-DET and P-SCN | primal − dual ≤ 1e-7 (relative) |
| T-MATH-03 | P-POLY dual reformulation vs explicit vertex enumeration of small polytopes | Identical feasibility and objective |
| T-MATH-04 | P-POLY pre-checks: empty set ⇒ `uncertainty-set-empty`; unbounded ⇒ `uncertainty-set-unbounded` | Correct 422 problems |
| T-MATH-05 | P-BUD integer Γ vs subset enumeration | Identical solutions |
| T-MATH-06 | P-SCN vs P-POLY on conv(scenarios) | Identical feasibility |
| T-MATH-07 | Fairness F2 bisection vs LP min-max | τ equal within 1e-6 |
| T-MATH-08 | Elastic diagnostic on a constructed infeasible case (s0 > smax) | Reports the minimal relaxation on that row; run status `infeasible` |
| T-MATH-09 | Units guard: coefficient with the wrong unit | Rejected (V-RESP-01) |
| T-MATH-10 | Backend cross-check SciPy-HiGHS vs highspy on 200 random instances | Objective difference ≤ 1e-7 |
| T-MATH-11 | **Golden [CALC-01]**: five plans reproduce [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §13.2 | ±0.1 m³/week; ±0.01 percentage points |
| T-MATH-12 | Multi-period P-MP with $|T| = 1$ equals P-DET or P-SCN | Identical |
| T-MATH-13 | Reproducibility: the same manifest twice | Identical outputs within solver tolerance [D1 p.13] |

### 3.2 Response and evaluation (T-RESP-xx, T-EVAL-xx)

| ID | Test | Pass criterion |
|---|---|---|
| T-RESP-01 | $E_1$ against tabulated values (0.1, 1, 2, plus large and small u) | ≤ 1e-8 |
| T-RESP-02 | Theis generator symmetry (i↔j), monotonicity in r and S, non-negativity | Holds |
| T-RESP-03 | Kernel identity $h(0) = \alpha$ under the default pattern | ≤ 1e-12 |
| T-RESP-04 | **Field–coefficient consistency**: field sampled at receptors = $s^0 + \alpha q$ | ≤ 1e-6 m |
| T-RESP-05 | Superposition check on MODFLOW template (Phase 2) | Error reported; threshold behaviour correct |
| T-EVAL-01 | Metric definitions on hand-built cases (fulfilment, margin, violations, normalized shortage) | Exact |
| T-EVAL-02 | Out-of-set stress scenario reports violations (conditional guarantee) [D1 p.13] | Violation count > 0 as constructed |

### 3.3 Property-based invariants (Hypothesis)

* Widening the uncertainty width κ never increases fulfilment (robust modes).
* Tightening any $s^{\max}_j$ never increases fulfilment.
* Adding a scenario to Ω never increases fulfilment.
* Permuting wells permutes the solution consistently.
* Scaling volume units (m³ ↔ kL) with consistent coefficient scaling leaves decisions invariant.
* Every returned schedule satisfies all enforced constraints within tolerance (independent re-check).

### 3.4 VOI (T-VOI-xx)

| ID | Test |
|---|---|
| T-VOI-01 | EVSI ≤ EVPI for the Bayesian rule; credible-set rule reports EVSI with its standard error |
| T-VOI-02 | An action with identical predicted observables across scenarios has EVSI = 0 |
| T-VOI-03 | **Golden [CALC-02]** with seed 20261129: EVSI(A1) = 74.25, EVSI(A2) = 0.00, EVPI = 342.27 (m³-eq/week) |

Status (2026-12-01, `engine/tests/test_voi.py`): T-VOI-02 and T-VOI-03 **green** (the golden values reproduce exactly, with $V_0$ = 509.70 and 47 LP solves). T-VOI-01 is green for the credible-set rule (EVSI ≤ EVPI on the demo, standard errors reported); the Bayesian rule is not implemented, so its half of T-VOI-01 is open.

### 3.5 Spatial (T-SP-xx)

| ID | Test |
|---|---|
| T-SP-01 | Sufficiency gates trigger correctly on small and clustered samples |
| T-SP-02 | Hard conditioning reproduced within measurement error at data points |
| T-SP-03 | Thickness stacking preserves interface order in every realization |
| T-SP-04 | Seed reproducibility (identical realizations) |
| T-SP-05 | Synthetic-truth recovery (B-SP-02) within agreed tolerances |

Status (2026-12-01): T-SP-01 is **green for the sample-density gate** (`engine/tests/test_geology.py`: N = 29 blocked, 30 well-spread allowed, duplicates counted once, collinear and poorly covering samples blocked). T-SP-02…05 need the spatial engine, which does not exist yet.

### 3.6 Suites added after M1 (local, 2026-12-01)

| Suite | Tests | Covers |
|---|---|---|
| `engine/tests/test_polyhedral.py` | 21 | P-POLY: box rows ≡ P-BOX (< 1e-8), pairwise caps safe at every vertex and less conservative than P-BOX, hand-checked coupled cap, gate rejections (V-POLY-01…03), limit offsets, λ tie-breaker, [CALC-01] unchanged with λ = 0 |
| `engine/tests/test_geology.py` | 50 | Interval rules V-BH-01…05, CRS rules V-CRS-01…03, datum rules V-VD-01/02, cluster frames, sample-density gate V-SD-01…03 |
| `engine/tests/test_voi.py` | 26 | T-VOI-01…03, reproducibility and candidate order, other seeds within Monte Carlo error, negative EVSI reported, costs and net value, priors, validation, not-assessable cases, vertex check |
| `services/api/tests/test_api.py` | 63 in total (30 SQLite, 30 PostgreSQL, 3 without a database) | P-POLY runs and gate errors, clusters with an EPSG CRS, boreholes and the gate, synthetic demo logs, UTC timestamps, VOI endpoint (golden values, explicit candidates, costs, validation, not assessable) |
| Vitest (`EvidenceParts.test.tsx`, `PolyVerification.test.tsx`, `format.test.ts`) | 40 in total | Gate panel, provenance badges, interval log, VOI ranking table and recommendation, vertex verification, number formatting |
| Playwright `apps/web/e2e/m2.spec.ts` | 4 | P-POLY run and comparison with P-SCN and P-BOX; Evidence with the N < 30 gate and the EVSI ranking; 0 third-party requests on all routes; axe on `/app/evidence`. Also run against the snapshot build |

## 4. Scientific validation (requires data and experts)

| Activity | When | Acceptance |
|---|---|---|
| Conceptual model review (G-SCI-1) | Before any field use | Advisor sign-off with documented changes |
| Pumping-test fits with hold-out events | Phase 2 with data | Residuals reported; failure cases listed; reviewer acceptance |
| Uncertainty representation review | Phase 2 | Documented scenarios cover hold-out responses, or bounds are widened; no confidence labels unless established |
| Spatial model diagnostics | Phase 2 | Gates and diagnostics pass, or the expert-scenario route is used |
| Superposition validity | Phase 2–3 | Errors within the agreed threshold over the operating range |
| Decision usefulness | Pilot | Facilitator and group feedback; comparison with current practice |

## 5. Backend and API tests

| Area | Tests |
|---|---|
| Contract | OpenAPI snapshot diff in CI; example payloads validate; generated TypeScript types compile |
| RBAC | Parametrised tests over the permission matrix ([SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §3): every route × role → expected 2xx/403/404 |
| Consent scopes | Data hidden or shown per `share_with_group`; coordinate generalisation applied |
| Validation rules | Fixture per rule V-* → expected blocker or warning |
| Idempotency | Repeated POST with the same key returns the same resource |
| Concurrency | `If-Match` mismatch → 412 |
| Jobs | Claim with SKIP LOCKED under 4 concurrent workers (no double execution); lease expiry → re-queue; retries with backoff; cancellation; idempotent handler re-execution produces identical outputs |
| Artifacts | Both backends: put/open/delete, hash verification, size limits, streaming with `Range`, ETag/304 |
| Migrations | `upgrade head` on empty and seeded databases; downgrade where supported; expand/contract rehearsal |
| Health | `live` independent of the database; `ready` 503 when the database is unavailable |

## 6. Frontend tests

* **Unit and component**: unit inputs and conversions, status chips, data-class badges, form validation, explanation rendering, scene registry rules (rejects layers without `data_class`).
* **Design tokens**: an automated contrast test over the token pairs in [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §2.2; it fails if any body-text pair is below 4.5:1.
* **3D**: acceptance tests AT-3D-01…16 and AT-3D-20…25 ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §7, §14). Picking with known coordinates; legend presence; watermark on synthetic clusters; context-loss recovery simulation (`WEBGL_lose_context`); WebGL-disabled fallback.
* **Landing**: AT-LP-01…12 ([LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) §11), including reduced-motion emulation and chunk-load failure.
* **UX**: AT-UX-01…10 ([APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) §20), including the "no dead buttons" scan (every enabled button has a handler and a test).
* **Visual regression**: Playwright screenshots at 1440, 1024 and 375 widths for key routes (SwiftShader in CI; tolerance tuned to avoid flakiness).

## 7. End-to-end journeys (Playwright)

| ID | Journey | Phase |
|---|---|---|
| J1 | **Demo**: landing → ENTER KUAN → Overview (synthetic) → Scenario Builder (demo bundle) → run deterministic + robust → Compare (9 vs 0 violations on the 18-scenario evaluation set) → Aquifer 3D difference view → export report | 1 |
| J2 | Facilitator: create cluster → add wells, pumps, demand, receptors (validation errors and fixes) → import CSV → validate → run | 1 |
| J3 | Hydrogeologist: upload synthetic borehole logs → interpret → sufficiency report → fit → simulate → approve → response set → robust run on the ensemble | 2 |
| J4 | VOI: generate candidates → run EVSI → review and approve ranking | 3 |
| J5 | Participant: log in on mobile → see own plan and explanation → manage consent | 1–2 |

## 8. Performance tests

As specified in [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §3–4: B-3D-01…07 (renderer on real hardware), B-LP-01 (landing vitals), B-API-01 (latency and cold start on Render plans), B-OPT-01/02 (solver scaling and agreement), B-MF-01/02, B-SP-01/02, B-VOI-01.

## 9. Security tests

Authentication flows (lockout, session rotation, expiry); CSRF enforcement; CORS strictness; rate limits; upload abuse cases (oversize, wrong magic bytes, ZIP bomb); injection attempts on filters and sorts (allow-list); CSV-injection-safe export; dependency audits (pip-audit, npm audit) in CI; secret scanning; CSP verified in staging (no violations in the browser console during J1).

## 10. Deployment tests

* Smoke suite S1–S10 after every deploy ([RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §5).
* SPIKE-01 (rewrite proxy) on staging.
* Restore drill before the competition (runbook §9).
* Offline fallback rehearsal with Wi-Fi off (runbook §11).

## 11. CI pipeline (GitHub Actions; tests and builds only)

CI uses GitHub's runners for checks only. **No deployment and no runtime hosting** happen outside Render (deploys are Render builds from the repository), which is consistent with the repository structure in the user directive (`.github/workflows/`).

```mermaid
flowchart LR
  A[push / PR] --> B[lint: ruff, eslint]
  B --> C[types: mypy, tsc]
  C --> D[engine tests + golden CALC-01/02]
  D --> E[API tests with PostGIS service container]
  E --> F[web unit + build]
  F --> G[Playwright J1 smoke + axe + visual]
  G --> H[contract diff + audits]
```

## 12. Defect severity and exit criteria

| Severity | Definition | Release rule |
|---|---|---|
| S1 | Wrong scientific result, protected constraint violated silently, data leak, demo-blocking | Must fix before release |
| S2 | Feature broken without workaround; accessibility blocker | Fix or hide the feature |
| S3 | Degraded behaviour with workaround | Track |
| S4 | Cosmetic | Track |

Release exit (competition vertical slice): all S1/S2 closed; J1 green on staging and production (or on the local stack and snapshot build if a Render deployment is not approved); T-MATH-11 golden test green, and T-VOI-03 if the VOI preview stretch item ships; smoke suite green; offline fallback rehearsed ([IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) §3.6).

## Related documents

[MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) · [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) · [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) · [FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md](FUNCTIONAL_NONFUNCTIONAL_REQUIREMENTS.md) · [RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md)
