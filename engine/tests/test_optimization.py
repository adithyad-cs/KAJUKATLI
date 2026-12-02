"""Mathematical tests T-MATH-01, 02, 05, 06, 07, 08, 10, 13 and property-based invariants (VALIDATION §3)."""

from __future__ import annotations

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from scipy.optimize import linprog

from kuan_engine.bundle import bundle_to_problem, problem_to_bundle, sha256_hex
from kuan_engine.domain import Demand, PlanningProblem, Receptor, ResponseScenario, ScenarioSet, Well
from kuan_engine.evaluation import evaluate_plan
from kuan_engine.explain import explain
from kuan_engine.optimization.formulations import (
    PlanOptions,
    bisection_tau,
    budget_subset_rows,
    build_lp,
    min_max_shortage,
    solve_plan,
)
from kuan_engine.optimization.lp import recheck
from kuan_engine.synthetic.demo_cluster import demo_cluster


def _well(i: int, rate: float = 10.0, hours: float = 50.0) -> Well:
    return Well(f"w{i}", f"W{i}", float(100 * i), 0.0, None, None, None, None, rate, hours, f"P{i}", "software_test")


def _receptor(j: int, s0: float | None, smax: float | None) -> Receptor:
    return Receptor(f"r{j}", f"R{j}", "domestic_well", 50.0, float(40 * j), s0, smax, "test threshold", "software_test")


def _scenario(sid: str, alpha: list[list[float]], n_rec: int, n_well: int) -> ResponseScenario:
    return ResponseScenario(
        sid,
        sid,
        tuple(f"r{j}" for j in range(n_rec)),
        tuple(f"w{i}" for i in range(n_well)),
        np.array(alpha),
        "theis_t0",
        {},
        "software_test",
        "software_test",
        "expert_bounds",
        "0.1.0",
    )


def _problem(n_well: int, receptors: list[Receptor], demand: float = 400.0, eta: float = 0.8) -> PlanningProblem:
    wells = tuple(_well(i) for i in range(n_well))
    demands = tuple(Demand(w.well_id, demand, eta, "test", "software_test") for w in wells)
    return PlanningProblem(wells, demands, tuple(receptors))


def test_one_well_binding_drawdown() -> None:
    """T-MATH-01: q* = (smax − s0)/α when the drawdown row binds before capacity or demand."""
    p = _problem(1, [_receptor(0, 0.1, 0.5)])
    sset = ScenarioSet("s", "s", "optimization", (_scenario("a", [[1e-3]], 1, 1),), "a")
    res = solve_plan(p, "det", sset)
    assert res.q is not None
    assert res.q[0] == pytest.approx(400.0, abs=1e-7)  # (0.5 − 0.1)/1e-3 = 400 < min(500, 500)
    assert res.binding_rows()


def test_two_wells_capacity_and_drawdown() -> None:
    p = _problem(2, [_receptor(0, 0.0, 0.3)])
    sset = ScenarioSet("s", "s", "optimization", (_scenario("a", [[1e-3, 0.0]], 1, 2),), "a")
    res = solve_plan(p, "det", sset)
    assert res.q is not None
    np.testing.assert_allclose(res.q, [300.0, 500.0], atol=1e-7)  # well 2 does not affect the receptor


def test_strong_duality_det_and_scn() -> None:
    """T-MATH-02: primal objective equals the dual objective (row and bound marginals)."""
    demo = demo_cluster()
    for f in ("det", "scn"):
        lp, _ = build_lp(demo.problem, f, demo.optimization_set, PlanOptions())  # type: ignore[arg-type]
        a, b = lp.matrices()
        res = linprog(lp.c, A_ub=a, b_ub=b, bounds=lp.bounds, method="highs")
        ub = np.array([hi if hi is not None else 0.0 for _, hi in lp.bounds])
        lb = np.array([lo for lo, _ in lp.bounds])
        dual = b @ res.ineqlin.marginals + ub @ res.upper.marginals + lb @ res.lower.marginals
        assert res.fun == pytest.approx(dual, rel=1e-7, abs=1e-7)


def test_budgeted_equals_subset_enumeration() -> None:
    """T-MATH-05: the dual Bertsimas–Sim counterpart equals nominal + all Γ-subset rows for integer Γ."""
    demo = demo_cluster()
    for gamma in (1, 2, 3):
        dual = solve_plan(demo.problem, "bud", demo.optimization_set, PlanOptions(gamma=float(gamma)))
        enum = budget_subset_rows(demo.problem, demo.optimization_set, gamma)
        assert dual.objective_m3 == pytest.approx(enum.objective_m3, abs=1e-6)


