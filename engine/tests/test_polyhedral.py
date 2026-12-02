"""P-POLY: polyhedral robust counterpart by LP duality, its pre-solve gate and the cost tie-breaker.

Evaluation labels: every robustness check here runs against the same uncertainty set the plan was built from
(in-sample). Vertex enumeration is an independent primal check of the dual reformulation, not new evidence.
"""

from __future__ import annotations

import numpy as np
import pytest

from kuan_engine.domain import Demand, PlanningProblem, Receptor, ResponseScenario, ScenarioSet, Well
from kuan_engine.evaluation import evaluate_plan, price_of_robustness_pct
from kuan_engine.optimization.formulations import (
    PlanOptions,
    finite_difference_shadow_price,
    scaled_alpha_stack,
    solve_plan,
)
from kuan_engine.optimization.polyhedral import (
    PolyhedralSet,
    PolyhedralSetError,
    PolyhedralUncertainty,
    box_uncertainty,
    ensemble_uncertainty,
    gate,
    validate_uncertainty,
    vertices,
    worst_case,
)
from kuan_engine.synthetic.demo_cluster import demo_cluster

TOL = 1e-8


@pytest.fixture(scope="module")
def demo():  # type: ignore[no-untyped-def]
    return demo_cluster()


def _ensemble_upper(problem: PlanningProblem, sset: ScenarioSet) -> np.ndarray:
    return np.max(np.stack([a for _, a in scaled_alpha_stack(sset, problem, 1.0)]), axis=0)


# ------------------------------------------------------------------------------------------------ (a) box ≡ P-BOX


def test_box_rows_reproduce_p_box_exactly(demo) -> None:  # type: ignore[no-untyped-def]
    """P-POLY with I α ≤ ᾱ (ᾱ = coefficient-wise ensemble maximum) equals P-BOX in objective and allocation."""
    p, s = demo.problem, demo.optimization_set
    box = solve_plan(p, "box", s)
    unc = box_uncertainty(p, _ensemble_upper(p, s))
    poly = solve_plan(p, "poly", s, PlanOptions(polyhedral=unc))
    assert box.solver_status == poly.solver_status == "optimal"
    assert box.q is not None and poly.q is not None
    assert box.objective_m3 is not None and poly.objective_m3 is not None
    assert abs(poly.objective_m3 - box.objective_m3) < TOL
    assert float(np.max(np.abs(poly.q - box.q))) < TOL


def test_ensemble_box_without_pairs_equals_p_box(demo) -> None:  # type: ignore[no-untyped-def]
    p, s = demo.problem, demo.optimization_set
    box = solve_plan(p, "box", s)
    unc = ensemble_uncertainty(p, s, pairs=False)
    assert unc.source == "ensemble_box"
    poly = solve_plan(p, "poly", s, PlanOptions(polyhedral=unc))
    assert poly.q is not None and box.q is not None
    assert box.objective_m3 is not None and poly.objective_m3 is not None
    assert abs(poly.objective_m3 - box.objective_m3) < TOL
    assert float(np.max(np.abs(poly.q - box.q))) < TOL


def test_box_worst_case_equals_upper_bound_response(demo) -> None:  # type: ignore[no-untyped-def]
    """Strong duality on a box: max_{0 ≤ α ≤ ᾱ} α·q = ᾱ·q for q ≥ 0."""
    p, s = demo.problem, demo.optimization_set
    upper = _ensemble_upper(p, s)
    unc = box_uncertainty(p, upper)
    q = np.array([100.0, 50.0, 0.0, 200.0, 10.0])
    for pset in unc.sets:
        j = p.receptor_index(pset.receptor_id)
        wc, arg = worst_case(p, pset, q)
        assert wc == pytest.approx(float(upper[j] @ q), rel=1e-12, abs=1e-15)
        assert float(arg @ q) == pytest.approx(wc, rel=1e-12)


# ------------------------------------------------------------------------------------------------ (b) coupled caps


