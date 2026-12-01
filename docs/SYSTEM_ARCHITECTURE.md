# 04 — System Architecture

| Field | Value |
|---|---|
| Document | `docs/SYSTEM_ARCHITECTURE.md` (04 of 34) |
| Status | Draft v0.2 — target architecture. A local subset is implemented (§8.1); deployment on Render is not authorised |
| Last updated | 2026-12-01 |
| Owner (role) | Backend/integration lead (architecture owner) |
| Decisions | [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) |

## 1. Architectural principles

From the team's design principles and the user directive:

1. **Evidence-first**: every parameter carries source, unit, time, uncertainty and reviewer.
2. **Separation of concerns**: geology/spatial uncertainty, hydraulic response, optimization and UI are separate modules. The scientific engine is a pure Python package independent of web frameworks and the frontend.
3. **Human approval**: interpretations, thresholds, spatial models and recommendations require authorised review.
4. **Reproducibility**: immutable run manifests (inputs hash, versions, seeds, solver settings).
5. **Graceful refusal**: insufficient data, uncheckable constraints and infeasibility are first-class outcomes.
6. **Modular monolith + background worker**: no microservices before they are needed.
7. **Render-only runtime**: every deployed component runs on Render; no external runtime services (no CDNs for fonts or libraries, no SaaS analytics, no external object storage).
8. **The frontend never computes science**: the browser renders artifacts and runs only display arithmetic (for example A − B differences of fields already computed by the engine).

## 2. System context

```mermaid
flowchart TB
  subgraph Users
    F[Facilitator]:::u
    P[Participant / farmer]:::u
    H[Hydrogeologist / reviewer]:::u
    A[Admin / auditor]:::u
    J[Public viewer / jury - synthetic demo]:::u
  end
  subgraph Render["Render (all runtime infrastructure)"]
    WEB["kuan-web<br/>Static Site (React/Vite, CDN)"]
    API["kuan-api<br/>Web Service (FastAPI)"]
    WRK["kuan-worker<br/>Background Worker (Docker: Python + MODFLOW 6)"]
    DB[("kuan-db<br/>Render Postgres 18 + PostGIS")]
    OBJ[("kuan-objects<br/>Private Service: S3 gateway + disk<br/>(full configuration)")]
  end
  GH["GitHub repository<br/>(source control only)"]
  Users -->|HTTPS| WEB
  WEB -->|"/api/* (same-origin rewrite or CORS)"| API
  API -->|private network| DB
  WRK -->|private network| DB
  API -->|private network, S3 API| OBJ
  WRK -->|private network, S3 API| OBJ
  GH -.->|build on push| WEB & API & WRK & OBJ
  classDef u fill:#1A2128,stroke:#45B8AC,color:#EDEAE2
```

