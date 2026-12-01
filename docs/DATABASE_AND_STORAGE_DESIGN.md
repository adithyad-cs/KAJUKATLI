# 19 — Database and Storage Design

| Field | Value |
|---|---|
| Document | `docs/DATABASE_AND_STORAGE_DESIGN.md` (19 of 34) |
| Status | Draft v0.2 — logical and physical target design. A reduced, portable schema is implemented locally (three Alembic revisions; §9.1) |
| Last updated | 2026-12-01 |
| Owner (role) | Backend lead |
| Depends on | [DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) (field definitions are authoritative there) |

## 1. Principles

1. **PostgreSQL is the system of record** (Render Postgres, PostgreSQL 18, PostGIS extension) — ADR-006.
2. **Raw data immutable, interpretations versioned**: updates create new versions (`version`, `supersedes_id`); destructive edits are not allowed on evidence tables.
3. **Runs are immutable**: run rows and manifests are never updated after completion, except to link review decisions (stored in separate tables).
4. **Large binaries live in the artifact store**, referenced by content hash. Small structured data stays relational.
5. **Every query is cluster-scoped** in the application layer. PostgreSQL Row-Level Security (RLS) is added as defence in depth in Phase 2.

## 2. Entity–relationship overview

```mermaid
erDiagram
  CLUSTER ||--o{ PARTICIPANT : has
  PARTICIPANT ||--o| PARTICIPANT_PII : "PII split"
  PARTICIPANT ||--o{ CONSENT_RECORD : grants
  CLUSTER ||--o{ WELL : contains
  PARTICIPANT ||--o{ WELL : owns
  WELL ||--o{ PUMP : has
  WELL ||--o{ CROP_DEMAND : serves
  WELL ||--o{ WATER_LEVEL_OBSERVATION : measured_at
  WELL ||--o{ PUMPING_EVENT : logs
  CLUSTER ||--o{ PROTECTED_RECEPTOR : protects
  CLUSTER ||--o{ BOREHOLE : contains
  BOREHOLE ||--o{ BOREHOLE_INTERVAL : logged_as
  BOREHOLE ||--o{ FRACTURE_OBSERVATION : records
  CLUSTER ||--o{ PUMPING_TEST : runs
  EVIDENCE_SOURCE ||--o{ WATER_LEVEL_OBSERVATION : supports
  EVIDENCE_SOURCE ||--o{ BOREHOLE_INTERVAL : supports
  CLUSTER ||--o{ SPATIAL_MODEL : models
  SPATIAL_MODEL ||--o{ REALISATION_SET : simulates
  REALISATION_SET ||--o{ SPATIAL_REALISATION : contains
  CLUSTER ||--o{ RESPONSE_SCENARIO_SET : derives
  RESPONSE_SCENARIO_SET ||--o{ RESPONSE_SCENARIO : contains
  RESPONSE_SCENARIO ||--o{ RESPONSE_COEFFICIENT : has
  SPATIAL_REALISATION ||--o{ RESPONSE_SCENARIO : feeds
  CLUSTER ||--o{ UNCERTAINTY_SET : builds
  CLUSTER ||--o{ PLANNING_SCENARIO : plans
  PLANNING_SCENARIO ||--o{ OPTIMIZATION_RUN : executes
  OPTIMIZATION_RUN ||--o{ SCHEDULE_LINE : outputs
  OPTIMIZATION_RUN ||--o{ RUN_METRIC : evaluated_by
  OPTIMIZATION_RUN ||--o{ VOI_ANALYSIS : bases
  CLUSTER ||--o{ INVESTIGATION_OPTION : considers
  REVIEW_DECISION }o--|| APP_USER : by
  JOB ||--o{ ARTIFACT : produces
  ARTIFACT ||--o{ ARTIFACT_CHUNK : "pg store"
  APP_USER ||--o{ ROLE_ASSIGNMENT : holds
  APP_USER ||--o{ AUDIT_EVENT : acts
```

## 3. Physical schema (selected DDL sketches)