def test_pairwise_caps_less_conservative_than_box_and_safe_at_every_vertex(demo) -> None:  # type: ignore[no-untyped-def]
    p, s = demo.problem, demo.optimization_set
    scn, box = solve_plan(p, "scn", s), solve_plan(p, "box", s)
    poly = solve_plan(p, "poly", s)  # default: ensemble box + pairwise caps
    assert poly.solver_status == "optimal" and poly.q is not None and poly.poly is not None
    unc = poly.poly.uncertainty
    assert unc is not None and unc.source == "ensemble_box_pairs"
    assert poly.source_scenario_ids == list(s.scenario_ids)

    # less conservative than P-BOX (strictly less unmet demand), never less conservative than P-SCN
    assert scn.objective_m3 is not None and box.objective_m3 is not None and poly.objective_m3 is not None
    assert poly.objective_m3 < box.objective_m3 - 1.0
    assert poly.objective_m3 >= scn.objective_m3 - TOL

    s0, smax = p.baseline(), p.limit()
    for rec in p.checkable_receptors:
        j = p.receptor_index(rec.receptor_id)
        pset = unc.for_receptor(rec.receptor_id)
        assert pset is not None and pset.d.shape == (5 + 10, 5)  # 5 box rows + C(5, 2) pair rows
        verts = vertices(p, pset)
        assert len(verts) > 0
        drawdown = s0[j] + verts @ poly.q
        assert float(drawdown.max()) <= smax[j] + 1e-9  # 0 violations at every vertex of U_j
        # the primal worst case recorded with the plan equals the vertex maximum (independent of the dual)
        assert poly.poly.worst_case_drawdown_m[rec.receptor_id] == pytest.approx(float(drawdown.max()), abs=1e-9)
        # every documented scenario lies inside U_j, so the plan also protects the whole ensemble
        for _, alpha in scaled_alpha_stack(s, p, 1.0):
            assert np.all(pset.d @ alpha[j] <= pset.g + 1e-15)

    ev = evaluate_plan(p, poly.q, s, set(poly.source_scenario_ids))
    assert ev.violations == 0 and ev.n_scenarios == 18
    assert ev.evaluation_label == "in_sample"
    ev_box = evaluate_plan(p, box.q, s, set(box.source_scenario_ids))  # type: ignore[arg-type]
    assert ev.fulfilment_pct > ev_box.fulfilment_pct


def _well(i: int, rate: float = 10.0, hours: float = 50.0) -> Well:
    return Well(f"w{i}", f"W{i}", float(100 * i), 0.0, None, None, None, None, rate, hours, f"P{i}", "software_test")


def _two_well_problem() -> tuple[PlanningProblem, ScenarioSet]:
    """Two wells (capacity 500 m³/week each, demand 400, η = 0.8) and one receptor with 1 m of headroom."""
    wells = (_well(0), _well(1))
    demands = tuple(Demand(w.well_id, 400.0, 0.8, "test", "software_test") for w in wells)
    rec = Receptor("r0", "R0", "domestic_well", 50.0, 40.0, 0.0, 1.0, "test threshold", "software_test")
    a = 2e-3
    sc = ResponseScenario(
        "a",
        "a",
        ("r0",),
        ("w0", "w1"),
        np.array([[a, 0.0]]),
        "theis_t0",
        {},
        "software_test",
        "software_test",
        "expert_bounds",
        "0.1.0",
    )
    sc2 = ResponseScenario(
        "b",
        "b",
        ("r0",),
        ("w0", "w1"),
        np.array([[0.0, a]]),
        "theis_t0",
        {},
        "software_test",
        "software_test",
        "expert_bounds",
        "0.1.0",
    )
    return PlanningProblem(wells, demands, (rec,)), ScenarioSet("s", "s", "optimization", (sc, sc2), "a")


def test_coupled_cap_hand_example() -> None:
    """U = {α ≥ 0 : α0 ≤ a, α1 ≤ a, α0 + α1 ≤ a}, a = 2e-3 m per (m³/week), headroom 1 m.

    Box (α0, α1 ≤ a independently): worst case a(q0 + q1) ≤ 1 → q0 + q1 ≤ 500, unmet 400 m³/week.
    Coupled: worst case a·max(q0, q1) ≤ 1 → both wells may pump their full 500 m³/week, unmet 0.
    """
    p, s = _two_well_problem()
    a = 2e-3
    coupled = PolyhedralUncertainty(
        "coupled",
        (PolyhedralSet("r0", ("w0", "w1"), np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]), np.array([a, a, a])),),
    )
    poly = solve_plan(p, "poly", s, PlanOptions(polyhedral=coupled))
    box = solve_plan(p, "box", s)
    assert poly.q is not None and box.q is not None
    assert poly.q == pytest.approx([500.0, 500.0], abs=1e-7)
    assert float(box.q.sum()) == pytest.approx(500.0, abs=1e-7)
    assert box.objective_m3 is not None and poly.objective_m3 is not None
    assert poly.objective_m3 < box.objective_m3
    verts = vertices(p, coupled.sets[0])
    assert {tuple(np.round(v / a, 12)) for v in verts} == {(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)}
    assert float((verts @ poly.q).max()) <= 1.0 + 1e-9
    # the auto-derived ensemble set for scenarios (a, 0) and (0, a) finds the same coupling
    default = solve_plan(p, "poly", s)
    assert default.q == pytest.approx([500.0, 500.0], abs=1e-7)


