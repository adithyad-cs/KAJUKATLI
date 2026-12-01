# 08 — Spatial Uncertainty Model (StrataBound-derived)

| Field | Value |
|---|---|
| Document | `docs/SPATIAL_UNCERTAINTY_MODEL.md` (08 of 34) |
| Status | Draft v0.1 — specification; **no spatial engine implemented** (only the pre-interpolation sample-density gate, §3); no real borehole data available |
| Last updated | 2026-12-01 |
| Owner (role) | Spatial/geostatistics engineer; hydrogeology advisor approval required (gate G-SCI-3) |
| Depends on | [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md), [DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) |
| Feeds | [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md), [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md), [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) |

## 1. Purpose and boundary

StrataBound was a geotechnical uncertainty workflow. It ingested structured borehole logs, estimated spatial correlation with variograms including anisotropy, generated conditional 3D random-field realizations, propagated them through an engineering response model, and used Bayesian information gain to choose the next borehole. Its original source brief was not supplied (`Internal B`, unavailable). KUAN reuses **the information architecture and selected geostatistical techniques**, adapted to hard-rock hydrogeology. It **does not import** foundation settlement modelling or soil-stratigraphy assumptions that ignore weathering and fracture-controlled flow.

The purpose of this module is to represent **what is unknown between sparse subsurface observations** as an auditable ensemble of plausible parameter scenarios, ready for conversion into hydraulic-response scenarios ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §1).

## 2. Candidate variables and admissible methods

Each variable must first be *defined*. KUAN does not run a variogram on an ill-defined mixture of lithology labels, fracture descriptions and pump yields.

| Variable (KUAN code) | Support | Admissible method | Cautions | Phase |
|---|---|---|---|---|
| `saprolite_thickness_m` | Point (borehole) | Conditional Gaussian simulation after a transform suited to a positive, bounded variable; trend model if justified; possibly several domains | Needs enough observations; check non-Gaussian and bounded behaviour | 2 |
| `weathered_zone_thickness_m` (saprolite + fissured) | Point | As above | As above | 2 |
| `depth_to_weathered_rock_interface_m` | Point | Derived from thicknesses (§4.4) to enforce ordering | Interface definition must be agreed | 2 |
| `log10_hydraulic_conductivity_m_per_day` / `log10_transmissivity_m2_per_day` | Test-scale (pumping test) | Log transform; anisotropic variogram; conditional simulation only if sample geometry supports it | Sparse tests rarely support stable variograms; test sensitivity to model choice | 2–3 |
| `geologic_unit` (categorical) | Interval | Indicator geostatistics, plurigaussian simulation (GSTools PGS), object-based simulation, or interpreted surfaces with alternatives | Never encode categories as a continuous Gaussian variable without justification | 2 |
| Fractures / water strikes | Point or interval observations with orientation | Structural mapping, fracture-set statistics, **discrete network scenarios** constrained by pumping tests | Never infer connectivity from proximity or lineaments alone | 2 (expert scenarios) / 3 (stochastic DFN research) |
| Recharge / boundary influence | Area | Scenario ranges or coupled-model ensembles | Not assigned to a cluster as an exact constant | 3 |

## 3. Data-sufficiency gates (no forced geostatistics)

Before fitting any spatial model, the engine computes a **sufficiency report** and the reviewer approves or rejects it. Thresholds are defaults, to be confirmed by the advisor (assumption A-S01). They follow common geostatistical practice, but the textbook values were not re-verified in this session (NV):

| Check | Default pass condition | If failed |
|---|---|---|
| Number of independent conditioning data for the variable | ≥ 30 for an exploratory variogram, ≥ 50 for an anisotropic one | Use an expert-specified variogram with sensitivity analysis, or no spatial model |
| Pairs per lag bin | ≥ 30 per bin; lags only up to about half the maximum separation | Merge bins or reduce maximum lag; mark low-confidence bins |
| Spatial coverage | Data span the modelling window; no unsampled area larger than one correlation length without disclosure | Restrict the model window; show a coverage warning in 3D |
| Support consistency | Same measurement support and method across data | Split variables by support; do not mix |
| Stationarity / trend | Trend tested (drift against coordinates or elevation) | Universal or external-drift kriging, or domain split |
| Outliers and duplicates | Reviewed and adjudicated, raw values preserved | Block until reviewed |