def test_interior_scenarios_do_not_change_scn() -> None:
    """T-MATH-06 (M1 form): adding convex combinations of documented scenarios leaves P-SCN unchanged."""
    demo = demo_cluster()
    base = solve_plan(demo.problem, "scn", demo.optimization_set)
    sc = demo.optimization_set.scenarios
    mix = ResponseScenario(
        "mix",
        "mix",
        sc[0].receptor_ids,
        sc[0].well_ids,
        0.5 * sc[0].alpha + 0.5 * sc[5].alpha,
        "theis_t0",
        sc[0].parameters,
        "software_test",
        "software_test",
        "expert_bounds",
        "0.1.0",
    )
    bigger = ScenarioSet("x", "x", "optimization", (*sc, mix), demo.optimization_set.nominal_scenario_id)
    res = solve_plan(demo.problem, "scn", bigger)
    assert res.objective_m3 == pytest.approx(base.objective_m3, abs=1e-6)


def test_min_max_lp_equals_bisection() -> None:
    """T-MATH-07: F2 by LP equals the bisection value."""
    demo = demo_cluster()
    status, tau, _ = min_max_shortage(demo.problem, demo.optimization_set, PlanOptions())
    assert status == "optimal" and tau is not None
    assert tau == pytest.approx(bisection_tau(demo.problem, demo.optimization_set), abs=1e-6)


def test_infeasible_reported_with_diagnostic() -> None:
    """T-MATH-08: baseline above the limit ⇒ status infeasible, no plan, minimal relaxation on that row."""
    p = _problem(2, [_receptor(0, 0.6, 0.5)])
    sset = ScenarioSet("s", "s", "optimization", (_scenario("a", [[1e-3, 2e-3]], 1, 2),), "a")
    res = solve_plan(p, "scn", sset)
    assert res.solver_status == "infeasible"
    assert res.q is None and not res.has_plan
    assert res.diagnostic is not None
    assert res.diagnostic.label.startswith("Diagnostic")
    top = res.diagnostic.relaxations[0]
    assert top["receptor_id"] == "r0"
    assert float(top["relaxation"]) == pytest.approx(0.1, abs=1e-7)  # type: ignore[arg-type]
    texts = " ".join(e["text"] for e in explain(p, res, sset))
    assert "does not relax protected limits" in texts


def test_unchecked_receptor_is_not_constrained() -> None:
    p = _problem(1, [_receptor(0, None, 0.5)])
    sset = ScenarioSet("s", "s", "optimization", (_scenario("a", [[1.0]], 1, 1),), "a")
    res = solve_plan(p, "det", sset)
    assert res.q is not None and res.q[0] == pytest.approx(500.0)  # not limited by the unchecked receptor
    assert res.unchecked_receptor_ids == ["r0"]
    assert any(e["kind"] == "unchecked_receptor" for e in explain(p, res, sset))


def test_highspy_cross_check_random_instances() -> None:
    """T-MATH-10: SciPy-HiGHS and highspy agree on random feasible instances."""
    highspy = pytest.importorskip("highspy")
    rng = np.random.default_rng(7)
    for _ in range(40):
        n, m = int(rng.integers(2, 8)), int(rng.integers(1, 6))
        p = _problem(n, [_receptor(j, 0.05, 0.6) for j in range(m)])
        sset = ScenarioSet(
            "s",
            "s",
            "optimization",
            tuple(_scenario(f"s{k}", rng.uniform(0, 2e-3, (m, n)).tolist(), m, n) for k in range(4)),
            "s0",
        )
        lp, _ = build_lp(p, "scn", sset, PlanOptions())
        a, b = lp.matrices()
        ref = linprog(lp.c, A_ub=a, b_ub=b, bounds=lp.bounds, method="highs")
        h = highspy.Highs()
        h.setOptionValue("output_flag", False)
        inf = highspy.kHighsInf
        lower = np.array([lo for lo, _ in lp.bounds])
        upper = np.array([hi if hi is not None else inf for _, hi in lp.bounds])
        h.addVars(lp.n, lower, upper)
        h.changeColsCost(lp.n, np.arange(lp.n, dtype=np.int32), lp.c)
        for row, rhs in zip(a, b, strict=True):
            idx = np.nonzero(row)[0].astype(np.int32)
            h.addRow(-inf, rhs, len(idx), idx, row[idx])
        h.run()
        assert h.getInfo().objective_function_value == pytest.approx(ref.fun, rel=1e-7, abs=1e-7)


