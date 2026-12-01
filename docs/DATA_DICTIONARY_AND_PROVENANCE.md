# 07 — Data Dictionary and Provenance

| Field | Value |
|---|---|
| Document | `docs/DATA_DICTIONARY_AND_PROVENANCE.md` (07 of 34) |
| Status | Draft v0.2 — canonical field definitions for API, database and engine. A subset is implemented locally (planning bundle, runs, boreholes and intervals as built in §4, validation rules in §7); see [DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md) §9.1 |
| Last updated | 2026-12-01 |
| Owner (role) | Backend lead + QA/data steward |
| Used by | [API_SPECIFICATION.md](API_SPECIFICATION.md), [DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md), [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) |

## 1. Principles

1. **Evidence-first**: every parameter has a source, unit, time, uncertainty and reviewer.
2. **Units in names**: numeric fields carry a unit suffix (`_m`, `_m3_per_week`, …). Dimensionless ratios have explicit names (`delivery_factor`, `storativity`). Canonical units are SI-based, and conversions are logged.
3. **Raw is immutable**: raw uploaded values and files are preserved with SHA-256 hashes. Normalised and interpreted values are separate records that link to the raw source.
4. **No fabrication**: missing values stay null with a reason. The system never imputes a baseline, capacity or coefficient silently [D1 p.9].
5. **Six data classes** label everything shown to users: `measured`, `interpreted`, `modelled`, `simulated`, `synthetic`, `conceptual` (§3).

## 2. Common provenance block

Embedded in every evidence-bearing entity (shown once here; referred to as `⟨prov⟩`):

| Field | Type | Values / unit | Required | Meaning |
|---|---|---|---|---|
| `data_class` | enum | measured, interpreted, modelled, simulated, synthetic, conceptual | yes | What kind of knowledge this is (§3) |
| `source_id` | FK → `evidence_source` | – | yes, except `conceptual` | Document, file, instrument log or person that supplied it |
| `method` | string | e.g. `dip_meter`, `flow_meter`, `log_description`, `theis_fit` | yes | How it was obtained |
| `observed_at` / `valid_from` / `valid_to` | timestamptz | ISO 8601 with timezone | when applicable | Time support |
| `recorded_by` | FK → `app_user` | – | yes | Who entered it |
| `interpreted_by` | FK → `app_user` \| text | – | for `interpreted` | Interpreter |
| `confidence` | enum | low, medium, high | for `interpreted` and `modelled` | Qualitative confidence |
| `uncertainty_value` + `uncertainty_unit` + `uncertainty_kind` | float, text, enum(`sd`, `half_range`, `interval`) | – | recommended | Quantitative uncertainty |
| `quality_flag` | enum | ok, suspect, conflict, rejected | yes | Validation outcome |
| `review_status` | enum | draft, submitted, approved, rejected, superseded | yes | Human review state |
| `version` / `supersedes_id` | int / FK | – | yes | Versioning; edits create new versions |
| `created_at` / `updated_at` | timestamptz | UTC | yes | System times |

## 3. Data classes (user-facing semantics)

