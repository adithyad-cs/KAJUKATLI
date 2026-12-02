"""Domain records used by the engine (Phase 1 subset of docs/DATA_DICTIONARY_AND_PROVENANCE.md §4).

Records are plain frozen dataclasses with unit-suffixed field names. Every record carries a ``data_class``
(measured | interpreted | modelled | simulated | conceptual | cited_prior | hypothetical | derived | software_test).
``software_test`` marks the CALC-01 benchmark values; the legacy spelling ``synthetic`` is accepted on input only
(see :func:`normalize_data_class`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray

from .units import UNIT_ALPHA, capacity_m3_per_week

DataClass = Literal[
    "measured",
    "interpreted",
    "modelled",
    "simulated",
    "conceptual",
    "cited_prior",
    "hypothetical",
    "derived",
    "software_test",
]
CalibrationStatus = Literal["measured", "calibrated", "inferred", "expert_assumed", "cited_prior", "software_test"]
LEGACY_VALUES = {"synthetic": "software_test"}  # stored before 2026-12-01; never emitted


def normalize_data_class(value: Any) -> Any:
    """Map the legacy label ``synthetic`` to ``software_test``; other values pass through unchanged."""
    return LEGACY_VALUES.get(value, value) if isinstance(value, str) else value


SetRole = Literal["optimization", "holdout", "stress"]

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class Well:
    well_id: str
    name: str
    x_m: float
    y_m: float
    ground_elevation_masl: float | None
    total_depth_m: float | None
    casing_depth_m: float | None
    pump_depth_m: float | None
    pump_rate_m3_per_h: float | None
    allowed_hours_per_week: float | None
    owner_alias: str
    data_class: DataClass

    @property
    def capacity_m3_per_week(self) -> float | None:
        if self.pump_rate_m3_per_h is None or self.allowed_hours_per_week is None:
            return None
        return capacity_m3_per_week(self.pump_rate_m3_per_h, self.allowed_hours_per_week)


@dataclass(frozen=True)
class Demand:
    well_id: str
    demand_m3_per_week: float
    delivery_factor: float
    source: str
    data_class: DataClass


@dataclass(frozen=True)
class Receptor:
    receptor_id: str
    name: str
    kind: str  # domestic_well | community_source | observation_point
    x_m: float
    y_m: float
    baseline_drawdown_m: float | None
    protected_limit_m: float | None
    threshold_source: str | None
    data_class: DataClass

    @property
    def checkable(self) -> bool:
        """A receptor is a protected constraint only with baseline, limit and a documented threshold source (V-REC-01)."""
        return (
            self.baseline_drawdown_m is not None and self.protected_limit_m is not None and bool(self.threshold_source)
        )


@dataclass(frozen=True, eq=False)
class ResponseScenario:
    """Response-scenario contract (docs/HYDRAULIC_RESPONSE_MODEL.md §10), Phase 1 coefficient form.

    ``alpha`` has shape (n_receptors, n_wells) in m per (m³/week), ordered by ``receptor_ids`` × ``well_ids``.
    """

    scenario_id: str
    label: str
    receptor_ids: tuple[str, ...]
    well_ids: tuple[str, ...]
    alpha: FloatArray
    response_method: str
    parameters: dict[str, Any]
    calibration_status: CalibrationStatus
    data_class: DataClass
    uncertainty_method: str
    model_version: str
    pumping_pattern: str = "equivalent_continuous"
    drawdown_measure: str = "end_of_period"
    planning_horizon: dict[str, int] = field(default_factory=lambda: {"period_days": 7, "periods": 1})
    unit: str = UNIT_ALPHA
    evidence_refs: tuple[str, ...] = ()
    random_seed: int | None = None
    limitations: tuple[str, ...] = ()

    def coefficient(self, receptor_id: str, well_id: str) -> float:
        return float(self.alpha[self.receptor_ids.index(receptor_id), self.well_ids.index(well_id)])


@dataclass(frozen=True, eq=False)
class ScenarioSet:
    set_id: str
    name: str
    role: SetRole
    scenarios: tuple[ResponseScenario, ...]
    nominal_scenario_id: str | None = None

    @property
    def scenario_ids(self) -> tuple[str, ...]:
        return tuple(s.scenario_id for s in self.scenarios)

    def alpha_stack(self) -> FloatArray:
        """Array of shape (n_scenarios, n_receptors, n_wells)."""
        return np.stack([s.alpha for s in self.scenarios])

    @property
    def nominal(self) -> ResponseScenario:
        if self.nominal_scenario_id is None:
            raise ValueError(f"scenario set {self.set_id} declares no nominal scenario")
        for s in self.scenarios:
            if s.scenario_id == self.nominal_scenario_id:
                return s
        raise ValueError(f"nominal scenario {self.nominal_scenario_id} not in set {self.set_id}")


@dataclass(frozen=True, eq=False)
class PlanningProblem:
    """Validated inputs for one weekly planning period (Phase 1: |T| = 1)."""

    wells: tuple[Well, ...]
    demands: tuple[Demand, ...]
    receptors: tuple[Receptor, ...]
    allow_surplus_pumping: bool = False
    shortfall_weights: tuple[float, ...] | None = None

    def __post_init__(self) -> None:
        demand_ids = [d.well_id for d in self.demands]
        if demand_ids != [w.well_id for w in self.wells]:
            raise ValueError("demands must be given for every well, in well order")

    @property
    def well_ids(self) -> tuple[str, ...]:
        return tuple(w.well_id for w in self.wells)

    @property
    def receptor_ids(self) -> tuple[str, ...]:
        return tuple(r.receptor_id for r in self.receptors)

    @property
    def checkable_receptors(self) -> tuple[Receptor, ...]:
        return tuple(r for r in self.receptors if r.checkable)

    @property
    def unchecked_receptors(self) -> tuple[Receptor, ...]:
        return tuple(r for r in self.receptors if not r.checkable)

    @property
    def demand(self) -> FloatArray:
        return np.array([d.demand_m3_per_week for d in self.demands], dtype=float)

    @property
    def eta(self) -> FloatArray:
        return np.array([d.delivery_factor for d in self.demands], dtype=float)

    @property
    def capacity(self) -> FloatArray:
        """Q^max per well; wells without a defensible capacity get 0 (excluded, reported by validation)."""
        return np.array([w.capacity_m3_per_week or 0.0 for w in self.wells], dtype=float)

    @property
    def upper_bound(self) -> FloatArray:
        """Q̄ = min(Q^max, d/η) unless surplus pumping is explicitly allowed (MATH §4.2)."""
        cap = self.capacity
        if self.allow_surplus_pumping:
            return cap
        return np.minimum(cap, self.demand / self.eta)

    @property
    def weights(self) -> FloatArray:
        if self.shortfall_weights is None:
            return np.ones(len(self.wells))
        return np.array(self.shortfall_weights, dtype=float)

    def receptor_index(self, receptor_id: str) -> int:
        return self.receptor_ids.index(receptor_id)

    def scenario_alpha(self, scenario: ResponseScenario) -> FloatArray:
        """Coefficients reordered to this problem's receptor and well order."""
        rows = [scenario.receptor_ids.index(r) for r in self.receptor_ids]
        cols = [scenario.well_ids.index(w) for w in self.well_ids]
        return scenario.alpha[np.ix_(rows, cols)]

    def baseline(self) -> FloatArray:
        return np.array(
            [r.baseline_drawdown_m if r.baseline_drawdown_m is not None else np.nan for r in self.receptors]
        )

    def limit(self) -> FloatArray:
        return np.array([r.protected_limit_m if r.protected_limit_m is not None else np.nan for r in self.receptors])