Constraints from Render (verified): static sites are not on the private network, browsers cannot reach private services, workers send but do not receive private traffic, and a persistent disk is attached to exactly one service instance ([RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §2). Consequently, all browser access to data and artifacts goes through `kuan-api`.

## 3. Logical architecture

```mermaid
flowchart LR
  subgraph Presentation [apps/web]
    LP[Landing + R3F hero]
    SHELL[App shell + routes]
    V3D[Aquifer 3D: VTK.js SceneController]
    FEAT[Feature screens]
  end
  subgraph Application [services/api]
    AUTH[Auth + RBAC]
    VAL[Validation orchestration]
    ORCH[Run/Job orchestration]
    ART[Artifact proxy + ETag]
    AUD[Audit]
  end
  subgraph Domain [engine: kuan_engine]
    HYD[hydrogeology]
    SPA[spatial_uncertainty]
    HRM[hydraulic_response]
    UNS[uncertainty_sets]
    OPT[optimization]
    TMP[temporal_response]
    VOI[value_of_information]
    EVA[evaluation]
    FLD[fields: KFB/1 serialisation]
    REP[reporting]
  end
  subgraph Execution [services/worker]
    JOBS[Job runner]
    MF6[MODFLOW 6 adapter]
  end
  subgraph Data
    PG[(PostgreSQL + PostGIS)]
    AS[(Artifact store)]
  end
  Presentation --> Application --> Domain
  Application --> PG
  ORCH --> PG
  JOBS --> Domain
  JOBS --> PG
  JOBS --> AS
  ART --> AS
  MF6 --> JOBS
```

### 3.1 Module responsibilities (logical modules)

| Logical module | KUAN package / service | Responsibility |
|---|---|---|
| Cluster & participant registry | `services/api` routers + DB | Clusters, participants, consent, roles |
| Evidence ingestion | `services/api` (upload) + `worker` (parse jobs) | Files, normalisation, provenance |
| Data validator | `kuan_engine.validation` (pure) + API orchestration | Units, CRS, time, ranges, duplicates, completeness |
| Hydrogeology workspace | `kuan_engine.hydrogeology` + UI | Units, interpretation rules, sections |
| Spatial uncertainty engine | `kuan_engine.spatial_uncertainty` (GSTools) | Variograms, conditional simulation, diagnostics |
| Hydraulic response engine | `kuan_engine.hydraulic_response` (+ MODFLOW adapter in worker) | α and kernels, calibration, consistency checks |
| Uncertainty-set builder | `kuan_engine.uncertainty_sets` | Scenario, box, polyhedral and budgeted sets; checks |
| Nominal / robust optimizer | `kuan_engine.optimization` (HiGHS) | P-DET, P-SCN, P-BOX, P-POLY, P-BUD, P-FAIR, P-ELASTIC |
| Scenario evaluator | `kuan_engine.evaluation` | Hold-out and stress evaluation, metrics |
| Value-of-information planner | `kuan_engine.value_of_information` | EVSI, heuristic score, candidate generation |
| Explanation & reporting | `kuan_engine.reporting` + UI | Plain-language explanations, reports |
| Run audit & reproducibility | API + DB + manifests | Immutable manifests; re-run; review decisions |

## 4. Physical architecture (Render)

| Service | Render type | Runtime | Plan (full config) | Purpose |
|---|---|---|---|---|
| `kuan-web` | Static Site | static (Vite build) | Free (CDN) | Landing + SPA |
| `kuan-api` | Web Service | Python 3.13 (native) | `1c-2g` | REST API, auth, validation, small solves, artifact proxy |
| `kuan-worker` | Background Worker | Docker (Python 3.13 + MODFLOW 6.8.2) | `1c-2g` | Long jobs: spatial, response, ensembles, VOI, field generation, imports |
| `kuan-db` | Render Postgres | PostgreSQL 18 + PostGIS | `0.5c-1g`, 10 GB | System of record + job queue |
| `kuan-objects` | Private Service + persistent disk | Docker (Versity S3 Gateway v1.11.0) | `0.5c-512mb` + 10 GB disk | Artifact store (full config) |

The low-cost demonstration configuration removes `kuan-objects` (artifacts in PostgreSQL) and can run jobs inline in the API. Full details, costs and the Blueprint are in [RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md).

## 5. Key data flows

### 5.1 Validate and run a small plan (synchronous)

```mermaid
sequenceDiagram
  participant U as Browser
  participant API as kuan-api
  participant ENG as kuan_engine
  participant DB as Postgres
  U->>API: POST /api/v1/planning-scenarios/{id}/validate
  API->>DB: load scenario + referenced records
  API->>ENG: validate(bundle)
  ENG-->>API: quality report (blockers, warnings, completeness)
  API-->>U: 200 report
  U->>API: POST /api/v1/optimization-runs {formulation: "scn", evaluate: true} (Idempotency-Key)
  API->>API: estimate size (|I|,|J|,|Ω|) → small ⇒ inline
  API->>ENG: build LPProblem → solve (HiGHS) → evaluate
  ENG-->>API: schedule, duals, metrics, explanations
  API->>DB: persist run + manifest + outputs (transaction)
  API-->>U: 201 run (status optimal)
```

### 5.2 Large or long work (asynchronous job)

```mermaid
sequenceDiagram
  participant U as Browser
  participant API as kuan-api
  participant DB as Postgres (jobs table)
  participant W as kuan-worker
  participant AS as Artifact store
  U->>API: POST /api/v1/clusters/{id}/spatial-models/{sm}/realisation-sets
  API->>DB: INSERT job (queued) + 202 Location: /api/v1/jobs/{job_id}
  W->>DB: SELECT … FOR UPDATE SKIP LOCKED (claim job)
  W->>W: run engine task (heartbeat, progress)
  W->>AS: put artifacts (KFB/1, realizations)
  W->>DB: results + status succeeded
  U->>API: GET /api/v1/jobs/{job_id} (poll with backoff)
  API-->>U: succeeded + result links
```

### 5.3 Spatial → response → robust allocation (Phase 2 bridge)

`spatial_model (approved)` → realization set (job) → for each realization: parameter set θ → response operator (analytical or MODFLOW job) → `response_scenario` records + checks → `uncertainty_set` (scenario formulation, optional reduction) → planning scenario → robust run → full-ensemble evaluation. This implements (Figure 3), with typed contracts at each hand-off ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §10).

