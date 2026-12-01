# KUAN — Integrated Aquifer Intelligence & Robust Groundwater Allocation

*From subsurface uncertainty to explainable groundwater decisions.*

> **Status (2026-12-01): local prototype.** The Phase 1 core (engine, API, web app and 3D workspace), a polyhedral robust formulation (P-POLY), the Phase 2 borehole/CRS foundation and a Phase 3 "what to measure next" preview (EVSI) run and are tested **locally** on a **synthetic** five-well cluster. Nothing is deployed, and the results are not field-validated. The authoritative status, evidence and limitations are in [`docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md`](docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §2, §9 and §10.

KUAN is an independent student project by team **KAJU KATLI** (team leader **ADITHYA D**) for **IDEATION 2026** (Agri Tech track), organised by the Anveshan Club, BIET Davangere.

## The problem

In Karnataka's weathered and fractured hard-rock aquifers, nearby borewells may or may not share connected fractures. Where they do, pumping at one well adds drawdown at another, including at drinking-water sources. The strength of that interaction is rarely known. A pumping plan that looks safe under one assumed aquifer response can fail under another plausible one. Proximity is not connectivity.

## What KUAN does

KUAN helps a participating farmer group and its facilitator plan **weekly pumping across a cluster of wells when well-to-well interference is uncertain**:

1. **Evidence and validation**: wells, pumps, demand, protected receptors and observations, each with units, data class and provenance.
2. **Uncertainty made explicit**: documented response scenarios or uncertainty sets for the interference coefficients.
3. **Robust allocation**: linear programs (solved with HiGHS) that keep modelled drawdown at protected receptors within limits for every documented scenario, compared side by side with a deterministic plan.
4. **Fairness and explanations**: normalized shortage per participant, a fairness frontier, and plain-language reasons. "The software proposes; people decide."
5. **Aquifer 3D**: a model-driven 3D workspace showing drawdown fields computed by the same response model the optimizer uses, with provenance on every layer.
6. **Subsurface evidence** (Phase 2 foundation): borehole logs with provenance on every interval, strict CRS and vertical-datum rules (no silent reprojection), and a sample-density gate that blocks interpolation with fewer than 30 well-spread boreholes.
7. **What to measure next** (Phase 3 preview): candidate pumping tests and logger readings ranked by the expected value of sample information (EVSI), each with its Monte Carlo standard error, awaiting a hydrogeologist's review.

**Synthetic worked example** (computed during design with SciPy-HiGHS and reproduced by the engine's golden test; not field data): on 18 documented response scenarios for a five-well cluster, a deterministic plan that looks feasible under the nominal response violates a protected limit in 9 scenarios. The scenario-robust plan violates none of these in-sample scenarios, at a 26.41% cost in usable supply ([details](docs/MATHEMATICAL_OPTIMIZATION_MODEL.md)). A second worked example values two candidate pumping tests on the same ensemble: under equal prior weights (an assumption), a W2→R2 test has an EVSI of 74.25 m³-equivalent per week and a W1→R1 test none; the engine reproduces both values in its tests ([details](docs/PHASE3_VOI_AND_DECISION_INTELLIGENCE.md)).

## What KUAN does not do

It does not control pumps, enforce quotas, guarantee sustainability, predict fracture connectivity from maps, forecast recharge, or claim water savings without a valid comparison. Robust results are conditional on the declared uncertainty set and the response approximation.

## Scope

| Phase | Name | Capability |
|---|---|---|
| 1 | KUAN Core | Robust weekly allocation: deterministic, scenario, box, polyhedral and budgeted formulations; fairness; sensitivity; infeasibility reporting; reproducible runs |
| 2 | StrataBound Integration | Boreholes, hydrogeology, sufficiency-gated geostatistics, conditional realizations, pumping-test calibration, optional MODFLOW 6, geological 3D |
| 3 | Decision Intelligence | Delayed drawdown and recovery, rolling horizon, value of information, fairness policies, decision records |

## Architecture

* **Frontend** (`apps/web`): React 19 + TypeScript + Vite, Tailwind CSS 4. React Three Fiber (three.js) for the cinematic landing; VTK.js for the scientific 3D workspace.
* **Backend** (`services/api`): FastAPI over a pure-Python scientific engine (`engine/kuan_engine`: NumPy, SciPy/HiGHS). GSTools and FloPy arrive with Phase 2.
* **Data**: PostgreSQL with Alembic migrations `0001`–`0003` (PostGIS planned for Phase 2 data). For local development without a database server, the API falls back to a SQLite file (ADR-023).
* **Hosting (planned, not deployed)**: **Render only**: a static site, a web service, a background worker and Render Postgres.

See [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md) and [`docs/ARCHITECTURE_DECISIONS.md`](docs/ARCHITECTURE_DECISIONS.md).

## Local development (commands verified on 2026-12-01)

**Prerequisites**: Python 3.13 with [uv](https://docs.astral.sh/uv/), and Node 22 with npm. PostgreSQL is optional.

1. **Run the stack** (installs dependencies, then starts the API on port 8000 and the web app on port 5173):

   ```bash
   scripts/dev.sh
   ```

   Open http://127.0.0.1:5173 and choose **ENTER KUAN**. The synthetic demo cluster is seeded on first use.
2. **Database**: without `DATABASE_URL`, the API uses a local SQLite file in `.kuan-local/`. To use PostgreSQL, export `DATABASE_URL` in your shell first; the API reads environment variables only and does not load `.env` files. The variable names are listed in [`.env.example`](.env.example). Never commit a real `.env`.
3. **Checks** (the same commands as [`.github/workflows/ci.yml`](.github/workflows/ci.yml)):

   ```bash
   uv run ruff check engine services scripts
   ```

   ```bash
   uv run mypy engine/kuan_engine services/api/kuan_api
   ```

   ```bash
   uv run pytest
   ```

   ```bash
   npm run lint -w apps/web && npm run typecheck -w apps/web && npm run test -w apps/web && npm run build -w apps/web
   ```

   Set `KUAN_TEST_DATABASE_URL` to a disposable PostgreSQL database to also run the API tests on PostgreSQL. The tests drop and recreate its `public` schema.
4. **Smoke suite** against a running stack: `scripts/smoke.sh`.
5. **Landing hero data** (regenerate after engine or demo-data changes; the engine tests fail when it is stale):

   ```bash
   uv run python scripts/export_hero_scene.py
   ```

6. **Offline snapshot** (the demo fallback: precomputed synthetic engine runs, no backend):

   ```bash
   scripts/snapshot.sh
   ```

   ```bash
   npm run preview -w apps/web -- --mode snapshot --outDir dist-snapshot
   ```

**Not available yet**: `docker compose`, the background worker, sign-in, spatial interpolation, multi-period planning, and any deployment. Deployment happens only with the team leader's approval ([`docs/RENDER_DEPLOYMENT_RUNBOOK.md`](docs/RENDER_DEPLOYMENT_RUNBOOK.md) §0).

## Documentation

Start with [`docs/INDEX.md`](docs/INDEX.md). It lists all 35 documents and gives reading paths by role. Key entry points:

* [Project charter](docs/PROJECT_CHARTER.md)
* [PRD](docs/PRD.md)
* [Roadmap](docs/IMPLEMENTATION_ROADMAP.md)
* [Mathematical model](docs/MATHEMATICAL_OPTIMIZATION_MODEL.md)
* [3D specification](docs/3D_SIMULATION_SPECIFICATION.md)
* [Render deployment](docs/RENDER_DEPLOYMENT_ARCHITECTURE.md)

## Contributing and repository rules

* The repository is **public**. Never commit confidential reference documents, personal data or secrets. Use [`.env.example`](.env.example) for configuration names only.
* GitHub operations (commits, pushes, branches, merges) and any deployment require the team leader's explicit approval while the project is in its current phase.
* Rules for AI-assisted sessions are in [`CLAUDE.md`](CLAUDE.md).

## Licence

No licence has been chosen yet (open question Q-G04). Until one is added, all rights are reserved by the authors.

## Acknowledgements and AI assistance

The documentation and the code (M1, M2 and the Phase 3 preview) were drafted with AI assistance (Claude Code), from the team's own dossiers and from public sources listed in [`docs/EVIDENCE_AND_SOURCE_REGISTER.md`](docs/EVIDENCE_AND_SOURCE_REGISTER.md). There are no sponsorships, partnerships or endorsements.
