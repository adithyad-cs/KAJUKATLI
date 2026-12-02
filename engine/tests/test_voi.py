"""VOI layer (T-VOI-01 … T-VOI-03, docs/VALIDATION_AND_TEST_STRATEGY.md §3.4; spec PHASE3 §11).

The golden values are the documented [CALC-02] results (scratchpad computation, seed 20261129), not values produced
by this engine; the engine recomputes them with its own planner (SciPy-HiGHS P-SCN).
"""

from __future__ import annotations

import json
from dataclasses import replace

import numpy as np
import pytest

from kuan_engine.domain import PlanningProblem, Receptor, ScenarioSet
from kuan_engine.optimization.formulations import PlanOptions, solve_plan
from kuan_engine.optimization.polyhedral import vertex_check
from kuan_engine.synthetic.demo_cluster import demo_cluster, demo_voi_candidates
from kuan_engine.voi import (
    REVIEW_STATUS,
    Candidate,
    VoiInputError,
    VoiSettings,
    analyse,
    generate_candidates,
    merge_candidates,
)


@pytest.fixture(scope="module")
def demo():  # type: ignore[no-untyped-def]
    return demo_cluster()


@pytest.fixture(scope="module")
def golden(demo):  # type: ignore[no-untyped-def]
    return analyse(demo.problem, demo.optimization_set, demo_voi_candidates())


def _by_id(result, action_id):  # type: ignore[no-untyped-def]
    return next(a for a in result.actions if a.candidate.action_id == action_id)


# ------------------------------------------------------------------------------------------------ T-VOI-03 golden


def test_calc02_golden_values(golden) -> None:  # type: ignore[no-untyped-def]
    """T-VOI-03: EVSI(A1) = 74.25, EVSI(A2) = 0.00, EVPI = 342.27, V0 = 509.70 m³-eq/week (seed 20261129)."""
    assert golden.status == "assessed"
    assert round(golden.v0_m3eq, 2) == 509.70
    assert round(golden.evpi_m3eq_per_week, 2) == 342.27
    a1, a2 = _by_id(golden, "inv_A1"), _by_id(golden, "inv_A2")
    assert round(a1.evsi_m3eq_per_week, 2) == 74.25
    assert round(a1.expected_loss_after_m3eq, 2) == 435.45
    assert round(a1.mean_credible_subset_size, 2) == 10.13
    assert round(a2.evsi_m3eq_per_week, 2) == 0.00
    assert round(a2.expected_loss_after_m3eq, 2) == 509.70
    assert round(a2.mean_credible_subset_size, 2) == 17.92
    assert [round(min(a1.predicted_m.values()), 4), round(max(a1.predicted_m.values()), 4)] == [0.0, 0.166]
    assert round(max(a2.predicted_m.values()), 4) == 0.0236
    assert golden.lp_solves == 47  # distinct plans solved, as documented


def test_prior_metrics_match_the_scenario_robust_plan(demo, golden) -> None:  # type: ignore[no-untyped-def]
    scn = solve_plan(demo.problem, "scn", demo.optimization_set)
    assert scn.q is not None
    assert golden.prior_shortage_m3_per_week == pytest.approx(509.7, abs=0.05)
    assert round(golden.prior_fulfilment_pct, 2) == 73.59
    assert golden.prior_exceedance_m == 0.0  # robust over every documented scenario
    assert list(golden.prior_plan_m3_per_week.values()) == pytest.approx(list(scn.q), abs=1e-9)


# ------------------------------------------------------------------------------------------------ T-VOI-01 / 02


def test_evsi_bounded_by_evpi_and_reports_standard_error(demo) -> None:  # type: ignore[no-untyped-def]
    """T-VOI-01 (credible-set rule): every EVSI ≤ EVPI, each with its Monte Carlo standard error."""
    p, s = demo.problem, demo.optimization_set
    res = analyse(p, s, merge_candidates(demo_voi_candidates(), generate_candidates(p, s, _q0(demo))))
    for a in res.actions:
        assert a.evsi_m3eq_per_week <= res.evpi_m3eq_per_week + 1e-9
        assert a.evsi_standard_error_m3eq is not None and a.evsi_standard_error_m3eq >= 0
    assert _by_id(res, "inv_A1").evsi_standard_error_m3eq > 0


