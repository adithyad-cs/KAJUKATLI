# 21 — Render Deployment Runbook

| Field | Value |
|---|---|
| Document | `docs/RENDER_DEPLOYMENT_RUNBOOK.md` (21 of 34) |
| Status | Draft v0.1 — procedures for future use; **no deployment has been performed** |
| Last updated | 2026-11-29 |
| Owner (role) | DevOps (backend/integration lead); backup operator: any trained team member |
| Architecture | [RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) |

## 0. Approval gates (mandatory)

The following require **explicit approval from the team leader** (recorded in the decision log of [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md)) before anyone performs them:

1. Creating or upgrading a Render workspace, or adding a payment method.
2. Creating any paid service (all services except the static site).
3. First public deployment (production URL shared outside the team).
4. Connecting the GitHub repository to Render. The repository is **public**, so confirm no confidential material is committed.
5. Loading any non-synthetic data.

## 1. Prerequisites

* The repository builds and tests green in CI (lint, type checks, unit and integration tests, web build).
* `render.yaml` is validated (`render blueprints validate render.yaml` with Render CLI ≥ 2.7.0, or the JSON schema in an IDE).
* No secrets in the repository; secret scanning is clean.
* Local stack (`docker compose`) rehearsal passes the smoke suite (§5).

## 2. First-time setup (staging first, then production)

| Step | Action | Verification |
|---|---|---|
| 1 | In the Render Dashboard create the workspace (Hobby for demo; Pro for the full product) | Billing page shows the plan |
| 2 | Connect the GitHub repository (read access) | Repository visible in "New Blueprint" |
| 3 | New → Blueprint → select the repository/branch → Render reads `render.yaml` | Resource list matches the expected services |
| 4 | Enter `sync: false` values when prompted (e.g. `CORS_ALLOWED_ORIGINS`; use a placeholder until URLs exist) | Values saved |
| 5 | Apply. Creation order is handled by Render. Expected order of readiness: `kuan-db` → `kuan-objects` → `kuan-api` (pre-deploy migration) → `kuan-worker` → `kuan-web` | Each service shows "Live" |
| 6 | Record service URLs; set `CORS_ALLOWED_ORIGINS` on `kuan-api` to the exact web origin; if adopting the rewrite, update the `/api/*` destination to the API host and redeploy `kuan-web` | Browser network calls succeed |
| 7 | Run **SPIKE-01** (B-DEP-01) on staging; record the result in [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) | Decision on ADR-014 option |
| 8 | Create the admin user via the one-off management command (Render Shell on the paid API service): `uv run python -m kuan_api.manage create-admin` | Login works |
| 9 | Seed the synthetic demo: `POST /api/v1/clusters/demo` (idempotent) | Overview shows the five-well SYNTHETIC cluster |
| 10 | Run the post-deploy smoke suite (§5) | All checks pass |
| 11 | Repeat steps 3–10 for production after staging is green | – |

## 3. Routine deployment

1. Open a pull request. CI runs lint, types, unit, mathematical, integration and web build tests, plus an OpenAPI snapshot diff.
2. Review. Merge to `main` only when CI is green.
3. Render auto-deploys on commit, or with `autoDeployTrigger: checksPass` once CI checks are wired to the repository.
4. Watch the deploy log for build success, then pre-deploy (`alembic upgrade head`), then start, then the health check passing (Render cancels the deploy if it is not healthy within 15 minutes).
5. Post-deploy smoke suite (§5).
6. Announce in the team channel with the commit SHA and the migration revision.

**Deploy freeze** for the competition: from T−12 h before the presentation slot, only critical fixes, each with a rollback plan.

## 4. Database migrations

* Use expand → migrate → contract ([DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md) §9). A release may only include migrations compatible with the previous application version.
* Before any destructive (contract) migration:
  1. Trigger a logical export in the Render Dashboard (Recovery page) and download it.
  2. Write the rollback plan in the PR.
  3. Run on staging first.
* A failed pre-deploy migration aborts the deploy (the previous version keeps running). Fix forward with a new migration. Never edit applied migrations.

## 5. Smoke test suite (scripted; `scripts/smoke.sh` at implementation)

| # | Check | Expected |
|---|---|---|
| S1 | `GET /api/v1/health/live` | 200 |
| S2 | `GET /api/v1/health/ready` | 200 (database reachable) |
| S3 | `GET /api/v1/meta/version` | Expected commit and engine, solver and MODFLOW versions |
| S4 | Load `/` | Landing renders; ENTER KUAN navigates to `/app/overview` |
| S5 | Demo cluster `GET` endpoints | Data returned; `is_synthetic: true` |
| S6 | `POST /api/v1/optimization-runs` (demo, `scn`) | `solver_status: optimal`; fulfilment 73.59% (CALC-01 golden values) |
| S7 | Scene manifest + one field download | KFB/1 manifest validates against the schema; binary hash matches the ETag |
| S8 | Background job (full configuration): small realization set | Job reaches `succeeded` |
| S9 | Refresh a deep link (`/app/aquifer`) | SPA fallback serves the app (rewrite rule) |
| S10 | CSP and security headers present | As configured |