### 5.4 3D scene load

`GET /api/v1/clusters/{id}/scenes/{scene_key}` returns the scene manifest (layers → field IDs, legends, data classes). The browser then fetches the KFB/1 manifests and binaries in parallel (`ETag`, gzip/br) and the VTK.js `SceneController` builds the layers. Fields are generated by the worker or API at run time and cached as artifacts keyed by content hash ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §6).

### 5.5 Value of information (Phase 3)

Base plan + ensemble + candidate actions → VOI job (preposterior loop with credible-subset caching) → `voi_analysis` results + manifest → hydrogeologist review → published ranking ([PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) §5).

## 6. Processing model

### 6.1 Sync versus async policy

| Work | Path | Rule |
|---|---|---|
| Validation of a planning scenario | Sync | Always; O(records) |
| LP solve | Sync if estimated rows × columns ≤ 50,000 and no parametric sweep; else job | Estimate from \|I\|, \|J\|, \|Ω\|, \|T\| |
| Evaluation on ≤ 200 scenarios | Sync (with solve) | |
| Parametric sweeps (> 20 solves), fairness frontier | Job | |
| Spatial fitting and simulation | Job | |
| MODFLOW runs, kernel extraction | Job (worker only — binary present) | |
| VOI analyses | Job | |
| Field generation (3D) | Sync for ≤ 128² surfaces; job otherwise | Cached by input hash |
| File imports | Job | Parsing and validation |

The API enforces a 30 s budget for synchronous requests and converts overruns to jobs, returning a `202` + job.

### 6.2 Job execution abstraction

```python
class JobExecutor(Protocol):
    def submit(self, kind: str, payload: dict, *, idempotency_key: str | None) -> JobRef: ...
    def status(self, job_id: str) -> JobStatus: ...
    def cancel(self, job_id: str) -> None: ...
```

