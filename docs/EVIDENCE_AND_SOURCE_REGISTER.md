# 30 — Evidence and Source Register

| Field | Value |
|---|---|
| Document | `docs/EVIDENCE_AND_SOURCE_REGISTER.md` (30 of 34) |
| Status | Draft v0.2. Records what was **actually** inspected during M0 (2026-11-29) and with what access status. Confidential-source boundary notes updated by the Q-G02 audit (2026-12-01, §2.4) |
| Last updated | 2026-12-01 |
| Owner (role) | Research/QA lead |
| Related | [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md) · [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) |

## 1. Status legend and citation tags

| Status | Meaning |
|---|---|
| **ACC** | Accessed: content fetched and read, in full or by targeted excerpt. Visual inspection of a web page counts as ACC (visual) |
| **SRO** | Search-only: known from a web-search summary, not read at the source |
| **INA** | Inaccessible: an access attempt failed (the failure is recorded) |
| **CIT** | Cited by a dossier; not accessed by us in M0 |
| **NV** | Not verified: a statement from general knowledge or design judgement, to be verified |
| **EXE** | Executed by the team in M0 (benchmarks, calculations) |

Citation tags used across the documentation:
* `[D1 p.N]`: pages of the team dossier D1. The confidential technical dossier D2 is not cited by page in public documents (§2.4).
* `[P1 s.N]`: deck slide.
* `[P1 slide 8 XML]`: the unlisted checklist slide part.
* `[USR]`: user-provided directive facts.
* `[S1]`…`[S15]`: published references (§4.4).
* `[CALC-01]`, `[CALC-02]`: worked examples.
* `B-…`: benchmarks.

## 2. Primary sources and reconciliations

### 2.1 Uploaded reference documents (confidential; never copied into the repository)

| ID | Document | Details | Status | Handling |
|---|---|---|---|---|
| D1 | KUAN Complete Project Dossier (team KAJU KATLI / ADITHYA D) | 19 pages; prepared 27 Nov 2026; Phase 1 model, data policy, architecture, MVP, validation, risks, jury Q&A, CSV templates, references [1]–[9] | **ACC** (full text extracted and read) | Team document |
| D2 | Technical project dossier (KUAN with StrataBound methods) | 35 pages; v1.0, 29 Nov 2026 | **ACC** (full text extracted and read) | **Boundary note.** Confidential working document: never copied into the repository; no page citations, quotations or ownership framing in public documents (Q-G02, §2.4). Its cover framing (prepared for Heloavy / HIVE Hub) is **excluded**: KUAN is an independent student project, not a Heloavy or HIVE Hub product (R1). Method content is used only in paraphrase |
| P1 | `ADITHYAD_KAJUKATLI_1.pptx` | 16:9; 7 listed slides; an unlisted `slide8.xml` with the template checklist; creator "Team KAJU KATLI \| ADITHYA D"; last modified by "Anveshan Club, BIET Davangere", 2026-11-24 | **ACC** (XML inspected; slides rendered to images and read) | A completed team submission deck on what appears to be the organisers' template; not a blank template |
| – | IDEATION 2026 master handoff, competition screenshots, MVP starter ZIP, blank official template | – | **Not supplied** | Not claimed as inspected; nothing derived from them |
| – | Organisation-internal briefs referenced inside D2 | – | **Not supplied** | **Excluded**; nothing derived from them |

### 2.2 Reconciliations (source conflict → decision)