def test_poly_drawdown_rows_are_protected_and_shadow_prices_work(demo) -> None:  # type: ignore[no-untyped-def]
    p, s = demo.problem, demo.optimization_set
    poly = solve_plan(p, "poly", s)
    kinds = {r.kind for r in poly.rows}
    assert {"poly_dual", "poly_drawdown"} <= kinds
    assert all(r.protected for r in poly.rows if r.kind == "poly_drawdown")
    assert any(r.kind == "poly_drawdown" for r, _ in poly.binding_rows())
    # a finite-difference re-solve with a raised limit must pass the primal re-check against the raised limit
    fd = finite_difference_shadow_price(p, "poly", s, "rcp_R1", options=PlanOptions())
    assert fd is not None
    assert fd >= -1e-6


def test_infeasible_polyhedral_plan_stays_infeasible() -> None:
    """Baseline above the limit: the protected row cannot hold, so no plan is shown (diagnostic only)."""
    p, s = _two_well_problem()
    rec = Receptor("r0", "R0", "domestic_well", 50.0, 40.0, 1.5, 1.0, "test threshold", "software_test")
    p = PlanningProblem(p.wells, p.demands, (rec,))
    res = solve_plan(p, "poly", s)
    assert res.solver_status == "infeasible" and res.q is None
    assert res.diagnostic is not None and res.diagnostic.label.startswith("Diagnostic")


# ------------------------------------------------------------------------------------------------ (c) gate


def _set(d: list[list[float]], g: list[float], **kw: object) -> PolyhedralSet:
    return PolyhedralSet("r0", ("w0", "w1"), np.array(d, dtype=float), np.array(g, dtype=float), **kw)  # type: ignore[arg-type]


def _rules(issues: list) -> set[str]:  # type: ignore[type-arg]
    return {i.rule_id for i in issues}


def test_gate_rejects_empty_set() -> None:
    issues, bound = gate(_set([[1.0, 0.0], [0.0, 1.0]], [-1e-3, 1e-3]), ("w0", "w1"))
    assert _rules(issues) == {"V-POLY-02"} and bound is None
    assert all(i.severity == "blocker" and i.entity_id == "r0" for i in issues)
    # contradictory rows: α0 + α1 ≥ 2a (as −α0 − α1 ≤ −2a) with α0, α1 ≤ a/2
    issues, _ = gate(_set([[1.0, 0.0], [0.0, 1.0], [-1.0, -1.0]], [1e-3, 1e-3, -4e-3]), ("w0", "w1"))
    assert _rules(issues) == {"V-POLY-02"}


def test_gate_rejects_unbounded_set() -> None:
    issues, bound = gate(_set([[1.0, 0.0]], [1e-3]), ("w0", "w1"))
    assert _rules(issues) == {"V-POLY-03"} and bound is None
    assert "w1" in issues[0].message
    # α0 ≤ α1 only: a ray along (1, 1) — no single coefficient is free, still unbounded
    issues, _ = gate(_set([[1.0, -1.0]], [0.0]), ("w0", "w1"))
    assert _rules(issues) == {"V-POLY-03"}


def test_gate_accepts_bounded_set_and_reports_max_sum() -> None:
    issues, bound = gate(_set([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]], [2e-3, 2e-3, 3e-3]), ("w0", "w1"))
    assert issues == [] and bound == pytest.approx(3e-3, rel=1e-12)
    # columns are matched by well id, not by position
    swapped = PolyhedralSet("r0", ("w1", "w0"), np.array([[1.0, 0.0], [0.0, 1.0]]), np.array([1e-3, 5e-3]))
    issues, bound = gate(swapped, ("w0", "w1"))
    assert issues == [] and bound == pytest.approx(6e-3)


@pytest.mark.parametrize(
    ("pset", "field"),
    [
        (_set([[1.0, 0.0], [0.0, 1.0]], [1e-3, 1e-3], unit="m_per_m3_per_day"), "unit"),
        (_set([[1.0, 0.0, 0.0]], [1e-3]), "well_ids"),
        (_set([[1.0, 0.0], [0.0, 1.0]], [1e-3]), "d"),
        (_set([[1.0, float("nan")], [0.0, 1.0]], [1e-3, 1e-3]), "d"),
        (PolyhedralSet("r0", ("w0", "w9"), np.eye(2), np.array([1e-3, 1e-3])), "well_ids"),
    ],
)
def test_gate_rejects_malformed_sets(pset: PolyhedralSet, field: str) -> None:
    issues, bound = gate(pset, ("w0", "w1"))
    assert bound is None
    assert any(i.rule_id == "V-POLY-01" and i.field == field for i in issues)


