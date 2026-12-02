"""Phase 3 value of information: "what to measure next" by preposterior analysis (EVSI).

Specification: docs/PHASE3_VOI_AND_DECISION_INTELLIGENCE.md §3–§6, §9, §11 (promoted from the M0 worked example
[CALC-02], experiments/m0/worked-examples/voi_example.py).

* States: the documented response scenarios Ω with prior weights p(ω). Equal weights are the default and are an
  **assumption**, not a fact; explicit weights need a recorded rationale.
* Decision rule δ_rob(Ω′): KUAN's operational scenario-robust plan (P-SCN) over a scenario subset Ω′.
* Loss of plan q if ω is true, in m³-equivalent per week:

      L(q, ω) = Σ_i w_i u_i(q) + ρ Σ_j max(0, s_j^ω(q) − s_j^max)

  ρ (m³-eq per metre of exceedance) is a stakeholder parameter; shortage and exceedance are also reported separately.
* Observation model of a candidate a: y = ŷ_a(ω) + ε, ε ~ N(0, σ_a²) (σ default 0.02 m, assumption A-V01).
* After observing y, KUAN re-plans over the credible subset Ω′(y) = {ω : p(y|ω) ≥ κ max_ω′ p(y|ω′)}
  (likelihood-ratio bound κ, default 1/20, assumption A-V02).

      V0      = Σ_ω p(ω) L(δ(Ω), ω)
      EVSI(a) = V0 − E_{ω, y}[ L(δ(Ω′(y)), ω) ]        Monte Carlo over y, stratified by ω, fixed seed
      EVPI    = V0 − Σ_ω p(ω) L(δ({ω}), ω)              perfect-information bound

For the credible-set rule EVSI is usually but not necessarily ≥ 0: a narrowed set can exclude the true scenario, and the
exceedance penalty prices that risk. Negative values are reported as computed. Noise draws are taken in candidate order
from one stream seeded with ``seed`` (so [CALC-02] reproduces exactly); reordering candidates changes the Monte Carlo
noise, not the expectation, and every EVSI carries its standard error.

Every number here is derived by the engine from the run's inputs (provenance ``derived``); its data class follows the
inputs (``software_test`` for the CALC-01 benchmark, ``derived`` otherwise). Recommendations are pending hydrogeologist review.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .domain import FloatArray, PlanningProblem, ScenarioSet
from .optimization.formulations import solve_plan
from .response.theis import distance_m, e1
from .validation import Issue

ACTION_KINDS: tuple[str, ...] = ("pumping_test", "observation_period")
ACTION_KIND_LABELS = {
    "pumping_test": "Controlled pumping test",
    "observation_period": "Observation period (logger at a receptor)",
}
DEFAULT_SIGMA_M = 0.02  # A-V01: instrument + model error of one logged drawdown reading
DEFAULT_LR_KEEP = 1.0 / 20.0  # A-V02: likelihood-ratio bound of the credible subset
DEFAULT_RHO_M3EQ_PER_M = 10_000.0  # illustrative stakeholder penalty ([CALC-02])
DEFAULT_N_NOISE = 200
DEFAULT_SEED = 20261129
EXCEEDANCE_TOL_M = 1e-6  # an outcome counts as exceeding a limit above this margin
NUMERIC_ZERO_M = 1e-9  # drawdown above a limit by less than this is floating-point noise at a binding row
METHOD = "evsi_preposterior"
DECISION_RULE = "P-SCN (scenario-robust LP) over the likelihood-ratio credible subset"
REVIEW_STATUS = "pending_hydrogeologist_review"
UNITS = {
    "loss": "m3eq_per_week",
    "evsi": "m3eq_per_week",
    "shortage": "m3_per_week",
    "drawdown": "m",
    "exceedance": "m (summed over protected receptors)",
    "fulfilment": "pct",
    "rho": "m3eq_per_m",
}
LIMITATIONS = (
    "VOI is only as good as the prior weights, observation models and loss parameters (spec §12)",
    "equal prior weights over expert scenarios are an assumption, not a fact",
    "the documented scenario set bounds what any measurement can reveal; out-of-set aquifer behaviour is not valued",
    "EVSI is per planning week; over a season it applies only while the information stays valid (decision horizon)",
    "recommendations require hydrogeologist review before they become an investigation plan",
    "observation readings are predicted by the same response model as the plan; model-structure error beyond σ is not "
    "represented, so EVSI is a within-model estimate (most optimistic for readings of the constrained quantity itself)",
)


class VoiInputError(ValueError):
    """Raised for malformed settings, priors or candidates; ``issues`` are structured validation issues."""

    def __init__(self, issues: list[Issue]):
        self.issues = issues
        super().__init__("; ".join(f"{i.rule_id} {i.field}: {i.message}" for i in issues))


@dataclass(frozen=True)
class Candidate:
    """One candidate investigation and its observation model."""

    action_id: str
    kind: str  # pumping_test | observation_period
    label: str = ""
    well_id: str | None = None  # pumping_test: pumped well
    receptor_id: str | None = None  # observed receptor
    rate_m3_per_day: float = 100.0  # pumping_test: test rate
    duration_days: float = 1.0  # pumping_test: reading at the end of the test
    pumping_m3_per_week: tuple[tuple[str, float], ...] | None = None  # observation_period; None = the prior plan
    sigma_m: float = DEFAULT_SIGMA_M
    cost: float | None = None  # user-entered, in cost_unit (KUAN never invents prices)
    cost_unit: str | None = None
    feasible: bool = True
    infeasible_reason: str | None = None
    origin: str = "user"  # user | documented | generated
    addresses: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "action_id": self.action_id,
            "kind": self.kind,
            "kind_label": ACTION_KIND_LABELS.get(self.kind, self.kind),
            "label": self.label,
            "well_id": self.well_id,
            "receptor_id": self.receptor_id,
            "rate_m3_per_day": self.rate_m3_per_day if self.kind == "pumping_test" else None,
            "duration_days": self.duration_days if self.kind == "pumping_test" else None,
            "pumping_m3_per_week": dict(self.pumping_m3_per_week) if self.pumping_m3_per_week is not None else None,
            "sigma_m": self.sigma_m,
            "cost": self.cost,
            "cost_unit": self.cost_unit,
            "feasible": self.feasible,
            "infeasible_reason": self.infeasible_reason,
            "origin": self.origin,
            "addresses": self.addresses,
        }


@dataclass(frozen=True)
class VoiSettings:
    rho_m3eq_per_m: float = DEFAULT_RHO_M3EQ_PER_M
    lr_keep: float = DEFAULT_LR_KEEP
    n_noise: int = DEFAULT_N_NOISE
    seed: int = DEFAULT_SEED
    decision_horizon_weeks: float = 1.0
    prior_weights: tuple[tuple[str, float], ...] = ()  # empty = equal weights (assumption)
    prior_rationale: str | None = None
    value_per_m3eq: float | None = None  # stakeholder-agreed conversion of 1 m³-eq into the cost unit
    value_unit: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "rho_m3eq_per_m": self.rho_m3eq_per_m,
            "lr_keep": self.lr_keep,
            "n_noise": self.n_noise,
            "seed": self.seed,
            "decision_horizon_weeks": self.decision_horizon_weeks,
            "prior": "explicit" if self.prior_weights else "equal",
            "prior_weights": dict(self.prior_weights) if self.prior_weights else None,
            "prior_rationale": self.prior_rationale
            or ("equal weights over the documented scenarios (assumption)" if not self.prior_weights else None),
            "value_per_m3eq": self.value_per_m3eq,
            "value_unit": self.value_unit,
        }


@dataclass
class ActionValue:
    candidate: Candidate
    status: str  # assessed | not_feasible | not_assessable
    reason: str | None = None
    predicted_m: dict[str, float] = field(default_factory=dict)
    expected_loss_after_m3eq: float | None = None
    evsi_m3eq_per_week: float | None = None
    evsi_standard_error_m3eq: float | None = None
    expected_shortage_after_m3_per_week: float | None = None
    shortage_reduction_m3_per_week: float | None = None
    fulfilment_after_pct: float | None = None
    fulfilment_gain_pct_points: float | None = None
    expected_exceedance_after_m: float | None = None
    exceedance_outcome_share: float | None = None
    mean_credible_subset_size: float | None = None
    distinct_plans: int | None = None
    expected_pumping_change_m3_per_week: dict[str, float] = field(default_factory=dict)
    max_pumping_increase_m3_per_week: dict[str, float] = field(default_factory=dict)
    max_usable_supply_gain_m3_per_week: float | None = None
    rank: int | None = None
    explanation: str = ""
    what_would_change: str = ""

    @property
    def assessed(self) -> bool:
        return self.status == "assessed"

    def signal_range_m(self) -> float | None:
        if not self.predicted_m:
            return None
        v = list(self.predicted_m.values())
        return float(max(v) - min(v))


@dataclass
class VoiResult:
    status: str  # assessed | not_assessable
    reason: str | None
    settings: VoiSettings
    n_scenarios: int
    scenario_set_id: str
    prior_weights: dict[str, float]
    v0_m3eq: float | None = None
    prior_shortage_m3_per_week: float | None = None
    prior_fulfilment_pct: float | None = None
    prior_exceedance_m: float | None = None
    evpi_m3eq_per_week: float | None = None
    prior_plan_m3_per_week: dict[str, float] = field(default_factory=dict)
    actions: list[ActionValue] = field(default_factory=list)
    recommendation: dict[str, Any] | None = None
    data_class: str = "modelled"
    lp_solves: int = 0
    assumptions: list[str] = field(default_factory=list)

    def ranked(self) -> list[ActionValue]:
        return sorted((a for a in self.actions if a.rank is not None), key=lambda a: a.rank or 0)

    def as_dict(self) -> dict[str, Any]:
        s = self.settings
        horizon = s.decision_horizon_weeks
        actions = []
        for a in sorted(self.actions, key=lambda a: (a.rank is None, a.rank or 0)):
            c = a.candidate
            evsi = a.evsi_m3eq_per_week
            per_cost = evsi / c.cost if evsi is not None and c.cost is not None and c.cost > 0 and c.cost_unit else None
            net = None
            if (
                evsi is not None
                and s.value_per_m3eq is not None
                and c.cost is not None
                and c.cost_unit is not None
                and s.value_unit == c.cost_unit
            ):
                net = evsi * horizon * s.value_per_m3eq - c.cost
            rng = a.signal_range_m()
            actions.append(
                {
                    **c.as_dict(),
                    "status": a.status,
                    "reason": a.reason,
                    "rank": a.rank,
                    "evsi_m3eq_per_week": evsi,
                    "evsi_standard_error_m3eq": a.evsi_standard_error_m3eq,
                    "evsi_m3eq_over_horizon": evsi * horizon if evsi is not None else None,
                    "evsi_fraction_of_evpi": (
                        evsi / self.evpi_m3eq_per_week
                        if evsi is not None and self.evpi_m3eq_per_week and self.evpi_m3eq_per_week > 0
                        else None
                    ),
                    "expected_loss_after_m3eq": a.expected_loss_after_m3eq,
                    "expected_shortage_after_m3_per_week": a.expected_shortage_after_m3_per_week,
                    "shortage_reduction_m3_per_week": a.shortage_reduction_m3_per_week,
                    "fulfilment_after_pct": a.fulfilment_after_pct,
                    "fulfilment_gain_pct_points": a.fulfilment_gain_pct_points,
                    "expected_exceedance_after_m": a.expected_exceedance_after_m,
                    "exceedance_outcome_share": a.exceedance_outcome_share,
                    "mean_credible_subset_size": a.mean_credible_subset_size,
                    "distinct_plans": a.distinct_plans,
                    "predicted_observation_m": a.predicted_m or None,
                    "predicted_range_m": [min(a.predicted_m.values()), max(a.predicted_m.values())]
                    if a.predicted_m
                    else None,
                    "signal_to_noise": rng / c.sigma_m if rng is not None and c.sigma_m > 0 else None,
                    "expected_pumping_change_m3_per_week": a.expected_pumping_change_m3_per_week or None,
                    "max_pumping_increase_m3_per_week": a.max_pumping_increase_m3_per_week or None,
                    "max_usable_supply_gain_m3_per_week": a.max_usable_supply_gain_m3_per_week,
                    "evsi_per_cost_unit": per_cost,
                    "net_value": net,
                    "net_value_unit": c.cost_unit if net is not None else None,
                    "explanation": a.explanation,
                    "what_would_change": a.what_would_change,
                }
            )
        return {
            "status": self.status,
            "reason": self.reason,
            "method": {
                "name": METHOD,
                "decision_rule": DECISION_RULE,
                "loss": "L(q, ω) = Σ w_i u_i(q) + ρ Σ_j max(0, s_j^ω(q) − s_j^max)",
                "monte_carlo": "stratified by true scenario; noise draws in candidate order from one seeded stream",
                **s.as_dict(),
            },
            "scenario_set_id": self.scenario_set_id,
            "n_scenarios": self.n_scenarios,
            "prior": {
                "weights": self.prior_weights,
                "expected_loss_m3eq_per_week": self.v0_m3eq,
                "expected_shortage_m3_per_week": self.prior_shortage_m3_per_week,
                "fulfilment_pct": self.prior_fulfilment_pct,
                "expected_exceedance_m": self.prior_exceedance_m,
                "plan_m3_per_week": self.prior_plan_m3_per_week,
            },
            "evpi_m3eq_per_week": self.evpi_m3eq_per_week,
            "evpi_m3eq_over_horizon": (
                self.evpi_m3eq_per_week * horizon if self.evpi_m3eq_per_week is not None else None
            ),
            "actions": actions,
            "recommendation": self.recommendation,
            "review_status": REVIEW_STATUS,
            "data_class": self.data_class,
            "provenance": "derived",
            "lp_solves": self.lp_solves,
            "units": UNITS,
            "assumptions": self.assumptions,
            "limitations": list(LIMITATIONS),
        }


# ------------------------------------------------------------------------------------------------ validation


def _vi(rule: str, fld: str, message: str, fix: str, entity_id: str | None = None) -> Issue:
    return Issue(rule, "blocker", "voi_analysis", entity_id, fld, message, fix)


def validate_inputs(
    problem: PlanningProblem, scenario_set: ScenarioSet, candidates: list[Candidate], settings: VoiSettings
) -> list[Issue]:
    out: list[Issue] = []
    s = settings
    if not (math.isfinite(s.rho_m3eq_per_m) and s.rho_m3eq_per_m >= 0):
        out.append(_vi("V-VOI-01", "rho_m3eq_per_m", "ρ must be finite and ≥ 0", "Enter the agreed penalty"))
    if not (0 < s.lr_keep <= 1):
        out.append(_vi("V-VOI-01", "lr_keep", "κ must lie in (0, 1]", "Use a likelihood-ratio bound such as 1/20"))
    if not (10 <= s.n_noise <= 5000):
        out.append(_vi("V-VOI-01", "n_noise", "Noise draws per scenario must lie in [10, 5000]", "Use e.g. 200"))
    if not (math.isfinite(s.decision_horizon_weeks) and s.decision_horizon_weeks > 0):
        out.append(_vi("V-VOI-01", "decision_horizon_weeks", "Decision horizon must be > 0 weeks", "Enter weeks"))
    if s.seed < 0:
        out.append(_vi("V-VOI-01", "seed", "Seed must be ≥ 0", "Use a non-negative integer"))
    if s.value_per_m3eq is not None and not (
        math.isfinite(s.value_per_m3eq) and s.value_per_m3eq >= 0 and s.value_unit
    ):
        out.append(
            _vi(
                "V-VOI-01",
                "value_per_m3eq",
                "A conversion of m³-eq into a cost unit needs a finite value ≥ 0 and its unit",
                "Enter the stakeholder-agreed conversion and its unit, or leave it empty",
            )
        )
    if s.prior_weights:
        ids = set(scenario_set.scenario_ids)
        given = dict(s.prior_weights)
        if set(given) != ids:
            out.append(
                _vi(
                    "V-VOI-02",
                    "prior_weights",
                    f"Prior weights must name every scenario of {scenario_set.set_id} exactly once",
                    "Give one weight per documented scenario",
                )
            )
        vals = np.array(list(given.values()), dtype=float)
        if not (np.all(np.isfinite(vals)) and np.all(vals >= 0) and vals.sum() > 0):
            out.append(_vi("V-VOI-02", "prior_weights", "Weights must be finite, ≥ 0 and not all zero", "Fix weights"))
        if not (s.prior_rationale or "").strip():
            out.append(
                _vi(
                    "V-VOI-02",
                    "prior_rationale",
                    "Explicit prior weights need a recorded rationale (expert elicitation or fitted model)",
                    "Record who set the weights and why, or use equal weights",
                )
            )
    seen: set[str] = set()
    for c in candidates:
        cid = c.action_id
        if cid in seen:
            out.append(_vi("V-VOI-03", "action_id", f"Duplicate action id {cid}", "Use unique ids", cid))
        seen.add(cid)
        if c.kind not in ACTION_KINDS:
            out.append(_vi("V-VOI-03", "kind", f"Unknown action type '{c.kind}'", f"Use one of {ACTION_KINDS}", cid))
            continue
        if c.receptor_id not in problem.receptor_ids:
            out.append(_vi("V-VOI-03", "receptor_id", "Unknown observed receptor", "Use a receptor id", cid))
        if c.kind == "pumping_test":
            if c.well_id not in problem.well_ids:
                out.append(_vi("V-VOI-03", "well_id", "Unknown pumped well", "Use a well id of the cluster", cid))
            if not (math.isfinite(c.rate_m3_per_day) and c.rate_m3_per_day > 0):
                out.append(_vi("V-VOI-03", "rate_m3_per_day", "Test rate must be > 0", "Enter a safe test rate", cid))
            if not (math.isfinite(c.duration_days) and c.duration_days > 0):
                out.append(_vi("V-VOI-03", "duration_days", "Test duration must be > 0", "Enter the duration", cid))
        if c.kind == "observation_period" and c.pumping_m3_per_week is not None:
            for wid, v in c.pumping_m3_per_week:
                if wid not in problem.well_ids or not (math.isfinite(v) and v >= 0):
                    out.append(
                        _vi(
                            "V-VOI-03",
                            "pumping_m3_per_week",
                            f"Monitored pumping must name known wells with volumes ≥ 0 ({wid})",
                            "Fix the pumping pattern",
                            cid,
                        )
                    )
        if not (math.isfinite(c.sigma_m) and c.sigma_m > 0):
            out.append(_vi("V-VOI-03", "sigma_m", "Observation error σ must be > 0 m", "Enter σ in metres", cid))
        if c.cost is not None and (not math.isfinite(c.cost) or c.cost < 0 or not c.cost_unit):
            out.append(_vi("V-VOI-03", "cost", "Cost must be ≥ 0 and carry its unit", "Enter cost and unit", cid))
    return out


# ------------------------------------------------------------------------------------------------ observation models


def _multiplier(params: dict[str, Any], well_id: str, receptor_id: str) -> float:
    hyp = params.get("connection_hypothesis") or {}
    if hyp.get("pumping_well_id") == well_id and hyp.get("receptor_id") == receptor_id:
        return float(hyp.get("multiplier", 1.0))
    return 1.0


def predicted_observation(
    problem: PlanningProblem, scenario_set: ScenarioSet, cand: Candidate, q_prior: FloatArray
) -> tuple[FloatArray | None, str | None]:
    """ŷ_a(ω) for every scenario (m), or (None, reason) when the scenarios cannot predict this observable."""
    j = problem.receptor_index(cand.receptor_id or "")
    rec = problem.receptors[j]
    if cand.kind == "pumping_test":
        well = problem.wells[problem.well_ids.index(cand.well_id or "")]
        r = distance_m(well.x_m, well.y_m, rec.x_m, rec.y_m)
        if r <= 0:
            return None, "The observation point coincides with the pumped well; Theis is singular at r = 0"
        out = []
        for sc in scenario_set.scenarios:
            t = sc.parameters.get("transmissivity_m2_per_day")
            s = sc.parameters.get("storativity")
            if sc.response_method != "theis_t0" or t is None or s is None or t <= 0 or s <= 0:
                return None, (
                    f"Scenario {sc.scenario_id} carries no Theis parameters (T, S); a pumping-test prediction needs "
                    "the same response model as the plan"
                )
            u = r * r * float(s) / (4.0 * float(t) * cand.duration_days)
            drawdown = cand.rate_m3_per_day * float(e1(u)[()]) / (4.0 * math.pi * float(t))
            out.append(drawdown * _multiplier(sc.parameters, well.well_id, rec.receptor_id))
        return np.array(out), None
    q_obs = np.array(q_prior, dtype=float)
    if cand.pumping_m3_per_week is not None:
        q_obs = np.zeros(len(problem.wells))
        for wid, v in cand.pumping_m3_per_week:
            q_obs[problem.well_ids.index(wid)] = v
    s0 = problem.baseline()[j]
    return np.array([s0 + float(sc.alpha[j] @ q_obs) for sc in scenario_set.scenarios]), None


# ------------------------------------------------------------------------------------------------ candidates


def generate_candidates(
    problem: PlanningProblem, scenario_set: ScenarioSet, q_prior: FloatArray, binding_tol_m: float = 1e-6
) -> list[Candidate]:
    """Binding-constraint analysis (spec §7.1–7.2): for each receptor whose robust row binds, a pumping test on the well
    whose coefficient range × upper bound is largest there, and an observation period at that receptor."""
    stack = scenario_set.alpha_stack()
    s0, smax = problem.baseline(), problem.limit()
    theis = all(
        sc.response_method == "theis_t0" and "transmissivity_m2_per_day" in sc.parameters
        for sc in scenario_set.scenarios
    )
    out: list[Candidate] = []
    for j, rec in enumerate(problem.receptors):
        if not rec.checkable:
            continue
        worst = float(s0[j] + np.max(stack[:, j, :] @ q_prior))
        if smax[j] - worst > binding_tol_m:
            continue
        spread = (stack[:, j, :].max(axis=0) - stack[:, j, :].min(axis=0)) * problem.upper_bound
        i = int(np.argmax(spread))
        if theis and spread[i] > 0:
            w = problem.wells[i]
            out.append(
                Candidate(
                    action_id=f"gen_test_{w.name}_{rec.name}",
                    kind="pumping_test",
                    label=f"Pumping test at {w.name}, observe {rec.name} (24 h, 100 m³/day)",
                    well_id=w.well_id,
                    receptor_id=rec.receptor_id,
                    origin="generated",
                    addresses=(
                        f"α[{rec.name},{w.name}]: largest coefficient range × upper bound at binding receptor "
                        f"{rec.name} ({spread[i]:.3f} m)"
                    ),
                )
            )
        out.append(
            Candidate(
                action_id=f"gen_obs_{rec.name}",
                kind="observation_period",
                label=f"Logger at {rec.name} for one week of the current robust plan",
                receptor_id=rec.receptor_id,
                origin="generated",
                addresses=f"combined response at binding receptor {rec.name} under the plan in force",
            )
        )
    return out


def merge_candidates(*groups: list[Candidate]) -> list[Candidate]:
    """Concatenate candidate lists, dropping later duplicates of the same (kind, well, receptor, pattern)."""
    seen: set[tuple[Any, ...]] = set()
    out = []
    for group in groups:
        for c in group:
            key = (c.kind, c.well_id, c.receptor_id, c.pumping_m3_per_week)
            if key in seen:
                continue
            seen.add(key)
            out.append(c)
    return out


# ------------------------------------------------------------------------------------------------ analysis


class _Planner:
    """δ_rob over scenario subsets, cached by subset signature (spec §5: caching makes preposterior analysis cheap)."""

    def __init__(self, problem: PlanningProblem, scenario_set: ScenarioSet):
        self.problem, self.sset = problem, scenario_set
        self.cache: dict[bytes, FloatArray | None] = {}

    def plan(self, mask: np.ndarray) -> FloatArray | None:
        key = np.asarray(mask, dtype=bool).tobytes()
        if key not in self.cache:
            scen = tuple(sc for sc, k in zip(self.sset.scenarios, mask, strict=True) if k)
            nominal = self.sset.nominal_scenario_id
            sub = ScenarioSet(
                f"{self.sset.set_id}|subset",
                "credible subset",
                self.sset.role,
                scen,
                nominal if nominal in {sc.scenario_id for sc in scen} else None,
            )
            res = solve_plan(self.problem, "scn", sub)
            self.cache[key] = res.q if res.has_plan else None
        return self.cache[key]


def _data_class(problem: PlanningProblem, scenario_set: ScenarioSet) -> str:
    classes = {sc.data_class for sc in scenario_set.scenarios} | {w.data_class for w in problem.wells}
    classes |= {r.data_class for r in problem.receptors}
    return "software_test" if classes == {"software_test"} else "derived"


def analyse(
    problem: PlanningProblem,
    scenario_set: ScenarioSet,
    candidates: list[Candidate],
    settings: VoiSettings | None = None,
) -> VoiResult:
    """Preposterior EVSI of each candidate under KUAN's operational rule; raises :class:`VoiInputError` on bad input."""
    settings = settings or VoiSettings()
    issues = validate_inputs(problem, scenario_set, candidates, settings)
    if issues:
        raise VoiInputError(issues)
    sc_ids = scenario_set.scenario_ids
    m_count = len(sc_ids)
    if settings.prior_weights:
        given = dict(settings.prior_weights)
        p = np.array([given[s] for s in sc_ids], dtype=float)
    else:
        p = np.ones(m_count)
    p = p / p.sum()
    result = VoiResult(
        status="assessed",
        reason=None,
        settings=settings,
        n_scenarios=m_count,
        scenario_set_id=scenario_set.set_id,
        prior_weights=dict(zip(sc_ids, map(float, p), strict=True)),
        data_class=_data_class(problem, scenario_set),
        assumptions=[
            f"A-V01: observation error σ = {DEFAULT_SIGMA_M} m per reading unless a candidate states its own",
            f"A-V02: credible subset keeps scenarios with likelihood ≥ κ = {settings.lr_keep:g} × the maximum",
            (
                "prior: equal weights over the documented scenarios (assumption)"
                if not settings.prior_weights
                else f"prior: explicit weights — {settings.prior_rationale}"
            ),
            f"ρ = {settings.rho_m3eq_per_m:g} m³-eq per metre of exceedance is a stakeholder parameter (illustrative)",
            "pumping tests are predicted with the same Theis T0 model and connection hypotheses as the scenarios",
            "observation periods: one end-of-week reading at the receptor under the stated pumping; baseline known",
        ],
    )
    planner = _Planner(problem, scenario_set)
    stack = scenario_set.alpha_stack()  # (M, J, n)
    s0, smax = problem.baseline(), problem.limit()
    check = np.array([r.checkable for r in problem.receptors])
    d, eta, w = problem.demand, problem.eta, problem.weights
    total_d = float(d.sum())

    def components(q: FloatArray) -> tuple[float, float, float, FloatArray]:
        unmet = np.maximum(d - eta * q, 0.0)
        dd = s0[None, :] + stack @ q  # (M, J)
        over = dd - smax[None, :]
        exc = np.where(check[None, :] & (over > NUMERIC_ZERO_M), over, 0.0).sum(axis=1)
        return float(w @ unmet), float(unmet.sum()), float(np.minimum(eta * q, d).sum()), exc

    q0 = planner.plan(np.ones(m_count, dtype=bool))
    if q0 is None:
        result.status = "not_assessable"
        result.reason = (
            "The scenario-robust plan over the documented set has no solution (a protected limit cannot be kept), so "
            "there is no decision for information to improve. Fix the planning inputs first."
        )
        result.actions = [ActionValue(c, "not_assessable", result.reason) for c in candidates]
        result.lp_solves = len(planner.cache)
        return result
    wu0, unmet0, usable0, exc0 = components(q0)
    loss0 = wu0 + settings.rho_m3eq_per_m * exc0
    v0 = float(p @ loss0)
    result.v0_m3eq = v0
    result.prior_shortage_m3_per_week = unmet0
    result.prior_fulfilment_pct = 100.0 * (1.0 - unmet0 / total_d) if total_d > 0 else 100.0
    result.prior_exceedance_m = float(p @ exc0)
    result.prior_plan_m3_per_week = dict(zip(problem.well_ids, map(float, q0), strict=True))
    perfect = np.zeros(m_count)
    for m in range(m_count):
        if p[m] == 0:
            continue
        qm = planner.plan(np.eye(m_count, dtype=bool)[m])
        if qm is None:
            result.status = "not_assessable"
            result.reason = f"No plan exists for scenario {sc_ids[m]} alone; EVPI is undefined"
            result.lp_solves = len(planner.cache)
            return result
        wu, _, _, exc = components(qm)
        perfect[m] = wu + settings.rho_m3eq_per_m * exc[m]
    result.evpi_m3eq_per_week = v0 - float(p @ perfect)

    rng = np.random.default_rng(settings.seed)
    n = settings.n_noise
    for cand in candidates:
        if not cand.feasible:
            result.actions.append(
                ActionValue(cand, "not_feasible", cand.infeasible_reason or "marked not feasible; kept, not ranked")
            )
            continue
        pred, why_not = predicted_observation(problem, scenario_set, cand, q0)
        if pred is None:
            result.actions.append(ActionValue(cand, "not_assessable", why_not))
            continue
        noise = rng.normal(0.0, cand.sigma_m, size=(m_count, n))
        result.actions.append(
            _assess(cand, pred, noise, p, planner, components, settings, q0, wu0, unmet0, usable0, v0, total_d, problem)
        )
        result.actions[-1].predicted_m = dict(zip(sc_ids, map(float, pred), strict=True))
    result.lp_solves = len(planner.cache)
    _rank_and_explain(result, problem, m_count)
    return result