def test_identical_observable_has_zero_value(demo) -> None:  # type: ignore[no-untyped-def]
    """T-VOI-02: a reading whose prediction is the same in every scenario cannot change the decision."""
    flat = Candidate(
        "obs_idle",
        "observation_period",
        "Logger at R1 while no well pumps",
        receptor_id="rcp_R1",
        pumping_m3_per_week=tuple((w, 0.0) for w in demo.problem.well_ids),
    )
    res = analyse(demo.problem, demo.optimization_set, [flat])
    a = res.actions[0]
    assert len(set(a.predicted_m.values())) == 1
    assert abs(a.evsi_m3eq_per_week) < 1e-9 and a.evsi_standard_error_m3eq < 1e-9  # zero up to rounding
    assert a.mean_credible_subset_size == 18.0 and a.distinct_plans == 1
    assert a.what_would_change == "No simulated outcome changes the plan."


def test_negative_evsi_is_reported_as_computed(demo) -> None:  # type: ignore[no-untyped-def]
    """An aggressive likelihood-ratio bound narrows the set so often to the wrong scenarios that EVSI turns negative."""
    res = analyse(demo.problem, demo.optimization_set, demo_voi_candidates()[:1], VoiSettings(lr_keep=0.9))
    a = res.actions[0]
    assert a.evsi_m3eq_per_week < -2 * a.evsi_standard_error_m3eq
    assert a.expected_exceedance_after_m > 0 and a.explanation.startswith("Negative")
    assert res.recommendation is not None and res.recommendation["action_id"] is None


# ------------------------------------------------------------------------------------------------ reproducibility


def test_seeded_runs_are_identical_and_order_stable(demo, golden) -> None:  # type: ignore[no-untyped-def]
    p, s = demo.problem, demo.optimization_set
    again = analyse(p, s, demo_voi_candidates())
    assert json.dumps(again.as_dict(), sort_keys=True) == json.dumps(golden.as_dict(), sort_keys=True)
    # candidates appended after the documented two do not change their values (one stream, candidate order)
    extra = analyse(p, s, [*demo_voi_candidates(), *generate_candidates(p, s, _q0(demo))])
    assert _by_id(extra, "inv_A1").evsi_m3eq_per_week == _by_id(golden, "inv_A1").evsi_m3eq_per_week
    # a not-feasible candidate consumes no noise draws
    blocked = replace(demo_voi_candidates()[1], action_id="inv_X", feasible=False, infeasible_reason="no consent")
    res = analyse(p, s, [blocked, *demo_voi_candidates()])
    assert _by_id(res, "inv_A1").evsi_m3eq_per_week == _by_id(golden, "inv_A1").evsi_m3eq_per_week
    x = _by_id(res, "inv_X")
    assert x.status == "not_feasible" and x.rank is None and x.reason == "no consent"


def test_other_seed_agrees_within_monte_carlo_error(demo, golden) -> None:  # type: ignore[no-untyped-def]
    res = analyse(demo.problem, demo.optimization_set, demo_voi_candidates(), VoiSettings(seed=7))
    a, g = _by_id(res, "inv_A1"), _by_id(golden, "inv_A1")
    se = float(np.hypot(a.evsi_standard_error_m3eq, g.evsi_standard_error_m3eq))
    assert abs(a.evsi_m3eq_per_week - g.evsi_m3eq_per_week) < 4 * se


# ------------------------------------------------------------------------------------------------ ranking and output


def _q0(demo) -> np.ndarray:  # type: ignore[no-untyped-def]
    q = solve_plan(demo.problem, "scn", demo.optimization_set).q
    assert q is not None
    return q


def test_generated_candidates_follow_binding_constraints(demo) -> None:  # type: ignore[no-untyped-def]
    gen = generate_candidates(demo.problem, demo.optimization_set, _q0(demo))
    kinds = {(c.kind, c.well_id, c.receptor_id) for c in gen}
    # both receptors bind in the robust plan; W2 has the widest coefficient range × bound at each
    assert kinds == {
        ("pumping_test", "wel_W2", "rcp_R1"),
        ("pumping_test", "wel_W2", "rcp_R2"),
        ("observation_period", None, "rcp_R1"),
        ("observation_period", None, "rcp_R2"),
    }
    assert all(c.origin == "generated" and c.addresses for c in gen)
    merged = merge_candidates(demo_voi_candidates(), gen)
    assert [c.action_id for c in merged][:2] == ["inv_A1", "inv_A2"]
    assert "gen_test_W2_R2" not in {c.action_id for c in merged}  # duplicate of the documented A1