def test_solve_plan_refuses_rejected_sets_before_solving() -> None:
    p, s = _two_well_problem()
    for d, g, rule in (
        ([[1.0, 0.0], [0.0, 1.0]], [-1e-3, 1e-3], "V-POLY-02"),
        ([[1.0, 0.0]], [1e-3], "V-POLY-03"),
    ):
        unc = PolyhedralUncertainty("bad", (_set(d, g),))
        with pytest.raises(PolyhedralSetError) as exc:
            solve_plan(p, "poly", s, PlanOptions(polyhedral=unc))
        assert _rules(exc.value.issues) == {rule}


def test_every_checkable_receptor_needs_exactly_one_set() -> None:
    p, _ = _two_well_problem()
    good = _set([[1.0, 0.0], [0.0, 1.0]], [1e-3, 1e-3])
    assert validate_uncertainty(p, PolyhedralUncertainty("ok", (good,))) == []
    missing = validate_uncertainty(p, PolyhedralUncertainty("none", ()))
    assert [(i.rule_id, i.entity_id) for i in missing] == [("V-POLY-01", "r0")]
    dup = validate_uncertainty(p, PolyhedralUncertainty("dup", (good, good)))
    assert any(i.rule_id == "V-POLY-01" and "More than one" in i.message for i in dup)
    unknown = PolyhedralSet("r9", ("w0", "w1"), np.eye(2), np.array([1e-3, 1e-3]))
    assert any(i.entity_id == "r9" for i in validate_uncertainty(p, PolyhedralUncertainty("u", (good, unknown))))


def test_uncertainty_round_trips_through_json() -> None:
    unc = PolyhedralUncertainty(
        "rt", (_set([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]], [1e-3, 1e-3, 1.5e-3], label="L"),), "explicit", ("a",)
    )
    back = PolyhedralUncertainty.from_dict(unc.as_dict())
    assert back.as_dict() == unc.as_dict()


# ------------------------------------------------------------------------------------------------ (e) CALC-01 + λ


def test_calc01_unchanged_with_lambda_zero(demo) -> None:  # type: ignore[no-untyped-def]
    """Explicit λ = 0 reproduces the CALC-01 acceptance values exactly (9/18 vs 0/18, 73.59 %, 26.41 %)."""
    p, s = demo.problem, demo.optimization_set
    zero = PlanOptions(pumping_cost_weight=0.0)
    det, scn = solve_plan(p, "det", s, zero), solve_plan(p, "scn", s, zero)
    assert det.q is not None and scn.q is not None
    np.testing.assert_array_equal(scn.q, solve_plan(p, "scn", s).q)  # type: ignore[arg-type]
    ev_det = evaluate_plan(p, det.q, s, set(det.source_scenario_ids))
    ev_scn = evaluate_plan(p, scn.q, s, set(scn.source_scenario_ids))
    assert (ev_det.violations, ev_scn.violations) == (9, 0)
    assert ev_scn.evaluation_label == "in_sample"
    assert round(ev_scn.fulfilment_pct, 2) == 73.59
    assert round(price_of_robustness_pct(p, det.q, scn.q), 2) == 26.41


def test_cost_tie_breaker_keeps_unmet_and_never_adds_pumping(demo) -> None:  # type: ignore[no-untyped-def]
    p, s = demo.problem, demo.optimization_set
    for f in ("scn", "poly"):
        base = solve_plan(p, f, s)  # type: ignore[arg-type]
        tie = solve_plan(p, f, s, PlanOptions(pumping_cost_weight=1e-6))  # type: ignore[arg-type]
        assert base.q is not None and tie.q is not None
        assert base.objective_m3 is not None and tie.objective_m3 is not None
        # objective_m3 stays the weighted unmet demand (m³/week), not the mixed tie-break objective
        assert tie.objective_m3 == pytest.approx(base.objective_m3, abs=1e-3)
        assert float(tie.q.sum()) <= float(base.q.sum()) + 1e-6
        ev = evaluate_plan(p, tie.q, s, set(tie.source_scenario_ids))
        assert ev.violations == 0


def test_cost_options_are_validated(demo) -> None:  # type: ignore[no-untyped-def]
    p, s = demo.problem, demo.optimization_set
    with pytest.raises(ValueError, match="unknown well"):
        solve_plan(p, "scn", s, PlanOptions(pumping_cost_weight=0.1, pumping_cost=(("wel_NOPE", 1.0),)))
    with pytest.raises(ValueError, match="non-negative"):
        solve_plan(p, "scn", s, PlanOptions(pumping_cost_weight=0.1, pumping_cost=(("wel_W1", -1.0),)))
    with pytest.raises(ValueError, match="λ"):
        solve_plan(p, "scn", s, PlanOptions(pumping_cost_weight=-1.0))
