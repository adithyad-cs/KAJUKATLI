"""Planning bundle: the JSON input snapshot of one planning scenario, and conversion to domain objects.

The bundle is what gets validated, hashed (``input_snapshot_hash``) and stored; every run is reproducible from it.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

import numpy as np

from .domain import Demand, PlanningProblem, Receptor, ResponseScenario, ScenarioSet, Well, normalize_data_class
from .units import to_m3_per_week
from .validation import validate_bundle

BUNDLE_VERSION = "1"


class BundleError(ValueError):
    def __init__(self, report: dict[str, Any]):
        super().__init__("planning bundle has blocking validation issues")
        self.report = report


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def sha256_hex(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def scenario_to_dict(s: ResponseScenario) -> dict[str, Any]:
    return {
        "scenario_id": s.scenario_id,
        "label": s.label,
        "receptor_ids": list(s.receptor_ids),
        "well_ids": list(s.well_ids),
        "alpha_m_per_m3_per_week": [[float(v) for v in row] for row in s.alpha],
        "unit": s.unit,
        "response_method": s.response_method,
        "parameters": s.parameters,
        "calibration_status": s.calibration_status,
        "data_class": s.data_class,
        "uncertainty_method": s.uncertainty_method,
        "model_version": s.model_version,
        "pumping_pattern": s.pumping_pattern,
        "drawdown_measure": s.drawdown_measure,
        "planning_horizon": dict(s.planning_horizon),
        "evidence_refs": list(s.evidence_refs),
        "random_seed": s.random_seed,
        "limitations": list(s.limitations),
    }


def scenario_from_dict(d: dict[str, Any]) -> ResponseScenario:
    return ResponseScenario(
        scenario_id=d["scenario_id"],
        label=d.get("label", d["scenario_id"]),
        receptor_ids=tuple(d["receptor_ids"]),
        well_ids=tuple(d["well_ids"]),
        alpha=np.array(d["alpha_m_per_m3_per_week"], dtype=float),
        response_method=d["response_method"],
        parameters=dict(d.get("parameters") or {}),
        calibration_status=normalize_data_class(d["calibration_status"]),
        data_class=normalize_data_class(d["data_class"]),
        uncertainty_method=d.get("uncertainty_method", "unspecified"),
        model_version=d.get("model_version", "0"),
        pumping_pattern=d.get("pumping_pattern", "equivalent_continuous"),
        drawdown_measure=d.get("drawdown_measure", "end_of_period"),
        planning_horizon=dict(d.get("planning_horizon") or {}),
        unit=d.get("unit", ""),
        evidence_refs=tuple(d.get("evidence_refs") or ()),
        random_seed=d.get("random_seed"),
        limitations=tuple(d.get("limitations") or ()),
    )


def set_to_dict(s: ScenarioSet) -> dict[str, Any]:
    return {
        "set_id": s.set_id,
        "name": s.name,
        "role": s.role,
        "nominal_scenario_id": s.nominal_scenario_id,
        "scenarios": [scenario_to_dict(x) for x in s.scenarios],
    }


def set_from_dict(d: dict[str, Any]) -> ScenarioSet:
    return ScenarioSet(
        set_id=d["set_id"],
        name=d.get("name", d["set_id"]),
        role=d["role"],
        scenarios=tuple(scenario_from_dict(x) for x in d["scenarios"]),
        nominal_scenario_id=d.get("nominal_scenario_id"),
    )


def problem_to_bundle(problem: PlanningProblem, sets: list[ScenarioSet], crs: str) -> dict[str, Any]:
    return {
        "bundle_version": BUNDLE_VERSION,
        "crs": crs,
        "policy": {"allow_surplus_pumping": problem.allow_surplus_pumping},
        "wells": [
            {
                "well_id": w.well_id,
                "name": w.name,
                "x_m": w.x_m,
                "y_m": w.y_m,
                "ground_elevation_masl": w.ground_elevation_masl,
                "total_depth_m": w.total_depth_m,
                "casing_depth_m": w.casing_depth_m,
                "pump_depth_m": w.pump_depth_m,
                "pump_rate_m3_per_h": w.pump_rate_m3_per_h,
                "allowed_hours_per_week": w.allowed_hours_per_week,
                "owner_alias": w.owner_alias,
                "data_class": w.data_class,
            }
            for w in problem.wells
        ],
        "demands": [
            {
                "well_id": d.well_id,
                "demand_value": d.demand_m3_per_week,
                "demand_unit": "m3_per_week",
                "delivery_factor": d.delivery_factor,
                "source": d.source,
                "data_class": d.data_class,
            }
            for d in problem.demands
        ],
        "receptors": [
            {
                "receptor_id": r.receptor_id,
                "name": r.name,
                "kind": r.kind,
                "x_m": r.x_m,
                "y_m": r.y_m,
                "baseline_drawdown_m": r.baseline_drawdown_m,
                "protected_limit_m": r.protected_limit_m,
                "threshold_source": r.threshold_source,
                "data_class": r.data_class,
            }
            for r in problem.receptors
        ],
        "scenario_sets": [set_to_dict(s) for s in sets],
    }


def bundle_to_problem(bundle: dict[str, Any]) -> tuple[PlanningProblem, dict[str, ScenarioSet]]:
    """Build domain objects from a bundle. Raises :class:`BundleError` when validation finds blockers."""
    report = validate_bundle(bundle)
    if not report.valid:
        raise BundleError(report.as_dict())
    wells = tuple(
        Well(
            well_id=w["well_id"],
            name=w.get("name", w["well_id"]),
            x_m=float(w["x_m"]),
            y_m=float(w["y_m"]),
            ground_elevation_masl=w.get("ground_elevation_masl"),
            total_depth_m=w.get("total_depth_m"),
            casing_depth_m=w.get("casing_depth_m"),
            pump_depth_m=w.get("pump_depth_m"),
            pump_rate_m3_per_h=(w.get("pump_rate_m3_per_h") if (w.get("pump_rate_m3_per_h") or 0) > 0 else None),
            allowed_hours_per_week=w.get("allowed_hours_per_week"),
            owner_alias=w.get("owner_alias", ""),
            data_class=normalize_data_class(w["data_class"]),
        )
        for w in bundle["wells"]
    )
    by_well = {d["well_id"]: d for d in bundle["demands"]}
    demands = tuple(
        Demand(
            well_id=w.well_id,
            demand_m3_per_week=to_m3_per_week(by_well[w.well_id]["demand_value"], by_well[w.well_id]["demand_unit"]),
            delivery_factor=float(by_well[w.well_id]["delivery_factor"]),
            source=by_well[w.well_id].get("source", ""),
            data_class=normalize_data_class(by_well[w.well_id].get("data_class", "software_test")),
        )
        for w in wells
    )
    receptors = tuple(
        Receptor(
            receptor_id=r["receptor_id"],
            name=r.get("name", r["receptor_id"]),
            kind=r.get("kind", "domestic_well"),
            x_m=float(r["x_m"]),
            y_m=float(r["y_m"]),
            baseline_drawdown_m=r.get("baseline_drawdown_m"),
            protected_limit_m=r.get("protected_limit_m"),
            threshold_source=r.get("threshold_source"),
            data_class=normalize_data_class(r.get("data_class", "software_test")),
        )
        for r in bundle["receptors"]
    )
    policy = bundle.get("policy") or {}
    problem = PlanningProblem(
        wells=wells,
        demands=demands,
        receptors=receptors,
        allow_surplus_pumping=bool(policy.get("allow_surplus_pumping", False)),
    )
    sets = {s["set_id"]: set_from_dict(s) for s in bundle["scenario_sets"]}
    return problem, sets