*As implemented (M2, local)*: the location checks run before any interpolation can start (`kuan_engine/geology/density.py`, rules V-SD-01…04; [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) §9.1): at least 30 distinct borehole locations, not collinear (σ₂/σ₁ ≥ 0.10), coverage of at least 50 % of the mapped area, and a projected CRS. A failure blocks interpolation and recommends discrete structural scenarios. Lag-pair counts, the anisotropy threshold and the reviewer's approval belong to the spatial engine, which is not implemented.

If the gates fail, KUAN offers **expert scenario construction** instead: a small, explicit set of alternative interface or parameter configurations defined by the hydrogeologist (typically 3–7), each labelled `expert_assumed`. This is often more defensible for sparse hard-rock data than a poorly supported random field.

## 4. Workflow (implementation mapping)

The steps follow, mapped to GSTools 1.7.0 (LGPL-3.0, Python ≥ 3.8), whose documented features include variogram estimation and fitting, directional variograms, kriging, conditioned field generation, transformations and plurigaussian simulation (README read during research). PyKrige 1.7.3 (BSD-3) is an alternative for 2D/3D ordinary and universal kriging, and scikit-gstat 1.0.27 (MIT) an optional variogram-diagnostics aid.

### 4.1 Derive the variable from evidence

Example: saprolite thickness at a borehole equals the depth of the agreed weathering transition minus the soil base, using a **versioned interpretation rule** (for example "first interval with weathering grade ≤ III below saprolite intervals"). Every derived value links to its source intervals, interpreter and confidence. Interpretation rules are reviewed and versioned ([DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) §6).

### 4.2 Exploratory analysis

Histograms, location maps, trend plots against x, y and elevation, declustering weights for clustered sampling, and duplicate or co-located detection. Results are stored as diagnostics attached to the spatial model record.

### 4.3 Transform

Positive or bounded variables are transformed (log, or a normal-score/Box-Cox-type transform from GSTools normalizers) and back-transformed per realization. The chosen transform is stored with its parameters.

### 4.4 Ordering constraints between surfaces

Interfaces must be stacked physically (soil base above saprolite base above fissured-layer base). KUAN simulates **thicknesses** (positive after back-transform) and stacks them:

```
depth_base_saprolite = depth_base_soil + thickness_saprolite
depth_base_fissured  = depth_base_saprolite + thickness_fissured
```

This guarantees ordering by construction. Correlation between thicknesses is modelled only if supported, for example through co-simulation or an expert-specified correlation; otherwise it is assumed independent and that assumption is disclosed.

### 4.5 Experimental variograms and anisotropy

* Omnidirectional variogram, then directional variograms (default azimuths 0°, 45°, 90°, 135° with ±22.5° tolerance and a bandwidth limit) when the data count passes the anisotropy gate.
* Fit candidate models (exponential, spherical, Gaussian, Matérn) with nugget. Select by weighted fit and cross-validation, never by appearance alone.
* Geometric anisotropy is a ratio plus a rotation angle, stored explicitly. A rose plot is shown in the Spatial Uncertainty screen.

### 4.6 Kriging and conditional simulation

* Kriging (ordinary, universal or external drift) gives the estimate and kriging variance, used for diagnostics and display only.
* Conditional realizations via GSTools `CondSRF` with **recorded seeds**. Measurement error is honoured: exact interpolation only where data are exact, otherwise a nugget or error term.
* **Hard-conditioning check**: each realization reproduces conditioning values within the declared measurement error at data locations.
* Categorical units use indicator or plurigaussian simulation, or interpreted alternative surfaces (§2).

### 4.7 Realism and validation

| Diagnostic | Target |
|---|---|
| Leave-one-out cross-validation | Standardized errors roughly zero mean and unit variance; no spatial pattern in residuals |
| Variogram reproduction | Realization variograms bracket the model |
| Histogram reproduction | Realization histograms consistent with the declustered data |
| Section realism | Expert inspects cross-sections; geological relationships respected |
| Synthetic-truth recovery (§9) | The ensemble covers the known truth at hold-out locations at the stated rate |

A model that fails diagnostics is **not passed silently**. The run status becomes `spatial_model_rejected` and downstream steps are blocked.

### 4.8 Ensemble size and convergence

Default 100 realizations, increased until the decision-relevant statistics stabilise: 5th and 95th percentile drawdown at binding receptors change by less than 2% when the ensemble size is doubled (assumption A-S03). Optimization may use a reduced representative set; evaluation always uses the full ensemble ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §12).

### 4.9 Provenance (mandatory)

Each realization stores: random seed, variogram model and parameters, anisotropy, transform, trend, conditioning-data version hash, software versions (GSTools, NumPy, kuan_engine), interpretation-rule version, expert override history and reviewer.

