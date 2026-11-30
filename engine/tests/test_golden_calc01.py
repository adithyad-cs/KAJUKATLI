"""T-MATH-11 — golden regression for the documented worked example CALC-01.

Expected values are the documented results (docs/MATHEMATICAL_OPTIMIZATION_MODEL.md §13.2), NOT values produced by
this engine. The engine computes them independently with SciPy-HiGHS. Tolerances: ±0.1 m³/week on pumping, ±0.01
percentage points on fulfilment, ±0.0006 m on drawdowns reported to three decimals.
"""

from __future__ import annotations

import numpy as np
import pytest

from kuan_engine.evaluation import evaluate_plan, price_of_robustness_pct
from kuan_engine.optimization.formulations import (
    bisection_tau,
    fairness_frontier,
    finite_difference_shadow_price,
    solve_plan,
)
from kuan_engine.synthetic.demo_cluster import demo_cluster

# plan: (q W1..W5, fulfilment %, total unmet, max ν, nominal dd R1/R2, worst dd R1/R2, violations of 18)
DOCUMENTED = {
    "det": ([470.6, 541.2, 352.9, 505.9, 400.0], 100.00, 0.0, 0.000, (0.509, 0.382), (1.109, 1.246), 9),
    "scn": ([470.6, 0.0, 296.4, 504.0, 400.0], 73.59, 509.7, 1.000, (0.263, 0.189), (0.550, 0.450), 0),
    "box": ([470.6, 0.0, 250.2, 446.2, 400.0], 69.01, 598.1, 1.000, (0.248, 0.179), (0.515, 0.422), 0),
    "bud": ([470.6, 85.7, 352.9, 505.9, 400.0], 79.94, 387.2, 0.842, (0.314, 0.220), (0.656, 0.559), 5),
    "fair": ([157.3, 180.9, 118.0, 169.1, 133.7], 33.43, 1284.8, 0.666, (0.237, 0.161), (0.437, 0.450), 0),
}


@pytest.fixture(scope="module")
def demo():  # type: ignore[no-untyped-def]
    return demo_cluster()


def test_nominal_coefficients_match_documentation(demo) -> None:  # type: ignore[no-untyped-def]
    alpha = demo.problem.scenario_alpha(demo.optimization_set.nominal) * 1e4
    np.testing.assert_allclose(alpha[0], [1.167, 4.280, 2.647, 0.447, 0.171], atol=5e-4)
    np.testing.assert_allclose(alpha[1], [0.088, 3.540, 0.152, 1.619, 1.218], atol=5e-4)
    assert len(demo.optimization_set.scenarios) == 18


@pytest.mark.parametrize("formulation", list(DOCUMENTED))
def test_plan_matches_documented_result(demo, formulation: str) -> None:  # type: ignore[no-untyped-def]
    q_doc, fulfil, unmet, max_nu, nom, worst, viol = DOCUMENTED[formulation]
    res = solve_plan(demo.problem, formulation, demo.optimization_set)  # type: ignore[arg-type]
    assert res.solver_status == "optimal"
    assert res.q is not None
    np.testing.assert_allclose(res.q, q_doc, atol=0.1)
    ev = evaluate_plan(demo.problem, res.q, demo.optimization_set, set(res.source_scenario_ids))
    assert ev.fulfilment_pct == pytest.approx(fulfil, abs=0.01)
    assert ev.total_unmet_m3 == pytest.approx(unmet, abs=0.1)
    assert ev.max_normalized_shortage == pytest.approx(max_nu, abs=0.001)
    assert ev.nominal_drawdown_m is not None
    assert [ev.nominal_drawdown_m[r] for r in ("rcp_R1", "rcp_R2")] == pytest.approx(nom, abs=6e-4)
    assert [ev.worst_drawdown_m[r] for r in ("rcp_R1", "rcp_R2")] == pytest.approx(worst, abs=6e-4)
    assert ev.violations == viol
    assert ev.n_scenarios == 18


def test_headline_acceptance_values(demo) -> None:  # type: ignore[no-untyped-def]
    """User acceptance gate: deterministic 9 violations, robust 0, fulfilment 73.59 %, price of robustness 26.41 %."""
    p, s = demo.problem, demo.optimization_set
    det, scn = solve_plan(p, "det", s), solve_plan(p, "scn", s)
    assert det.q is not None and scn.q is not None
    ev_det = evaluate_plan(p, det.q, s, set(det.source_scenario_ids))
    ev_scn = evaluate_plan(p, scn.q, s, set(scn.source_scenario_ids))
    assert ev_det.violations == 9
    assert ev_scn.violations == 0
    assert ev_scn.evaluation_label == "in_sample"  # 0/18 holds by construction and must be labelled so
    assert round(ev_scn.fulfilment_pct, 2) == 73.59
    assert round(price_of_robustness_pct(p, det.q, scn.q), 2) == 26.41


def test_fairness_tau_and_frontier(demo) -> None:  # type: ignore[no-untyped-def]
    p, s = demo.problem, demo.optimization_set
    fair = solve_plan(p, "fair", s)
    assert fair.tau_star == pytest.approx(0.6657, abs=5e-5)
    assert fair.tau_star == pytest.approx(bisection_tau(p, s), abs=1e-6)  # T-MATH-07
    frontier = fairness_frontier(p, s, [1.0, 0.9, 0.8, 0.7, 0.6657])
    fulfil = []
    for r in frontier:
        assert r.q is not None
        fulfil.append(evaluate_plan(p, r.q, s, set()).fulfilment_pct)
    assert fulfil == pytest.approx([73.59, 68.11, 60.97, 50.65, 33.46], abs=0.01)


def test_shadow_prices_finite_difference(demo) -> None:  # type: ignore[no-untyped-def]
    p, s = demo.problem, demo.optimization_set
    r1 = finite_difference_shadow_price(p, "scn", s, "rcp_R1")
    r2 = finite_difference_shadow_price(p, "scn", s, "rcp_R2")
    assert r1 == pytest.approx(1288.8, abs=0.5)
    assert r2 == pytest.approx(105.5, abs=0.5)


def test_robust_plan_fails_out_of_set_stress(demo) -> None:  # type: ignore[no-untyped-def]
    """T-EVAL-02: the guarantee is conditional — outside the documented set violations can occur and are reported."""
    p = demo.problem
    scn = solve_plan(p, "scn", demo.optimization_set)
    assert scn.q is not None
    ev = evaluate_plan(p, scn.q, demo.stress_set, set(scn.source_scenario_ids))
    assert ev.evaluation_label == "stress"
    assert ev.violations > 0
