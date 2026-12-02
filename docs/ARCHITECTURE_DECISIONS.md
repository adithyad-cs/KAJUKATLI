# 05 — Architecture Decision Records

| Field | Value |
|---|---|
| Document | `docs/ARCHITECTURE_DECISIONS.md` (05 of 34) |
| Status | Decisions accepted for implementation. ADR-001…ADR-022 are the M0 baseline; ADR-023/024 (M1) and ADR-025/026 (M2, Phase 3 preview) record implementation decisions. Many are implemented locally ([PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §2); ratification by the team leader is pending |
| Last updated | 2026-12-01 |
| Owner (role) | Architecture owner (backend/integration lead) with workstream leads |

Format: Context → Decision → Alternatives considered → Consequences → Evidence. Status values are `Accepted`, `Accepted (provisional)` (pending a named benchmark or spike) and `Proposed`. "Accepted" means accepted into the M0 documentation baseline; **ratification by the team leader is pending** at the M0 review ([PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §5).

---

### ADR-001 — Modular monolith plus background worker

* **Context**: small team, tight schedule, scientific workloads with long-running jobs. The earlier design work favoured a modular monolith with background workers and no microservices until they are needed.
* **Decision**: one FastAPI service (`kuan-api`), one job worker (`kuan-worker`) and one pure scientific package (`kuan_engine`) shared by both.
* **Alternatives**: microservices per domain (rejected: operational overhead, cross-service consistency); serverless functions (rejected: no Render equivalent for long scientific jobs except Workflows, see ADR-007).
* **Consequences**: simple deployment; clear module boundaries enforced by package structure and import rules (`kuan_engine` must not import web frameworks).
* **Status**: Accepted.

### ADR-002 — Render-only runtime infrastructure

* **Context**: user mandate — all deployed runtime infrastructure on Render. No Vercel, Supabase, Neon, AWS S3, Cloudflare R2, Firebase or Railway.
* **Decision**: Static Site (web), Web Service (API), Background Worker (jobs), Render Postgres (database), and a Private Service with a persistent disk (artifact store, full configuration). GitHub is used only for source control.
* **Consequences**: no third-party CDNs (fonts and libraries are bundled), no external analytics, no Cesium ion (ADR-004), and no external object storage (ADR-008). Backups also live on Render, supplemented by periodic manual exports ([RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §9).
* **Evidence**: Render docs read 2026-11-29 ([RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md)).
* **Status**: Accepted.

### ADR-003 — Monorepo layout, Blueprint at the repository root

* **Context**: one product across web, API, worker and engine; Render Blueprints default to `render.yaml` in the repository root (customisable at setup).
* **Decision**: monorepo per [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) §8, with `render.yaml` at the root, `rootDir` and `buildFilter` per service, a uv workspace for Python, and an npm workspace for the web app.
* **Alternatives**: `infra/render/render.yaml` with a custom path (rejected: an extra manual setup step and drift risk); polyrepo (rejected: contract drift).
* **Consequences**: build filters prevent unrelated rebuilds; shared contracts are versioned together.
* **Status**: Accepted.

### ADR-004 — 3D architecture: R3F hero + VTK.js scientific workspace

* **Context**: priority #1 is model-driven scientific 3D; priority #3 is a cinematic hero. Isolated benchmarks showed comparable raymarching cost, with VTK.js providing native scientific features (clipping, transfer functions, marching cubes, pickers, widgets, scalar bars) and three.js/R3F providing art direction and post-processing ([3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) §4–5).
* **Decision**: React Three Fiber (three r187) for the landing hero; VTK.js 38.1.0 for the workspace; one active WebGL2 context at a time, with explicit disposal on route change.
* **Alternatives**: R3F everywhere (weighted score 3.55; rebuilds scientific tooling); VTK.js everywhere (3.75; weak hero); deck.gl or Cesium (2.40; no volume rendering; Cesium ion runtime dependency).
* **Consequences**: two rendering libraries, but each is lazy-loaded in its own route chunk. The hero carries no scientific data.
* **Status**: **Accepted (provisional)** — B-3D-01…07 on real hardware must pass ([BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §3).

### ADR-005 — Field data format KFB/1 (+ VTI export)

* **Context**: the browser needs fast ingestion of scalar fields with provenance.
* **Decision**: a JSON manifest plus raw little-endian Float32 arrays (optional Uint16 quantisation for large display-only volumes), HTTP-compressed, with ETag = SHA-256; a `.vti` export endpoint for interoperability.
* **Alternatives**: VTK XML at runtime (parse overhead), glTF (no scalar semantics), Zarr/NetCDF in the browser (tooling weight).
* **Consequences**: requires a JSON Schema (`shared/contracts/kfb-1.0.schema.json`) and a small reader in the `SceneController`.
* **Status**: Accepted.

### ADR-006 — PostgreSQL (Render Postgres) + PostGIS as the system of record

* **Context**: the source dossiers propose SQLite/JSON for the prototype and PostgreSQL + PostGIS for the pilot [D1 p.10]. Render service filesystems are ephemeral (changes are lost on redeploy or restart unless written to a persistent disk).
* **Decision**: Render Postgres (PostgreSQL 18) from day one, with the PostGIS extension for geometries (EPSG:32643) and spatial queries, and Alembic migrations. Local development uses a PostGIS container.
* **Alternatives**: SQLite on a persistent disk (rejected: blocks API scaling and zero-downtime deploys, and gives weaker concurrency); JSON files (rejected: no integrity or audit).
* **Consequences**: free Postgres expires after 30 days, so paid plans are used for anything persistent ([RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §3).
* **Status**: Accepted.

### ADR-007 — Job execution: PostgreSQL-backed queue + Docker background worker

* **Context**: long jobs (spatial simulation, MODFLOW, VOI). Render options verified on 2026-11-29:
  * **Workflows**: no beta label; Python and TypeScript SDKs; runs up to 24 h; retries; `flex` billing $0.20/CPU-h + $0.05/GB-h. Workflows support only `node` and `python` runtimes, accept **no Docker fields**, and are not supported in preview environments.
  * **Background Workers**: Docker supported; paid only.
  * **Key Value**: Valkey 8, with `noeviction` recommended for queues; free tier has no persistence.
* **Decision**: a `job` table in PostgreSQL with `SELECT … FOR UPDATE SKIP LOCKED`, leases, heartbeats, retries and idempotent handlers, consumed by a Docker background worker that contains the MODFLOW 6.8.2 binary. A `JobExecutor` abstraction allows an `InlineExecutor` (demo) and a future `RenderWorkflowsExecutor` for fan-out tasks that do not need MODFLOW.
* **Alternatives**:
  * Celery/RQ on Key Value (rejected: an extra paid datastore and a second source of truth for job state).
  * Workflows as the primary executor (rejected for now: no Docker, so the MODFLOW binary would need build-time download on the native runtime; vendor lock-in of orchestration; benefits matter mainly at fan-out scale).
* **Consequences**: one datastore holds both state and queue; the queue scales adequately for KUAN's job volume (tens to hundreds of jobs per day).
* **Status**: Accepted.

### ADR-008 — Artifact storage: Postgres store (demo) / Versity S3 Gateway on Render (full); MinIO rejected

* **Context**: large artifacts (realizations, field bundles, reports) need durable storage on Render. A Render disk attaches to a single service and is unreachable from other services, builds or pre-deploy steps.
* **Evidence on candidates** (checked 2026-11-29):
  * **MinIO** community repository: README states "THIS REPOSITORY IS NO LONGER MAINTAINED"; source-only distribution; legacy binaries not updated; repository **archived on 2026-04-25** (read-only); AGPL-3.0.
  * **Versity S3 Gateway**: v1.11.0 (2026-11-06), Apache-2.0; S3 API over a POSIX directory; single binary; the README states it is production-ready.
  * **SeaweedFS**: 4.55 (2026-11-23), Apache-2.0; `weed mini` single-node mode, "fine for single-node production" per its README, but its admin UI needs securing.
  * **RustFS**: 1.0.7 (2026-11-26), Apache-2.0; newer project.
* **Decision**:
  * **Demo configuration**: `PostgresArtifactStore` (chunked `bytea`; ≤ 64 MB per artifact; covered by database PITR).
  * **Full configuration**: `S3ArtifactStore` against **Versity S3 Gateway** running as a Render **Private Service** (Docker) with a persistent disk at `/data`, reached over the private network with access keys from environment variables.
  * SeaweedFS is the documented fallback; RustFS is on watch.
* **Alternatives**: MinIO (rejected: unmaintained and archived; security-patch risk); AIStor Free (rejected for now: proprietary licence terms not reviewed); external S3 or R2 (rejected by ADR-002).
* **Consequences**: the objects service has brief downtime on deploy (disk) and cannot scale horizontally. Daily disk snapshots are retained for 7 days. The browser accesses artifacts only through the API.
* **Status**: Accepted.

### ADR-009 — Charts: Observable Plot

* **Context**: scientific 2D charts (schedules, margins, distributions, variograms, frontiers) with typographic control and small payloads. The dossiers proposed Plotly [D1 p.10].
* **Decision**: `@observablehq/plot` 0.6.19 (ISC), lazy-loaded per screen.
* **Alternatives**: Plotly.js (`dist-min` 6.18 MB unpacked; heavy and hard to style coherently); ECharts (capable, but less aligned with grammar-of-graphics annotation needs); Recharts (limited scientific primitives).
* **Consequences**: interactivity (tooltips, brushing) needs light custom code; tables provide accessible equivalents.
* **Status**: Accepted.

### ADR-010 — Motion library: Motion (not GSAP)

* **Context**: DOM animation and reduced-motion support. GSAP is now free under Webflow's proprietary "Standard No Charge" licence, which includes prohibited uses and termination clauses (licence page read 2026-11-29).
* **Decision**: Motion 14.14.0 (MIT) with `MotionConfig reducedMotion="user"`; R3F `useFrame` + maath for 3D.
* **Alternatives**: GSAP (strong tooling, but a proprietary licence and duplicated capability); CSS-only (insufficient for orchestrated sequences).
* **Status**: Accepted.

### ADR-011 — LP solver: HiGHS via SciPy (primary) + highspy (diagnostics); Pyomo optional

* **Context**: the dossiers propose Pyomo + HiGHS [D1 p.10]; the user asked for SciPy HiGHS, Pyomo and HiGHS to be evaluated.
* **Decision**: build canonical matrices in `kuan_engine` with row and column metadata; solve with `scipy.optimize.linprog(method="highs")` (duals via `ineqlin.marginals`); use `highspy` 1.16.0 for ranging, diagnostics and cross-checking in tests. Pyomo 6.11.0 is allowed in research notebooks only.
* **Alternatives**: Pyomo on the runtime path (rejected: heavier dependency, slower cold starts, little benefit for matrix-shaped LPs); commercial solvers (unnecessary).
* **Status**: Accepted.

### ADR-012 — Default robust formulation: finite-scenario (P-SCN)

* **Context**: auditability; Phase 2 produces ensembles; budgeted sets can fail the documented ensemble ([CALC-01]: Γ = 2 violated 5 of 18 scenarios).
* **Decision**: P-SCN is the default. P-BOX and P-POLY (with dualisation checks) are available. P-BUD is allowed only with an ensemble violation check.
* **Status**: Accepted.

### ADR-013 — Response operator tiers; MODFLOW 6 optional in Phase 2–3

* **Context**: D1 excludes a calibrated 3D twin or full MODFLOW model from the MVP [D1 p.12]; MODFLOW stays optional in the source dossiers; the user requires a model-driven 3D workspace and an evaluation of MODFLOW.
* **Decision**: T0 analytical (synthetic, labelled) in Phase 1 drives the optimizer **and** the 3D drawdown fields; T1 calibrated analytical and T2 MODFLOW 6.8.2 via FloPy 3.12 follow in Phase 2–3 in the worker; T3 deconvolution in Phase 3.
* **Consequences**: the Phase 1 3D view shows depth-averaged analytical fields (labelled); true layered 3D fields arrive with T2.
* **Status**: Accepted.

### ADR-014 — Authentication and session transport

* **Context**: the static site and API live on different `onrender.com` subdomains (cross-site for cookies; `onrender.com` is treated as a public suffix — assumption A-T04, to verify). A static-site rewrite can target a full public URL, but the handling of POST, `Set-Cookie` and headers is undocumented.
* **Decision**:
  1. **SPIKE-01 / B-DEP-01**: verify a `/api/*` rewrite to the API. If it passes, use same-origin `HttpOnly; Secure; SameSite=Lax` session cookies.
  2. Otherwise, use **custom domains** under one registrable domain (e.g. `app.<domain>` and `api.<domain>`) with `SameSite=Lax` cookies and credentialed CORS restricted to the web origin.
  3. If neither is available at event time: short-lived bearer tokens held in memory, with a refresh endpoint.
  4. A **public read-only demo mode** for the synthetic cluster requires no login.
* **Status**: Accepted (provisional, pending SPIKE-01).

### ADR-015 — Runtime pins: Python 3.13, Node 22, TypeScript 6.0

* **Context**: NumPy 2.5, SciPy 1.18, FloPy 3.12 and pyproj 3.8 need Python ≥ 3.12; Render's default for new services is Python 3.14.10; TypeScript 7.0.2 exists but typescript-eslint 8.74 supports `typescript <6.1.0`; vtk.js development needs Node ≥ 22.
* **Decision**: Python 3.13 (`.python-version`), Node 22 (`.node-version`), TypeScript 6.0.3.
* **Status**: Accepted (re-verify at implementation start).

### ADR-016 — Self-hosted fonts and no third-party scripts

* **Decision**: Fontsource packages (OFL) bundled; no font CDNs, analytics, chat widgets or trackers.
* **Consequences**: Render-only compliance; privacy; predictable performance.
* **Status**: Accepted.

### ADR-017 — Render region: Singapore

* **Context**: users are in Karnataka. Render regions are Oregon, Ohio, Virginia, Frankfurt and Singapore; the private network works only within one region; static sites are global CDN.
* **Decision**: all region-bound services in `singapore`.
* **Status**: Accepted.

### ADR-018 — Notation and unit conventions

* **Decision**: unmet demand renamed `u` (the dossiers' `s[i,t]` collided with drawdown symbols); pump capacity stored as rate (m³/h) × allowed hours (h/week), resolving the source dossiers' `m3_week` versus `m3_day` conflict; unit suffixes in all field names.
* **Status**: Accepted.

### ADR-019 — Native scrolling (no smooth-scroll library)

* **Decision**: no scroll-jacking. Lenis and similar libraries are not used, which avoids accessibility regressions.
* **Status**: Accepted.

### ADR-020 — Client state: Zustand + TanStack Query

* **Decision**: Zustand for UI state; TanStack Query for server state and caching. Redux is not needed.
* **Status**: Accepted.

### ADR-021 — SPA with React Router 8 on a static site

* **Context**: Render Static Site hosting; no server rendering required; SPA fallback via a rewrite rule.
* **Decision**: Vite SPA with React Router 8 in data-router mode (`createBrowserRouter`). Framework or server modes are not used. The exact v8 API is to be confirmed from official docs at implementation (not accessed in this session).
* **Status**: Accepted (provisional on API confirmation).

### ADR-022 — Package managers: uv (Python), npm (web)

* **Context**: Render supports uv when a `uv.lock` exists in the service root (docs read).
* **Decision**: uv workspace with a lock file; npm with `package-lock.json`. The uv version is pinned through `UV_VERSION` at implementation.
* **Status**: Accepted.

### ADR-023 — Local zero-dependency database mode (M1)

* **Status**: Accepted (M1, 2026-11-30). Ratification by the team leader pending.
* **Context**: ADR-006 makes PostgreSQL the system of record; R9 planned local development on the same PostgreSQL in a container. The M1 build environment has PostgreSQL 16 but no Docker daemon, and the demo laptops may not have Docker. The user asked that local M1 never depend on external services.
* **Decision**: the API uses a portable SQLAlchemy 2.1 schema. When `DATABASE_URL` is unset, it falls back to a local SQLite file (`.kuan-local/`) for development and tests. When set (Render, CI, local PostgreSQL), it uses PostgreSQL through psycopg 3; `postgresql://` URLs are mapped to the psycopg driver. Alembic migration `0001_m1_initial` runs on both. M1 uses no PostGIS types (coordinates are stored as numbers plus CRS); PostGIS columns arrive with Phase 2 data.
* **Alternatives**: PostgreSQL-only (blocks demos without a database server); in-memory store (no persistence, so no reproducible runs).
* **Consequences**: the API suite runs on both backends in CI (`KUAN_TEST_DATABASE_URL`). SQLite is never used for deployed environments (ADR-006 still holds). The `docker compose` workflow in the runbook remains unverified because no Docker daemon was available.
* **Evidence**: 11 API tests pass on SQLite and the same 11 on PostgreSQL 16 (M1 test run, 2026-11-30).

### ADR-024 — The landing hero renders the synthetic demonstration cluster from exported engine outputs

* **Status**: Accepted (M1, 2026-11-30). Ratification by the team leader pending.
* **Context**: [LANDING_PAGE_AND_MOTION_SPEC.md](LANDING_PAGE_AND_MOTION_SPEC.md) §1 specified the hero as conceptual artwork with no values. The team leader's M1 instruction (2026-11-30) asked for a cinematic, interactive 3D underground scene that shows clearly labelled synthetic values (borewell depths, groundwater levels, drawdown) and makes the link to the scientific workflow visible. Free-form artwork cannot show values honestly; values typed into the front end would be invented.
* **Decision**: the hero is a dramatised view of the synthetic demonstration cluster. `kuan_engine.synthetic.hero_scene` exports the conceptual layer surfaces (class `conceptual`), the synthetic wells, borehole logs and receptors (`synthetic`), and the scenario-robust plan with its modelled drawdown under the nominal response (`modelled`). `scripts/export_hero_scene.py` writes them to `apps/web/src/features/landing/hero-scene.json`, and `engine/tests/test_hero_scene.py` fails when that file no longer matches the engine. The front end only maps coordinates, samples the grids and formats labels; it recomputes no science. Every value is shown with its unit and data class. Vertical scale (×4) and drawdown (×8, never drawn below the saprolite base) are exaggerated and captioned. Motion (water shimmer, pumping pulses, particles drifting to the pumping well) is captioned as illustrative.
* **Alternatives**: keep the artwork without values (does not meet the instruction); fetch the values live from the API (the landing would depend on the API being up and would load more slowly; the offline snapshot already covers live values in section 04).
* **Consequences**: the hero needs regenerating when the engine or the demo cluster changes (the test catches staleness). The landing's initial bundle grows by about 18 KB gzip of data, which the no-WebGL legend and details panel also use. The hero never claims a simulation: moving the cursor reads values and runs nothing.
* **Evidence**: `engine/tests/test_hero_scene.py` (4 tests, including the receptor check: grid interpolation within 2 mm of the optimizer); `apps/web/src/features/landing/hero.test.ts`; `apps/web/e2e/hero.spec.ts`.

### ADR-025 — P-POLY: default uncertainty set and a mandatory pre-solve gate (M2)

* **Status**: Accepted (M2, 2026-12-01). Ratification by the team leader pending.
* **Context**: [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §5.2 specifies P-POLY through LP duality. The duality step is valid only for non-empty, bounded polyhedra, and the demo has no evidence-based joint constraints between coefficients. Users still need a one-click polyhedral plan to compare with P-SCN and P-BOX.
* **Decision**: every polyhedron passes a gate before any LP is built (structure V-POLY-01, non-emptiness V-POLY-02 by a phase-one LP, boundedness V-POLY-03 through $\max \mathbf 1^{\top}\alpha$, numerical failures V-POLY-04); a failure is a `422` with structured issues, never a silent fallback. Without explicit sets the engine derives the ensemble box plus pairwise coupling caps from the documented scenarios; the resolved sets are written into the run manifest. After solving, the worst case is re-checked from the primal side against the same effective limits, and every vertex is enumerated for the run record (up to 500 000 candidate active sets). An optional cost tie-breaker $\lambda\sum c_i q_i$ defaults to $\lambda = 0$.
* **Alternatives**: convex hull of the scenarios (needs facet enumeration, and equals P-SCN anyway); a total-sum budget on the coefficients (has no basis in the demo data); trusting the dual without a primal check.
* **Consequences**: P-POLY on the demo lies between P-SCN and P-BOX (72.26 % against 73.59 % and 69.01 %, synthetic, in-sample). Real polyhedra must come from evidence (pumping tests, advisor review) and pass the same gate. One weekly period only.
* **Evidence**: `engine/tests/test_polyhedral.py` (21 tests); API tests on SQLite and PostgreSQL; the M2 Playwright journey.

### ADR-026 — VOI preview: run-scoped, stateless, seeded EVSI (Phase 3 preview)

* **Status**: Accepted (2026-12-01, team leader's instruction for the endpoint path). Ratification pending.
* **Context**: [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) specifies stored VOI analyses (`POST /voi-analyses`) with candidate management and review records. The team leader asked for the EVSI layer to be wired into the engine, API and workspace now, as `POST /optimization-runs/{run_id}/voi`, with the offline snapshot working identically.
* **Decision**: the analysis is computed on request from the run's frozen planning scenario, with KUAN's operational rule (P-SCN over the credible subset) whatever the base run's formulation. It is deterministic for a seed; noise is drawn in candidate order from one seeded stream so that [CALC-02] reproduces exactly; every EVSI carries its standard error. Nothing is stored except an audit event and the `analysis_hash` of the inputs. Only observation models that follow from the existing response model are offered (pumping test, observation period).
* **Alternatives**: a `voi_analysis` table and job (deferred to M5 with review records); independent random streams per candidate (better for comparing candidates, but they cannot reproduce [CALC-02]).
* **Consequences**: re-sending the same request reproduces the same numbers; the snapshot stores the default analysis. Recommendations stay "pending hydrogeologist review" because no review record exists yet. Reordering candidates changes the Monte Carlo noise but not the expectation.
* **Evidence**: `engine/tests/test_voi.py` (26 tests, including T-VOI-01…03); API tests; the Evidence journey in `apps/web/e2e/m2.spec.ts`; B-VOI-01.

### ADR-027 — Provenance vocabulary and the Davanagere hybrid scenario cluster

* **Status**: Accepted (2026-12-01, team leader's instruction). Ratification pending.
* **Context**: the single label "synthetic" mixed two different things: software-test values chosen to exercise the engine (CALC-01), and regional figures from published reports applied to an invented layout. The team leader asked for a Davanagere-setting cluster and for "synthetic" to be replaced by precise provenance, without any "observed" or "field pilot" claim.
* **Decision**: data classes `cited_prior`, `hypothetical`, `derived` and `software_test` (the old `synthetic`, accepted on input only and read in the new terms from records stored before migration `0004_provenance_vocabulary`). New cluster `davanagere-hybrid-01` (cited CGWB/NAQUIM priors, hypothetical 500 m layout in EPSG:32643, forward Theis α), seeded by `POST /api/v1/clusters/davanagere-hybrid` and the web default; CALC-01 moves to `clu_calc01_benchmark` and stays selectable. Each cluster carries a display frame so the conceptual terrain and the 10 m grid sit on its coordinates. Stored run results, manifests and frozen planning bundles are never rewritten (their hashes cover them).
* **Alternatives**: tagging layout values as observed or calling the cluster a pilot (rejected: fabrication); calibrating to public water-level series (rejected: no matching pumping records, sources unreachable); keeping "synthetic" (rejected by the team leader).
* **Consequences**: engine version 0.2.0; API field `is_software_test` replaces `is_synthetic`; the offline snapshot holds both clusters (about 35 MB). The priors are unverified against the originals (CIT) until checked.
* **Evidence**: `engine/tests/test_davanagere_hybrid.py`, `services/api/tests/test_api_davanagere_hybrid.py` (including migration 0004 on SQLite and PostgreSQL), `apps/web/e2e/davanagere.spec.ts`; [data/davanagere/PROVENANCE.md](../data/davanagere/PROVENANCE.md).

## Superseded or rejected options summary

| Option | Reason |
|---|---|
| Vercel / Supabase / Neon / S3 / R2 / Firebase / Railway | User mandate (ADR-002) |
| MinIO community edition | Unmaintained; repository archived 2026-04-25 (ADR-008) |
| SQLite/JSON prototype storage | Ephemeral filesystem; integrity (ADR-006) |
| Cesium (default ion) | External runtime dependency (ADR-004) |
| Plotly for charts and 3D | Size and control (ADR-009, ADR-004) |
| GSAP | Proprietary licence; duplication (ADR-010) |
| Free Render instances for the live demo | Spin-down after 15 min idle, about 1 min wake; free DB expires in 30 days ([RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §3) |

## Related documents

[SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) · [3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) · [RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) · [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) · [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md)