## 5. From geology to hydraulic parameters

Per realization $m$, a parameter set $\theta^{(m)}$ is assembled:

* Layer geometry from §4.4.
* Hydraulic properties per unit: either constants per realization (drawn from advisor-approved priors) or spatial fields (for example log-K) where the gates pass. Example transmissivity of the transmissive layer: $T^{(m)}(x,y) = K^{(m)}_{\text{fis}}(x,y)\,b^{(m)}_{\text{fis}}(x,y)$. Correlations between geometry and K are modelled only with evidence.
* Structural scenarios (dykes or fracture zones) are superimposed as alternative configurations, each a separate scenario family, never blended into a smooth field.

$\theta^{(m)}$ is then passed to the response operator ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §4) to obtain $\alpha^{(m)}$ and later $h^{(m)}$.

## 6. Uncertainty propagation and its presentation

* The output to the optimizer is an **ensemble of response scenarios**, never a voxel field.
* The output to users comprises realization browsing, statistics fields (mean, standard deviation, P10/P90), and **fraction-of-realizations maps** such as "fraction of realizations in which the fissured layer is deeper than 30 m". These are labelled "fraction of N realizations", **not probability**, unless the ensemble is formally calibrated [D1 p.9].
* Sensitivity to the variogram choice is shown by comparing alternative models' ensembles on the decision metrics (fulfilment and worst-case margin), not only on maps.

## 7. Interfaces

| Input | From |
|---|---|
| Borehole intervals, water strikes, fracture observations | Evidence Manager ([APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) §6) |
| Unit catalogue, interpretation rules | Hydrogeology workspace |
| Window, CRS (EPSG:32643 for real data; `KUAN-LOCAL-SYNTH` for synthetic) | Cluster definition |

| Output | To |
|---|---|
| `spatial_model` record + diagnostics | API / DB ([DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md)) |
| `spatial_realisation` artifacts (KFB/1 field bundles: surfaces, unit volumes, property grids) | Artifact store; 3D renderer ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §6) |
| Parameter sets $\theta^{(m)}$ | Response engine |

API operations (see [API_SPECIFICATION.md](API_SPECIFICATION.md) §7): `POST /api/v1/clusters/{cluster_id}/spatial-models` (create and fit, as a job), `GET …/spatial-models/{id}/diagnostics`, `POST …/spatial-models/{id}/realisation-sets` (simulate, as a job), `POST …/spatial-models/{id}/review` (approve or reject).

## 8. Compute considerations

Conditional simulation of 2D surfaces at 128 × 128 for 100 realizations is light. 3D property fields (for example 128 × 128 × 32 × 100 realizations × 4 bytes ≈ 210 MB) are heavier and are produced by the worker, stored as compressed artifacts, and **never shipped wholesale to the browser**. Only statistics and user-selected realizations are streamed ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §9). Runtime is to be benchmarked (B-SP-01 in [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md)).

## 9. Synthetic Phase 2 demonstration dataset ("synthetic truth")

To build and test the engine before real data exist, KUAN generates a **known synthetic truth**:

1. Define true thickness fields from a known variogram (for example exponential, anisotropy ratio 2:1 at 30°) over a 2.5 km × 2.5 km window in `KUAN-LOCAL-SYNTH`.
2. Sample 36–60 synthetic boreholes with realistic logging noise and interval coding.
3. Run the full workflow blind, without access to the truth parameters.
4. Score: variogram parameter recovery, cross-validation statistics, and ensemble coverage of the truth at hold-out boreholes.

Every object is labelled `synthetic`. The dataset exists to validate software behaviour, not hydrogeology. It is also the Phase 2 demo content.

## 10. What KUAN must never do

* Present a smooth 3D colour field as a fracture-network model.
* Present a realization as measured geology.
* Claim connectivity between specific wells from a spatial model.
* Hide a failed diagnostic, or auto-approve a spatial model. Expert review is not automated.

## 11. Limitations and open questions

Sparse hard-rock datasets often fail the sufficiency gates. That is an expected and acceptable outcome, and the fallback is explicit expert scenarios. Whether KUAN should support stochastic discrete-fracture-network generation in Phase 3 is open (question Q-S02 in [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md)). The dossiers recommend structural mapping and explicit network scenarios constrained by tests rather than generic random fields.

## Related documents

[HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) · [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) · [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) · [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) · [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) · [GLOSSARY.md](GLOSSARY.md)
