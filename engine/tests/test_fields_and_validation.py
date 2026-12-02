"""T-RESP-04 field–coefficient consistency, KFB/1 encoding, benchmark geology checks and validation rules."""

from __future__ import annotations

import copy
import hashlib
import itertools

import numpy as np
import pytest

from kuan_engine.bundle import BundleError, bundle_to_problem, problem_to_bundle
from kuan_engine.fields import (
    DEFAULT_GRID,
    difference_surface,
    drawdown_envelope,
    drawdown_surface,
    mean_water_table,
    synthetic_boreholes,
    terrain_and_layers,
)
from kuan_engine.optimization.formulations import solve_plan
from kuan_engine.synthetic.demo_cluster import demo_cluster
from kuan_engine.validation import validate_bundle

DEMO = demo_cluster()
WT = mean_water_table()


@pytest.fixture(scope="module")
def plans() -> dict[str, np.ndarray]:
    out = {}
    for f in ("det", "scn"):
        res = solve_plan(DEMO.problem, f, DEMO.optimization_set)  # type: ignore[arg-type]
        assert res.q is not None
        out[f] = res.q
    return out


def test_receptors_lie_on_grid_nodes() -> None:
    for r in DEMO.problem.receptors:
        assert DEFAULT_GRID.node_index(r.x_m, r.y_m) is not None


def test_field_consistency_all_scenarios(plans: dict[str, np.ndarray]) -> None:
    """T-RESP-04: every scenario × plan surface equals s0 + α q at each receptor within 1e-6 m (float64 and float32)."""
    for q in plans.values():
        for sc in DEMO.optimization_set.scenarios + DEMO.stress_set.scenarios:
            fb = drawdown_surface(DEMO.problem, sc, DEMO.optimization_set, q, "run_test", WT, DEMO.crs)
            c = fb.manifest["consistency"]
            assert c["float64"]["passed"], c
            assert c["float32"]["passed"], c
            assert c["float64"]["max_abs_error_m"] <= 1e-6


def test_kfb_binary_layout_and_hashes(plans: dict[str, np.ndarray]) -> None:
    sc = DEMO.optimization_set.nominal
    fb = drawdown_surface(DEMO.problem, sc, DEMO.optimization_set, plans["scn"], "run_test", WT, DEMO.crs)
    raw = fb.binary()
    nx, ny = DEFAULT_GRID.nx, DEFAULT_GRID.ny
    assert len(raw) == 4 * nx * ny * len(fb.manifest["arrays"])
    for meta in fb.manifest["arrays"]:
        chunk = raw[meta["byte_offset"] : meta["byte_offset"] + meta["byte_length"]]
        assert hashlib.sha256(chunk).hexdigest() == meta["sha256"]
    assert fb.manifest["kfb_version"] == "1.0"
    assert fb.manifest["data_class"] == "software_test"
    assert "depth-averaged" in fb.manifest["provenance"]["labels"]


def test_envelope_and_difference_consistency(plans: dict[str, np.ndarray]) -> None:
    env = drawdown_envelope(DEMO.problem, DEMO.optimization_set, plans["det"], "run_det", WT, DEMO.crs)
    assert env.manifest["consistency"]["float64"]["passed"]
    sc = DEMO.optimization_set.nominal
    diff = difference_surface(
        DEMO.problem, sc, DEMO.optimization_set, plans["det"], plans["scn"], "a", "b", WT, DEMO.crs
    )
    assert diff.manifest["consistency"]["float64"]["passed"]
    # the deterministic plan pumps more everywhere it differs, so A − B is non-negative at receptors
    assert diff.manifest["arrays"][0]["range"][1] > 0


def test_conceptual_layers_are_ordered_and_labelled() -> None:
    fb = terrain_and_layers(DEMO.crs)
    a = fb.arrays
    assert np.all(a["ground_masl"] > a["water_table_masl"])
    assert np.all(a["ground_masl"] > a["base_saprolite_masl"])
    assert np.all(a["base_saprolite_masl"] > a["base_fissured_masl"])
    assert fb.manifest["data_class"] == "conceptual"