def test_ranking_recommendation_and_explanations(demo, golden) -> None:  # type: ignore[no-untyped-def]
    a1, a2 = _by_id(golden, "inv_A1"), _by_id(golden, "inv_A2")
    assert (a1.rank, a2.rank) == (1, 2)
    assert "measurement error" in a2.explanation and "not valuable merely because it collects data" in a2.explanation
    assert "W2 could pump up to" in a1.what_would_change
    assert a1.max_pumping_increase_m3_per_week["wel_W2"] > 0
    assert a1.shortage_reduction_m3_per_week > 0 and a1.fulfilment_gain_pct_points > 0
    rec = golden.recommendation
    assert rec["action_id"] == "inv_A1" and rec["review_status"] == REVIEW_STATUS
    assert "22% of the perfect-information bound" in rec["text"]
    p, s = demo.problem, demo.optimization_set
    full = analyse(p, s, merge_candidates(demo_voi_candidates(), generate_candidates(p, s, _q0(demo))))
    ranked = full.ranked()
    assert [a.rank for a in ranked] == list(range(1, len(ranked) + 1))
    evsi = [a.evsi_m3eq_per_week for a in ranked]
    assert evsi == sorted(evsi, reverse=True)
    assert full.recommendation["action_id"] == ranked[0].candidate.action_id


def test_as_dict_labels_units_and_provenance(golden) -> None:  # type: ignore[no-untyped-def]
    out = golden.as_dict()
    json.dumps(out)
    assert out["data_class"] == "software_test" and out["provenance"] == "derived"
    assert out["review_status"] == REVIEW_STATUS and out["method"]["name"] == "evsi_preposterior"
    assert out["method"]["prior"] == "equal" and "assumption" in out["method"]["prior_rationale"]
    assert out["units"]["evsi"] == "m3eq_per_week"
    assert any(x.startswith("A-V01") for x in out["assumptions"])
    a1 = out["actions"][0]
    assert a1["action_id"] == "inv_A1" and a1["evsi_m3eq_over_horizon"] == a1["evsi_m3eq_per_week"]
    assert a1["cost"] is None and a1["net_value"] is None  # KUAN does not invent prices


def test_cost_and_net_value_only_with_a_conversion(demo) -> None:  # type: ignore[no-untyped-def]
    a1 = replace(demo_voi_candidates()[0], cost=20.0, cost_unit="CU")
    p, s = demo.problem, demo.optimization_set
    no_conv = analyse(p, s, [a1]).as_dict()["actions"][0]
    assert no_conv["net_value"] is None and no_conv["evsi_per_cost_unit"] == pytest.approx(74.25 / 20.0, abs=1e-3)
    conv = analyse(p, s, [a1], VoiSettings(decision_horizon_weeks=4, value_per_m3eq=0.5, value_unit="CU"))
    act = conv.as_dict()["actions"][0]
    assert act["evsi_m3eq_over_horizon"] == pytest.approx(4 * act["evsi_m3eq_per_week"])
    assert act["net_value"] == pytest.approx(4 * act["evsi_m3eq_per_week"] * 0.5 - 20.0)
    other_unit = analyse(p, s, [a1], VoiSettings(value_per_m3eq=0.5, value_unit="INR")).as_dict()["actions"][0]
    assert other_unit["net_value"] is None  # units differ: no net value


def test_explicit_prior_weights(demo) -> None:  # type: ignore[no-untyped-def]
    p, s = demo.problem, demo.optimization_set
    ids = s.scenario_ids
    weights = tuple((sid, 1.0 if sid.endswith("_H1") else 0.0) for sid in ids)
    res = analyse(p, s, demo_voi_candidates(), VoiSettings(prior_weights=weights, prior_rationale="test: H1 only"))
    assert sum(res.prior_weights.values()) == pytest.approx(1.0)
    assert all(res.prior_weights[sid] == 0.0 for sid in ids if sid.endswith("_H2"))
    for a in res.actions:
        assert a.evsi_m3eq_per_week <= res.evpi_m3eq_per_week + 1e-9


# ------------------------------------------------------------------------------------------------ not assessable


def test_pumping_test_needs_theis_parameters(demo) -> None:  # type: ignore[no-untyped-def]
    s = demo.optimization_set
    bare = ScenarioSet(
        s.set_id, s.name, s.role, tuple(replace(sc, parameters={}) for sc in s.scenarios), s.nominal_scenario_id
    )
    res = analyse(demo.problem, bare, demo_voi_candidates())
    assert all(a.status == "not_assessable" and "Theis" in (a.reason or "") for a in res.actions)
    assert res.recommendation["action_id"] is None
    # an observation period only needs the coefficients
    obs = Candidate("obs_R2", "observation_period", "Logger at R2", receptor_id="rcp_R2")
    assert analyse(demo.problem, bare, [obs]).actions[0].status == "assessed"


