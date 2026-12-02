"""Davanagere hybrid scenario cluster: forward Theis responses, honest provenance, layout rules and full solves."""

from __future__ import annotations

import json
import math

import numpy as np
import pytest

from kuan_engine.bundle import problem_to_bundle
from kuan_engine.davanagere_hybrid import (
    _RECEPTORS,
    CRS,
    FRAME,
    H2,
    OPTIMIZATION_S,
    OPTIMIZATION_T,
    REGIONAL_PRIORS,
    VERTICAL_DATUM,
    WEATHERED_BASE_MBGL,
    hybrid_cluster,
    hypothetical_logs,
    layout_records,
    voi_candidates,
)
from kuan_engine.evaluation import evaluate_plan
from kuan_engine.fields import consistency_check, drawdown_components, ground_at, mean_water_table
from kuan_engine.geology import interpolation_gate, validate_cluster_boreholes, validate_cluster_frame
from kuan_engine.optimization.formulations import solve_plan
from kuan_engine.optimization.polyhedral import vertex_check
from kuan_engine.response.theis import distance_m, theis_alpha
from kuan_engine.validation import validate_bundle
from kuan_engine.voi import VoiSettings, analyse, generate_candidates, merge_candidates

C = hybrid_cluster()


def test_alpha_is_forward_theis_from_exact_epsg32643_distances() -> None:
    """Every coefficient equals the Theis T0 operator at the scenario's (T, S) and the exact Euclidean distance; the
    only modification is the documented ×1.8 on W2→R2 under H2. Nothing is fitted."""
    assert len(C.optimization_set.scenarios) == 18
    for sc in C.optimization_set.scenarios:
        t, s = sc.parameters["transmissivity_m2_per_day"], sc.parameters["storativity"]
        assert t in OPTIMIZATION_T and s in OPTIMIZATION_S
        h2 = sc.parameters["connection_hypothesis"]["hypothesis_id"] == "H2"
        for j, rec in enumerate(C.problem.receptors):
            for i, well in enumerate(C.problem.wells):
                r = math.hypot(well.x_m - rec.x_m, well.y_m - rec.y_m)
                assert r == pytest.approx(distance_m(well.x_m, well.y_m, rec.x_m, rec.y_m))
                expected = float(theis_alpha(r, t, s))
                if h2 and well.well_id == H2.pumping_well_id and rec.receptor_id == H2.receptor_id:
                    expected *= 1.8
                assert sc.alpha[j, i] == pytest.approx(expected, rel=1e-12)
    assert C.optimization_set.nominal_scenario_id == "rsc_T60_S0.005_H1"


def test_provenance_labels() -> None:
    assert {w.data_class for w in C.problem.wells} == {"hypothetical"}
    assert {r.data_class for r in C.problem.receptors} == {"hypothetical"}
    assert {d.data_class for d in C.problem.demands} == {"hypothetical"}
    for s in (*C.optimization_set.scenarios, *C.stress_set.scenarios):
        assert s.data_class == "derived" and s.calibration_status == "cited_prior"
        assert any("not calibrated to any well" in lim for lim in s.limitations)
    assert all("not independently verified" in p["source"].lower() for p in REGIONAL_PRIORS)
    assert {p["key"] for p in REGIONAL_PRIORS} >= {"nallur_transmissivity", "stage_of_extraction", "aq1_weathered"}
    stage = next(p for p in REGIONAL_PRIORS if p["key"] == "stage_of_extraction")["value"]
    assert "85.65" in stage and "91" in stage
    assert layout_records()["data_class"] == "hypothetical"
    bundle = problem_to_bundle(C.problem, [C.optimization_set, C.stress_set], CRS)
    assert "synthetic" not in json.dumps(bundle).lower()


