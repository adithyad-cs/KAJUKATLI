"""The CALC-01 software-test benchmark: a five-well cluster (worked example CALC-01, MATHEMATICAL_OPTIMIZATION_MODEL §13).

ALL VALUES ARE SOFTWARE-TEST VALUES, chosen to make the robustness trade-off visible. They are not
measurements, not regional estimates for Davanagere or Karnataka, and not regulatory thresholds. Coordinates are in
the local engineering frame ``KUAN-LOCAL-SYNTH`` (metres, arbitrary origin) and are not real farm locations.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..domain import Demand, PlanningProblem, Receptor, ScenarioSet, Well
from ..fields import _ground
from ..response.scenarios import ConnectionHypothesis, theis_t0_set
from ..voi import Candidate

CRS = "KUAN-LOCAL-SYNTH"
BENCHMARK_THRESHOLD_SOURCE = "software-test benchmark value (not a regulatory or field-validated threshold)"
BENCHMARK_DEMAND_SOURCE = "software-test benchmark value (not a crop-water assessment)"
ALLOWED_HOURS_PER_WEEK = 49.0  # benchmark operating-hours assumption (A-O02)

# (id, name, x, y, pump rate m³/h, demand m³/week, ground elevation, total depth, casing depth, pump depth)
_WELLS = (
    ("wel_W1", "W1", 0.0, 0.0, 10.0, 400.0, 602.4, 92.0, 18.0, 62.0),
    ("wel_W2", "W2", 420.0, 150.0, 12.0, 460.0, 604.1, 110.0, 21.0, 74.0),
    ("wel_W3", "W3", 160.0, 500.0, 8.0, 300.0, 606.3, 85.0, 17.0, 58.0),
    ("wel_W4", "W4", 700.0, 460.0, 11.0, 430.0, 607.0, 101.0, 19.0, 66.0),
    ("wel_W5", "W5", 600.0, -220.0, 9.0, 340.0, 600.8, 96.0, 20.0, 64.0),
)
# (id, name, kind, x, y, baseline m, limit m)
_RECEPTORS = (
    ("rcp_R1", "R1", "domestic_well", 260.0, 260.0, 0.10, 0.55),
    ("rcp_R2", "R2", "community_source", 640.0, 140.0, 0.05, 0.45),
)
DELIVERY_FACTOR = 0.85

OPTIMIZATION_T = (15.0, 30.0, 60.0)
OPTIMIZATION_S = (0.002, 0.005, 0.01)
STRESS_T = (10.0,)  # deliberately outside the documented range: an out-of-set stress test (T-EVAL-02)
STRESS_S = (0.001, 0.002)
NOMINAL = (30.0, 0.005, "H1")

H1 = ConnectionHypothesis("H1", "no preferential connection")
H2 = ConnectionHypothesis(
    "H2",
    "expert-assumed preferential fracture path W2→R2 (coefficient ×1.8)",
    pumping_well_id="wel_W2",
    receptor_id="rcp_R2",
    multiplier=1.8,
)


@dataclass(frozen=True, eq=False)
class DemoCluster:
    cluster_id: str
    name: str
    crs: str
    problem: PlanningProblem
    optimization_set: ScenarioSet
    stress_set: ScenarioSet
    is_software_test: bool = True


def demo_wells() -> tuple[Well, ...]:
    return tuple(
        Well(
            well_id=wid,
            name=name,
            x_m=x,
            y_m=y,
            ground_elevation_masl=round(float(_ground(np.array([x]), np.array([y]))[0]), 2),
            total_depth_m=depth,
            casing_depth_m=casing,
            pump_depth_m=pump,
            pump_rate_m3_per_h=rate,
            allowed_hours_per_week=ALLOWED_HOURS_PER_WEEK,
            owner_alias=f"Participant {name[1:]}",
            data_class="software_test",
        )
        for wid, name, x, y, rate, _d, _z, depth, casing, pump in _WELLS
    )


def demo_receptors() -> tuple[Receptor, ...]:
    return tuple(
        Receptor(
            receptor_id=rid,
            name=name,
            kind=kind,
            x_m=x,
            y_m=y,
            baseline_drawdown_m=s0,
            protected_limit_m=smax,
            threshold_source=BENCHMARK_THRESHOLD_SOURCE,
            data_class="software_test",
        )
        for rid, name, kind, x, y, s0, smax in _RECEPTORS
    )


def demo_demands() -> tuple[Demand, ...]:
    return tuple(
        Demand(
            well_id=wid,
            demand_m3_per_week=d,
            delivery_factor=DELIVERY_FACTOR,
            source=BENCHMARK_DEMAND_SOURCE,
            data_class="software_test",
        )
        for wid, _n, _x, _y, _r, d, *_rest in _WELLS
    )


def demo_cluster() -> DemoCluster:
    wells, receptors = demo_wells(), demo_receptors()
    problem = PlanningProblem(wells=wells, demands=demo_demands(), receptors=receptors)
    opt = theis_t0_set(
        "rss_demo_calc01",
        "Documented ensemble: T × S × connection hypothesis (18 scenarios)",
        "optimization",
        wells,
        receptors,
        OPTIMIZATION_T,
        OPTIMIZATION_S,
        (H1, H2),
        nominal=NOMINAL,
    )
    stress = theis_t0_set(
        "rss_demo_stress",
        "Out-of-set stress scenarios: T = 10 m²/day (below the documented range)",
        "stress",
        wells,
        receptors,
        STRESS_T,
        STRESS_S,
        (H1, H2),
    )
    return DemoCluster(
        cluster_id="clu_calc01_benchmark",
        name="CALC-01 software-test benchmark (five wells)",
        crs=CRS,
        problem=problem,
        optimization_set=opt,
        stress_set=stress,
    )


def demo_voi_candidates() -> list[Candidate]:
    """The two documented candidate investigations of [CALC-02] (docs/PHASE3_VOI_AND_DECISION_INTELLIGENCE.md §6).

    Both pump 100 m³/day for 24 h and read the drawdown at the observed receptor (σ = 0.02 m, A-V01). No costs are
    attached: KUAN does not invent prices; users enter costs in their own unit.
    """
    return [
        Candidate(
            action_id="inv_A1",
            kind="pumping_test",
            label="A1: pumping test at W2, observe R2 (24 h, 100 m³/day)",
            well_id="wel_W2",
            receptor_id="rcp_R2",
            origin="documented",
            addresses="W2→R2 response and the expert-assumed H2 connection (binding at R2)",
        ),
        Candidate(
            action_id="inv_A2",
            kind="pumping_test",
            label="A2: pumping test at W1, observe R1 (24 h, 100 m³/day)",
            well_id="wel_W1",
            receptor_id="rcp_R1",
            origin="documented",
            addresses="W1→R1 response",
        ),
    ]
