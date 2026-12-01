# 33 — Glossary

| Field | Value |
|---|---|
| Document | `docs/GLOSSARY.md` (33 of 34) |
| Status | Draft v0.1 |
| Last updated | 2026-11-29 |
| Owner (role) | Research/QA lead |
| Sources | Plain-language definitions adapted from [D1 p.18]; KUAN-specific terms defined by this documentation |

Symbols follow the canonical notation in [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §2.

## A–C

| Term | Meaning |
|---|---|
| **α (alpha), response coefficient** | Simplified model parameter: metres of drawdown at protected receptor $j$ per m³/week pumped at well $i$ over the weekly response definition. Unit `m_per_m3_per_week` |
| **ADR** | Architecture Decision Record ([ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md)) |
| **Anisotropy** | Spatial correlation that differs by direction (e.g. along versus across fracture trends); modelled with directional variograms |
| **Aquifer** | A geological formation or system that can store and transmit groundwater |
| **Assessment unit (AU)** | A block, taluk or similar unit used in groundwater resource assessment. The CGWB stage-of-extraction figure refers to an AU, not to individual wells |
| **Baseline drawdown ($s^0$)** | Drawdown at a receptor expected without the cluster's planned pumping in the period (m) |
| **Box set** | Uncertainty set where each coefficient varies independently between lower and upper bounds (Soyster-type worst case) |
| **Budgeted set (Γ)** | Bertsimas–Sim uncertainty set: at most Γ coefficients per receptor deviate to their worst value at once |
| **Calibration status** | One of `measured`, `calibrated`, `inferred`, `expert_assumed`, `synthetic` |
| **CGWB** | Central Ground Water Board (India) |
| **Conditional realization** | A simulated spatial field that honours the observed data at their locations; one equally plausible version of the subsurface given the data and the model |
| **Conditional guarantee** | Robust feasibility holds only if the true response lies in the declared set, the linear response approximation is adequate and the thresholds are valid |
| **Credible subset** | In KUAN's EVSI rule: the scenarios whose likelihood for an observation is at least κ times the best one; the plan is re-optimized over them |
| **CVS** | Competition Vertical Slice, milestone M1 |

## D–F

| Term | Meaning |
|---|---|
| **Data class** | Provenance category of a value: `measured`, `interpreted`, `modelled`, `simulated`, `synthetic`, `conceptual` ([DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) §3) |
| **Delivery factor ($\eta$)** | Fraction of pumped volume that becomes usable irrigation supply (0 < η ≤ 1) |
| **Demand ($d$)** | Usable irrigation demand at a well for the period (m³/week) |
| **Deterministic baseline (P-DET)** | Plan computed with one fixed set of coefficients |
| **Drawdown** | Lowering of groundwater level caused by pumping or other stresses (m) |
| **Dualization** | Using LP duality to rewrite a worst-case constraint over a polyhedral set as ordinary linear constraints [D1 p.18] |
| **EPSG:32643** | WGS 84 / UTM zone 43N, the computation CRS for the Davanagere region |
| **Elastic diagnostic (P-ELASTIC)** | Auxiliary LP that measures how much constraints would have to be relaxed to become feasible; a diagnostic, never a plan |
| **EVPI** | Expected value of perfect information: the most any information could improve the decision |
| **EVSI** | Expected value of sample information: the expected decision improvement from a specific investigation, computed preposterior |
| **Expert scenario** | A small, explicit, hydrogeologist-defined alternative configuration (labelled `expert_assumed`), used when data do not support geostatistics |
| **Fairness frontier** | The trade-off curve between total demand fulfilment and the cap on any participant's normalized shortage |
| **Fractured (fissured) layer** | Rock zone where joints and fractures transmit groundwater; connectivity varies by site |
| **FPO** | Farmer Producer Organisation |

## G–M

| Term | Meaning |
|---|---|
| **Graceful refusal** | Declining to produce a result (`not_assessable`) when evidence is insufficient, with reasons |
| **Hard-rock aquifer** | Groundwater system in crystalline rock where storage and flow are controlled by weathering and fractures |
| **Heuristic priority score (HPS)** | A labelled heuristic for ranking investigations when priors do not support EVSI |
| **HiGHS** | Open-source linear and mixed-integer optimization solver (MIT), used through SciPy and highspy |
| **Hold-out scenario** | A response scenario withheld from optimization and used only to evaluate a plan |
| **In-sample evaluation** | Evaluating a plan on the same scenarios it was optimized over. Robust feasibility there holds by construction |
| **KFB/1** | KUAN Field Bundle, version 1: JSON manifest plus binary Float32 arrays for 3D fields, with provenance ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §6) |
| **Kernel ($h(n)$)** | Pulse response: drawdown at a receptor $n$ weeks after one week of unit pumping; $h(0) = \alpha$ (Phase 3) |
| **Kriging** | Geostatistical interpolation giving an estimate and its variance |
| **MODFLOW 6** | USGS modular hydrologic model (current release 6.8.2, 30 Oct 2026); optional numerical engine in KUAN Phases 2–3 |
| **Manifest (run manifest)** | Immutable record of a run's inputs (hash), versions, options, seeds and outputs, enabling reproduction |