Conventions: text ULID primary keys with prefixes; `timestamptz`; `numeric` avoided for scientific floats (`double precision` used); JSONB for structured method parameters; enums as PostgreSQL `CHECK` constraints on text, which are easier to migrate than native enums.

```sql
CREATE EXTENSION IF NOT EXISTS postgis;   -- available on Render Postgres (docs: postgresql-extensions)

CREATE TABLE cluster (
  cluster_id            text PRIMARY KEY,
  name                  text NOT NULL,
  crs_code              text NOT NULL CHECK (crs_code IN ('EPSG:32643','KUAN-LOCAL-SYNTH')),
  boundary              geometry(Polygon),                -- SRID 32643 or 0 (local synthetic)
  planning_period_days  int  NOT NULL DEFAULT 7,
  is_synthetic          boolean NOT NULL DEFAULT false,
  status                text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','active','archived')),
  created_by            text NOT NULL REFERENCES app_user(user_id),
  created_at            timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT boundary_srid CHECK (boundary IS NULL OR ST_SRID(boundary) IN (0, 32643))
);

CREATE TABLE well (
  well_id               text PRIMARY KEY,
  cluster_id            text NOT NULL REFERENCES cluster(cluster_id),
  participant_id        text REFERENCES participant(participant_id),
  label                 text NOT NULL,
  well_type             text NOT NULL CHECK (well_type IN ('borewell','dug_well','dug_cum_bore','observation')),
  geom                  geometry(Point) NOT NULL,
  location_accuracy_m   double precision,
  ground_elevation_masl double precision,
  total_depth_m         double precision CHECK (total_depth_m > 0),
  casing_depth_m        double precision,
  open_intervals        jsonb NOT NULL DEFAULT '[]',
  participates_in_allocation boolean NOT NULL DEFAULT true,
  -- provenance block
  data_class            text NOT NULL CHECK (data_class IN ('measured','interpreted','modelled','simulated','synthetic','conceptual')),
  source_id             text REFERENCES evidence_source(source_id),
  review_status         text NOT NULL DEFAULT 'draft',
  version               int  NOT NULL DEFAULT 1,
  supersedes_id         text REFERENCES well(well_id),
  created_at            timestamptz NOT NULL DEFAULT now(),
  UNIQUE (cluster_id, label, version)
);
CREATE INDEX well_geom_gix ON well USING GIST (geom);

CREATE TABLE protected_receptor (
  receptor_id           text PRIMARY KEY,
  cluster_id            text NOT NULL REFERENCES cluster(cluster_id),
  receptor_type         text NOT NULL,
  well_id               text REFERENCES well(well_id),
  geom                  geometry(Point) NOT NULL,
  baseline_drawdown_m   double precision,
  drawdown_limit_m      double precision CHECK (drawdown_limit_m IS NULL OR drawdown_limit_m >= 0),
  threshold_source      text,
  reviewed_by           text REFERENCES app_user(user_id),
  review_date           date,
  is_active_constraint  boolean GENERATED ALWAYS AS (
      baseline_drawdown_m IS NOT NULL AND drawdown_limit_m IS NOT NULL AND threshold_source IS NOT NULL AND reviewed_by IS NOT NULL) STORED,
  data_class            text NOT NULL,
  created_at            timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE response_coefficient (
  scenario_id           text NOT NULL REFERENCES response_scenario(scenario_id),
  receptor_id           text NOT NULL REFERENCES protected_receptor(receptor_id),
  pumping_well_id       text NOT NULL REFERENCES well(well_id),
  value_m_per_m3_per_week double precision NOT NULL CHECK (value_m_per_m3_per_week >= 0),
  lower_m_per_m3_per_week double precision,
  upper_m_per_m3_per_week double precision,
  PRIMARY KEY (scenario_id, receptor_id, pumping_well_id),
  CHECK (lower_m_per_m3_per_week IS NULL OR lower_m_per_m3_per_week <= value_m_per_m3_per_week),
  CHECK (upper_m_per_m3_per_week IS NULL OR upper_m_per_m3_per_week >= value_m_per_m3_per_week)
);

CREATE TABLE optimization_run (
  run_id                text PRIMARY KEY,
  planning_scenario_id  text NOT NULL REFERENCES planning_scenario(planning_scenario_id),
  formulation           text NOT NULL CHECK (formulation IN ('det','scn','box','poly','bud','fair','mp','elastic')),
  solver_name           text NOT NULL,
  solver_version        text NOT NULL,
  solver_status         text CHECK (solver_status IN ('optimal','feasible','infeasible','unbounded','time_limit','numerical_issue','error')),
  run_outcome           text NOT NULL CHECK (run_outcome IN ('queued','running','completed','not_assessable','failed')),
  objective_value       double precision,
  input_snapshot_hash   text NOT NULL,
  output_hash           text,
  manifest_artifact_id  text REFERENCES artifact(artifact_id),
  data_class            text NOT NULL,
  job_id                text REFERENCES job(job_id),
  created_by            text NOT NULL REFERENCES app_user(user_id),
  created_at            timestamptz NOT NULL DEFAULT now(),
  completed_at          timestamptz
);
```