def test_reproducibility_from_bundle() -> None:
    """T-MATH-13: the same bundle twice gives identical hashes and identical outputs."""
    demo = demo_cluster()
    bundle = problem_to_bundle(demo.problem, [demo.optimization_set], "KUAN-LOCAL-SYNTH")
    assert sha256_hex(bundle) == sha256_hex(
        problem_to_bundle(demo.problem, [demo.optimization_set], "KUAN-LOCAL-SYNTH")
    )
    p1, s1 = bundle_to_problem(bundle)
    p2, s2 = bundle_to_problem(bundle)
    r1 = solve_plan(p1, "scn", s1["rss_demo_calc01"])
    r2 = solve_plan(p2, "scn", s2["rss_demo_calc01"])
    assert r1.q is not None and r2.q is not None
    np.testing.assert_array_equal(r1.q, r2.q)


def test_evaluation_metrics_hand_built() -> None:
    """T-EVAL-01: fulfilment, unmet, normalized shortage, margins and violations on a hand-built case."""
    p = _problem(2, [_receptor(0, 0.1, 0.5)], demand=400.0, eta=0.8)
    sset = ScenarioSet(
        "s", "s", "optimization", (_scenario("a", [[1e-3, 0.0]], 1, 2), _scenario("b", [[2e-3, 0.0]], 1, 2)), "a"
    )
    ev = evaluate_plan(p, np.array([250.0, 500.0]), sset, {"a"})
    assert ev.unmet_m3 == {"w0": pytest.approx(200.0), "w1": pytest.approx(0.0)}
    assert ev.fulfilment_pct == pytest.approx(75.0)
    assert ev.normalized_shortage["w0"] == pytest.approx(0.5)
    assert ev.worst_drawdown_m["r0"] == pytest.approx(0.6)
    assert ev.worst_margin_m["r0"] == pytest.approx(-0.1)
    assert ev.violations == 1
    assert ev.evaluation_label == "overlap"


# ------------------------------------------------------------------------------- property-based invariants

DEMO = demo_cluster()


def _fulfil(res) -> float:  # type: ignore[no-untyped-def]
    assert res.q is not None
    return evaluate_plan(DEMO.problem, res.q, DEMO.optimization_set, set()).fulfilment_pct


@settings(max_examples=25, deadline=None)
@given(k1=st.floats(0.0, 1.5), k2=st.floats(0.0, 1.5))
def test_wider_bounds_never_increase_fulfilment(k1: float, k2: float) -> None:
    lo, hi = sorted((k1, k2))
    a = solve_plan(DEMO.problem, "box", DEMO.optimization_set, PlanOptions(kappa=lo))
    b = solve_plan(DEMO.problem, "box", DEMO.optimization_set, PlanOptions(kappa=hi))
    assert _fulfil(b) <= _fulfil(a) + 1e-7


@settings(max_examples=25, deadline=None)
@given(delta=st.floats(0.0, 0.3))
def test_tighter_limit_never_increases_fulfilment(delta: float) -> None:
    base = solve_plan(DEMO.problem, "scn", DEMO.optimization_set)
    tight = solve_plan(
        DEMO.problem,
        "scn",
        DEMO.optimization_set,
        PlanOptions(limit_offsets_m=(("rcp_R1", -delta), ("rcp_R2", -delta))),
    )
    if tight.has_plan:
        assert _fulfil(tight) <= _fulfil(base) + 1e-7


@settings(max_examples=20, deadline=None)
@given(k=st.integers(1, 17))
def test_adding_scenarios_never_increases_fulfilment(k: int) -> None:
    sc = DEMO.optimization_set.scenarios
    small = ScenarioSet("a", "a", "optimization", sc[:k], None)
    large = ScenarioSet("b", "b", "optimization", sc[: k + 1], None)
    assert _fulfil(solve_plan(DEMO.problem, "scn", large)) <= _fulfil(solve_plan(DEMO.problem, "scn", small)) + 1e-7


@settings(max_examples=20, deadline=None)
@given(f=st.sampled_from(["det", "scn", "box", "bud", "fair"]), kappa=st.floats(0.2, 1.3))
def test_every_schedule_satisfies_enforced_constraints(f: str, kappa: float) -> None:
    opts = PlanOptions(kappa=kappa)
    res = solve_plan(DEMO.problem, f, DEMO.optimization_set, opts)  # type: ignore[arg-type]
    if res.has_plan and f != "fair":
        lp, _ = build_lp(DEMO.problem, f, DEMO.optimization_set, opts)  # type: ignore[arg-type]
        assert res.q is not None and res.u is not None
        x = np.concatenate([res.q, res.u, np.zeros(lp.n - 2 * len(res.q))])
        rows = [i for i in recheck(lp, x) if lp.rows[i].kind not in {"budget_link", "budget_drawdown"}]
        assert rows == []
