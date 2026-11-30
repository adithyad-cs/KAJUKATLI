"""Scenario evaluator (docs/MATHEMATICAL_OPTIMIZATION_MODEL.md §11). All metrics are computed here, never in the UI.

Evaluation results are labelled (FR-P1-046):
* ``in_sample``: every evaluated scenario was enforced during optimization (robust feasibility holds by construction);
* ``hold_out``: no evaluated scenario was enforced;
* ``overlap``: some were;
* ``stress``: a set declared as out-of-set stress scenarios.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

from .domain import FloatArray, PlanningProblem, ScenarioSet

VIOLATION_TOLERANCE_M = 1e-6
EvaluationLabel = Literal["in_sample", "hold_out", "overlap", "stress"]


@dataclass(frozen=True)
class ScenarioOutcome:
    scenario_id: str
    label: str
    drawdown_m: dict[str, float]
    margin_m: dict[str, float]
    violated_receptor_ids: tuple[str, ...]

    @property
    def violated(self) -> bool:
        return bool(self.violated_receptor_ids)


@dataclass(frozen=True)
class PlanEvaluation:
    scenario_set_id: str
    evaluation_label: EvaluationLabel
    n_scenarios: int
    violations: int
    outcomes: tuple[ScenarioOutcome, ...]
    worst_drawdown_m: dict[str, float]
    worst_margin_m: dict[str, float]
    nominal_drawdown_m: dict[str, float] | None
    nominal_margin_m: dict[str, float] | None
    unchecked_receptor_ids: tuple[str, ...]
    total_pumping_m3: float
    usable_supply_m3: float
    total_demand_m3: float
    total_unmet_m3: float
    fulfilment_pct: float
    unmet_m3: dict[str, float]
    normalized_shortage: dict[str, float]
    max_normalized_shortage: float
    shortage_spread: float


def label_for(scenario_set: ScenarioSet, enforced_scenario_ids: set[str]) -> EvaluationLabel:
    if scenario_set.role == "stress":
        return "stress"
    ids = set(scenario_set.scenario_ids)
    if ids <= enforced_scenario_ids:
        return "in_sample"
    if not ids & enforced_scenario_ids:
        return "hold_out"
    return "overlap"


def supply_metrics(problem: PlanningProblem, q: FloatArray) -> dict[str, object]:
    d, eta = problem.demand, problem.eta
    usable = np.minimum(eta * q, d)
    unmet = np.maximum(d - eta * q, 0.0)
    nu = np.divide(unmet, d, out=np.zeros_like(unmet), where=d > 0)
    total_d = float(d.sum())
    return {
        "total_pumping_m3": float(q.sum()),
        "usable_supply_m3": float(usable.sum()),
        "total_demand_m3": total_d,
        "total_unmet_m3": float(unmet.sum()),
        "fulfilment_pct": 100.0 * (1.0 - float(unmet.sum()) / total_d) if total_d > 0 else 100.0,
        "unmet_m3": dict(zip(problem.well_ids, map(float, unmet), strict=True)),
        "normalized_shortage": dict(zip(problem.well_ids, map(float, nu), strict=True)),
        "max_normalized_shortage": float(nu.max()) if len(nu) else 0.0,
        "shortage_spread": float(nu.max() - nu.min()) if len(nu) else 0.0,
    }


def receptor_drawdown(problem: PlanningProblem, alpha: FloatArray, q: FloatArray) -> FloatArray:
    """s_j = s0_j + Σ_i α_ji q_i (m). NaN for receptors without a baseline."""
    return problem.baseline() + alpha @ q


def evaluate_plan(
    problem: PlanningProblem, q: FloatArray, scenario_set: ScenarioSet, enforced_scenario_ids: set[str]
) -> PlanEvaluation:
    q = np.asarray(q, dtype=float)
    smax = problem.limit()
    checkable = [r.checkable for r in problem.receptors]
    rids = problem.receptor_ids
    outcomes = []
    for scen in scenario_set.scenarios:
        dd = receptor_drawdown(problem, problem.scenario_alpha(scen), q)
        margin = smax - dd
        violated = tuple(
            rid for rid, m, ok in zip(rids, margin, checkable, strict=True) if ok and m < -VIOLATION_TOLERANCE_M
        )
        outcomes.append(
            ScenarioOutcome(
                scen.scenario_id,
                scen.label,
                {rid: float(v) for rid, v, ok in zip(rids, dd, checkable, strict=True) if ok},
                {rid: float(v) for rid, v, ok in zip(rids, margin, checkable, strict=True) if ok},
                violated,
            )
        )
    checked_ids = [rid for rid, ok in zip(rids, checkable, strict=True) if ok]
    worst = {rid: max(o.drawdown_m[rid] for o in outcomes) for rid in checked_ids}
    worst_margin = {rid: min(o.margin_m[rid] for o in outcomes) for rid in checked_ids}
    nominal_dd = nominal_margin = None
    if scenario_set.nominal_scenario_id is not None:
        nom = next(o for o in outcomes if o.scenario_id == scenario_set.nominal_scenario_id)
        nominal_dd, nominal_margin = dict(nom.drawdown_m), dict(nom.margin_m)
    sm = supply_metrics(problem, q)
    return PlanEvaluation(
        scenario_set_id=scenario_set.set_id,
        evaluation_label=label_for(scenario_set, enforced_scenario_ids),
        n_scenarios=len(outcomes),
        violations=sum(1 for o in outcomes if o.violated),
        outcomes=tuple(outcomes),
        worst_drawdown_m=worst,
        worst_margin_m=worst_margin,
        nominal_drawdown_m=nominal_dd,
        nominal_margin_m=nominal_margin,
        unchecked_receptor_ids=tuple(r.receptor_id for r in problem.unchecked_receptors),
        total_pumping_m3=float(sm["total_pumping_m3"]),  # type: ignore[arg-type]
        usable_supply_m3=float(sm["usable_supply_m3"]),  # type: ignore[arg-type]
        total_demand_m3=float(sm["total_demand_m3"]),  # type: ignore[arg-type]
        total_unmet_m3=float(sm["total_unmet_m3"]),  # type: ignore[arg-type]
        fulfilment_pct=float(sm["fulfilment_pct"]),  # type: ignore[arg-type]
        unmet_m3=sm["unmet_m3"],  # type: ignore[arg-type]
        normalized_shortage=sm["normalized_shortage"],  # type: ignore[arg-type]
        max_normalized_shortage=float(sm["max_normalized_shortage"]),  # type: ignore[arg-type]
        shortage_spread=float(sm["shortage_spread"]),  # type: ignore[arg-type]
    )


def price_of_robustness_pct(problem: PlanningProblem, q_deterministic: FloatArray, q_robust: FloatArray) -> float:
    """PoR = (V_DET − V_ROB) / V_DET in usable supply, on identical inputs (MATH §9)."""
    v_det = float(np.minimum(problem.eta * q_deterministic, problem.demand).sum())
    v_rob = float(np.minimum(problem.eta * q_robust, problem.demand).sum())
    return 100.0 * (v_det - v_rob) / v_det if v_det > 0 else 0.0