Remaining tables follow the data dictionary §4 one-to-one: `participant`, `participant_pii` (separate schema `pii`), `consent_record`, `pump`, `crop_demand`, `water_level_observation`, `pumping_event`, `pumping_test`, `time_series`, `borehole`, `borehole_interval`, `fracture_observation`, `geologic_unit`, `interpretation_rule`, `evidence_source`, `spatial_model`, `realisation_set`, `spatial_realisation`, `response_scenario_set`, `response_scenario`, `uncertainty_set`, `planning_scenario`, `schedule_line`, `run_metric`, `investigation_option`, `voi_analysis`, `review_decision`, `artifact`, `artifact_chunk`, `job`, `app_user`, `role_assignment`, `session`, `idempotency_key`, `audit_event`.

**Schemas (namespaces)**: `public` (domain), `pii` (participant PII; separate role grants), `ops` (job, idempotency, sessions), `audit` (append-only).

## 4. Immutability and versioning

* Evidence tables: `UPDATE` is allowed only on `review_status`. Other changes insert a new version row with `supersedes_id`. Database triggers enforce this. Every change writes an audit event.
* `optimization_run`, `schedule_line`, `run_metric` and the manifest artifact are written in one transaction at completion. After `run_outcome = 'completed'`, a trigger rejects updates.
* `audit_event` is insert-only (trigger blocks UPDATE and DELETE; the application role has no UPDATE/DELETE privilege).

## 5. Job queue (`ops.job`)

```sql
CREATE TABLE ops.job (
  job_id        text PRIMARY KEY,
  kind          text NOT NULL,
  status        text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued','running','succeeded','failed','cancelled')),
  priority      int  NOT NULL DEFAULT 100,
  payload       jsonb NOT NULL,
  idempotency_key text UNIQUE,
  attempt       int  NOT NULL DEFAULT 0,
  max_attempts  int  NOT NULL DEFAULT 3,
  run_after     timestamptz NOT NULL DEFAULT now(),
  locked_by     text,
  locked_until  timestamptz,
  progress_pct  real NOT NULL DEFAULT 0,
  stage         text,
  result_ref    jsonb,
  error         jsonb,
  cancel_requested boolean NOT NULL DEFAULT false,
  created_at    timestamptz NOT NULL DEFAULT now(),
  started_at    timestamptz,
  finished_at   timestamptz
);
CREATE INDEX job_ready_idx ON ops.job (priority, run_after) WHERE status = 'queued';

-- Claim one job (worker loop)
WITH next AS (
  SELECT job_id FROM ops.job
  WHERE status = 'queued' AND run_after <= now()
  ORDER BY priority, run_after
  FOR UPDATE SKIP LOCKED
  LIMIT 1
)
UPDATE ops.job j
SET status = 'running', attempt = attempt + 1, locked_by = :worker_id,
    locked_until = now() + interval '5 minutes', started_at = coalesce(started_at, now())
FROM next WHERE j.job_id = next.job_id
RETURNING j.*;
```