| Implementation | Use |
|---|---|
| `InlineExecutor` | Local development and the low-cost demo (runs in a bounded thread pool inside the API; size limits enforced) |
| `PostgresQueueExecutor` (**default**) | The `job` table with `SELECT … FOR UPDATE SKIP LOCKED`; worker leases with `locked_until` heartbeats; retries with exponential backoff (max 3); dead-letter status `failed` with error JSON |
| `RenderWorkflowsExecutor` (future) | Fan-out of embarrassingly parallel tasks (VOI Monte Carlo, ensemble kernels). It cannot run the Docker-packaged MODFLOW binary, because Workflows support only Python and Node native runtimes and no Docker fields ([RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §6) |

Job guarantees: at-least-once execution. Handlers are **idempotent** (output keyed by input hash; writes upsert). Cancellation is cooperative (checked between steps). Progress is stored as `progress_pct` + `stage`.

### 6.3 Artifact storage abstraction

```python
class ArtifactStore(Protocol):
    def put(self, data: bytes | BinaryIO, *, content_type: str, kind: str) -> ArtifactRef: ...  # content-addressed (sha256)
    def open(self, ref: ArtifactRef) -> BinaryIO: ...
    def delete(self, ref: ArtifactRef) -> None: ...
```

| Implementation | Configuration | Notes |
|---|---|---|
| `PostgresArtifactStore` | Low-cost demo | `bytea` chunks (≤ 1 MB per row) in `artifact_chunk`; max 64 MB per artifact; included in database backups |
| `S3ArtifactStore` | Full | boto3 to `kuan-objects` (Versity S3 Gateway) over the private network; bucket `kuan-artifacts`; checksum verified on read |

The browser never receives storage URLs. `GET /api/v1/artifacts/{id}` and the field endpoints stream bytes after authorisation, with `ETag` and `Cache-Control: private, max-age=…` ([API_SPECIFICATION.md](API_SPECIFICATION.md) §10).

## 7. Cross-cutting concerns

| Concern | Approach |
|---|---|
| Configuration | `pydantic-settings` 2.16.3; environment variables only ([.env.example](../.env.example)) |
| Logging | `structlog` 26.1.0 JSON logs with `request_id`, `job_id`, `run_id`, `user_role` (never PII) to Render logs |
| Errors | RFC 9457 problem details (`application/problem+json`) with stable `type` URIs |
| Auth and RBAC | Session-based authentication (`HttpOnly` cookie, same-site via rewrite or custom domains; bearer fallback) + role checks per route ([SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §4) |
| Audit | Append-only `audit_event` for imports, edits, model changes, runs, reviews and overrides |
| Time | UTC storage, timezone-aware; display Asia/Kolkata |
| i18n | String catalogue in the frontend; Kannada planned |
| Health | `/api/v1/health/live`, `/api/v1/health/ready` (DB check) — Render health check uses `ready` |
| Observability | Render service metrics and logs; job metrics table (durations, failures); no third-party APM (Render-only) |

## 8. Repository structure (final)

Refines the hypothesis in the user directive (§11):

```text
KAJUKATLI/
├── apps/
│   └── web/                         # React 19 + TS + Vite 8 + Tailwind 4
│       ├── public/                  # static assets (fonts bundled via packages; poster image)
│       └── src/
│           ├── app/                 # providers, router (React Router 8), shell
│           ├── routes/              # route modules (landing, app/*)
│           ├── features/
│           │   ├── landing/         # R3F hero, ENTER KUAN transition
│           │   ├── overview/        # (dashboard)
│           │   ├── aquifer-3d/      # VTK.js SceneController, layers, inspector
│           │   ├── wells/  evidence/  hydrogeology/  spatial-uncertainty/
│           │   ├── hydraulic-response/  scenarios/  optimization/  compare/
│           │   ├── value-of-information/  reports/  settings/
│           ├── components/          # design-system components
│           ├── services/            # API client (generated types), query hooks
│           ├── stores/              # Zustand slices
│           ├── styles/              # tokens.css (@theme), globals
│           └── types/
├── services/
│   ├── api/                         # FastAPI app (package kuan_api)
│   │   ├── kuan_api/  (routers, auth, deps, schemas, db, artifacts, jobs)
│   │   └── alembic/                 # migrations
│   └── worker/                      # package kuan_worker (job runner, MODFLOW adapter)
│       └── Dockerfile
├── engine/
│   └── kuan_engine/                 # pure scientific package (no FastAPI imports)
│       ├── validation/  hydrogeology/  spatial_uncertainty/  hydraulic_response/
│       ├── uncertainty_sets/  optimization/  temporal_response/
│       ├── value_of_information/  evaluation/  fields/  reporting/
├── shared/
│   ├── contracts/                   # JSON Schemas: KFB/1, scene manifest, response scenario, run manifest
│   └── schemas/                     # generated OpenAPI snapshot (openapi.json) for TS type generation
├── data/
│   ├── synthetic/                   # five-well demo (Phase 1), synthetic-truth geology (Phase 2) — generated, labelled
│   └── examples/                    # CSV templates
├── docs/                            # this documentation set
├── tests/                           # cross-package: integration, end_to_end, scientific, mathematical
├── infra/
│   └── render/                      # objects-service Dockerfile, ops scripts, env templates (no secrets)
├── scripts/                         # dev tooling (codegen, seed synthetic data, export snapshot)
├── .github/workflows/               # CI (lint, type, tests, build); no deployment to non-Render targets
├── render.yaml                      # Render Blueprint (repository root = Render default location)
├── pyproject.toml / uv.lock         # uv workspace: engine, services/api, services/worker
├── package.json / package-lock.json # npm workspace root for apps/web
├── .python-version (3.13)  .node-version (22)
├── CLAUDE.md  README.md  .env.example
```

Unit tests live next to each package (`engine/tests`, `services/api/tests`, `apps/web/src/**/*.test.tsx`). Cross-cutting suites live in `/tests`.

### 8.1 As built (local, 2026-12-01)

The implemented subset is smaller and flatter than the target structure above:

```text
apps/web/                 React 19.3.1 + TS 6.0.3 + Vite 8.4.0 + Tailwind 4.3.5; React Router 8 (lazy, retryable route chunks)
  src/app/                shell, error boundaries, retryable imports
  src/routes/             Landing, Overview, Scenarios, Optimization, Compare, Aquifer, Evidence (+ loaders)
  src/features/           landing/ (R3F hero, Ambient Aquifer background), aquifer-3d/ (VTK.js SceneController, 2D plan),
                          optimization/ (P-POLY vertex verification), evidence/ (boreholes, gate, VOI ranking)
  src/lib/                API client (live and snapshot modes), hand-written types, TanStack Query hooks, Zustand store
  public/media/ambient/   local background video (WebM/MP4, landscape and portrait) and stills, with their licence note
  e2e/                    Playwright suites (ambient, app, hero, J1, M2, resilience)
services/api/kuan_api/    FastAPI app: main (routes, request models), service, db (SQLAlchemy), migrations (Alembic 0001–0003)
engine/kuan_engine/       pure package: domain, units, validation, bundle, evaluation, explain, fields,
                          response/ (Theis T0, scenarios), optimization/ (formulations, LP, polyhedral),
                          geology/ (boreholes, sample-density gate), voi.py, synthetic/ (demo cluster, hero scene)
experiments/m0/           M0 worked examples ([CALC-01], [CALC-02]) and the renderer benchmark harness
scripts/                  dev, smoke, hero-scene export, offline snapshot
```

Not built yet: `services/worker`, `shared/contracts` and `shared/schemas` (empty placeholder folders), `data/`, `infra/render`, a root `tests/` suite, `render.yaml`, generated client types, PostGIS columns, the job queue and object storage. All jobs run inside the API process (status document §9.4).

## 9. Technology stack (pinned candidates)

Versions were verified on 2026-11-29 from the npm and PyPI registries. They are re-verified when implementation starts, and licences are listed in [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) §5.

| Layer | Choice (version) |
|---|---|
| Frontend runtime | React 19.3.1, React Router 8.5.3 (data mode), Vite 8.4.0, TypeScript 6.0.3 (TS 7.0.2 exists, but typescript-eslint 8.74 supports < 6.1), Tailwind CSS 4.3.5 |
| 3D | `@kitware/vtk.js` 38.1.0 (workspace); three 0.187.0 + `@react-three/fiber` 9.8.2 + `@react-three/drei` 10.7.9 (+ `@react-three/postprocessing` 3.2.2 optional) (hero) |
| Motion and charts | motion 14.14.0; `@observablehq/plot` 0.6.19 |
| State and data | zustand 5.1.0; `@tanstack/react-query` 5.108.4; openapi-typescript 7.13.0; fflate 0.8.3 |
| Backend | Python 3.13; FastAPI 0.165.0; uvicorn 0.55.0; pydantic 2.14.4; pydantic-settings 2.16.3; SQLAlchemy 2.1.9; Alembic 1.20.1; psycopg 3.3.9; GeoAlchemy2 0.21.0 |
| Science | NumPy 2.5.5; SciPy 1.18.1; pandas 3.1.1; highspy 1.16.0; GSTools 1.7.0; PyKrige 1.7.3; FloPy 3.12.0; MODFLOW 6.8.2 (binary); shapely 2.2.0; pyproj 3.8.0; Pyomo 6.11.0 (optional, research only) |
| Storage | Render Postgres 18 + PostGIS; Versity S3 Gateway v1.11.0 (full config); boto3 1.44.13 |
| Testing | pytest 9.2.0; hypothesis 6.170.24; vitest 5.1.2; `@testing-library/react` 16.3.3; `@playwright/test` 1.65.1 |
| Quality | ruff 0.17.6; mypy 2.4.1; eslint 10.16.0; typescript-eslint 8.74.0 |

**As used (verified against the manifests on 2026-12-01)**: every pinned package the code uses matches its pin above (React 19.3.1, React Router 8.5.3, Vite 8.4.0, TypeScript 6.0.3, Tailwind 4.3.5, VTK.js 38.1.0, three 0.187.0, `@react-three/fiber` 9.8.2, motion 14.14.0, Observable Plot 0.6.19, zustand 5.1.0, TanStack Query 5.108.4, Vitest 5.1.2, Playwright 1.65.1, ESLint 10.16.0, typescript-eslint 8.74.0; Python 3.13.18, FastAPI 0.165.0, uvicorn 0.55.0, pydantic 2.14.4, pydantic-settings 2.16.3, SQLAlchemy 2.1.9, Alembic 1.20.1, psycopg 3.3.9, NumPy 2.5.5, SciPy 1.18.1, highspy 1.16.0, pytest 9.2.0, hypothesis 6.170.24, ruff 0.17.6, mypy 2.4.1). Not used yet: `@react-three/drei`, `@react-three/postprocessing`, openapi-typescript, GeoAlchemy2, pandas, GSTools, PyKrige, FloPy, MODFLOW, shapely, pyproj, Pyomo, boto3 and the S3 gateway; `fflate` is present only as a transitive dependency.

## 10. Scalability and limits

* One API instance at first. Render Postgres plans allow 100 connections, so the API uses a pool of 10 and the worker 4.
* The worker runs 1 job concurrently per CPU (configurable). MODFLOW jobs parallelise across realizations with a process pool sized to the plan's CPUs.
* A persistent disk prevents scaling and zero-downtime deploys **for that service only** (`kuan-objects`), which is acceptable for an internal artifact store ([RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §5).
* Multi-cluster tenancy (a later multi-cluster stage) is supported by `cluster_id` scoping on every query. Stronger isolation is deferred until after pilots.

## Related documents

[ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) · [API_SPECIFICATION.md](API_SPECIFICATION.md) · [DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md) · [RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) · [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) · [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md)
