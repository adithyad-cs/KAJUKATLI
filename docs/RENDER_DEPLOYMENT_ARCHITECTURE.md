# 20 — Render Deployment Architecture (Render-only)

| Field | Value |
|---|---|
| Document | `docs/RENDER_DEPLOYMENT_ARCHITECTURE.md` (20 of 34) |
| Status | Draft v0.1 — **nothing deployed**; no Render account action taken |
| Last updated | 2026-11-29 (all Render facts verified from official docs on this date) |
| Owner (role) | Backend/integration lead (DevOps) |
| Companion | [RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) |

## 1. Mandate and scope

All deployed runtime infrastructure runs on **Render** (ADR-002). GitHub is used for source control only. Excluded: Vercel, Supabase, Neon, AWS S3, Cloudflare R2, Firebase, Railway, external databases and external object storage. Local Docker Compose is a development and offline fallback only (§11), not a deployment target.

## 2. Verified Render facts used by this design

Sources: Markdown versions of official pages read on 2026-11-29 — `pricing.md`, `docs/blueprint-spec.md`, `docs/compute-plans-update.md`, `docs/free.md`, `docs/disks.md`, `docs/private-network.md`, `docs/private-services.md`, `docs/background-workers.md`, `docs/web-services.md`, `docs/health-checks.md`, `docs/deploys.md`, `docs/redirects-rewrites.md`, `docs/workflows.md`, `docs/workflows-limits.md`, `docs/postgresql-extensions.md`, `docs/postgresql-backups.md`, `docs/key-value.md`, plus the Python-version section of `docs/llms-full.txt` ([EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md) §3).

| Topic | Verified fact | Design consequence |
|---|---|---|
| Plan IDs | Renamed 2026-08-26 to `{CPU}c-{RAM}g`; legacy names still accepted (`starter` = `0.5c-512mb`, `standard` = `1c-2g`, `pro` = `2c-4g`) | Blueprint uses new IDs |
| Compute prices (web / private / worker) | `free` 0.1 CPU/512 MB $0 (web only); `0.5c-512mb` $7; `1c-2g` $25; `2c-4g` $85; `2c-8g` $135; `4c-8g` $175 per month; prorated per second | §8 costing |
| Workspace plans | Hobby $0 + compute (25 services, 5 GB bandwidth, 500 build min, 1 seat, PITR 3 days, logs 7 days, 2 environments per project); Pro $25/month + compute (25 GB bandwidth, 1,000 build min, PITR 7 days, logs 14 days, unlimited seats) | Hobby for demo; Pro for the full product |
| Bandwidth | 5 GB (Hobby) / 25 GB (Pro) included, then $0.15/GB | Field bundles are compressed and cached |
| Static sites | Free; global CDN; count against bandwidth and pipeline minutes; **not on the private network** | Browser talks only to `kuan-api` |
| Rewrites | Existing files win; first matching rule applies; destination may be a path **or a full public URL**; behaviour for POST, cookies and headers not documented | SPIKE-01 decides same-origin API (§7) |
| Free web service | Spins down after 15 min without inbound traffic; wakes in about 1 min; 750 instance hours/month; ephemeral filesystem; no disks; **cannot receive private network traffic**; may restart any time | Never used for the live demo |
| Free Postgres | 1 per workspace; 1 GB; **expires 30 days after creation**, 14-day grace, then deleted; no backups | Not used for anything persistent |
| Free Key Value | 25 MB; in-memory only; data lost on restart or upgrade | Not used |
| Service types without free plans | Background workers, private services, cron jobs | Workers and objects are paid |
| Web service port | Bind `0.0.0.0` on `PORT` (default 10000) | uvicorn binds `$PORT` |
| Health checks | HTTP path for web services (2xx/3xx within 5 s); a new deploy must be healthy within 15 min or it is cancelled; failing 15 s → unrouted; 60 s → restarted. Private services: TCP checks only | `/api/v1/health/ready` |
| Deploy commands | Build timeout 120 min; **pre-deploy 30 min, paid web/private/worker only, runs on separate compute**; start 15 min | Migrations in `preDeployCommand` |
| Shutdown | SIGTERM, then default 30 s delay (max 300) via `maxShutdownDelaySeconds`; cannot be changed for services with a disk | Graceful shutdown in API and worker |
| Persistent disks | $0.25/GB-month; paid web/private/worker only; **single instance; not reachable from other services, builds or pre-deploy**; **disables zero-downtime deploys**; daily snapshots kept 7 days; size can only grow | Only `kuan-objects` has a disk |
| Private network | Same region + workspace; web and private services have internal hostnames; workers, workflows and cron can **send but not receive**; port 10000 special for web services; reserved ports 18012/18013/19099 | Objects as a private service |
| Postgres | Plans `0.1c-256mb` $6, `0.5c-1g` $19, `1c-2g` $40…; storage $0.30/GB (1 GB or multiples of 5 GB; increase only); 100 connections on small plans; PostGIS available via `CREATE EXTENSION`; default major version 18; PITR paid only; logical exports kept 7 days | PostGIS enabled by migration |
| Key Value | Valkey 8; `noeviction` recommended for queues; `ipAllowList` required in Blueprints | Not needed (ADR-007) |
| Workflows | Documentation carries no beta label; tasks and flows; Python SDK `render` 1.11.0 (`from render import Workflows`, `@app.task`); runs up to 24 h; automatic retries; `flex` $0.20/active CPU-hour + $0.05/active GB-hour; state retained 30 days ($0.25/GB); Blueprint `type: workflow` with `runtime` node/python only, **no Docker fields**, region required, no previews | Optional future executor (ADR-007) |
| Regions | oregon (default), ohio, virginia, frankfurt, singapore | All in `singapore` (ADR-017) |
| Python version | Default for services created from 2026-11-03 is 3.14.10. Set with `PYTHON_VERSION` (fully qualified) or `.python-version` (major.minor allowed) | `.python-version` = `3.13` |
| Node version | `NODE_VERSION` or `.node-version` | `.node-version` = `22` |
| uv | Supported when `uv.lock` exists in the service root | uv workspace |
| Blueprint validation | JSON schema `https://render.com/schema/render.yaml.json`; `render blueprints validate` (CLI ≥ 2.7.0); no variable interpolation; `sync: false` prompts only on initial creation | Validate before applying |

