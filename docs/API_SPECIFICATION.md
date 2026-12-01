# 18 — API Specification (v1)

| Field | Value |
|---|---|
| Document | `docs/API_SPECIFICATION.md` (18 of 34) |
| Status | Draft v0.2 — contract design. The implemented subset (local, 2026-12-01) is listed in §3.12; deviations in [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §9.4 and §10.4 |
| Last updated | 2026-12-01 |
| Owner (role) | Backend/integration lead |
| Depends on | [DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md), [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md), [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) |

## 1. Conventions

| Topic | Rule |
|---|---|
| Base path | `/api/v1` (served by `kuan-api`; the browser reaches it same-origin via static-site rewrite if SPIKE-01 passes, otherwise cross-origin with credentialed CORS — ADR-014) |
| Format | JSON (UTF-8), `snake_case`; binary for field data and artifacts |
| IDs | ULIDs with type prefixes: `clu_`, `par_`, `wel_`, `pmp_`, `rcp_`, `dem_`, `obs_`, `pev_`, `pts_`, `bh_`, `bhi_`, `frc_`, `src_`, `spm_`, `rls_`, `rlz_`, `rsc_`, `uns_`, `psc_`, `run_`, `job_`, `fld_`, `art_`, `inv_`, `voi_`, `rev_`, `usr_` |
| Time | RFC 3339 with timezone; stored and returned in UTC |
| Units | Encoded in field names (`_m`, `_m3_per_week`, `_m_per_m3_per_week`, …) per the data dictionary |
| Pagination | Cursor-based: `?limit=50&cursor=…`; response `{ "items": [...], "next_cursor": "…" \| null }`; maximum limit 200 |
| Filtering and sorting | `?filter[field]=value`, `?sort=-created_at` (allow-listed fields) |
| Idempotency | `Idempotency-Key` header required on POSTs that create runs, jobs or imports; keys retained 24 h; replay returns the original response |
| Concurrency | `ETag` on resources; `If-Match` required for PATCH/DELETE; `412 Precondition Failed` on mismatch |
| Errors | RFC 9457 `application/problem+json` with relative `type` URIs under `/api/v1/problems/{code}` (§11) |
| Provenance | Every evidence-bearing resource embeds the provenance block (`data_class`, `source_id`, `method`, `review_status`, `version`, …) |
| Versioning | URL major version. Additive changes are non-breaking. Breaking changes need `/api/v2` and a ≥ 90-day deprecation notice via a `Deprecation` header |
| Schema source | Pydantic models → FastAPI OpenAPI 3.1 → `shared/schemas/openapi.json` snapshot (CI diff check) → TypeScript types via openapi-typescript 7.13.0 |

## 2. Authentication and authorisation

| Method | Path | Purpose | Notes |
|---|---|---|---|
| POST | `/api/v1/auth/login` | Email + password → session | argon2id verification; rate-limited (5 attempts per 15 min per account and IP); returns user + roles; sets `HttpOnly; Secure; SameSite=Lax` cookie (cookie mode) or returns a short-lived token (bearer fallback) |
| POST | `/api/v1/auth/logout` | End session | Revokes server-side session |
| GET | `/api/v1/auth/me` | Current user, roles, cluster memberships | |
| POST | `/api/v1/auth/refresh` | Bearer mode only | Rotating refresh token |
| GET | `/api/v1/auth/csrf` | Cookie mode: issue CSRF token | Unsafe methods require the `X-CSRF-Token` header plus an `Origin` check |

Roles: `admin`, `facilitator`, `participant`, `hydrogeologist`, `auditor`, `public_viewer`. The permission matrix is in [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §3. **Public demo**: `GET` endpoints for clusters flagged `is_synthetic = true` are readable without a session, and `POST /optimization-runs` on the demo cluster is allowed for `public_viewer` (rate-limited, results marked synthetic). No other writes are available without a session.

## 3. Endpoint catalogue

`S` = synchronous, `A` = asynchronous (returns `202` + job). Role column shows the minimum write role (reads per matrix).

### 3.1 Platform

| Method | Path | Purpose | S/A |
|---|---|---|---|
| GET | `/api/v1/health/live` | Process up (no dependencies) | S |
| GET | `/api/v1/health/ready` | Database reachable (≤ 2 s) — Render `healthCheckPath` | S |
| GET | `/api/v1/meta/version` | App, engine, solver, MODFLOW, schema versions | S |
| GET | `/api/v1/problems/{code}` | Human documentation for an error type | S |

### 3.2 Clusters, participants, consent

| Method | Path | Purpose | Role |
|---|---|---|---|
| GET/POST | `/api/v1/clusters` | List / create cluster | facilitator |
| GET/PATCH | `/api/v1/clusters/{cluster_id}` | Read / update | facilitator |
| POST | `/api/v1/clusters/demo` | Instantiate the synthetic five-well demo cluster (idempotent) | admin, facilitator |
| GET/POST | `/api/v1/clusters/{cluster_id}/participants` | Participants (PII split; aliases returned to non-admins) | facilitator |
| GET/POST | `/api/v1/participants/{participant_id}/consents` | Consent records | facilitator (record), participant (own) |

### 3.3 Wells, pumps, receptors, demand, observations

| Method | Path | Purpose |
|---|---|---|
| GET/POST | `/api/v1/clusters/{cluster_id}/wells` | List / create wells |
| GET/PATCH/DELETE | `/api/v1/wells/{well_id}` | Well CRUD (DELETE = soft-archive) |
| GET/POST | `/api/v1/wells/{well_id}/pumps` | Pump records (capacity derived) |
| GET/POST | `/api/v1/clusters/{cluster_id}/receptors` | Protected receptors |
| GET/PATCH | `/api/v1/receptors/{receptor_id}` | Including threshold activation (requires `threshold_source`) |
| GET/POST | `/api/v1/wells/{well_id}/demands` | Crop demand by week |
| GET/POST | `/api/v1/wells/{well_id}/water-levels` | Observations |
| POST | `/api/v1/clusters/{cluster_id}/imports` (A) | CSV import job (template type declared; unit declarations required) |
| GET | `/api/v1/imports/{import_id}` | Accepted/rejected rows report |

### 3.4 Evidence and subsurface (Phase 2)

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/clusters/{cluster_id}/evidence` (A) | Upload a file (multipart; ≤ 50 MB; type allow-list) → evidence source + parse job |
| GET | `/api/v1/evidence/{source_id}` | Metadata, hash, linked records, confidentiality |
| GET/POST | `/api/v1/clusters/{cluster_id}/boreholes` | Boreholes |
| GET/POST | `/api/v1/boreholes/{borehole_id}/intervals` | Intervals (raw + interpreted, versioned) |
| GET/POST | `/api/v1/boreholes/{borehole_id}/fractures` | Fracture observations |
| GET/POST | `/api/v1/clusters/{cluster_id}/pumping-tests` | Pumping tests (series as time-series artifacts) |
| GET/PUT | `/api/v1/clusters/{cluster_id}/geologic-units` | Unit catalogue |
| GET/POST | `/api/v1/clusters/{cluster_id}/interpretation-rules` | Versioned rules |
| POST | `/api/v1/clusters/{cluster_id}/hydro-model/validate` | Conceptual model completeness and consistency report |

### 3.5 Spatial uncertainty (Phase 2)

| Method | Path | Purpose | S/A |
|---|---|---|---|
| POST | `/api/v1/clusters/{cluster_id}/spatial-models` | Create model for a variable; returns the sufficiency report | S |
| POST | `/api/v1/spatial-models/{spatial_model_id}/fit` | Variograms + fit + cross-validation | A |
| GET | `/api/v1/spatial-models/{spatial_model_id}/diagnostics` | Variograms, CV, coverage | S |
| POST | `/api/v1/spatial-models/{spatial_model_id}/realisation-sets` | Conditional simulation (N, seed policy) | A |
| GET | `/api/v1/realisation-sets/{set_id}` | Realization list + statistics field IDs | S |
| POST | `/api/v1/spatial-models/{spatial_model_id}/review` | Approve / reject with reason | S |
| POST | `/api/v1/clusters/{cluster_id}/expert-scenarios` | Expert-defined alternative configurations | S |

### 3.6 Hydraulic response and uncertainty sets

| Method | Path | Purpose | S/A |
|---|---|---|---|
| POST | `/api/v1/clusters/{cluster_id}/response-scenario-sets` | Generate scenarios: method `theis_t0` (synthetic), `analytical_calibrated_t1`, `modflow6_t2`, `expert_x` | A (S for small T0) |
| GET | `/api/v1/response-scenario-sets/{set_id}` | Scenarios, checks (superposition, consistency) | S |
| GET | `/api/v1/response-scenarios/{scenario_id}` | Full contract ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §10) | S |
| POST | `/api/v1/pumping-tests/{test_id}/analyses` | Fit analytical models; hold-out residuals | A |
| POST | `/api/v1/clusters/{cluster_id}/uncertainty-sets` | Build a set: `scenario`, `box`, `polyhedral`, `budgeted` → runs checks (non-empty, bounded, containment, ensemble violations) | S |
| GET | `/api/v1/uncertainty-sets/{set_id}` | Definition + checks + version | S |

### 3.7 Planning scenarios, optimization, evaluation

| Method | Path | Purpose | S/A |
|---|---|---|---|
| POST | `/api/v1/clusters/{cluster_id}/planning-scenarios` | Create input bundle | S |
| GET/PATCH | `/api/v1/planning-scenarios/{planning_scenario_id}` | Read / edit (draft only) | S |
| POST | `/api/v1/planning-scenarios/{planning_scenario_id}/validate` | Data-quality report; freezes `input_snapshot_hash` when valid | S |
| POST | `/api/v1/optimization-runs` | Run one formulation (`det`, `scn`, `box`, `poly`, `bud`, `fair`, `mp`) with `evaluate` option; 422 if blockers | S or A (size policy) |
| GET | `/api/v1/optimization-runs/{run_id}` | Status, schedule, duals, metrics, explanations, manifest link | S |
| GET | `/api/v1/optimization-runs/{run_id}/manifest` | Immutable manifest (§9) | S |
| POST | `/api/v1/optimization-runs/{run_id}/rerun` | Re-run from manifest; reports reproducibility delta | A |
| POST | `/api/v1/optimization-runs/{run_id}/diagnose` | Elastic infeasibility diagnostic (labelled diagnostic) | S/A |
| POST | `/api/v1/optimization-runs/{run_id}/sweeps` | Parametric sweep (κ, Γ, s_max what-if, τ_cap frontier) | A |
| POST | `/api/v1/evaluations` | Evaluate one or more runs on an evaluation set (hold-out + stress) | S/A |
| GET | `/api/v1/comparisons?run_ids=a,b,c` | Comparison table (blocked if input hashes differ) | S |

### 3.8 Fields, scenes, artifacts (3D)

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/clusters/{cluster_id}/scenes/{scene_key}` | Scene manifest for a context (`scene_key` encodes plan, scenario, realization and time selections) |
| POST | `/api/v1/fields` | Request field generation (kind, plan, scenario, grid) → existing `field_id` if cached, otherwise 202 + job |
| GET | `/api/v1/fields/{field_id}` | KFB/1 manifest (`application/vnd.kuan.kfb+json`) |
| GET | `/api/v1/fields/{field_id}/data` | Binary arrays; `ETag`; gzip/br; `Range` supported |
| POST | `/api/v1/fields/{field_id}/section` | Resample along a polyline → 2D section field |
| GET | `/api/v1/fields/{field_id}/export?format=vti` | VTK XML export |
| GET | `/api/v1/artifacts/{artifact_id}` | Authorised artifact stream |
| GET | `/api/v1/provenance/{object_id}` | Lineage chain ([DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) §9) |

### 3.9 Value of information and decisions (Phase 3)

| Method | Path | Purpose | S/A |
|---|---|---|---|
| GET/POST | `/api/v1/clusters/{cluster_id}/investigation-options` | Candidate actions (generated + human) | S |
| POST | `/api/v1/clusters/{cluster_id}/investigation-options/generate` | Model-driven candidate generation | A |
| POST | `/api/v1/voi-analyses` | EVSI or heuristic priority analysis | A |
| GET | `/api/v1/voi-analyses/{voi_id}` | Results + manifest | S |
| POST | `/api/v1/reviews` | Record review decision or override (`subject_type`, `subject_id`, `decision`, `override_reason`) | S |
| GET | `/api/v1/clusters/{cluster_id}/history` | Timeline of runs, reviews, data changes | S |
| POST | `/api/v1/reports` | Generate report (PDF/HTML/CSV/JSON) for a run or analysis | A |

### 3.10 Jobs and audit

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/jobs/{job_id}` | Status, progress %, stage, result links, error |
| POST | `/api/v1/jobs/{job_id}/cancel` | Cooperative cancel |
| GET | `/api/v1/audit-events` | Auditor/admin; filters by cluster, actor, type, time |

### 3.11 Traceability to dossier API proposals

| Dossier route | v1 resource |
|---|---|
| `POST /scenario/validate` [D1 p.11] | `POST /planning-scenarios/{id}/validate` |
| `POST /optimize/deterministic` [D1] | `POST /optimization-runs` with `formulation: "det"` |
| `POST /optimize/robust` [D1] | `POST /optimization-runs` with `scn`/`box`/`poly`/`bud` |
| `POST /scenario/evaluate` [D1] | `POST /evaluations` |
| `GET /runs/{run_id}` [D1] | `GET /optimization-runs/{run_id}` (+ `/manifest`) |
| `POST /clusters` | `POST /clusters` |
| `POST /wells/import` | `POST /clusters/{id}/imports` |
| `POST /evidence/pumping-tests` | `POST /clusters/{id}/pumping-tests` |
| `POST /hydro-model/validate` | `POST /clusters/{id}/hydro-model/validate` |
| `POST /uncertainty/build` | `POST /spatial-models/{id}/realisation-sets` |
| `POST /response/calibrate` | `POST /clusters/{id}/response-scenario-sets`, `POST /pumping-tests/{id}/analyses` |
| `POST /uncertainty-set/build` | `POST /clusters/{id}/uncertainty-sets` |
| `POST /voi/rank` | `POST /voi-analyses` (preview implemented as `POST /optimization-runs/{run_id}/voi`, §3.12) |
| `POST /reviews/{run_id}` | `POST /reviews` |

### 3.12 Implemented subset (local, as of 2026-12-01)

36 handlers under `/api/v1`, verified by the API tests on SQLite and PostgreSQL. No authentication yet (public synthetic demo only).

| Group | Implemented |
|---|---|
| Platform | `GET /health/live`, `GET /health/ready`, `GET /meta/version` (reports `schema_revision` `0003_m2_cluster_frame`), `GET /problems/{code}`, `GET /audit-events` |
| Clusters | `POST /clusters/demo` (idempotent; also stores the five synthetic demo logs), **`POST /clusters`**, `GET /clusters`, `GET /clusters/{cluster_id}`, `…/wells`, `…/receptors` |
| Response sets | `GET /clusters/{cluster_id}/response-scenario-sets`, `GET /response-scenario-sets/{set_id}` |
| Planning | `GET/POST /clusters/{cluster_id}/planning-scenarios`, `GET/PATCH /planning-scenarios/{ps_id}`, `POST /planning-scenarios/{ps_id}/validate` |
| Optimization | `POST /optimization-runs` (`det`, `scn`, `box`, `bud`, **`poly`**, `fair`), `GET /clusters/{cluster_id}/optimization-runs`, `GET /optimization-runs/{run_id}` (+ `/manifest`), `POST …/rerun`, `POST …/sweeps`, `GET …/report`, `GET /comparisons` |
| Value of information | **`POST /optimization-runs/{run_id}/voi`** |
| 3D | `GET /clusters/{cluster_id}/scenes/{run_id}`, `POST /fields`, `GET /fields/{field_id}` (+ `/data`, `/export`) |
| Geology | **`POST/GET /clusters/{cluster_id}/boreholes`**, **`GET /boreholes/{borehole_id}`**, **`GET /clusters/{cluster_id}/interpolation-readiness`** |

**`POST /clusters`** creates a non-synthetic cluster frame: `{ "name", "crs": "EPSG:<code>", "vertical_datum" }`. The CRS must be a supported EPSG code (4326, 32643, 32644) and the datum one of EGM2008, EGM96, MSL_SOI, WGS84_ELLIPSOID; `KUAN-LOCAL-SYNTH` and `LOCAL_SYNTH` are reserved for the synthetic demo. Errors return `422 validation-error` with rule IDs (V-CRS-01/03, V-VD-01) and nothing is stored. The new cluster has no wells, receptors or response sets yet.

**`POST /clusters/{cluster_id}/boreholes`** body: `name`, `x`, `y` (stored as given, never reprojected), `crs`, `ground_elevation_m`, `vertical_datum`, `total_depth_m`, `intervals[]` (≤ 500: `from_depth_m`, `to_depth_m`, `lithology_code`, `weathering_class`, `fracture_observed`, `water_strike_depth_m`, `source_type`, `confidence`, `interpreter_id`). The record is checked against the cluster's CRS and datum and the boreholes already stored (rules in [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) §9.1). Blockers return `422` with `errors` (and `warnings`) and nothing is stored. `201` returns the borehole with per-interval `lithology_name`, `weathering_name`, `data_class` and `confidence_basis`, a `provenance` summary (`source_types` counts, `reprojected: false`), stored warnings and the cluster's `interpolation_gate` after the new record. `GET` on the collection returns `{ items, interpolation_gate, next_cursor }`.

**`GET /clusters/{cluster_id}/interpolation-readiness`** returns the sample-density gate: `allowed`, `status` (`allowed` | `blocked`), `n_samples`, `n_distinct`, `min_samples` (30), `collinearity_ratio`, `coverage_fraction` with their thresholds, `issues` (V-SD-01…04), `recommendation`, `diagnostic_label`, `crs` and `sample_source_types`.

**`POST /optimization-runs` with `formulation: "poly"`** accepts `options.polyhedral_sets` (one per checkable receptor: `receptor_id`, `well_ids`, `d`, `g`, `unit`), `options.pumping_cost_weight` (λ, default 0) and `options.pumping_cost` (relative $c_i$). Without sets the default ensemble box + pairwise caps is used. Rejected sets return `422 validation-error` with V-POLY-01…04 issues; `polyhedral_sets` with any other formulation is also a `422`. The result carries a `polyhedral` block: set name and source, rows per receptor, maximum $\mathbf 1^{\top}\alpha$, primal worst-case drawdown, method and `vertex_check` (vertices checked and above the limit, per receptor).

**`POST /optimization-runs/{run_id}/voi`** (Phase 3 preview; rate-limited like run creation). Body (all optional):

```json
{ "candidates": [ { "action_id": "inv_A1", "kind": "pumping_test", "well_id": "wel_W2", "receptor_id": "rcp_R2",
                    "rate_m3_per_day": 100, "duration_days": 1, "sigma_m": 0.02, "cost": 20, "cost_unit": "CU" } ],
  "include_generated": false, "rho_m3eq_per_m": 10000, "lr_keep": 0.05, "n_noise": 200, "seed": 20261129,
  "decision_horizon_weeks": 1, "prior_weights": null, "prior_rationale": null, "value_per_m3eq": null, "value_unit": null }
```

* Without `candidates`, the documented demo candidates (on the demo cluster) and the binding-constraint candidates are analysed. `kind` is `pumping_test` or `observation_period` (a logger reading under `pumping_m3_per_week`, default the current robust plan).
* The decision rule is always P-SCN over the credible subset; for a base run of another formulation the response says so in `base_run_note`.
* Response: `status` (`assessed` | `not_assessable` with `reason`), `method` (rule, loss, settings, prior), `prior` (expected loss, shortage, fulfilment, exceedance, plan), `evpi_m3eq_per_week`, ranked `actions` (EVSI ± standard error, share of EVPI, shortage reduction, fulfilment gain, exceedance risk, credible-subset size, predicted range, signal ÷ σ, cost, EVSI per cost unit, `net_value` only with a stated conversion in the same unit, `explanation`, `what_would_change`), `recommendation`, `review_status: "pending_hydrogeologist_review"`, `data_class`, `provenance: "derived"`, `units`, `assumptions`, `limitations`, `analysis_hash` and `computed_at`.
* Errors: `404` unknown run; `422 validation-error` with V-VOI-01 (settings), V-VOI-02 (prior weights) or V-VOI-03 (candidates). Analyses are not stored; an audit event `voi_computed` is (ADR-026).

## 4. Selected schemas (examples)

### 4.1 Create optimization run — request

```json
{
  "planning_scenario_id": "psc_01JD9A0K2M3N4P5Q6R7S8T9V0W",
  "formulation": "scn",
  "uncertainty_set_ids": ["uns_01JD9A1B2C3D4E5F6G7H8J9K0L"],
  "fairness": { "rule": "report_only" },
  "options": { "allow_surplus_pumping": false, "prune_dominated_scenarios": true, "solver_backend": "scipy_highs", "time_limit_s": 20 },
  "evaluate": { "evaluation_set_id": "uns_01JD9A1B2C3D4E5F6G7H8J9K0L", "include_out_of_set_stress": true }
}
```

### 4.2 Optimization run — response (abridged)

```json
{
  "run_id": "run_01JD9A3X4Y5Z6A7B8C9D0E1F2G",
  "status": "completed",
  "solver_status": "optimal",
  "data_class": "synthetic",
  "formulation": "scn",
  "objective_value_m3eq": 509.7,
  "schedule": [
    { "well_id": "wel_W1", "pumping_m3_per_week": 470.6, "unmet_m3_per_week": 0.0, "normalized_shortage": 0.0, "binding_constraints": ["capacity"], "explanation": "W1 is pumping its full requirement within capacity." },
    { "well_id": "wel_W2", "pumping_m3_per_week": 0.0, "unmet_m3_per_week": 460.0, "normalized_shortage": 1.0, "binding_constraints": ["drawdown_limit:rcp_R2:scn_T15_S0.002_H2"], "explanation": "W2 is curtailed because, in scenario T15/S0.002 (expert-assumed connection H2), R2 would exceed its 0.45 m limit." }
  ],
  "receptors": [ { "receptor_id": "rcp_R1", "nominal_drawdown_m": 0.263, "worst_case_drawdown_m": 0.55, "limit_m": 0.55, "margin_m": 0.0, "shadow_price_m3_per_m": 1288.8 } ],
  "metrics": { "demand_fulfilment_pct": 73.59, "total_pumping_m3_per_week": 1670.9, "violation_count": 0, "max_normalized_shortage": 1.0 },
  "limitations": ["Weekly aggregate response; no temporal carry-over", "Synthetic coefficients (Theis T0)"],
  "manifest_url": "/api/v1/optimization-runs/run_01JD9A3X4Y5Z6A7B8C9D0E1F2G/manifest"
}
```

Values shown are the synthetic [CALC-01] results ([MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §13).

### 4.3 Validation report

```json
{
  "planning_scenario_id": "psc_…",
  "valid": false,
  "completeness_pct": 82.5,
  "blockers": [ { "rule_id": "V-RESP-01", "field": "response_scenario[rsc_…].unit", "message": "Coefficient unit must be m_per_m3_per_week" } ],
  "warnings": [ { "rule_id": "V-REC-01", "receptor_id": "rcp_R3", "message": "R3 has no baseline water level; it will be reported as unchecked." } ]
}
```

### 4.4 Job

```json
{ "job_id": "job_…", "kind": "realisation_set", "status": "running", "progress_pct": 42.0, "stage": "simulating realization 42/100",
  "attempt": 1, "max_attempts": 3, "result": null, "error": null, "created_at": "2026-11-29T13:02:11Z" }
```

### 4.5 VOI analysis — request (abridged)

```json
{ "base_run_id": "run_…", "method": "evsi_preposterior", "option_ids": ["inv_A1", "inv_A2"],
  "settings": { "rho_m3eq_per_m": 10000, "sigma_m": 0.02, "credible_ratio": 0.05, "n_noise": 200, "decision_horizon_weeks": 8,
                "priors": { "kind": "equal", "rationale": "Equiprobable realizations under the fitted model" } } }
```

## 5. Contract files

| File | Content |
|---|---|
| `shared/schemas/openapi.json` | Generated OpenAPI 3.1 snapshot (CI fails on undeclared changes) |
| `shared/contracts/kfb-1.0.schema.json` | Field bundle manifest ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §6) |
| `shared/contracts/scene-manifest.schema.json` | Scene composition |
| `shared/contracts/response_scenario.schema.json` | Response-scenario contract |
| `shared/contracts/run_manifest.schema.json` | Run manifest (§9) |

## 6. Status codes

| Code | Use |
|---|---|
| 200 / 201 | Success / created. **An infeasible optimization is a successful run** (`201`, `solver_status: "infeasible"`) |
| 202 | Accepted; job created (`Location: /api/v1/jobs/{job_id}`) |
| 304 | Not modified (ETag) |
| 400 | Malformed request |
| 401 / 403 | Unauthenticated / forbidden (role or consent scope) |
| 404 | Not found (also used for objects the caller may not know exist) |
| 409 | Conflict (duplicate import, state transition invalid) |
| 412 | Precondition failed (ETag mismatch) |
| 413 | Payload too large |
| 422 | Validation or scientific precondition failure (blockers, unbounded uncertainty set, not assessable) |
| 429 | Rate limited |
| 500 / 503 | Server error / dependency unavailable (database not ready) |

## 7. Limits

JSON body ≤ 2 MB; uploads ≤ 50 MB (configurable); field binaries streamed; synchronous request budget 30 s (larger work becomes a job); public demo runs: 10 per IP per hour.

## 8. Caching

Artifacts and field data are content-addressed: `ETag` = SHA-256, `Cache-Control: private, max-age=86400, immutable` for content-hash URLs. Mutable resources use `Cache-Control: no-store` and ETags for revalidation.

## 9. Run manifest (immutable)

Fields (from A8, extended): `run_id`, `created_at`, `cluster_id`, `planning_scenario_id`, `input_snapshot_hash`, `formulation`, `model_version`, `engine_version`, `uncertainty_set_ids` + versions + check results, `response_scenario_set_ids`, `spatial_realisation_ids`, `response_model_version`, `solver_name`, `solver_version`, `solver_options`, `objective_weights`, `fairness_policy`, `random_seeds`, `solver_status`, `output_hash`, `evaluation_set_id`, `metrics`, `limitations`, `data_class`, `reviewer_decision` (filled later in a separate review record). Manifests are stored as JSON artifacts with SHA-256, and are never edited.

## 10. Artifact streaming

`GET /api/v1/artifacts/{id}` and `/fields/{id}/data`: the API authorises by cluster membership and consent scope, then streams from the active `ArtifactStore` (PostgreSQL chunks or the S3 gateway on the private network). Storage URLs are never exposed to browsers ([SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) §6.3).

## 11. Problem types (catalogue excerpt)

| `type` | Title | HTTP |
|---|---|---|
| `/api/v1/problems/validation-error` | Request or data validation failed (`errors[]` with `rule_id`, `field`) | 422 |
| `/api/v1/problems/not-assessable` | Insufficient evidence to run (missing capacity, baseline, unchecked receptors marked) | 422 |
| `/api/v1/problems/uncertainty-set-empty` | Uncertainty set infeasible | 422 |
| `/api/v1/problems/uncertainty-set-unbounded` | Uncertainty set unbounded in a drawdown-increasing direction | 422 |
| `/api/v1/problems/comparison-input-mismatch` | Plans built from different inputs | 409 |
| `/api/v1/problems/consent-scope` | Data not shareable under the consent scope | 403 |
| `/api/v1/problems/precondition-failed` | ETag mismatch | 412 |
| `/api/v1/problems/rate-limited` | Too many requests | 429 |
| `/api/v1/problems/dependency-unavailable` | Database or artifact store unavailable | 503 |

Example:

```json
{ "type": "/api/v1/problems/uncertainty-set-unbounded", "title": "Uncertainty set is unbounded", "status": 422,
  "detail": "U for receptor R1 is unbounded in the direction of alpha[R1,W2]; robust drawdown would be unbounded.",
  "instance": "/api/v1/clusters/clu_…/uncertainty-sets", "receptor_id": "rcp_R1", "request_id": "req_…" }
```

## Related documents

[DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) · [DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md) · [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) · [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) · [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) · [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md)