def _assess(
    cand: Candidate,
    pred: FloatArray,
    noise: FloatArray,
    p: FloatArray,
    planner: _Planner,
    components: Any,
    settings: VoiSettings,
    q0: FloatArray,
    wu0: float,
    unmet0: float,
    usable0: float,
    v0: float,
    total_d: float,
    problem: PlanningProblem,
) -> ActionValue:
    m_count, n = noise.shape
    y = pred[:, None] + noise  # (M, N): observation if scenario m is true
    like = np.exp(-0.5 * ((y[:, :, None] - pred[None, None, :]) / cand.sigma_m) ** 2)  # (M, N, M′)
    keep = (like >= settings.lr_keep * like.max(axis=2, keepdims=True)) & (p > 0)[None, None, :]
    keep[~keep.any(axis=2)] = p > 0  # cannot happen with p > 0 everywhere; guards zero-weight priors
    subsets, inverse = np.unique(keep.reshape(-1, m_count), axis=0, return_inverse=True)
    inverse = inverse.reshape(m_count, n)
    plans = []
    for mask in subsets:
        q = planner.plan(mask)
        if q is None:
            return ActionValue(cand, "not_assessable", "A posterior re-plan had no solution")
        plans.append(q)
    comp = [components(q) for q in plans]
    wu = np.array([c[0] for c in comp])
    unmet = np.array([c[1] for c in comp])
    usable = np.array([c[2] for c in comp])
    exc = np.stack([c[3] for c in comp])  # (U, M)
    rows = np.arange(m_count)[:, None]
    exc_draw = exc[inverse, rows]  # (M, N): exceedance of the chosen plan in the true scenario
    loss = wu[inverse] + settings.rho_m3eq_per_m * exc_draw
    e_loss = float(p @ loss.mean(axis=1))
    var = float((p**2) @ (loss.var(axis=1, ddof=1) / n))
    shortage = float(p @ unmet[inverse].mean(axis=1))
    freq = np.zeros(len(plans))
    np.add.at(freq, inverse, np.repeat(p[:, None] / n, n, axis=1))
    dq = np.stack(plans) - q0[None, :]
    seen = freq > 0
    av = ActionValue(
        cand,
        "assessed",
        expected_loss_after_m3eq=e_loss,
        evsi_m3eq_per_week=v0 - e_loss,
        evsi_standard_error_m3eq=math.sqrt(max(var, 0.0)),
        expected_shortage_after_m3_per_week=shortage,
        shortage_reduction_m3_per_week=unmet0 - shortage,
        fulfilment_after_pct=100.0 * (1.0 - shortage / total_d) if total_d > 0 else 100.0,
        fulfilment_gain_pct_points=100.0 * (unmet0 - shortage) / total_d if total_d > 0 else 0.0,
        expected_exceedance_after_m=float(p @ exc_draw.mean(axis=1)),
        exceedance_outcome_share=float(p @ (exc_draw > EXCEEDANCE_TOL_M).mean(axis=1)),
        mean_credible_subset_size=float(p @ keep.sum(axis=2).mean(axis=1)),
        distinct_plans=len(plans),
        expected_pumping_change_m3_per_week=dict(zip(problem.well_ids, map(float, freq @ dq), strict=True)),
        max_pumping_increase_m3_per_week=dict(
            zip(problem.well_ids, map(float, np.maximum(dq[seen].max(axis=0), 0.0)), strict=True)
        ),
        max_usable_supply_gain_m3_per_week=float(max(0.0, (usable[seen] - usable0).max())),
    )
    return av