def test_layout_rules_and_frame() -> None:
    xs = [p.x_m for p in (*C.problem.wells, *C.problem.receptors)]
    ys = [p.y_m for p in (*C.problem.wells, *C.problem.receptors)]
    assert max(xs) - min(xs) <= 500.0 and max(ys) - min(ys) <= 500.0  # 500 m × 500 m footprint
    for w in C.problem.wells:
        assert 95.0 <= (w.total_depth_m or 0) <= 165.0 and 26.0 <= (w.total_depth_m or 0) <= 200.0
    for _rid, _n, _k, x, y, rl, _d, _l in _RECEPTORS:
        assert ground_at(x, y, FRAME) == pytest.approx(rl, abs=1e-9)  # terrain passes through the stated RL_MSL
        assert FRAME.grid().node_index(x, y) is not None  # receptors sit on grid nodes (T-RESP-04)
    assert validate_cluster_frame(CRS, VERTICAL_DATUM) == []
    logs = hypothetical_logs()
    assert [i for i in validate_cluster_boreholes(logs, CRS, VERTICAL_DATUM) if i.severity == "blocker"] == []
    for bh in logs:
        assert {iv.source_type for iv in bh.intervals} == {"hypothetical"}
        assert bh.intervals[1].to_depth_m == WEATHERED_BASE_MBGL
        strikes = [iv.water_strike_depth_m for iv in bh.intervals if iv.water_strike_depth_m is not None]
        assert len(strikes) == 2 and all(58.0 <= s <= 135.0 for s in strikes)
    gate = interpolation_gate([(b.x, b.y) for b in logs]).as_dict()
    assert gate["status"] == "blocked" and gate["n_distinct"] == 5 and gate["min_samples"] == 30


def test_bundle_validates_with_the_cited_prior_notice() -> None:
    rep = validate_bundle(problem_to_bundle(C.problem, [C.optimization_set, C.stress_set], CRS))
    assert rep.valid
    notes = [i.message for i in rep.issues if i.rule_id == "V-RESP-02"]
    assert notes and all("hypothetical 500 m farm layout; not calibrated to any well" in m for m in notes)


@pytest.mark.parametrize("formulation", ["det", "scn", "box", "bud", "poly", "fair"])
def test_every_formulation_solves(formulation: str) -> None:
    res = solve_plan(C.problem, formulation, C.optimization_set)  # type: ignore[arg-type]
    assert res.solver_status == "optimal" and res.has_plan
    ev = evaluate_plan(C.problem, res.q, C.optimization_set, set(res.enforced_scenario_ids))
    if formulation in ("scn", "box", "poly", "fair"):
        assert ev.violations == 0  # in-sample by construction (robust on the 18 documented scenarios)
    if formulation == "poly":
        assert res.poly is not None
        checks = vertex_check(C.problem, res.poly.uncertainty, res.q)
        assert all(c["status"] == "verified" and c["exceeding_vertices"] == 0 for c in checks.values())


def test_deterministic_plan_is_not_robust_here() -> None:
    """The nominal-only plan exceeds a limit in some documented scenarios: the reason robust planning matters here."""
    res = solve_plan(C.problem, "det", C.optimization_set)
    ev = evaluate_plan(C.problem, res.q, C.optimization_set, set(res.enforced_scenario_ids))
    assert ev.violations > 0


def test_field_matches_optimizer_at_receptors_in_the_projected_frame() -> None:
    res = solve_plan(C.problem, "scn", C.optimization_set)
    grid = FRAME.grid()
    sc = C.optimization_set.nominal
    total = drawdown_components(C.problem, sc, res.q, grid)["drawdown_m"]
    check = consistency_check(C.problem, sc, res.q, total, grid)
    assert check["passed"] and check["max_abs_error_m"] <= 1e-6
    assert 560.0 < mean_water_table(grid, FRAME) < 600.0


def test_voi_runs_on_the_hybrid_cluster() -> None:
    res = solve_plan(C.problem, "scn", C.optimization_set)
    cands = merge_candidates(voi_candidates(), generate_candidates(C.problem, C.optimization_set, np.asarray(res.q)))
    out = analyse(C.problem, C.optimization_set, cands, VoiSettings(n_noise=50)).as_dict()
    assert out["status"] == "assessed" and out["data_class"] == "derived"
    assert out["recommendation"]["review_status"] == "pending_hydrogeologist_review"
    assert any(a["action_id"] == "dvg_D1" and a["evsi_m3eq_per_week"] is not None for a in out["actions"])
