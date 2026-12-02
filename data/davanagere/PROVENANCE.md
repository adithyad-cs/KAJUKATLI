# Davanagere hybrid scenario cluster — provenance (`davanagere-hybrid-01`)

**What this cluster is.** Regional hydrogeological priors cited from CGWB/NAQUIM Davanagere reports, applied to a hypothetical 500 m farm layout; not calibrated to any well.

**What it is not.** It is not a field pilot, not an observed dataset and not a calibrated model. No value in it was measured at any well. No farm, farmer, well owner or partner is involved.

Source of truth in code: [`engine/kuan_engine/davanagere_hybrid.py`](../../engine/kuan_engine/davanagere_hybrid.py). Seeded by `POST /api/v1/clusters/davanagere-hybrid` (idempotent: 201 on creation, 200 afterwards). Default cluster in the web workspace; the CALC-01 software-test benchmark stays selectable in the header's cluster switcher.

## 1. Provenance labels

| Label (UI) | `data_class` | Applies to |
|---|---|---|
| Cited regional prior · CGWB/NAQUIM | `cited_prior` (scenario `calibration_status`) | Transmissivity and storativity ranges, depth ranges of the weathered and fractured zones, district water-level range, stage of extraction |
| Hypothetical layout | `hypothetical` | Wells W1–W5, receptors R1–R2, coordinates, depths, casing and pump depths, logs and water strikes, pumps, operating hours, crops, demands, protected limits |
| Derived | `derived` | Response coefficients α (forward Theis T0), every plan, field, comparison and EVSI value |
| Software-test benchmark | `software_test` | The separate CALC-01 cluster `clu_calc01_benchmark` only (formerly labelled "synthetic") |

## 2. Cited regional priors (as supplied; not independently verified)

Access status: **CIT** (cited, not accessed from this repository). The CGWB/NAQUIM publication portal was not reachable from the build environment (proxy refusal), so title, year and page of each figure must be checked against the original reports before any external use.

| Prior | Value | Use in KUAN |
|---|---|---|
| Aquifer system | Two-tier weathered and fractured Peninsular Gneiss / schist | Conceptual profile of the hypothetical logs |
| Aq-I weathered zone (saprolite) | 5.7–36.7 m bgl; specific yield ≈ 0.02 | Weathered base of the logs at 30 m; upper storativity S = 0.02 |
| Aq-II fractured basement | 22–200 m bgl (about 80 % of fractures at 50–200 m); specific yield ≈ 0.002 | Water strikes at 58–135 m; lower storativity S = 0.002 |
| District pre-monsoon depth to water | 1.50–14.84 m bgl | Receptor static levels (12.40 and 14.20 m bgl) set inside the range |
| Stage of groundwater extraction — **two assessments** | **85.65 %** (CGWB 2025 compilation, Davanagere assessment unit, Semi-Critical; register [S1]) and **91 %** (2009 excerpt, as supplied by the team) | Context only. Shown side by side; neither replaces the other. Register [S1] also records 90.23 % (Critical) for 2024. Regional indicators, never well-level evidence |
| Harapanahalli irrigation borewells | 6,376 | Context only |
| Channagiri (Nallur) exploratory well transmissivity | 171 m²/day | Upper transmissivity of the ensemble |
| Jagalur well yields | 1–5 l/s (low-yield hard rock) | Context for the low end of the ensemble |

**Ensemble actually solved**: T ∈ {20, 60, 171} m²/day × S ∈ {0.002, 0.005, 0.02} × connection hypothesis {H1, H2} = 18 scenarios; nominal T = 60, S = 0.005, H1. 171 m²/day is the cited value; 20 and 60 m²/day are grid points chosen by the team inside the cited range; S = 0.005 is an intermediate grid point. Specific yield is used as an effective storativity prior, which overstates storage for confined fractured flow; this is a stated assumption. Stress set (out of ensemble): T = 10 m²/day × S ∈ {0.002, 0.005} × {H1, H2}. H2 is an expert-assumed NE–SW fracture coupling W2→R2 (coefficient × 1.8), never inferred from distance or maps.

## 3. Hypothetical layout (500 m × 500 m, EPSG:32643, heights MSL_SOI)

| Well | Easting, northing (m) | Crop (assumed) | Area (ac) | Crop water use (mm/day, assumed) | Pump (HP / m³/h, assumed) | Depth (m) |
|---|---|---|---|---|---|---|
| W1 | 598450, 1598930 | Maize | 2.0 | 5.0 | 5 / 7 | 120 |
| W2 | 598700, 1599250 | Arecanut | 2.5 | 4.5 | 7.5 / 10 | 165 |
| W3 | 598520, 1599380 | Paddy | 1.8 | 8.0 | 7.5 / 10 | 95 |
| W4 | 598860, 1599020 | Sugarcane | 2.2 | 7.0 | 7.5 / 10 | 140 |
| W5 | 598780, 1598950 | Horticulture / vegetables | 1.5 | 5.0 | 5 / 6.5 | 110 |

Weekly demand = area × 4,046.856 m²/ac × crop water use × 7 days (no rainfall credit): 283.3, 318.7, 407.9, 436.3 and 212.5 m³/week (total 1,658.7). Allowed hours 49 h/week (7 h/day of farm power, assumed); delivery factor 0.85. These are a **modelled schedule**, never metered records.

| Receptor | Easting, northing (m) | Ground RL (m MSL) | Static level (m bgl) | Protected limit (m of pumping-induced drawdown) |
|---|---|---|---|---|
| R1 domestic well | 598420, 1599110 | 594.2 | 12.40 | 0.55 |
| R2 community source | 598890, 1599340 | 589.8 | 14.20 | 0.45 |

Coordinates are illustrative placements in the Jagalur–Harapanahalli setting. They do not mark any real well, farm or person. Limits are hypothetical, not regulatory or field-validated thresholds. The display terrain passes through the two receptor RLs; it is a conceptual surface, not a survey.

## 4. Derived values

α is computed forward with the Theis T0 operator from (T, S) and the exact Euclidean distance in EPSG:32643; there is no curve fitting and no calibration. All T0 limitations apply (homogeneous, isotropic, confined, infinite aquifer); hard-rock aquifers violate them. The live results are reported in [`docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md`](../../docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §11 and are reproduced by `engine/tests/test_davanagere_hybrid.py` and `services/api/tests/test_api_davanagere_hybrid.py`. The robust plans' "0 of 18" is **in-sample**.

Before any field use: controlled pumping tests, monitoring, consent and expert review.