| ID | Conflict | Decision | Where applied |
|---|---|---|---|
| R1 | **Exclusion.** D2's cover frames the work as prepared for Heloavy / HIVE Hub; the team leader's directive defines KUAN as an independent student project | Ownership framing excluded: KUAN is not a Heloavy or HIVE Hub project or product. StrataBound is kept only as a source of selected methods | [PROJECT_CHARTER.md](PROJECT_CHARTER.md) §1 |
| R2 | Titles: D1 "Uncertainty-aware groundwater allocation…" [D1 p.1]; deck "Robust weekly pumping plans…" [P1 s.1]; D2 "Integrated Aquifer Intelligence & Robust Groundwater Allocation" | D2 title as the product identity plus the user's tagline; the earlier titles describe the Phase 1 core | Charter §1 |
| R3 | D1/D2 MVPs exclude a "calibrated 3D groundwater digital twin or full MODFLOW model" [D1 p.12], versus the user's 3D priority and MODFLOW evaluation | 3D shows model outputs with provenance; no "calibrated twin" claim; MODFLOW 6 is an optional Phase 2–3 engine | ADR-004, ADR-013 |
| R4 | Pump capacity unit: `pump_capacity_m3_week` [D1 App. B p.18] versus `pump_capacity_m3_day` | Store the rate (m³/h) and allowed hours per week; derive $Q^{\max}$ in m³/week | ADR-018; FR-P1-004 |
| R5 | Notation clash: D1/D2 use `s[i,t]` for unmet demand and `s0`/`Smax` for drawdown [D1 p.7] | Unmet demand renamed $u_{i,t}$ | ADR-018 |
| R6 | API: 5 routes [D1 p.11] versus 14 routes | A unified `/api/v1` resource design with a traceability table | [API_SPECIFICATION.md](API_SPECIFICATION.md) §3.11 |
| R7 | VOI defined as "E[value after a] − current value − cost(a)" mixes units | EVSI and net value defined separately; cost kept separate unless commensurate | [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) |
| R8 | Roadmaps: D1 stages 0–5 [D1 p.15], D2 build order 1–6 and 12-week plan, user phases 1–3 | Mapped to M0–M6 | [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) §5 |
| R9 | Storage: SQLite/JSON [D1 p.10] versus the Render-only directive | Render Postgres (+ PostGIS) for every deployed environment; local development falls back to SQLite when `DATABASE_URL` is unset, and the test suite also runs on PostgreSQL | ADR-006, ADR-023 |
| R10 | Optimization layer: Pyomo + HiGHS [D1 p.10], [P1 s.4] | HiGHS via SciPy (primary) + highspy; Pyomo optional for research | ADR-011 |
| R11 | D2's preference for 2D first, with 3D only where it adds decision value, versus the user's 3D priority | 3D is tied to decision outputs; 2D views remain first-class | ADR-004; [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §1 |
| R12 | D2's commercial analysis versus the directive | **Excluded**, except the adoption principle and discovery questions (paraphrased as user research) | [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md) §1 |
| R13 | D2 cites MODFLOW 6.8.1 (23 Sep 2026) [S10] | Verified the current release as **6.8.2 (30 Oct 2026)** on the official repository (§4.2); 6.8.1 was correct when D2 was written | [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §7 |

### 2.3 Other observed discrepancies (recorded, not resolved by us)

| ID | Observation | Handling |
|---|---|---|
| X1 | D2's prior-art text cites "Ranjbar, Cherubini and Baldock (2025) … [S9]", but D2's source list assigns S9 to Wagner (1999) and has no Ranjbar entry. Ranjbar et al. (2025) appears as D1 reference [7] [D1 p.19] | Cite Ranjbar via D1 [7]; cite Wagner as [S9] |
| X2 | The deck's references include "CGWB–GWD Karnataka 2024" [P1 s.7]; the dossiers cite the CGWB 2025 compilation and the 2024 category [D1 p.3], [S1] | No conflict in values; the deck's citation text should name both reports precisely |
| X3 | The deck names the stack "Python • Pyomo • HiGHS • FastAPI • React" [P1 s.4] | Superseded by R10 and the Render-only stack; slide update recommended ([HACKATHON_DEMO_AND_PRESENTATION.md](HACKATHON_DEMO_AND_PRESENTATION.md) §3) |
| X4 | The deck file name has a `_1` suffix versus the checklist's `Teamleadername_TeamName` [P1 slide 8 XML] | Open question Q-C03 |

### 2.4 Q-G02 confidential-source audit (2026-12-01)

**Boundary note.** Before the first commit of the documentation set, every Markdown file (`CLAUDE.md`, `README.md`, `docs/*.md`) was audited for the confidential technical dossier D2 and its organisation framing:

| Check | Result |
|---|---|
| D2 page citations (`[D2 p.N]` and variants) | 291 removed from 30 documents; statements now stand on D1 citations, published references [S1]–[S15], executed evidence or KUAN's own design |
| Prose mentions of D2 outside the registers | 44 reworded or removed; verbatim D2 wording paraphrased |
| Heloavy / HIVE Hub | Named only as exclusions: this register (§2.1, R1), [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §10 and `CLAUDE.md` §1. No document frames KUAN as their product |
| Where D2 may still be named | Boundary notes in this register, the governance documents ([SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md), [RISK_REGISTER.md](RISK_REGISTER.md) RSK-18, [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md) Q-G02, [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md)) and `CLAUDE.md` |
| Pre-audit copies | Kept privately outside the repository with checksums, so the original page mapping stays available to the team leader |

New passages derived from D2 follow the same rule and need the team leader's review before they are committed.

## 3. Render sources (official documentation, Markdown versions read on 2026-11-29)

| Source | Status | Used for |
|---|---|---|
| `render.com/pricing.md` | ACC (full) | Workspace plans; compute, Postgres, Key Value, Workflows, disk and bandwidth prices |
| `docs/compute-plans-update.md` | ACC (full) | Plan IDs renamed on 2026-08-26; legacy names still accepted |
| `docs/blueprint-spec.md` | ACC (full) | `render.yaml` fields, service types, env-var sources, validation |
| `docs/free.md` | ACC (full) | Spin-down after 15 min, free Postgres expiry (30 days + 14-day grace), limits |
| `docs/redirects-rewrites.md` | ACC (full) | Rewrites to a full URL are allowed; POST and cookie behaviour unstated (SPIKE-01) |
| `docs/disks.md` | ACC | Single instance, daily snapshots (7 days), no zero-downtime deploys |
| `docs/private-network.md`, `docs/private-services.md`, `docs/background-workers.md` | ACC | Private networking; static sites not on the private network; workers cannot receive traffic |
| `docs/web-services.md` | ACC (excerpts) | Port binding, TLS termination |
| `docs/health-checks.md` | ACC | HTTP check semantics and timings |
| `docs/deploys.md` | ACC (excerpts) | Build, pre-deploy and start timeouts; shutdown delay |
| `docs/workflows.md`, `docs/workflows-limits.md` | ACC (main page read; limits by excerpt) | Workflows: Python/Node only, no Docker, run limits, pricing |
| `docs/postgresql-extensions.md`, `docs/postgresql-backups.md` | ACC (excerpts) | PostGIS availability; PITR by plan; logical exports |
| `docs/key-value.md` | ACC (excerpts) | Valkey, persistence, `noeviction` for queues |
| `docs/llms-full.txt` (Python-version section) | ACC (excerpt) | Default Python version (3.14.10) and how to pin it |
| `docs/compute-plans.md`, `docs/workflows-sdk-python.md`, `docs/static-sites.md`, `docs/postgresql-creating-connecting.md` | Downloaded, **not read** | – |
| `docs/postgresql-refresh.md` | INA (HTTP 404) | – |
| Claim of a Key Value price change from 1 Oct 2026 | SRO; **not confirmed** (the pricing page read today shows 256 MB at $10) | Not used |

Prices change. Re-verify on the pricing page before any purchase (DEP-T01).

## 4. Other external sources

### 4.1 3D, frontend and motion

| Source | Status | Used for |
|---|---|---|
| kitware.github.io/vtk-js: docs index, React usage, WebGPU, rendering profiles, ES6 dependency, examples index | ACC (text) | VTK.js capabilities and integration ([3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) §12) |
| Kitware/vtk-js and Kitware/react-vtk-js READMEs | ACC | Packaging, React wrapper status |
| threejs.org examples list; homepage; `VolumeShader.js` in the r187 tarball | ACC | three.js volume rendering approach |
| github.com/mrdoob/three.js/releases ("r187 Latest") | ACC (via fetch tool) | Version |
| threejs.org/docs | Reachable; content not studied in depth | – |
| r3f.docs.pmnd.rs: scaling performance, pitfalls | ACC | R3F performance rules |
| cesium.com: platform, quickstart; deck.gl: OrbitView, layers, what's new | ACC | Option O4 assessment |
| motion.dev: accessibility, `useReducedMotion` | ACC | Motion library choice (ADR-010) |
| gsap.com: licensing, `matchMedia` | ACC | GSAP licence assessment (ADR-010) |
| npm registry (versions, licences, tarball sizes) | ACC | Stack pins (§5) |
| WebGPU behaviour, real-GPU performance, mobile | **Not tested** | B-3D-01…06 |

### 4.2 Scientific software and object storage

| Source | Status | Used for |
|---|---|---|
| MODFLOW 6 repository: release 6.8.2 (30 Oct 2026); README (citation, disclaimer) | ACC (release via fetch tool; README downloaded and read) | R13; ADR-013 |
| FloPy, GSTools, PyKrige, HiGHS READMEs; SciPy `linprog` source | ACC | Engine choices |
| PyPI JSON metadata (versions, licences) | ACC | Stack pins (§5) |
| MinIO README ("THIS REPOSITORY IS NO LONGER MAINTAINED"; AGPL-3.0); archived 2026-04-25 | ACC (README read; archive date via fetch tool) | ADR-008: MinIO rejected |
| Versity S3 Gateway README (Apache-2.0) and release v1.11.0 (2026-11-06) | ACC (README; release via fetch tool) | ADR-008: selected for the full configuration |
| SeaweedFS README (Apache-2.0) and release 4.55 (2026-11-23) | ACC | Fallback |
| RustFS README (Apache-2.0) and release 1.0.7 (2026-11-26) | ACC | Watch list |
| `api.github.com` repository metadata | INA (HTTP 403 to the automated client) | Replaced by the fetch tool |
| Garage | Not attempted | – |

### 4.3 UI/UX references

The 18 references studied, with access status (visually inspected, partially accessed or inaccessible), are listed in [UI_UX_REFERENCE_RESEARCH.md](UI_UX_REFERENCE_RESEARCH.md) §2. Inaccessible: Awwwards (HTTP 502 / connection failure) and SiteInspire (security checkpoint, HTTP 429). Partial: Land-book (CDN refused thumbnails), Recent.design, Figma Community, Mobbin (login wall).

### 4.4 Sources cited by the dossiers (not accessed by us)

| Source | Status | Use in KUAN documents |
|---|---|---|
| [S1] CGWB National Compilation on Dynamic Ground Water Resources of India 2025 (Davanagere AU 85.65%, Semi-Critical; 90.23% Critical in 2024) = D1 [1] | **CIT** | Context only; never presented as well-level evidence |
| [S2] PIB / Ministry of Jal Shakti, 1 Dec 2025 | CIT | Context |
| [S3] Lachassagne, Dewandel & Wyns (2021), hard-rock aquifer review = D1 [2] | CIT | Conceptual model ([HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md)) |
| [S4] Brauns et al. (2022), tank recharge in Karnataka = D1 [3] | CIT | Recharge variability |
| [S5] The Groundwater Project, well interference = D1 [4] | CIT | Superposition caveat |
| [S6] USGS Water-Supply Paper 2220, aquifer tests | CIT | Pumping-test workflow |
| [S7] Kalwij & Peralta (2006) = D1 [5]; [S8] Sreekanth et al. (2016) = D1 [6]; Ranjbar et al. (2025) = D1 [7] | CIT | Prior art |
| [S9] Wagner (1999), data worth | CIT | VOI lineage |
| [S10] USGS MODFLOW 6 page; [S11] FloPy page | CIT (superseded by our direct check of the release, §4.2) | R13 |
| [S12] Reddy, Pavelic & Reddy (2021), APFAMGS = D1 [8] | CIT | Participatory precedent |
| [S13] Seequent Leapfrog Works features | **ACC (visual)**: marketing page inspected | Differentiation |
| [S14] AGS4 format record (UK National Archives) | CIT | Q-D03 |
| [S15] CGWB aquifer mapping, Harihara taluk (2017) | CIT | Future regional context |
| D1 [9] Collins et al. (2020), sheared gneiss, Cauvery basin | CIT | Hard-rock context |

### 4.5 Standards and law (general knowledge; not accessed in M0)

| Item | Status | Use |
|---|---|---|
| WCAG 2.2 (including SC 2.5.8 Target Size, 24 × 24 CSS px) | NV | NFR-A11Y |
| India's Digital Personal Data Protection Act, 2023 | NV; legal advice required (Q-G01) | Governance |
| EPSG:32643 (WGS 84 / UTM zone 43N) for the Davanagere region | NV (standard CRS registry entry) | ADR-018 |
| RFC 9457 problem details | NV | API errors |

## 5. Licences of the pinned stack (from npm and PyPI metadata, 2026-11-29)

**Frontend (npm)**:

| Licence | Packages |
|---|---|
| MIT | react 19.3.1 · react-router 8.5.3 · vite 8.4.0 · @vitejs/plugin-react 6.3.0 · tailwindcss 4.3.5 · three 0.187.0 · @react-three/fiber 9.8.2 · @react-three/drei 10.7.9 · @react-three/postprocessing 3.2.2 · motion 14.14.0 · zustand 5.1.0 · @tanstack/react-query 5.108.4 · openapi-typescript 7.13.0 · fflate 0.8.3 · maath 0.10.8 · vitest 5.1.2 · @testing-library/react 16.3.3 · eslint 10.16.0 · typescript-eslint 8.74.0 |
| Apache-2.0 | typescript 6.0.3 · @playwright/test 1.65.1 |
| BSD-3-Clause | @kitware/vtk.js 38.1.0 |
| ISC | @observablehq/plot 0.6.19 · lucide-react (candidate; version to pin, UX-T02) |
| OFL-1.1 | @fontsource-variable/instrument-sans 5.3.0 · @fontsource/instrument-serif 5.3.0 · @fontsource/ibm-plex-mono 5.3.0 |
| **Rejected** | gsap 3.15.1: "Standard 'no charge' license" (proprietary terms), so ADR-010 chose Motion |

**Backend and science (PyPI)**:

| Licence | Packages |
|---|---|
| MIT | fastapi 0.165.0 · pydantic 2.14.4 · pydantic-settings 2.16.3 · sqlalchemy 2.1.9 · alembic 1.20.1 · geoalchemy2 0.21.0 · highspy 1.16.0 · scikit-gstat 1.0.27 · pyproj 3.8.0 · argon2-cffi 25.1.0 · pytest 9.2.0 · mypy 2.4.1 · ruff 0.17.6 |
| BSD-3-Clause | uvicorn 0.55.0 · pandas 3.1.1 · pyomo 6.11.0 · pykrige 1.7.3 · shapely 2.2.0 · httpx 0.29.0 |
| BSD (classifier) | scipy 1.18.1 |
| Compound | numpy 2.5.5 (BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0) · orjson 3.13.0 (MPL-2.0 AND (Apache-2.0 OR MIT)) · structlog 26.1.0 (MIT OR Apache-2.0) |
| Apache-2.0 | boto3 1.44.13 · render-sdk 1.11.0 (optional) |
| LGPL-3.0 | psycopg 3.3.9 (LGPL-3.0-only) · gstools 1.7.0 |
| MPL-2.0 | hypothesis 6.170.24 (development only) |
| CC0-1.0 | flopy 3.12.0 · modflowapi 1.0.2 (optional) |

**Binaries and services**:

| Component | Licence | Status |
|---|---|---|
| MODFLOW 6.8.2 (USGS) | USGS software; README disclaimer read; licence file not inspected | NV (DEP-T04) |
| HiGHS (inside highspy) | MIT, per the README; the Apache-licensed HiPO extras are not used | ACC |
| PostgreSQL / PostGIS (managed by Render) | PostgreSQL License / GPL-2.0-or-later | NV; used as a managed service, not redistributed |
| Versity S3 Gateway | Apache-2.0 | ACC |

**Obligations**:
* LGPL libraries (psycopg, GSTools) are used unmodified as dynamically imported packages. Their notices go in `THIRD_PARTY_NOTICES` at implementation.
* OFL fonts are self-hosted with the licence file.
* Re-verify everything at implementation start (VER-01).

## 6. Internal evidence produced in M0

| ID | What | Status | Location |
|---|---|---|---|
| B-3D-SW | Renderer benchmarks (three.js r187 versus VTK.js 38.1.0) on CPU software rendering: matrix, repeats, picking, context switch | EXE | Results: [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §2. The harness and raw outputs are in the session scratchpad, outside the repository and ephemeral |
| CALC-01 | Synthetic five-well worked example: P-DET, P-SCN, P-BOX, P-BUD, P-FAIR, frontier, shadow prices (SciPy-HiGHS) | EXE | Results: [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §13; to be reimplemented as golden test T-MATH-11 |
| CALC-02 | EVSI worked example on the CALC-01 ensemble (seed 20261129) | EXE | Results: [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md); golden test T-VOI-03 |
| Contrast checks | WCAG contrast ratios of design-token pairs | EXE | [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §2 |

Scratchpad files are not part of the repository. If the team wants to keep the worked-example scripts, the team leader decides where they go (open question Q-G03).

## Related documents

[ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md) · [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) · [UI_UX_REFERENCE_RESEARCH.md](UI_UX_REFERENCE_RESEARCH.md) · [3D_SIMULATION_RESEARCH.md](3D_SIMULATION_RESEARCH.md) · [RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) · [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md)
