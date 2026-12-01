# 06 — Hydrogeology Model (conceptual)

| Field | Value |
|---|---|
| Document | `docs/HYDROGEOLOGY_MODEL.md` (06 of 34) |
| Status | Draft v0.2 — conceptual specification with the M2 borehole implementation record (§9.1); **not reviewed by a hydrogeologist yet** (gate G-SCI-1) |
| Last updated | 2026-12-01 |
| Owner (role) | Hydrogeology / data lead; external hydrogeology advisor (to be recruited) |
| Feeds | [SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md), [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md), [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) |

## 1. Purpose and honesty statement

This document fixes the **conceptual hydrogeological model** that KUAN's data model, spatial uncertainty engine, response operator and 3D scene must respect. It is a *framework for representing evidence*, not a description of any real site. No site has been selected. Davanagere is a motivating regional context, **not an assumed pilot site**. Statements about hard-rock behaviour summarise literature cited by the project dossiers. Those papers were **not re-read in this session** (status `CIT` in [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md)) and must be checked before being quoted in the final presentation.

## 2. Regional context and its correct interpretation

| Evidence | What it supports | What it does **not** support | Source |
|---|---|---|---|
| CGWB 2025 national compilation: Davanagere assessment unit at 85.65% stage of groundwater extraction, **Semi-Critical** (2024: 90.23%, Critical; marked improved) | Groundwater planning is regionally relevant | Not a measurement of any well, village or local fracture connection; not a weekly pumping limit | [D1 p.3–4], (CGWB report cited, `CIT`) |
| PIB release, 1 Dec 2025: Davanagere among Karnataka's Semi-Critical districts | Same regional context | Same limits | (`CIT`) |
| Dynamic Ground Water Resources of Karnataka 2024 (CGWB & GWD) | Deck-cited regional assessment | Same limits | [P1 s.2] (`CIT`) |
| CGWB aquifer mapping, Harihara taluk, Davanagere district (2017) | A future source for local unit descriptions | Not yet read, so no content is assumed | (`CIT`) |

Rule: KUAN must never describe the whole district as over-exploited, or derive a cluster pumping cap from a district or assessment-unit percentage [D1 p.7].

## 3. Conceptual model of weathered crystalline (hard-rock) aquifers

The dossiers adopt the widely used stratiform conceptualisation of weathered crystalline aquifers: a weathered, storage-capable but generally lower-permeability **saprolite** above a more permeable **fractured (fissured) layer**. Storage and hydraulic conductivity depend strongly on weathering profiles, fracture networks and geological discontinuities [D1 p.3], citing Lachassagne, Dewandel & Wyns (2021).

| Unit (KUAN code) | Typical role | KUAN representation | Key uncertainty |
|---|---|---|---|
| `SOIL` / `REGOLITH_TOP` | Thin cover; recharge interface | Surface layer in sections; not modelled hydraulically in Phase 1 | Thickness, infiltration |
| `SAPROLITE` | Capacitive layer: storage (specific yield), lower permeability; can drain into the fissured layer | Unit with thickness surface; Sy and K priors (Phase 2) | Thickness (spatially variable), Sy, K |
| `FISSURED` | Transmissive layer: dense sub-horizontal fissuring near the weathering front; permeability typically decreasing with depth | Unit with base surface; T/K fields (Phase 2) | Depth to base, K with depth, connectivity |
| `FRESH_BASEMENT` | Low permeability; occasional discrete deep fractures | Lower unit; near-impermeable default with optional discrete-fracture scenarios | Presence of productive deep fractures |
| `STRUCTURE` (dyke, quartz vein, shear zone, lineament) | May act as barrier **or** conduit depending on site | Interpreted line or plane objects with confidence; scenario alternatives | Hydraulic role is site-specific (cf. sheared-gneiss connectivity study, Collins et al. 2020 [D1 p.19], `CIT`) |