## 6. Rollback

| Situation | Action |
|---|---|
| Bad application release (no schema change) | Render Dashboard → service → Deploys → **Rollback** to the last good deploy (instant rollbacks: Hobby retains 5 builds, Pro 15) |
| Release with backward-compatible migration | Roll back the application; leave the schema (expand-only migrations are safe) |
| Release with incompatible migration (should not happen under policy) | Restore with Postgres PITR to a **new** instance at a time before the migration → update `DATABASE_URL` (Blueprint or dashboard) → redeploy API and worker → verify → decommission the faulty instance after investigation |
| Static site regression | Roll back `kuan-web` deploy (CDN invalidation is automatic per Render docs) |

## 7. Incident playbooks

| Incident | Detection | Response |
|---|---|---|
| API unhealthy | Health-check failures; Render restarts after 60 s of failures | Check logs (structlog JSON); if caused by the database, see "Database unavailable"; otherwise roll back |
| Database unavailable | `ready` returns 503; errors in logs | Check Render status and the Postgres dashboard; the API serves the maintenance banner; switch the demo to snapshot mode (§11) if the outage overlaps the presentation |
| Jobs stuck | Jobs `running` with expired leases | The reaper re-queues automatically; if repeated, inspect the `error` JSON, fix, re-queue with `POST /jobs/{id}/cancel` and resubmit |
| Worker crash loop | Render events | Roll back the worker; jobs remain queued (durable) |
| Artifact store down (`kuan-objects`) | S3 errors | Writes fail with a clear error and are retried by jobs; reads of cached fields fail with per-layer errors in 3D; restart the service; if the disk is corrupt, restore the latest snapshot (loses changes since the snapshot; affected derived caches regenerate automatically) |
| Accidental data deletion | User report or audit | PITR restore to a new instance → extract the needed rows → re-import through admin tooling; record in the audit log |
| Secret exposure | Scanner or report | Rotate immediately: regenerate `SESSION_SECRET` (invalidates sessions) and Versity root keys (update both `kuan-objects` and consumers); review the audit log |
| Bandwidth or build-minute overrun | Billing alerts and emails | Investigate large downloads (field caching headers), reduce build frequency, add the payment method or limits |

## 8. Backups

| Asset | Routine | Retention |
|---|---|---|
| Postgres (paid) | Continuous PITR (Render) | 3 days (Hobby) / 7 days (Pro) |
| Postgres logical export | **Weekly** manual export from the Dashboard, downloaded to an encrypted offline drive by the data steward | Render keeps exports 7 days; the team keeps 8 weekly copies |
| `kuan-objects` disk | Automatic daily snapshot | 7 days |
| Run manifests and evidence files | Included in the above | – |

## 9. Restore drills

* **Before the competition**: one PITR restore of staging to a new instance, with smoke tests against it.
* **Quarterly** in the full-product phase: restore a logical export into a fresh staging database; restore a disk snapshot in staging.
* Record the duration and issues in the status document.

## 10. Event-day operations (IDEATION 2026, 1–2 December 2026)

| When | Action |
|---|---|
| T−24 h | Final production deploy; freeze. Seed the demo; run the smoke suite. Generate the **snapshot build** from production runs. Copy snapshot and local stack to two laptops. |
| T−2 h | Verify production health; pre-load the demo cluster scene (warms caches); check the venue network; hotspot ready. |
| T−15 min | Open the landing page and the workspace in separate tabs; confirm the synthetic banner; run the CALC-01 golden run once. |
| During demo | One operator drives; a second monitors health and is ready to switch to snapshot mode. |
| After | Suspend paid services or downgrade to the demo configuration (billing is prorated per second); keep the database if needed (paid DBs do not expire). |

## 11. Offline and local fallback procedures

1. **Local stack**: `docker compose up` (PostGIS, API, worker, web), then `POST /api/v1/clusters/demo` against `localhost`, then open `http://localhost:<web-port>`.
2. **Snapshot mode**: `npm run build:snapshot` (bundles precomputed artifacts), then serve `apps/web/dist` with any static server. The banner shows "Offline snapshot — computed {timestamp} by run {run_id}".
3. Test both at T−24 h with Wi-Fi disabled.

## 12. Cost control and teardown

* Use the demo configuration for the event ($14.50/month list price, prorated) unless async jobs are needed ($21.50 with a worker).
* After the event, suspend services not in use. Delete staging if it is not needed. Never rely on the free database for retained data (expires 30 days after creation, then deleted after a 14-day grace).
* Re-verify prices on the pricing page before any upgrade.

## 13. Checklists

**Pre-deploy**: CI green · migrations reviewed · secrets not in the diff · release notes · rollback plan.

**Post-deploy**: smoke suite pass · logs clean for 10 min · job queue healthy · version endpoint matches.

**Pre-demo**: production smoke pass · snapshot build verified offline · two laptops charged · hotspot tested · synthetic labels visible · fallback rehearsed.

## Related documents

[RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) · [DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md) · [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) · [HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) · [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md)