def _rank_and_explain(result: VoiResult, problem: PlanningProblem, m_count: int) -> None:
    assessed = [a for a in result.actions if a.assessed]
    order = sorted(
        assessed,
        key=lambda a: (
            -(a.evsi_m3eq_per_week or 0.0),
            a.candidate.cost if a.candidate.cost is not None else math.inf,
            a.candidate.action_id,
        ),
    )
    names = dict(zip(problem.well_ids, (w.name for w in problem.wells), strict=True))
    for k, a in enumerate(order, start=1):
        a.rank = k
        evsi, se = a.evsi_m3eq_per_week or 0.0, a.evsi_standard_error_m3eq or 0.0
        sig = a.signal_range_m() or 0.0
        sigma = a.candidate.sigma_m
        subset = a.mean_credible_subset_size or float(m_count)
        threshold = max(2.0 * se, 1e-6)
        if evsi > threshold:
            a.explanation = (
                f"Discriminates between scenarios that limit the plan: the predicted signal spans {sig:.3f} m against "
                f"σ = {sigma:g} m, the credible set shrinks from {m_count} to {subset:.1f} scenarios on average, and the "
                f"expected unmet demand falls by {a.shortage_reduction_m3_per_week or 0.0:.1f} m³/week."
            )
        elif evsi < -threshold:
            a.explanation = (
                "Negative under the credible-set rule: narrowing the set sometimes excludes the true scenario, and the "
                f"exceedance penalty ρ prices that risk (expected exceedance {a.expected_exceedance_after_m or 0.0:.4f} m)."
            )
        elif sig < 2.0 * sigma:
            a.explanation = (
                f"Its predicted signal ({sig:.3f} m across scenarios) is close to the measurement error (σ = {sigma:g} m), "
                "so plausible outcomes rarely change the plan. A test is not valuable merely because it collects data."
            )
        else:
            a.explanation = (
                f"It narrows the scenario set (to {subset:.1f} of {m_count} on average), but not among the scenarios "
                "that drive the binding constraints, so the plan barely changes."
            )
        gains = a.max_pumping_increase_m3_per_week
        best = max(gains, key=lambda wid: gains[wid]) if gains else None
        if best is not None and gains[best] > 0.05:
            a.what_would_change = (
                f"In the most favourable simulated outcomes {names[best]} could pump up to {gains[best]:.1f} m³/week "
                f"more ({a.max_usable_supply_gain_m3_per_week or 0.0:.1f} m³/week more usable supply) while keeping the "
                "protected limits of the scenarios still credible after the measurement."
            )
        else:
            a.what_would_change = "No simulated outcome changes the plan."
    top = order[0] if order else None
    if top is not None and (top.evsi_m3eq_per_week or 0.0) > max(2.0 * (top.evsi_standard_error_m3eq or 0.0), 1e-6):
        frac = (
            f" ({(top.evsi_m3eq_per_week or 0.0) / result.evpi_m3eq_per_week:.0%} of the perfect-information bound "
            f"EVPI = {result.evpi_m3eq_per_week:.2f})"
            if result.evpi_m3eq_per_week and result.evpi_m3eq_per_week > 0
            else ""
        )
        result.recommendation = {
            "action_id": top.candidate.action_id,
            "label": top.candidate.label,
            "evsi_m3eq_per_week": top.evsi_m3eq_per_week,
            "evsi_standard_error_m3eq": top.evsi_standard_error_m3eq,
            "review_status": REVIEW_STATUS,
            "text": (
                f"Recommended next measurement: {top.candidate.label}. Expected decision value "
                f"{top.evsi_m3eq_per_week:.2f} ± {top.evsi_standard_error_m3eq:.2f} m³-eq/week{frac}. "
                f"{top.explanation} Pending hydrogeologist review before it becomes KUAN's investigation plan."
            ),
        }
    else:
        result.recommendation = {
            "action_id": None,
            "label": None,
            "evsi_m3eq_per_week": None,
            "evsi_standard_error_m3eq": None,
            "review_status": REVIEW_STATUS,
            "text": (
                "None of the candidates shows decision value above its Monte Carlo error. Consider other investigation "
                "types (recovery monitoring, a second observation point) or review the candidate list."
            ),
        }
