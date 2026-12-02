"""Building documented response-scenario ensembles from the T0 generator.

A connection hypothesis (tier X, expert-assumed) multiplies one well→receptor coefficient. It represents a possible
preferential fracture path that a hydrogeologist wants tested; it is never inferred from distance (proximity is not
connectivity).
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import numpy as np

from .. import MODEL_VERSION
from ..domain import CalibrationStatus, DataClass, Receptor, ResponseScenario, ScenarioSet, SetRole, Well
from .theis import distance_m, theis_alpha

T0_LIMITATIONS = (
    "Theis T0: homogeneous, isotropic, confined, infinite aquifer assumed; hard-rock aquifers violate these assumptions",
    "weekly response only; no delayed drawdown, recovery or carry-over between weeks",
    "linear superposition assumed over the operating range (not checked for T0)",
)
BENCHMARK_PARAMETER_NOTE = "software-test benchmark parameters; not regional estimates for any real site"


@dataclass(frozen=True)
class ConnectionHypothesis:
    hypothesis_id: str
    label: str
    pumping_well_id: str | None = None
    receptor_id: str | None = None
    multiplier: float = 1.0
    footprint_radius_m: float = 60.0  # schematic spatial footprint used only for 3D fields (see fields.py)

    def as_parameters(self) -> dict[str, object]:
        return {
            "hypothesis_id": self.hypothesis_id,
            "label": self.label,
            "tier": "X" if self.multiplier != 1.0 else None,
            "pumping_well_id": self.pumping_well_id,
            "receptor_id": self.receptor_id,
            "multiplier": self.multiplier,
            "footprint_radius_m": self.footprint_radius_m,
            "status": "expert_assumed" if self.multiplier != 1.0 else "none",
        }


def theis_t0_scenario(
    wells: tuple[Well, ...],
    receptors: tuple[Receptor, ...],
    transmissivity_m2_per_day: float,
    storativity: float,
    hypothesis: ConnectionHypothesis,
    calibration_status: CalibrationStatus = "software_test",
    data_class: DataClass = "software_test",
    parameter_note: str = BENCHMARK_PARAMETER_NOTE,
) -> ResponseScenario:
    alpha = np.zeros((len(receptors), len(wells)))
    for j, rec in enumerate(receptors):
        for i, well in enumerate(wells):
            r = distance_m(well.x_m, well.y_m, rec.x_m, rec.y_m)
            alpha[j, i] = float(theis_alpha(r, transmissivity_m2_per_day, storativity))
            if hypothesis.pumping_well_id == well.well_id and hypothesis.receptor_id == rec.receptor_id:
                alpha[j, i] *= hypothesis.multiplier
    tag = f"T{transmissivity_m2_per_day:g}_S{storativity:g}_{hypothesis.hypothesis_id}"
    return ResponseScenario(
        scenario_id=f"rsc_{tag}",
        label=f"T{transmissivity_m2_per_day:g} / S{storativity:g} / {hypothesis.hypothesis_id}",
        receptor_ids=tuple(r.receptor_id for r in receptors),
        well_ids=tuple(w.well_id for w in wells),
        alpha=alpha,
        response_method="theis_t0",
        parameters={
            "transmissivity_m2_per_day": transmissivity_m2_per_day,
            "storativity": storativity,
            "period_days": 7,
            "connection_hypothesis": hypothesis.as_parameters(),
        },
        calibration_status=calibration_status,
        data_class=data_class,
        uncertainty_method="expert_bounds",
        model_version=MODEL_VERSION,
        limitations=T0_LIMITATIONS
        + (parameter_note,)
        + (
            ("expert-assumed connection hypothesis; to be tested by a controlled pumping test",)
            if hypothesis.multiplier != 1.0
            else ()
        ),
    )


def theis_t0_set(
    set_id: str,
    name: str,
    role: SetRole,
    wells: tuple[Well, ...],
    receptors: tuple[Receptor, ...],
    transmissivities_m2_per_day: tuple[float, ...],
    storativities: tuple[float, ...],
    hypotheses: tuple[ConnectionHypothesis, ...],
    nominal: tuple[float, float, str] | None = None,
    calibration_status: CalibrationStatus = "software_test",
    data_class: DataClass = "software_test",
    parameter_note: str = BENCHMARK_PARAMETER_NOTE,
) -> ScenarioSet:
    """Full factorial ensemble T × S × hypothesis (deterministic; no random seed needed)."""
    scenarios = tuple(
        theis_t0_scenario(wells, receptors, t, s, h, calibration_status, data_class, parameter_note)
        for t, s, h in product(transmissivities_m2_per_day, storativities, hypotheses)
    )
    nominal_id = None
    if nominal is not None:
        nominal_id = f"rsc_T{nominal[0]:g}_S{nominal[1]:g}_{nominal[2]}"
        if nominal_id not in {s.scenario_id for s in scenarios}:
            raise ValueError(f"nominal scenario {nominal_id} is not part of the ensemble")
    return ScenarioSet(set_id=set_id, name=name, role=role, scenarios=scenarios, nominal_scenario_id=nominal_id)