def test_infeasible_planning_problem_is_not_assessable(demo) -> None:  # type: ignore[no-untyped-def]
    p = demo.problem
    rec = replace(p.receptors[0], baseline_drawdown_m=0.60)  # baseline above the 0.55 m limit
    bad = PlanningProblem(p.wells, p.demands, (rec, *p.receptors[1:]))
    res = analyse(bad, demo.optimization_set, demo_voi_candidates())
    assert res.status == "not_assessable" and res.v0_m3eq is None
    assert all(a.status == "not_assessable" for a in res.actions)


@pytest.mark.parametrize(
    ("candidate", "settings", "rule", "field"),
    [
        (Candidate("x", "pumping_test", well_id="wel_NOPE", receptor_id="rcp_R1"), None, "V-VOI-03", "well_id"),
        (Candidate("x", "pumping_test", well_id="wel_W1", receptor_id="rcp_R9"), None, "V-VOI-03", "receptor_id"),
        (Candidate("x", "packer_test", receptor_id="rcp_R1"), None, "V-VOI-03", "kind"),
        (Candidate("x", "observation_period", receptor_id="rcp_R1", sigma_m=0.0), None, "V-VOI-03", "sigma_m"),
        (Candidate("x", "observation_period", receptor_id="rcp_R1", cost=5.0), None, "V-VOI-03", "cost"),
        (
            Candidate("x", "pumping_test", well_id="wel_W1", receptor_id="rcp_R1", rate_m3_per_day=0.0),
            None,
            "V-VOI-03",
            "rate_m3_per_day",
        ),
        (Candidate("x", "observation_period", receptor_id="rcp_R1"), VoiSettings(lr_keep=0.0), "V-VOI-01", "lr_keep"),
        (Candidate("x", "observation_period", receptor_id="rcp_R1"), VoiSettings(n_noise=5), "V-VOI-01", "n_noise"),
        (
            Candidate("x", "observation_period", receptor_id="rcp_R1"),
            VoiSettings(prior_weights=(("rsc_nope", 1.0),)),
            "V-VOI-02",
            "prior_weights",
        ),
    ],
)
def test_input_validation(demo, candidate: Candidate, settings: VoiSettings | None, rule: str, field: str) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(VoiInputError) as exc:
        analyse(demo.problem, demo.optimization_set, [candidate], settings)
    assert any(i.rule_id == rule and i.field == field for i in exc.value.issues), exc.value.issues


def test_duplicate_action_ids_and_missing_rationale(demo) -> None:  # type: ignore[no-untyped-def]
    c = Candidate("dup", "observation_period", receptor_id="rcp_R1")
    with pytest.raises(VoiInputError, match="Duplicate"):
        analyse(demo.problem, demo.optimization_set, [c, c])
    weights = tuple((sid, 1.0) for sid in demo.optimization_set.scenario_ids)
    with pytest.raises(VoiInputError, match="rationale"):
        analyse(demo.problem, demo.optimization_set, [c], VoiSettings(prior_weights=weights))


# ------------------------------------------------------------------------------------------------ P-POLY vertex check


def test_vertex_check_on_the_polyhedral_plan(demo) -> None:  # type: ignore[no-untyped-def]
    res = solve_plan(demo.problem, "poly", demo.optimization_set, PlanOptions())
    assert res.q is not None and res.poly is not None and res.poly.uncertainty is not None
    check = vertex_check(demo.problem, res.poly.uncertainty, res.q)
    assert set(check) == {"rcp_R1", "rcp_R2"}
    for rid, c in check.items():
        assert c["status"] == "verified" and c["exceeding_vertices"] == 0 and c["n_vertices"] > 0
        assert c["max_drawdown_m"] == pytest.approx(res.poly.worst_case_drawdown_m[rid], abs=1e-9)


def test_receptor_without_threshold_is_not_scored(demo) -> None:  # type: ignore[no-untyped-def]
    p = demo.problem
    unchecked = replace(p.receptors[1], threshold_source=None)
    prob = PlanningProblem(p.wells, p.demands, (p.receptors[0], unchecked))
    assert isinstance(prob.receptors[1], Receptor) and not prob.receptors[1].checkable
    res = analyse(prob, demo.optimization_set, demo_voi_candidates()[:1])
    assert res.status == "assessed" and res.prior_exceedance_m == 0.0
