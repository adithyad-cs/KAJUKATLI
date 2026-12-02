"""Scene data for the landing hero: a dramatised view of the CALC-01 software-test benchmark.

Every value the hero shows comes from this function, so the landing page never invents numbers:

* the benchmark terrain and the conceptual layer surfaces (data class ``conceptual``);
* the benchmark wells, borehole logs and receptors (``software_test``);
* the scenario-robust (P-SCN) plan, the deterministic plan for comparison, and the robust plan's modelled drawdown
  under the nominal response (``derived`` from benchmark inputs; depth-averaged Theis T0 approximation).

The web app imports the exported JSON (``scripts/export_hero_scene.py``); ``engine/tests/test_hero_scene.py`` fails
when the committed asset no longer matches this function.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from kuan_engine import ENGINE_VERSION, MODEL_VERSION
from kuan_engine.evaluation import evaluate_plan
from kuan_engine.fields import (
    CONCEPTUAL_LABEL,
    DRAWDOWN_LIMITATIONS,
    GridSpec,
    _layers,
    drawdown_components,
    synthetic_boreholes,
)
from kuan_engine.optimization.formulations import FORMULATION_LABELS, limiting_factors, solve_plan
from kuan_engine.synthetic.demo_cluster import demo_cluster

HERO_FORMAT = "kuan-hero-scene/1"
# 1 km square around the cluster, 25 m spacing. No well or receptor lies on a node, so no node sits on the
# logarithmic singularity of the Theis response at a pumping well.
HERO_GRID = GridSpec(origin_x_m=-150.0, origin_y_m=-380.0, spacing_m=25.0, nx=41, ny=41)
SOIL_THICKNESS_M = 1.5  # as in the benchmark borehole logs
BLOCK_BOTTOM_MASL = 490.0  # below the deepest benchmark well bottom (W2: 499 m asl)
BINDING_TOLERANCE_M = 1e-6


def _rounded(a: Any, nd: int) -> list[float]:
    return [round(float(v), nd) for v in np.asarray(a, dtype=float).ravel()]


def hero_scene_data() -> dict[str, Any]:
    demo = demo_cluster()
    problem, opt = demo.problem, demo.optimization_set
    robust = solve_plan(problem, "scn", opt)
    det = solve_plan(problem, "det", opt)
    if not (robust.has_plan and det.has_plan) or robust.q is None or det.q is None:
        raise RuntimeError("the demo plans must be optimal to export the hero scene")
    q, q_det = robust.q, det.q
    nominal = opt.nominal

    gx, gy = HERO_GRID.mesh()
    layers = _layers(gx, gy)
    drawdown = drawdown_components(problem, nominal, q, HERO_GRID)["drawdown_m"]
    evaluation = evaluate_plan(problem, q, opt, set(robust.enforced_scenario_ids))
    holes = {h["well_id"]: h for h in synthetic_boreholes(problem)["boreholes"]}
    limits = limiting_factors(problem, robust)
    limits_det = limiting_factors(problem, det)

    wells = []
    for i, w in enumerate(problem.wells):
        h = holes[w.well_id]
        wells.append(
            {
                "well_id": w.well_id,
                "name": w.name,
                "x_m": w.x_m,
                "y_m": w.y_m,
                "collar_masl": h["collar_masl"],
                "total_depth_m": h["total_depth_m"],
                "casing_depth_m": h["casing_depth_m"],
                "pump_depth_m": h["pump_depth_m"],
                "static_water_level_mbgl": h["static_water_level_mbgl"],
                "intervals": h["intervals"],
                "water_strikes": [s["depth_mbgl"] for s in h["water_strikes"]],
                "capacity_m3_per_week": round(float(problem.capacity[i]), 1),
                "demand_m3_per_week": round(float(problem.demand[i]), 1),
                "robust_pumping_m3_per_week": round(float(q[i]), 1),
                "robust_limited_by": limits[i],
                "deterministic_pumping_m3_per_week": round(float(q_det[i]), 1),
                "deterministic_limited_by": limits_det[i],
                "data_class": "software_test",
            }
        )

    receptors = []
    for r in problem.receptors:
        worst = evaluation.worst_drawdown_m.get(r.receptor_id)
        nominal_dd = (evaluation.nominal_drawdown_m or {}).get(r.receptor_id)
        margin = evaluation.worst_margin_m.get(r.receptor_id)
        receptors.append(
            {
                "receptor_id": r.receptor_id,
                "name": r.name,
                "kind": r.kind,
                "x_m": r.x_m,
                "y_m": r.y_m,
                "baseline_drawdown_m": r.baseline_drawdown_m,
                "protected_limit_m": r.protected_limit_m,
                "robust_nominal_drawdown_m": None if nominal_dd is None else round(float(nominal_dd), 3),
                "robust_worst_drawdown_m": None if worst is None else round(float(worst), 3),
                "binding": margin is not None and margin <= BINDING_TOLERANCE_M,
                "data_class": "software_test",
            }
        )

    return {
        "format": HERO_FORMAT,
        "generated_by": "scripts/export_hero_scene.py (KUAN engine hero-scene export)",
        "engine_version": ENGINE_VERSION,
        "model_version": MODEL_VERSION,
        "cluster_id": demo.cluster_id,
        "crs": demo.crs,
        "notice": "CALC-01 software-test benchmark: not a real site. Values are software-test values, not field data.",
        "grid": {
            "origin_x_m": HERO_GRID.origin_x_m,
            "origin_y_m": HERO_GRID.origin_y_m,
            "spacing_m": HERO_GRID.spacing_m,
            "nx": HERO_GRID.nx,
            "ny": HERO_GRID.ny,
            "order": "x fastest, then y",
        },
        "layers": {
            "data_class": "conceptual",
            "limitation": CONCEPTUAL_LABEL,
            "soil_thickness_m": SOIL_THICKNESS_M,
            "bottom_masl": BLOCK_BOTTOM_MASL,
            "ground_masl": _rounded(layers["ground_masl"], 2),
            "base_saprolite_masl": _rounded(layers["base_saprolite_masl"], 2),
            "base_fissured_masl": _rounded(layers["base_fissured_masl"], 2),
            "water_table_masl": _rounded(layers["water_table_masl"], 2),
        },
        "plan": {
            "formulation": "scn",
            "label": FORMULATION_LABELS["scn"],
            "comparison_formulation": "det",
            "comparison_label": FORMULATION_LABELS["det"],
            "scenario_set_id": opt.set_id,
            "n_scenarios": len(opt.scenarios),
            "evaluation_label": evaluation.evaluation_label,
            "drawdown_scenario_id": nominal.scenario_id,
            "drawdown_scenario_label": nominal.label,
            "drawdown_m": _rounded(drawdown, 3),
            "drawdown_data_class": "modelled",
            "drawdown_limitations": DRAWDOWN_LIMITATIONS,
        },
        "wells": wells,
        "receptors": receptors,
    }