Figure reference: the conceptual cross-section in [D1 p.4] (ground surface, weathered/saprolite zone, fractured rock layer, less-weathered basement, wells W1–W3, "possible hydraulic connection — measure, do not assume"). KUAN's landing hero and the 3D workspace's conceptual layer follow this ordering. In the workspace, interfaces come only from evidence or modelled realizations ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §4).

## 4. Non-negotiable hydrogeology rules

1. **Proximity is not connectivity.** Never infer hydraulic connection from straight-line distance between wells [D1 p.4].
2. **A continuous random field is not a fracture network.** Gaussian fields can represent spatially correlated properties under stated assumptions. They do not model discrete fracture connectivity or preferential pathways.
3. **Interpretations are labelled.** Weathering boundaries, fracture orientations, water strikes and hydrogeological units carry interpreter, method and confidence. They are never displayed as direct measurements.
4. **Recharge is evidence-based.** Tank or stream recharge varies by catchment setting (Brauns et al. 2022, [D1 p.4], `CIT`). Recharge is never inserted as an unverified constant or used to justify a pumping cap.
5. **3D is not proof.** A 3D geological model does not prove that fractures connect. 3D is used to communicate evidence and model outputs, not to substitute for them.

## 5. Wells and receptors

**Participating wells** (decision units): typically borewells cased through soil and saprolite, with open hole in the fissured layer and basement. The data model records total depth, casing depth, open interval(s), pump setting depth, rated or measured discharge, operating hours and consent status. Dug or dug-cum-bore wells are supported (large-diameter storage effects: [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §6.3).

**Protected receptors** (constraint units): domestic drinking-water borewells, community supply sources and observation wells for which a **protected drawdown limit** (m) or equivalent availability threshold is defined. Each threshold records its **authority or agreement source**, validity period and reviewer. A receptor without a baseline or threshold is **unchecked**, never silently protected or dropped [D1 p.9].

## 6. Water levels, datums and seasonality

* Water levels are stored as measured, with measuring point, vertical datum, timestamp (with timezone) and pumping state (static or pumping, other pumping active).
* Canonical internal representations: depth below ground level (`_mbgl`) for user display and elevation (`_masl` or project datum) for modelling. Conversions require a surveyed or estimated ground elevation with its uncertainty. Without it, levels from different wells are **not compared**.
* Seasonal cycles (monsoon recharge, dry-season decline) are not modelled in Phase 1. They enter Phase 3 as background trajectories $s^0_{j,t}$ or scenario dimensions when time series support them ([MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §10).
* Nonlinearity watch-point (hypothesis, to be confirmed with the advisor): when water levels fall within the fissured layer, productive fissures may dewater, transmissivity can drop and well yields decline. Linear coefficients calibrated at higher water levels would then under-predict drawdown. KUAN records the water-level state at calibration and warns when the current state differs materially (assumption A-H06).

## 7. Physical assumptions by phase

| ID | Assumption | Phase 1 | Phase 2 | Phase 3 | Validation route |
|---|---|---|---|---|---|
| A-H01 | Linear superposition over the operating range | Assumed | Checked against MODFLOW full runs | Checked continuously | Superposition test ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §2) |
| A-H02 | Equivalent-porous-medium representation at cluster scale | n/a (coefficients only) | Assumed, layered | Assumed | Hold-out pumping-test fit; expert review |
| A-H03 | One planning period; no carry-over except baseline | Assumed | Assumed | Replaced by kernels | — |
| A-H04 | Baseline drawdown $s^0$ known per receptor | Required input | Required input | Trajectory | Missing ⇒ receptor unchecked |
| A-H05 | Large-diameter well storage negligible for interference at receptors | Assumed | Reviewed per test | Reviewed | Test interpretation |
| A-H06 | Water-level state at calibration is representative | Not assessed | Recorded | Monitored | State comparison warning |
| A-H07 | Superposition error threshold 10% | – | Default | Default | Advisor to confirm |
| A-H08 | Boundaries far enough not to affect weekly responses (numerical) | – | Assumed per model | Assumed | Sensitivity to domain size |
| A-H09 | Recharge and other pumping are scenario inputs, not predictions | Omitted | Scenario | Scenario | Sensitivity tests |

The full assumption register is in [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md).

## 8. Synthetic parameter ranges (demonstration only)

The synthetic demonstration ([MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §13) uses $T \in \{15, 30, 60\}$ m²/day and $S \in \{0.002, 0.005, 0.01\}$, plus one expert-assumed preferential-connection hypothesis. **These are software-test values, chosen to make the trade-off visible. They are not regional estimates for Davanagere or Karnataka** and must not be presented as such. Real ranges come from pumping-test interpretation and advisor review (gate G-SCI-2).

Phase 2 synthetic geology (for UI and engine testing) will generate interface surfaces with plausible relative ordering (soil above saprolite above fissured layer above basement) and thicknesses with spatial correlation. Every generated object carries `data_class = synthetic` ([SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md) §9).

## 9. How the conceptual model maps into KUAN

| Concept | Data entity | Engine use | 3D representation |
|---|---|---|---|
| Hydrogeological unit | `geologic_unit` (catalogue reviewed per cluster) | Layer assignment; priors | Coloured unit volumes / surfaces (conceptual or modelled) |
| Borehole interval | `borehole_interval` | Conditioning data for interfaces; categorical sequences | Tubes segmented by lithology and weathering |
| Water strike | `borehole_interval.water_strike_*` | Evidence of productive zones (not connectivity) | Markers at depth with confidence |
| Fracture observation | `fracture_observation` | Structural statistics; scenario construction | Discs or ticks at depth with orientation (interpreted) |
| Interface surface | `spatial_realisation` (surface kind) | Layer geometry per realization | Surfaces with realization selector |
| Receptor | `protected_receptor` | Constraint rows | Distinct glyph with limit ring |
| Response scenario | `response_scenario` | α / h | Drawdown field evaluated by the same operator |

### 9.1 As implemented (M2, local): boreholes, frames and the sample-density gate

Engine package `kuan_engine/geology` (pure Python) and API tables `borehole` and `borehole_interval` (migration `0002_m2_borehole_geology`); cluster vertical datum in migration `0003_m2_cluster_frame`. Endpoints: [API_SPECIFICATION.md](API_SPECIFICATION.md) §3.12.

**Records**. A borehole stores its name, collar coordinates **exactly as given** with their CRS, collar elevation with its vertical datum, total depth and data class. Each logged interval stores `from_depth_m` and `to_depth_m` (metres below ground level; boreholes assumed vertical), `lithology_code`, `weathering_class`, `fracture_observed` (yes, no or unknown), `water_strike_depth_m`, `source_type` (`observed`, `interpreted` or `synthetic`, mapped to the data classes `measured`, `interpreted` and `synthetic`), `confidence` (0–1) and, for interpreted intervals, a pseudonymous `interpreter_id`.

**Vocabularies**. Lithology: SOIL, LAT (laterite), SAP (saprolite), FIS (fissured / fractured weathered rock), BAS (less-weathered to fresh basement), QTZ (quartz vein), DOL (dolerite dyke), CLAY, SAND, UNK. Weathering: ISRM grades W1 (fresh) to W6 (residual soil).

**Rules** (blockers stop ingestion and nothing is stored; warnings are stored with the record):

| Rule | Check |
|---|---|
| V-BH-01 | Depths: 0 ≤ from < to, within the total depth; intervals sorted and not overlapping; at least one interval; unique borehole IDs |
| V-BH-02 | Lithology code and weathering class from the vocabularies |
| V-BH-03 | A water strike lies inside its interval |
| V-BH-04 | Provenance: known source type; confidence in [0, 1]; interpreted intervals name an interpreter |
| V-BH-05 | Warning: unlogged gap between intervals (shown as unlogged, never interpolated) |
| V-CRS-01 | Horizontal CRS required as `EPSG:<code>`; `KUAN-LOCAL-SYNTH` only for all-synthetic records and the synthetic demo cluster |
| V-CRS-02 | The borehole CRS equals the cluster CRS. **KUAN never reprojects silently**: reproject with a documented tool before ingestion |
| V-CRS-03 | Supported codes EPSG:4326, EPSG:32643, EPSG:32644, with plausible coordinates (longitude/latitude ranges; UTM easting 100–900 km) |
| V-VD-01 | A collar elevation needs a vertical datum from EGM2008, EGM96, MSL_SOI, WGS84_ELLIPSOID; LOCAL_SYNTH only for synthetic records |
| V-VD-02 | One vertical datum per cluster, equal to the cluster's declared datum. **Heights are never converted silently** |

A new cluster with real coordinates must declare a supported EPSG CRS and a real vertical datum (`POST /api/v1/clusters`); the synthetic frame and datum are reserved for the demo.

**Sample-density gate** (`interpolation_gate`). Variogram, kriging or conditional-simulation work is **blocked** unless all checks pass:

| Rule | Check |
|---|---|
| V-SD-01 | At least **30** distinct borehole locations (locations within 1 mm count once) |
| V-SD-02 | Not (near-)collinear: ratio of the singular values of the centred coordinates σ₂/σ₁ ≥ 0.10 |
| V-SD-03 | The boreholes' convex hull covers ≥ 50 % of the mapped area (the hull of the cluster's wells and receptors). A cluster without wells and receptors has no mapped area, so it is blocked |
| V-SD-04 | A geographic CRS (EPSG:4326) is blocked: distances in degrees are not valid variogram lags |

A blocked gate returns status `blocked`, the label "Diagnostic — interpolation blocked" and the recommendation to use **discrete structural scenarios** (a few documented alternative structures, each carried as a response scenario and evaluated robustly) until enough well-spread boreholes exist. KUAN contains no interpolation code yet; the gate decides only whether it may be attempted.

**Demo**. The synthetic cluster carries five synthetic logs, one at each well, sampled from the conceptual layering used in the 3D view (soil, saprolite, fissured layer, basement). Weathering grades are given only where the unit defines them (soil W6, saprolite W5); the fissured interval carries a synthetic water-strike marker; confidence is shown as "n/a". With N = 5 the gate is blocked.

**Not yet implemented**: raw descriptions next to versioned interpretations, fracture orientation, drilling method and date, strip logs and cross-sections, reviewer approval of sufficiency reports, and any spatial model.

## 10. Hydrogeologist review checklist (gate G-SCI-1)

Adapted from hydrogeology mentor questions:

1. Is the selected cluster one hydrogeological unit, or does it cross distinct aquifer domains?
2. Which variables are adequately sampled for spatial modelling, and which must remain categorical or expert-interpreted?
3. Are borehole logs and fracture or water-strike descriptions consistent enough to compare?
4. Which wells can serve as pumping and observation wells for controlled tests?
5. How should pre-test trends, other pumping and recovery be handled?
6. What response model is defensible over a weekly period, and is additive response acceptable here?
7. What counts as a protected receptor, and who validates its threshold?
8. Is a finite scenario ensemble more defensible than one polyhedral set?
9. Which investigation would most reduce decision-relevant uncertainty?
10. What outcome would make the advisor reject the model or stop a pilot?

## 11. Limitations

This conceptual model is generic to weathered crystalline aquifers as summarised in the dossiers. Site-specific geology (structures, alluvial patches, perched zones, canal-command influences) may require additional units and scenarios. KUAN's design keeps the unit catalogue configurable for that reason.

## Related documents

[SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md) · [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) · [DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) · [3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) · [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md) · [GLOSSARY.md](GLOSSARY.md)