## 3. Environments

| Environment | Where | Purpose | Data |
|---|---|---|---|
| Local | Developer machine (Docker Compose: PostGIS, API, worker, web dev server) | Development, tests | Synthetic only |
| Staging | Render project `kuan`, environment `staging` (`kuan-*-stg` services) | Pre-release verification, SPIKE-01 | Synthetic only |
| Production | Render project `kuan`, environment `production` (`kuan-*` services) | Competition demo and later pilots | Synthetic; real data only after governance gates ([SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §10) |

The Hobby workspace allows 2 environments per project (pricing page), which covers staging and production. Staging is optional for the event (cost, §8).

## 4. Service specifications

### 4.1 `kuan-web` — Static Site

* `type: web`, `runtime: static`, `rootDir: apps/web`, `buildCommand: npm ci && npm run build`, `staticPublishPath: ./dist`.
* `routes`, in order:
  1. `/api/*` → `https://<kuan-api public host>/api/*` (rewrite, **only if SPIKE-01 passes**);
  2. `/*` → `/index.html` (SPA fallback).

  Existing files are always served first (Render rule).
* `headers`: security headers on `/*` (§10); long-cache immutable headers on `/assets/*` (hashed filenames); `Cache-Control: no-cache` on `/index.html`.
* Build-time environment: `VITE_API_BASE_URL` (the API origin, e.g. `https://<kuan-api public host>`; left unset with a same-origin rewrite, because the client already requests `/api/v1/…`; corrected in M1), `VITE_KUAN_ENV`, `VITE_DATA_MODE` (`live` | `snapshot`).

### 4.2 `kuan-api` — Web Service (FastAPI)

* `type: web`, `runtime: python`, `rootDir: services/api`, `plan: 0.5c-512mb` (demo) or `1c-2g` (full), `region: singapore`.
* `buildCommand`: `uv sync --frozen --no-dev` (workspace install of `kuan_engine` + `kuan_api`). `uv.lock` lives at the workspace root; whether Render's uv detection works with `rootDir` must be verified in the first build (task DEP-T03; fallback: `pip install` from an exported requirements file).
* `preDeployCommand`: `uv run alembic upgrade head` (paid plans).
* `startCommand`: `uv run uvicorn kuan_api.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`.
* `healthCheckPath: /api/v1/health/ready`. `maxShutdownDelaySeconds: 60`.
* Environment: `DATABASE_URL` (from database `connectionString`, internal URL), `ARTIFACT_BACKEND` (`postgres` | `s3`), `ARTIFACT_S3_HOSTPORT` (from `kuan-objects` `hostport`; the app builds `http://{hostport}` because Blueprints have no interpolation), S3 credentials (`fromService … envVarKey`), `SESSION_SECRET` (`generateValue: true`), `CORS_ALLOWED_ORIGINS` (`sync: false`, set after first deploy), `JOB_EXECUTOR` (`inline` | `postgres`), `KUAN_ENV`, `LOG_LEVEL`. Full list: [.env.example](../.env.example).

### 4.3 `kuan-worker` — Background Worker (Docker)

* `type: worker`, `runtime: docker`, `rootDir: .`, `dockerfilePath: ./services/worker/Dockerfile`, `dockerContext: .`, `plan: 1c-2g` (full; omitted in demo), `region: singapore`.
* Image: `python:3.13-slim` base; uv sync of engine + worker; **MODFLOW 6.8.2** Linux executable from the official USGS release assets, pinned by version and SHA-256 checksum, placed on `PATH`; non-root user.
* `dockerCommand`: `python -m kuan_worker` (job loop: claim, heartbeat, execute, retry).
* Environment: `DATABASE_URL`, artifact settings, `WORKER_CONCURRENCY`, `MF6_EXE=/usr/local/bin/mf6`.
* Graceful shutdown: on SIGTERM, stop claiming, finish or checkpoint the current step, release the lease (within `maxShutdownDelaySeconds: 300`).

### 4.4 `kuan-db` — Render Postgres

* `databases[].name: kuan-db`, `plan: 0.1c-256mb` (demo) or `0.5c-1g` (full), `postgresMajorVersion: "18"`, `diskSizeGB: 5` (demo) or `10` (full), `region: singapore`.
* `ipAllowList: []` (private network only; administrators use the Render shell or a temporary allow-list entry with a documented reason).
* Extensions: `postgis` created in the first Alembic migration.

### 4.5 `kuan-objects` — Private Service (full configuration only)

* `type: pserv`, `runtime: docker`, `rootDir: infra/render/objects`, Dockerfile based on the official Versity S3 Gateway **v1.11.0** release, `plan: 0.5c-512mb`, `region: singapore`.
* `disk: { name: artifacts, mountPath: /data, sizeGB: 10 }` (`/data` is not on the disallowed mount-path list).
* Command: `versitygw --port :10000 posix /data/objects` with root credentials from environment variables (`ROOT_ACCESS_KEY` `generateValue: true`, `ROOT_SECRET_KEY` `generateValue: true`), as in the Versity README quick start. The exact flags are verified against v1.11.0 documentation at implementation (task DEP-T05). No public exposure: a private service has no `onrender.com` subdomain.
* Consequences: brief downtime on deploy (disk), no scaling, daily snapshots retained 7 days.

### 4.6 Not used (documented decision)

* **Render Key Value**: not required; the job queue lives in PostgreSQL (ADR-007).
* **Cron jobs**: not required initially. Weekly artifact garbage collection runs as a scheduled job in the worker loop (`run_after` scheduling).
* **Workflows**: future adapter only.

## 5. Topology and networking

```mermaid
flowchart LR
  B[Browser] -->|HTTPS| CDN[kuan-web Static Site CDN]
  B -->|"HTTPS /api/v1/* (rewrite via CDN if SPIKE-01 passes, else direct)"| API[kuan-api Web Service]
  API -->|"private: DATABASE_URL (internal)"| DB[(kuan-db Postgres 18 + PostGIS)]
  API -->|"private: http://kuan-objects:10000 (S3)"| OBJ[(kuan-objects pserv + disk /data)]
  W[kuan-worker Docker] -->|private| DB
  W -->|private S3| OBJ
```

* TLS is terminated by Render for web services and static sites (automatic managed certificates; HTTP redirected to HTTPS).
* **CORS** (used if the rewrite is not adopted): allow only the exact web origin(s) from `CORS_ALLOWED_ORIGINS`, `allow_credentials` only with exact origins, and methods and headers restricted.
* **Custom domains** (optional, Hobby includes 2): `app.<domain>` → `kuan-web`, `api.<domain>` → `kuan-api`. This enables same-site cookies even without the rewrite (ADR-014).

## 6. Background processing on Render: comparison

| Criterion | Background Worker + PostgreSQL queue (**selected**) | Render Workflows | Worker + Key Value (Celery/RQ) |
|---|---|---|---|
| Runs the MODFLOW binary | Yes (Docker) | Not via Docker; a native Python build would have to download the binary at build time | Yes (Docker) |
| Cost floor | $7–25/month always on | Pay per active CPU-second (`flex` $0.20/CPU-h) | Worker + Key Value ($10+/month) |
| Durability and retries | Our implementation (leases, retries, idempotency) | Managed retries; state retained 30 days | Library-managed; Key Value persistence on paid plans |
| Fan-out (VOI, ensembles) | Process pool on one instance | Excellent (parallel runs, up to 24 h each) | Multiple workers |
| Previews and Blueprint | Full support | Blueprint yes; **no preview environments** | Full |
| Lock-in | Low (plain SQL) | Higher (SDK) | Low |
| Decision | **Default** | Future `RenderWorkflowsExecutor` for MODFLOW-free fan-out | Rejected (extra datastore) |

## 7. SPIKE-01: same-origin API through static-site rewrite

**Hypothesis**: a rewrite rule `/api/*` → `https://kuan-api…/api/*` on the static site proxies all methods, preserves request bodies and headers, and returns `Set-Cookie` to the browser. **Status: untested**; the documentation says only that the destination may be a full URL.

Test plan (staging, after deployment authorisation; B-DEP-01):

1. `GET` JSON;
2. `POST` JSON (2 KB and 1 MB);
3. `Set-Cookie` round trip;
4. `Authorization` header passthrough;
5. a 20 MB binary download with `Range`;
6. a 25 s request (timeout behaviour);
7. `ETag`/`304` behaviour;
8. client IP headers.

Pass ⇒ ADR-014 option 1 (same-origin cookies). Fail ⇒ custom domains (option 2) or bearer tokens (option 3).

## 8. Configurations and costs (prices verified 2026-11-29; subject to change)

### 8.1 Low-cost demonstration configuration (Hobby workspace)

| Item | Plan | Monthly |
|---|---|---|
| `kuan-web` Static Site | – | $0 |
| `kuan-api` (jobs inline via `JOB_EXECUTOR=inline`; artifacts in Postgres) | `0.5c-512mb` | $7.00 |
| `kuan-db` | `0.1c-256mb` + 5 GB × $0.30 | $6.00 + $1.50 |
| Workspace | Hobby | $0 |
| **Total** | | **$14.50 / month** (prorated per second; about $1.45 for a 3-day event window) |
| Optional `kuan-worker` (`0.5c-512mb`) for asynchronous jobs | | +$7.00 → $21.50 |

Suitable for the synthetic demo: Phase 1 LPs (milliseconds to seconds), small T0 fields, small synthetic Phase 2 samples. **Not** suitable for MODFLOW ensembles or large VOI analyses: 0.5 CPU and 512 MB, and no MODFLOW binary on the native runtime.

### 8.2 Reliable full-product configuration (Pro workspace)

| Item | Plan | Monthly |
|---|---|---|
| `kuan-web` | – | $0 |
| `kuan-api` | `1c-2g` | $25.00 |
| `kuan-worker` (Docker + MODFLOW) | `1c-2g` | $25.00 |
| `kuan-db` | `0.5c-1g` + 10 GB × $0.30 | $19.00 + $3.00 |
| `kuan-objects` (Versity) | `0.5c-512mb` + 10 GB disk × $0.25 | $7.00 + $2.50 |
| Workspace | Pro (7-day PITR, 25 GB bandwidth, seats, 14-day logs) | $25.00 |
| **Total** | | **$106.50 / month** |
| Optional staging (`0.5c-512mb` API + `0.5c-512mb` worker + `0.1c-256mb` DB + 5 GB; Postgres artifacts) | | +$21.50 |

**Estimates, not verified prices**: bandwidth use (expected within the included 5/25 GB for synthetic demos), build minutes (Docker worker builds are expected to take several minutes each; to be measured), and worker sizing for MODFLOW ensembles (B-MF-01 may justify `2c-4g` at $85).

### 8.3 Why not the free tier for the competition

Free web services sleep after 15 minutes idle and take about a minute to wake, which is unacceptable in a live five-minute demo. Free Postgres expires after 30 days and has no backups. Free instances cannot host workers or disks. The landing static site is the only free component used.

## 9. Blueprint draft (`render.yaml`) — production environment

> **Draft for review — not applied.** Field names come from the official Blueprint reference (2026-11-29). Validate with the JSON schema or `render blueprints validate` before creating resources. Values marked `<…>` are filled after first creation (no interpolation support).

```yaml
projects:
  - name: kuan
    environments:
      - name: production
        services:
          - type: web
            name: kuan-web
            runtime: static
            rootDir: apps/web
            buildCommand: npm ci && npm run build
            staticPublishPath: ./dist
            buildFilter:
              paths: ["apps/web/**", "shared/**"]
            envVars:
              - key: VITE_API_BASE_URL
                value: https://<kuan-api public host>   # API origin; remove this variable if SPIKE-01 passes (same-origin rewrite)
              - key: VITE_DATA_MODE
                value: live
            headers:
              - path: /*
                name: X-Content-Type-Options
                value: nosniff
              - path: /*
                name: Referrer-Policy
                value: strict-origin-when-cross-origin
              - path: /assets/*
                name: Cache-Control
                value: public, max-age=31536000, immutable
            routes:
              - type: rewrite            # only if SPIKE-01 passes
                source: /api/*
                destination: https://<kuan-api-host>/api/*
              - type: rewrite
                source: /*
                destination: /index.html

          - type: web
            name: kuan-api
            runtime: python
            plan: 1c-2g
            region: singapore
            rootDir: services/api
            buildCommand: uv sync --frozen --no-dev
            preDeployCommand: uv run alembic upgrade head
            startCommand: uv run uvicorn kuan_api.main:app --host 0.0.0.0 --port $PORT --proxy-headers
            healthCheckPath: /api/v1/health/ready
            maxShutdownDelaySeconds: 60
            buildFilter:
              paths: ["services/api/**", "engine/**", "shared/**", "uv.lock", "pyproject.toml"]
            envVars:
              - key: DATABASE_URL
                fromDatabase: { name: kuan-db, property: connectionString }
              - key: ARTIFACT_BACKEND
                value: s3
              - key: ARTIFACT_S3_HOSTPORT
                fromService: { name: kuan-objects, type: pserv, property: hostport }
              - key: ARTIFACT_S3_ACCESS_KEY_ID
                fromService: { name: kuan-objects, type: pserv, envVarKey: ROOT_ACCESS_KEY }
              - key: ARTIFACT_S3_SECRET_ACCESS_KEY
                fromService: { name: kuan-objects, type: pserv, envVarKey: ROOT_SECRET_KEY }
              - key: SESSION_SECRET
                generateValue: true
              - key: CORS_ALLOWED_ORIGINS
                sync: false
              - fromGroup: kuan-shared

          - type: worker
            name: kuan-worker
            runtime: docker
            plan: 1c-2g
            region: singapore
            dockerfilePath: ./services/worker/Dockerfile
            dockerContext: .
            maxShutdownDelaySeconds: 300
            buildFilter:
              paths: ["services/worker/**", "engine/**", "shared/**", "uv.lock"]
            envVars:
              - key: DATABASE_URL
                fromDatabase: { name: kuan-db, property: connectionString }
              - key: ARTIFACT_BACKEND
                value: s3
              - key: ARTIFACT_S3_HOSTPORT
                fromService: { name: kuan-objects, type: pserv, property: hostport }
              - key: ARTIFACT_S3_ACCESS_KEY_ID
                fromService: { name: kuan-objects, type: pserv, envVarKey: ROOT_ACCESS_KEY }
              - key: ARTIFACT_S3_SECRET_ACCESS_KEY
                fromService: { name: kuan-objects, type: pserv, envVarKey: ROOT_SECRET_KEY }
              - fromGroup: kuan-shared

          - type: pserv
            name: kuan-objects
            runtime: docker
            plan: 0.5c-512mb
            region: singapore
            rootDir: infra/render/objects
            disk:
              name: artifacts
              mountPath: /data
              sizeGB: 10
            envVars:
              - key: ROOT_ACCESS_KEY
                generateValue: true
              - key: ROOT_SECRET_KEY
                generateValue: true
              - key: PORT
                value: 10000

        databases:
          - name: kuan-db
            plan: 0.5c-1g
            region: singapore
            postgresMajorVersion: "18"
            diskSizeGB: 10
            databaseName: kuan
            user: kuan_app
            ipAllowList: []

        envVarGroups:
          - name: kuan-shared
            envVars:
              - key: KUAN_ENV
                value: production
              - key: LOG_LEVEL
                value: info
              - key: JOB_EXECUTOR
                value: postgres
```

Notes:

* `generateValue` produces a base64 256-bit value. Versity credential format requirements must be checked (DEP-T05).
* Referencing another service's environment variable with `envVarKey` is documented. It is resolved at Blueprint sync, not continuously.
* The demo configuration removes `kuan-worker` and `kuan-objects`, sets `ARTIFACT_BACKEND=postgres` and `JOB_EXECUTOR=inline`, and switches `kuan-api` to `0.5c-512mb` and `kuan-db` to `0.1c-256mb` with `diskSizeGB: 5`.

## 10. Security configuration on Render

* Secrets only in Render environment variables (`generateValue` or `sync: false`); never in the repository.
* Database not publicly reachable (`ipAllowList: []`).
* Static-site security headers: `Content-Security-Policy` (`default-src 'self'; img-src 'self' data: blob:; connect-src 'self' <api-origin>; worker-src 'self' blob:; style-src 'self'; frame-ancestors 'none'`), `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy` (camera allowed only for Evidence uploads from mobile). VTK.js and three.js do not need `eval`. The CSP is tested in staging.
* Private services have no public URL. Workers receive no inbound traffic.
* Full governance: [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md).

## 11. Local and offline fallback (not a deployment)

1. **Local stack** (`docker compose`): `postgis/postgis` image, API, worker (same Dockerfile), and web (`vite preview`). The same synthetic data and the same engine run on the team laptop for development and as a **venue fallback** if internet access fails.
2. **Snapshot mode**: a static build with `VITE_DATA_MODE=snapshot` bundles precomputed synthetic artifacts (scene manifests, KFB/1 fields, run JSON) produced by the real engine, and disables write actions. A persistent banner states "Offline snapshot — computed {timestamp} by run {run_id}". It runs from any static file server on a laptop.

Both are documented in [RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §11 and rehearsed before the event ([HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) §6).

## 12. Observability

* Render service logs (JSON from structlog). Retention 7 days (Hobby) / 14 days (Pro).
* Render metrics (CPU, memory, bandwidth) and deploy notifications.
* Application metrics tables: job durations, failures, run counts, solver times (queried in Reports).
* No third-party APM (Render-only).

## 13. Risks specific to Render

| Risk | Mitigation |
|---|---|
| Static-site rewrite cannot proxy POST or cookies | SPIKE-01; custom domains; bearer fallback |
| uv detection with `rootDir` in a workspace fails | Exported requirements fallback (DEP-T03) |
| Disk-backed objects service downtime on deploy | Deploy objects rarely; API retries reads; demo configuration avoids it |
| Price or plan changes | Costs re-verified before purchase; the dashboard shows actual billing |
| Region outage | Snapshot mode for demos; logical exports kept off-platform as backup copies (operational, not runtime) |

## Related documents

[RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) · [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) · [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) · [DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md) · [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) · [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md)