## N–R

| Term | Meaning |
|---|---|
| **Normalized shortage ($\nu$)** | Unmet demand divided by demand for a participant ($u/d$); 1.0 means fully curtailed |
| **P-SCN** | Scenario-robust LP: the protected constraint is enforced for every scenario in a documented finite ensemble (KUAN default) |
| **P-POLY** | Robust LP over a polyhedral set, solved through dualization |
| **PITR** | Point-in-time recovery (Render Postgres backups) |
| **Price of robustness** | Relative loss in usable supply of a robust plan against the deterministic plan on identical inputs |
| **Protected receptor** | A drinking-water well, community source or observation point whose drawdown must stay below a protected limit |
| **Protected limit ($s^{\max}$)** | Maximum allowed drawdown at a receptor (m), with a documented threshold source |
| **Provenance** | Who supplied a value, how it was obtained, when, and from which evidence |
| **Realization** | One equally plausible simulated version of an uncertain spatial field |
| **Response scenario** | A complete, documented set of response coefficients or kernels with the contract fields ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §10) |
| **Robust optimization** | Optimization that enforces constraints for every parameter value inside a specified uncertainty set |
| **Rolling horizon** | Re-planning each week with updated observations and committing only the first week |

## S–Z

| Term | Meaning |
|---|---|
| **Saprolite** | Strongly weathered, relatively porous layer that can store groundwater above fractured rock |
| **Shadow price** | Dual value of a constraint: here, the gain in usable supply (m³) per metre of extra protected limit |
| **SPIKE-01** | Planned experiment on whether a Render static-site rewrite can proxy the API with cookies |
| **Stage of extraction** | Annual groundwater extraction as a percentage of the annual extractable resource of an assessment unit (standard CGWB definition; not re-verified in M0) |
| **StrataBound** | Source of selected internal methods (borehole-informed spatial uncertainty and value of information) integrated into KUAN; not a separate product |
| **Sufficiency gate** | Pre-check that data support a spatial model before any fit |
| **Superposition** | Adding drawdowns from several pumping wells; valid only for linear systems within an operating range |
| **Synthetic** | Generated for testing or demonstration; not a measurement. Always labelled |
| **T, S** | Transmissivity (m²/day) and storativity (–) |
| **Theis generator (T0)** | KUAN's synthetic coefficient generator using the Theis well function: $\alpha = W(u)/(4\pi T \cdot 7)$ |
| **Tier (T0–T3, X)** | Response-operator method levels: T0 synthetic analytical, T1 analytical calibrated to pumping tests, T2 numerical (MODFLOW 6), T3 data-driven kernels from monitoring, X expert-assumed ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §4) |
| **Uncertainty set (U)** | Mathematically defined collection of plausible values for uncertain parameters |
| **Unmet demand ($u$)** | Usable demand not supplied by the plan (m³/week); renamed from the dossiers' `s[i,t]` (R5) |
| **Variogram** | Function describing how dissimilarity between values grows with separation distance |
| **VE** | Vertical exaggeration in 3D (default ×5), always displayed |
| **VOI** | Value of information: the decision value of an investigation, net of cost when units allow |
| **Well interference** | Combined drawdown where the pumping influence of several wells overlaps |

## Related documents

[MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) · [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) · [DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) · [INDEX.md](INDEX.md)