| Class | Definition | Example | 3D/UI convention ([DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §9) |
|---|---|---|---|
| `measured` | Directly observed with an instrument or recorded fact | Dip-meter water level; metered pump volume | Solid; badge **M** |
| `interpreted` | Human judgement applied to observations | Saprolite base picked from a log; fracture orientation | Solid with dashed outline; badge **I**; interpreter shown |
| `modelled` | Output of a fitted or reviewed model from evidence | Calibrated α; kriged surface | Smooth colormap; badge **MOD**; method + version |
| `simulated` | Realization or numerical run under stated assumptions | A conditional realization; a MODFLOW scenario head field | Colormap + realization ID; badge **SIM** |
| `synthetic` | Invented for testing or demonstration | The five-well demo cluster | Hatched watermark "SYNTHETIC"; badge **SYN** |
| `conceptual` | Illustrative; not derived from data | Landing-page aquifer artwork; the conceptual cross-section | Desaturated; badge **C**; caption "Conceptual illustration" |

Rule: a derived object's class is the **weakest** of its inputs in the order measured > interpreted > modelled/simulated > synthetic > conceptual. Anything computed from synthetic inputs is synthetic.

## 4. Entities and fields

Types use PostgreSQL vocabulary. PK = ULID text (sortable, opaque) unless stated.

### 4.1 Organisation and governance

**`cluster`** — one planning unit

| Field | Type | Unit | Notes |
|---|---|---|---|
| `cluster_id` | text PK | – | ULID |
| `name` | text | – | |
| `boundary` | geometry(Polygon, 32643) \| null | – | Real clusters in EPSG:32643; synthetic in local CRS (`crs_code`) |
| `crs_code` | text | – | `EPSG:32643` or `KUAN-LOCAL-SYNTH` |
| `planning_period_days` | int | d | 7 in Phase 1 |
| `status` | enum | draft, active, archived | |
| `is_synthetic` | bool | – | True for demo clusters (forces SYNTHETIC watermark) |
| `created_by` | FK app_user | – | |

**`participant`** — a consenting well owner or household (PII separated, [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §5)

| Field | Type | Notes |
|---|---|---|
| `participant_id` | text PK | |
| `cluster_id` | FK | |
| `display_alias` | text | Shown to other participants (e.g. "Farm 3") |
| `pii_ref` | FK → `participant_pii` | Name and phone in a separately protected table |
| `consent_status` | enum: pending, granted, withdrawn | Drives data visibility [D1 p.8] |

**`consent_record`**: `consent_id`, `participant_id`, `scope` (enum: registry, water_levels, pump_data, share_with_group, research), `granted_at`, `withdrawn_at`, `evidence_source_id` (signed form), `recorded_by`.

### 4.2 Wells, pumps and receptors

**`well`** [D1 p.11]

| Field | Type | Unit | Notes |
|---|---|---|---|
| `well_id` | text PK | – | |
| `cluster_id`, `participant_id` | FK | – | |
| `label` | text | – | e.g. "W2" |
| `well_type` | enum | – | borewell, dug_well, dug_cum_bore, observation |
| `location` | geometry(Point) | – | In cluster CRS; original coordinates retained in `location_original` + `location_original_crs` |
| `location_accuracy_m` | float | m | GPS accuracy; spatial relationships are not over-claimed |
| `ground_elevation_masl` + `⟨prov⟩` | float | m | Needed to compare levels between wells |
| `total_depth_m`, `casing_depth_m` | float | m | Below ground level |
| `open_intervals` | jsonb | m | `[{top_m, bottom_m}]` |
| `pump_setting_depth_m` | float | m | |
| `participates_in_allocation` | bool | – | False for observation-only wells |
| `consent_status` | enum | – | Mirrors participant consent for this well |
| `⟨prov⟩` | | | |

**`pump`**

| Field | Type | Unit | Notes |
|---|---|---|---|
| `pump_id`, `well_id` | text | – | |
| `discharge_m3_per_h` + `⟨prov⟩` | float | m³/h | Measured or rated; method required |
| `rated_power_kw` | float | kW | Optional |
| `allowed_hours_per_week` + `⟨prov⟩` | float | h/week | Power-supply or agreed hours (assumption A-O02) |
| `capacity_m3_per_week` | float (derived) | m³/week | `discharge_m3_per_h × allowed_hours_per_week`; resolves the conflicting source fields `pump_capacity_m3_week` and `pump_capacity_m3_day` (R4) |
| `maintenance_state` | enum | – | ok, degraded, unknown |

**`protected_receptor`** [D1 p.11]

| Field | Type | Unit | Notes |
|---|---|---|---|
| `receptor_id` | text PK | – | |
| `cluster_id` | FK | – | |
| `receptor_type` | enum | – | domestic_borewell, community_supply, observation_well, other |
| `well_id` | FK \| null | – | If the receptor is a well |
| `location` | geometry(Point) | – | |
| `baseline_drawdown_m` + `⟨prov⟩` | float \| null | m | Null ⇒ receptor **unchecked** [D1 p.9] |
| `drawdown_limit_m` | float \| null | m | Protected limit |
| `threshold_source` | text | – | Authority or agreement; required to activate |
| `authority_or_agreement`, `valid_from`, `reviewed_by`, `review_date` | text, date, FK, date | – | – |
| `is_active_constraint` | bool (derived) | – | True only if baseline, limit and source exist and are approved |

### 4.3 Demand

**`crop_demand`** [D1 p.11]

| Field | Type | Unit | Notes |
|---|---|---|---|
| `demand_id`, `well_id` | text | – | Demand assigned to a well |
| `period_start` | date | – | Week start (ISO week) |
| `crop_code`, `growth_stage` | text | – | Code lists configurable |
| `crop_area_ha` | float | ha | |
| `irrigation_demand_m3_per_week` | float | m³/week | **Usable** demand $d$ |
| `delivery_factor` | float | – | $\eta \in (0, 1]$ |
| `demand_status` | enum | – | declared, approved (user-declared and approved demand are kept separate) |
| `priority_policy_version` | text | – | Weight / fairness policy reference |
| `⟨prov⟩` | | | |

### 4.4 Observations and tests

**`water_level_observation`**

| Field | Type | Unit | Notes |
|---|---|---|---|
| `observation_id`, `well_id` | text | – | Receptors use their `well_id` |
| `observed_at` | timestamptz | – | |
| `water_level_mbgl` | float | m | Depth below measuring point corrected to ground |
| `measuring_point_height_m` | float | m | Above ground |
| `vertical_datum` | text | – | |
| `measurement_type` | enum | – | static, pumping, recovery |
| `pumping_state_nearby` | enum | – | none, some, unknown |
| `instrument`, `measurement_error_m` | text, float | –, m | |
| `⟨prov⟩` | | | |

**`pumping_event`**: `event_id`, `well_id`, `start_time`, `end_time`, `rate_series_id` (FK → `time_series`), `pumped_volume_m3`, `interruption_flag`, `meter_method`, `rate_uncertainty_m3_per_h`, `test_protocol_id`, `⟨prov⟩`.

**`pumping_test`**: `test_id`, `pumping_well_id`, `observation_well_ids[]`, `protocol` (jsonb: rate, duration, sampling schedule), `pre_test_trend` (jsonb), `recovery_monitored` (bool), `confounders` (text[]), `analysis_ids[]`, `⟨prov⟩`.

**`time_series`**: `series_id`, `kind` (water_level, rate), `unit`, `artifact_id` (Parquet in the artifact store), `n_points`, `t_start`, `t_end`, `sha256`.

### 4.5 Subsurface evidence (Phase 2)

**`borehole`**: `borehole_id`, `well_id` (nullable: exploratory boreholes exist), `location`, `collar_elevation_masl`, `total_depth_m`, `drilled_at`, `log_source_id`, `⟨prov⟩`.

**`borehole_interval`**

| Field | Type | Unit | Notes |
|---|---|---|---|
| `interval_id`, `borehole_id` | text | – | |
| `from_depth_m`, `to_depth_m` | float | m | `from < to`; no overlaps within one interpretation version |
| `lithology_code` | text FK → `lithology_code` | – | Catalogue per cluster |
| `weathering_class` | text | – | Configurable scale (e.g. grades I–VI); mapping reviewed |
| `geologic_unit_code` | text FK | – | SOIL, SAPROLITE, FISSURED, FRESH_BASEMENT, STRUCTURE… ([HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) §3) |
| `fracture_description`, `fracture_orientation` | text, jsonb | –, deg | `{dip_deg, dip_direction_deg}` when measured |
| `water_strike_depth_m`, `water_strike_note`, `water_strike_yield_m3_per_h` | float, text, float | m, –, m³/h | Water strike ≠ connectivity |
| `logger`, `interpreted_by`, `interpretation_confidence` | text | – | – |
| `source_file_hash` | text | – | SHA-256 of the raw log file |
| `raw_text` | text | – | Original log wording preserved |
| `⟨prov⟩` | – | | Raw description vs interpreted values kept separate |

**`fracture_observation`**: `fracture_id`, `borehole_id` \| `outcrop_location`, `depth_m`, `dip_deg`, `dip_direction_deg`, `aperture_note`, `is_open`, `⟨prov⟩`.

**`geologic_unit`** (catalogue): `unit_code`, `cluster_id`, `name`, `description`, `display_color_token`, `order_index`, `reviewed_by`.

**`interpretation_rule`**: `rule_id`, `variable` (e.g. `saprolite_thickness_m`), `definition` (structured jsonb), `version`, `approved_by`.

### 4.6 Models and scenarios

*As implemented (M2, local)*: `borehole_interval` stores `seq`, `from_depth_m`, `to_depth_m`, `lithology_code` (fixed vocabulary SOIL, LAT, SAP, FIS, BAS, QTZ, DOL, CLAY, SAND, UNK), `weathering_class` (ISRM W1–W6), `fracture_observed` (boolean or null), `water_strike_depth_m`, `source_type` (`observed` | `interpreted` | `synthetic`, mapped to the data classes `measured` | `interpreted` | `synthetic`), `confidence` (0–1) and `interpreter_id`. Not yet stored: raw log text, interpretation versions, geologic unit, fracture description and orientation, water-strike yield, source file hash.

**`spatial_model`**: `spatial_model_id`, `cluster_id`, `variable`, `domain`, `crs_code`, `transform` (jsonb), `trend` (jsonb), `variogram` (jsonb: model, sill, range(s), nugget, anisotropy ratio, angle), `sufficiency_report` (jsonb), `diagnostics` (jsonb), `software_versions` (jsonb), `status` (draft, fitted, approved, rejected), `⟨prov⟩` with `data_class = modelled`.

**`spatial_realisation`**: `realisation_id`, `spatial_model_id`, `realisation_set_id`, `random_seed`, `conditioning_data_version` (hash), `artifact_id`, `stats` (jsonb), `data_class` (simulated \| synthetic).

**`response_scenario`**: all fields in [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §10, stored relationally (header) plus `response_coefficient` rows (`scenario_id`, `receptor_id`, `pumping_well_id`, `value_m_per_m3_per_week`, `lower_m_per_m3_per_week`, `upper_m_per_m3_per_week`) and, for Phase 3, `response_kernel` artifacts.

**`uncertainty_set`**: `set_id`, `receptor_id`, `formulation` (scenario, box, polyhedral, budgeted), `scenario_set_id` \| `d_matrix` (jsonb) + `g_vector` (jsonb) \| `gamma`, `checks` (jsonb: non_empty, bounded, containment), `version`, `evidence_refs`.

**`planning_scenario`** (optimization input bundle): `planning_scenario_id`, `cluster_id`, `period_start`, `well_inputs` (refs + overrides), `receptor_refs`, `uncertainty_set_ids`, `objective` (jsonb: weights, λ, cost source), `fairness_policy` (jsonb), `options` (allow_surplus_pumping, pruning), `validation_report` (jsonb), `input_snapshot_hash`, `status`.

### 4.7 Runs, outputs and decisions

**`optimization_run`** [D1 p.11]: `run_id`, `planning_scenario_id`, `formulation` (det, scn, box, poly, bud, fair, mp, elastic), `model_version`, `uncertainty_set_version`, `solver_name`, `solver_version`, `solver_options`, `objective_weights`, `solver_status` (optimal, feasible, infeasible, unbounded, time_limit, numerical_issue, error), `run_outcome` (completed, not_assessable, failed), `objective_value`, `solve_time_ms`, `manifest_artifact_id`, `output_hash`, `random_seed`, `created_by`, `created_at`, `job_id`.

**`schedule_line`** [D1 p.11]: `run_id`, `well_id`, `period_start`, `pumping_m3_per_week`, `unmet_m3_per_week`, `normalized_shortage`, `explanation_code`, `binding_constraints` (jsonb).

**`run_metric`** [D1 p.11]: `run_id`, `evaluation_set_id`, `demand_fulfilment_pct`, `total_pumping_m3_per_week`, `worst_case_drawdown_m` (per receptor jsonb), `constraint_margin_m` (per receptor), `violation_count`, `max_normalized_shortage`, `solve_time_ms`, `data_completeness_pct`.

**`investigation_option`**: `option_id`, `cluster_id`, `action_type` (pumping_test, recovery_monitoring, observation_period, temporary_logger, borehole, geophysical_survey, water_level_campaign), `location`, `targets` (jsonb: wells, receptors, variables), `observation_model` (jsonb), `estimated_cost_value`, `cost_unit` (INR \| CU), `cost_source`, `feasibility` (jsonb: consent, access, season, safety, disruption), `status`.

**`voi_analysis`**: `voi_id`, `run_id` (base plan), `method` (evsi_preposterior, heuristic_priority), `settings` (jsonb: ρ, σ, κ, N, horizon, priors), `results` (jsonb per option: evsi, hps, credible-set size, change narrative), `manifest_artifact_id`, `review_status`.

**`review_decision`**: `decision_id`, `subject_type` (run, spatial_model, voi_analysis, receptor_threshold), `subject_id`, `reviewer_id`, `decision` (approved, rejected, accepted_with_override), `override_reason`, `decided_at`.

### 4.8 Platform

**`evidence_source`**: `source_id`, `kind` (file, document, instrument_log, person_statement, external_publication), `title`, `artifact_id`, `sha256`, `received_at`, `confidentiality` (public, cluster, restricted), `license_note`.

**`artifact`**: `artifact_id`, `kind` (raw_file, field_bundle, realisation, manifest, report, time_series), `storage_backend` (postgres, s3), `object_key`, `content_type`, `byte_size`, `sha256`, `created_by_job_id`, `retention_class`.

**`job`**: `job_id`, `kind`, `status` (queued, running, succeeded, failed, cancelled), `progress_pct`, `attempt`, `max_attempts`, `payload` (jsonb), `result_ref`, `error` (jsonb), `locked_by`, `locked_until`, `created_at`, `started_at`, `finished_at`.

**`app_user`** / **`role_assignment`** / **`audit_event`**: see [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) §3 and §8.

## 5. Import templates (CSV) and canonical mapping

The dossier templates [D1 p.18], map to canonical fields. Importers accept **declared units** and convert them, logging every conversion.

| Template file | Canonical entity | Notable mapping |
|---|---|---|
| `wells.csv` | `well` + `pump` | `pump_capacity_m3_week` or `pump_capacity_m3_day` (legacy template fields) are **not accepted as primary**: importers require `discharge_m3_per_h` and `allowed_hours_per_week`, or record the provided capacity with `method = declared_capacity` and its period |
| `demand.csv` | `crop_demand` | `demand_m3` with `period_id` ⇒ `irrigation_demand_m3_per_week` |
| `levels.csv` / `water_levels.csv` | `water_level_observation` | `water_level_m` requires a stated reference (mbgl or datum) |
| `interaction_bounds.csv` | `response_scenario` (+ coefficients) | `alpha_lower`/`alpha_upper` require `unit` and `response_horizon`; rejected otherwise |
| `protected.csv` / `protected_receptors.csv` | `protected_receptor` | `limit_source` / `threshold_source` mandatory to activate |
| `borehole_intervals.csv` | `borehole_interval` | Raw text preserved; codes mapped through the catalogue |
| `pumping_events.csv` | `pumping_event` | Rate series stored as `time_series` artifacts |
| `run_manifest.json` | `optimization_run` manifest | Schema in [API_SPECIFICATION.md](API_SPECIFICATION.md) §9 |

Future: AGS4-format borehole import was noted as a structured geotechnical transfer format; it is considered for Phase 2+ (question Q-D03).

## 6. Unit normalisation rules

| Input unit | Canonical | Rule |
|---|---|---|
| ft | m | × 0.3048 |
| L/s | m³/h | × 3.6 |
| m³/day | m³/h | ÷ 24 (rate); never converted to a weekly volume without stated hours |
| gallons (imperial) | m³ | × 0.00454609 (only if explicitly declared imperial) |
| m above datum ↔ mbgl | – | Requires ground elevation; otherwise conversion refused |
| Local time | UTC | Timezone required; display in Asia/Kolkata |

Rejected silently never: an ambiguous unit causes a validation error with a message naming the field.

## 7. Validation rules (examples)

| Rule ID | Check | Severity |
|---|---|---|
| V-UNIT-01 | Unit present and convertible | blocker |
| V-RANGE-01 | `delivery_factor` in (0, 1] | blocker |
| V-RANGE-02 | `discharge_m3_per_h` in (0, 200] (configurable plausibility) | warning above range |
| V-RANGE-03 | `water_level_mbgl` within [0, total_depth_m] | warning |
| V-INT-01 | Borehole intervals contiguous and non-overlapping per version | blocker (implemented in M2 as V-BH-01 for order and overlaps, and V-BH-05 for gaps as a warning) |
| V-TIME-01 | Timestamps have a timezone; pumping and level series aligned | blocker |
| V-CRS-01 | A horizontal CRS is declared and recognised (`EPSG:<code>`; `KUAN-LOCAL-SYNTH` only for synthetic records and the demo cluster), and coordinates are present and numeric | blocker |
| V-CRS-02 | A record's CRS equals its cluster's CRS; KUAN never reprojects silently (added in M2) | blocker |
| V-CRS-03 | Coordinates plausible for the declared CRS: supported codes EPSG:4326, EPSG:32643, EPSG:32644; longitude/latitude ranges (catches swapped axes); UTM easting and northing ranges (added in M2) | blocker |
| V-DUP-01 | Duplicate or contradictory observations flagged, raw preserved, adjudication required | blocker until reviewed |
| V-REC-01 | Receptor without baseline or source ⇒ `is_active_constraint = false` and a visible "unchecked" state | warning |
| V-RESP-01 | Response coefficient unit `m_per_m3_per_week`, non-negative, horizon declared | blocker |
| V-CONS-01 | Data shared beyond the owner only with `consent_record.scope = share_with_group` | blocker |
| V-RANGE-04 | Every well has a demand entry; demand ≥ 0; at least one well (added in M1) | blocker |
| V-RANGE-05 | `allowed_hours_per_week` in [0, 168] (added in M1) | blocker |
| V-RANGE-06 | Protected limit > 0 m and baseline ≥ 0 m (blocker); baseline ≥ limit (warning: every plan will be infeasible) (added in M1) | blocker / warning |
| V-RESP-02 | Synthetic response scenarios: results are a software demonstration, never field-ready (added in M1) | info |

| V-BH-01…05 | Borehole intervals: depth order and overlaps, vocabularies, water strike inside its interval, provenance, unlogged gaps (warning). Details in [HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) §9.1 (added in M2) | blocker; V-BH-05 warning |
| V-VD-01…02 | Vertical datum required for a collar elevation, from the controlled list; one datum per cluster, equal to the cluster's; no silent conversion (added in M2) | blocker |
| V-SD-01…04 | Sample-density gate before any interpolation: ≥ 30 distinct locations, not collinear, ≥ 50 % coverage of the mapped area, projected CRS (added in M2) | blocker (interpolation only) |
| V-POLY-01…04 | Polyhedral uncertainty sets: well-formed, non-empty, bounded, numerically checkable ([MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §5.2.1; added in M2) | blocker |
| V-VOI-01…03 | VOI requests: settings, prior weights with a rationale, candidate definitions ([PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) §13; added in M2) | blocker |

*V-CRS-01 refined on 2026-12-01 to match the implementation*: the M0 wording ("coordinates valid for the declared CRS; lat/lon swap detection; point inside the cluster window") is now split into V-CRS-01 (CRS declared and recognised, coordinates present) and V-CRS-03 (plausibility, which catches swapped axes). The cluster-window check is not implemented yet.

Validation produces a **data-quality report** with a completeness score: the share of required fields backed by measurements or explicit assumptions [D1 p.13].

## 8. Missing- and weak-data policy

Adopted from [D1 p.9]:

| Condition | KUAN response |
|---|---|
| Missing pump capacity | Well excluded from optimization until a defensible bound exists |
| No water-level baseline | Receptor constraint unavailable; never fabricated |
| No pumping-test evidence | Synthetic demonstration only; schedules never labelled field-ready |
| Poor coefficient fit | Widen bounds or refuse to issue a recommendation |
| Contradictory measurements | Show the conflict, request review, preserve raw values |
| Infeasible robust model | Report infeasibility and conflicting constraints; never relax protection silently |
| Spatial model fails diagnostics | Block downstream use; offer the expert-scenario route |

## 9. Lineage

Every output traces back through an explicit lineage graph stored in run manifests:

```
evidence_source ─▶ observation / interval (raw ─▶ normalised)
                     └─▶ interpretation (rule vN, interpreter)
                           └─▶ spatial_model ─▶ spatial_realisation (seed)
                                 └─▶ response_scenario (method, versions)
                                       └─▶ uncertainty_set (checks)
                                             └─▶ planning_scenario (input hash)
                                                   └─▶ optimization_run (solver, status, output hash)
                                                         └─▶ schedule / metrics / voi_analysis ─▶ review_decision
```

The 3D inspector's "Provenance" tab renders this chain for any selected object ([3D_SIMULATION_SPECIFICATION.md](3D_SIMULATION_SPECIFICATION.md) §8).

## Related documents

[DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md) · [API_SPECIFICATION.md](API_SPECIFICATION.md) · [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) · [SECURITY_PRIVACY_AND_GOVERNANCE.md](SECURITY_PRIVACY_AND_GOVERNANCE.md) · [GLOSSARY.md](GLOSSARY.md)