* Heartbeat: the worker extends `locked_until` every 60 s and writes progress.
* Reaper: jobs with `status = 'running' AND locked_until < now()` return to `queued` if `attempt < max_attempts`, otherwise become `failed`.
* Retries: exponential backoff (`run_after = now() + 2^attempt × 30 s`).
* Handlers are idempotent: they compute an input hash and upsert outputs keyed by it.
* Optional `LISTEN/NOTIFY` wakes the worker promptly; polling every 2 s is the fallback.

## 6. Artifact storage

### 6.1 Metadata

`artifact(artifact_id, kind, storage_backend CHECK IN ('postgres','s3'), object_key, content_type, byte_size, sha256 UNIQUE, created_by_job_id, retention_class, created_at, ref_count)`.

### 6.2 PostgreSQL backend (demo configuration)

`artifact_chunk(artifact_id, seq, data bytea, PRIMARY KEY (artifact_id, seq))`, with chunks ≤ 1 MB and a maximum artifact size of 64 MB. Field bundles at Phase 1 sizes (128² Float32 = 64 KB) are small. Phase 2 3D fields (≤ 25 MB) fit. Large realization sets should move to the full configuration.

### 6.3 S3 backend (full configuration)

* Versity S3 Gateway v1.11.0 on `kuan-objects` (Render private service, persistent disk mounted at `/data`), bucket `kuan-artifacts`.
* Object keys: `sha256/<first2>/<next2>/<sha256>` (content-addressed; deduplicated).
* Access: boto3 1.44.13 with `endpoint_url = http://kuan-objects:<port>` over the private network. Path-style addressing. Credentials from environment variables (`ARTIFACT_S3_ACCESS_KEY_ID`, `ARTIFACT_S3_SECRET_ACCESS_KEY`).
* Integrity: SHA-256 verified on write (computed before upload) and on read (streamed hash check for manifests; size check for large binaries).

### 6.4 Retention and garbage collection

| Retention class | Examples | Policy |
|---|---|---|
| `evidence_raw` | Uploaded logs, sheets | Kept until cluster deletion or consent withdrawal (PII-bearing files deleted on withdrawal) |
| `run_record` | Manifests, schedules, reports | Kept for the cluster's lifetime (reproducibility) |
| `derived_cache` | Field bundles, section resamples | Re-creatable; garbage-collected after 30 days without reference |
| `ensemble` | Realization sets | Kept while referenced by a run or approved model; otherwise 90 days |

A weekly garbage-collection job deletes unreferenced `derived_cache` artifacts (reference counts come from manifests and scene caches).

## 7. Time series

Small series (< 100k points per series) go in the `time_series_point(series_id, t timestamptz, value double precision)` table, partitioned by series hash range if needed. Larger series are stored as compressed NumPy `.npz` artifacts (no extra dependency), with metadata in `time_series`. A dedicated time-series extension is introduced only if volumes justify it.

## 8. PostGIS usage

* Geometries: `well.geom`, `protected_receptor.geom`, `borehole.geom`, `cluster.boundary`. GIST indexes.
* SRIDs: 32643 for real clusters (WGS 84 / UTM 43N; computation in metres); 0 for `KUAN-LOCAL-SYNTH` demo data. Original coordinates and CRS are retained in JSONB (`location_original`).
* Queries: containment (`ST_Within`), display distances, buffers for map context. **Distances are never used to infer hydraulic connection** ([HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) §4).
* Raster storage (`postgis_raster`) is **not** used. Grids live in artifacts.

## 9. Migrations (Alembic 1.20.1)