def test_synthetic_boreholes_contiguous_intervals() -> None:
    """V-INT-01 on the synthetic logs: contiguous, non-overlapping, within total depth; strikes in the fissured layer."""
    logs = synthetic_boreholes(DEMO.problem)
    assert logs["data_class"] == "software_test"
    for bh in logs["boreholes"]:
        iv = bh["intervals"]
        assert iv[0]["from_mbgl"] == 0.0
        for a, b in itertools.pairwise(iv):
            assert a["to_mbgl"] == b["from_mbgl"]
        assert iv[-1]["to_mbgl"] <= bh["total_depth_m"] + 1e-9
        fis = next(i for i in iv if i["unit_code"] == "FIS")
        for s in bh["water_strikes"]:
            assert fis["from_mbgl"] <= s["depth_mbgl"] <= fis["to_mbgl"]


# ----------------------------------------------------------------------------------------------- validation

BUNDLE = problem_to_bundle(DEMO.problem, [DEMO.optimization_set, DEMO.stress_set], DEMO.crs)


def _rules(bundle: dict) -> set[str]:  # type: ignore[type-arg]
    return {i.rule_id for i in validate_bundle(bundle).blockers}


def test_demo_bundle_is_valid() -> None:
    rep = validate_bundle(BUNDLE)
    assert rep.valid
    assert rep.completeness_pct == pytest.approx(100.0)
    assert any(i.rule_id == "V-RESP-02" for i in rep.issues)  # software-test benchmark notice


def test_wrong_coefficient_unit_is_blocked() -> None:
    """T-MATH-09 / V-RESP-01."""
    b = copy.deepcopy(BUNDLE)
    b["scenario_sets"][0]["scenarios"][0]["unit"] = "m_per_m3_per_day"
    assert "V-RESP-01" in _rules(b)
    with pytest.raises(BundleError):
        bundle_to_problem(b)


def test_missing_demand_unit_is_blocked() -> None:
    b = copy.deepcopy(BUNDLE)
    b["demands"][0]["demand_unit"] = None
    assert "V-UNIT-01" in _rules(b)


def test_daily_demand_is_converted() -> None:
    b = copy.deepcopy(BUNDLE)
    b["demands"][0]["demand_value"] = 400.0 / 7
    b["demands"][0]["demand_unit"] = "m3_per_day"
    p, _ = bundle_to_problem(b)
    assert p.demand[0] == pytest.approx(400.0)


def test_negative_and_out_of_range_values() -> None:
    b = copy.deepcopy(BUNDLE)
    b["demands"][1]["demand_value"] = -5
    b["demands"][2]["delivery_factor"] = 1.2
    b["wells"][3]["allowed_hours_per_week"] = 200
    assert {"V-RANGE-04", "V-RANGE-01", "V-RANGE-05"} <= _rules(b)


def test_duplicate_ids_and_crs() -> None:
    b = copy.deepcopy(BUNDLE)
    b["wells"][1]["well_id"] = b["wells"][0]["well_id"]
    b["crs"] = "lat/lon"
    assert {"V-DUP-01", "V-CRS-01"} <= _rules(b)


def test_receptor_without_baseline_is_unchecked() -> None:
    b = copy.deepcopy(BUNDLE)
    b["receptors"][0]["baseline_drawdown_m"] = None
    rep = validate_bundle(b)
    assert rep.valid  # a warning, not a blocker
    assert rep.unchecked_receptor_ids == ["rcp_R1"]
    p, _ = bundle_to_problem(b)
    assert [r.receptor_id for r in p.unchecked_receptors] == ["rcp_R1"]


def test_missing_capacity_excludes_well() -> None:
    b = copy.deepcopy(BUNDLE)
    b["wells"][0]["pump_rate_m3_per_h"] = None
    rep = validate_bundle(b)
    assert rep.excluded_well_ids == ["wel_W1"]
    p, sets = bundle_to_problem(b)
    res = solve_plan(p, "det", sets["rss_demo_calc01"])
    assert res.q is not None and res.q[0] == 0.0


def test_mixed_patterns_blocked() -> None:
    b = copy.deepcopy(BUNDLE)
    b["scenario_sets"][0]["scenarios"][1]["drawdown_measure"] = "period_max"
    assert "V-RESP-01" in _rules(b)