* One linear history in `services/api/alembic`. Autogenerated diffs are **always reviewed by hand**.
* The **expand → migrate → contract** pattern keeps deploys non-breaking: add columns or tables (nullable), deploy code that writes both, backfill, then remove old structures in a later release.
* The Render `preDeployCommand: alembic upgrade head` runs on the API service on paid plans. It runs on separate compute before the new version starts, with a 30-minute limit (Render docs). A failure aborts the deploy, and the previous version keeps serving.
* Destructive migrations require a fresh logical export and a written rollback plan ([RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §6).
* Seed data: the synthetic demo cluster is created by an idempotent command (`POST /api/v1/clusters/demo` or a management script), not by migrations.

### 9.1 As implemented (local, M1–M2)

The implemented schema is a reduced, portable subset that runs on SQLite (local fallback, ADR-023) and PostgreSQL 16 (tests). Migrations live in `services/api/kuan_api/migrations` (configuration `services/api/alembic.ini`) and run as `alembic upgrade head` when the API starts.

| Revision | Tables and columns |
|---|---|
| `0001_m1_initial` | `cluster` (frozen base bundle as JSON), `planning_scenario` (overrides, bundle, validation, input hash), `optimization_run` (request, result, manifest; optional unique idempotency key), `field_artifact` (KFB/1 binary with SHA-256 and cache key), `audit_event` |
| `0002_m2_borehole_geology` | `borehole` (cluster FK, name, x, y as given, CRS, collar elevation, vertical datum, total depth, data class, stored warnings) and `borehole_interval` (borehole FK with cascade delete, sequence, depths, lithology code, weathering class, fracture observed, water strike, source type, confidence, interpreter). Check constraints: depths ordered and non-negative, confidence in [0, 1], source type in the allowed list; unique (borehole, sequence) |
| `0003_m2_cluster_frame` | `cluster.vertical_datum` (nullable); the synthetic demo cluster is back-filled with `LOCAL_SYNTH` |

JSON columns use JSONB on PostgreSQL. Not yet implemented: PostGIS geometries (§8; coordinates are stored as numbers plus CRS), the `ops.job` queue (§5), the S3 artifact backend (§6.3), the participant and PII tables, time series (§7), stored uncertainty sets and VOI analyses (ADR-026). Every revision downgrades cleanly; the round trip `0003 → 0001 → head` was verified on 2026-12-01.

## 10. Connections and pooling

SQLAlchemy 2.1 with psycopg 3. API pool size 10 (overflow 5); worker pool 4. Render small Postgres plans allow 100 connections (pricing page). The Render-managed PgBouncer (`connectionPool: pgbouncer` in the Blueprint) is not enabled initially. If enabled later, transaction-pooling caveats apply (disable server-side prepared statements in psycopg).

## 11. Backups and recovery (summary)

| Mechanism | Coverage | Retention (verified) |
|---|---|---|
| Render Postgres point-in-time recovery (paid plans) | Whole database, restored to a **new** instance | Hobby workspace: 3 days; Pro: 7 days |
| Render logical exports (paid) | Downloadable dump | Kept 7 days by Render; team downloads weekly copies to an offline encrypted drive |
| Persistent disk snapshots (`kuan-objects`) | Artifact store disk | Daily, retained 7 days; restore replaces the whole disk |
| Free Postgres | **No backups**; expires 30 days after creation (14-day grace, then deleted) | Not used for anything persistent |

Procedures: [RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §8–9.

## 12. Data volumes (planning estimates)

| Item | Demo cluster | Pilot cluster (est.) |
|---|---|---|
| Wells + receptors | 7 | 20–60 |
| Boreholes / intervals | 0 (Phase 1) / 40 / 400 synthetic (Phase 2) | 30–100 / 300–1,500 |
| Water-level observations | < 100 | 10⁴–10⁵ per year |
| Response scenarios | 18 | 50–500 |
| Runs | 10–100 | 100–1,000 per season |
| Artifacts | < 50 MB | 1–20 GB (realizations dominate) |

These estimates are inputs to plan sizing ([RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §8), not commitments.

## 13. Privacy in the data layer

PII is isolated in schema `pii` (name, phone, address), joined only for authorised roles. Participant aliases appear elsewhere. Exact coordinates of private wells are visible only to roles permitted by consent; other roles receive coordinates snapped to a 250 m grid for map context ([SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §5). On consent withdrawal, PII rows are deleted and evidence linked to the participant is anonymised or deleted per scope. The audit trail keeps non-PII references.

## Related documents

[DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) · [API_SPECIFICATION.md](API_SPECIFICATION.md) · [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) · [RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) · [RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) · [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md)
