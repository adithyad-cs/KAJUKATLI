"""Template-based plain-language explanations generated from solver outputs (MATH §12).

Every sentence is derived from row metadata, bounds and evaluation results; nothing is free-written. Each
explanation carries references to the records it is based on, so the UI can link to them.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np

from .domain import PlanningProblem, ScenarioSet
from .evaluation import PlanEvaluation
from .optimization.formulations import FORMULATION_LABELS, PlanResult

PHASE1_BOUNDARY = (
    "This is a one-week plan. It does not represent delayed drawdown, recovery or carry-over from earlier weeks "
    "(Phase 1 boundary)."
)
PROPOSES = "The software proposes; people decide."


def _fmt(v: float, nd: int = 1) -> str:
    return f"{v:,.{nd}f}"


def _evidence_note(statuses: Sequence[str]) -> str:
    if "software_test" in statuses:
        return "Software-test benchmark results are a software demonstration, not field evidence."
    if "cited_prior" in statuses:
        return (
            "Coefficients come from cited regional priors applied to a hypothetical layout; not calibrated to any well."
        )
    return "Check the provenance of every coefficient before field use."


def explain(
    problem: PlanningProblem, result: PlanResult, scenario_set: ScenarioSet, evaluation: PlanEvaluation | None = None
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    names = {w.well_id: w.name for w in problem.wells}
    rnames = {r.receptor_id: r.name for r in problem.receptors}
    rlimits = {r.receptor_id: r.protected_limit_m for r in problem.receptors}
    labels = {s.scenario_id: s for s in scenario_set.scenarios}

    if result.solver_status == "infeasible":
        out.append(
            {
                "kind": "infeasible",
                "refs": {},
                "text": "No weekly plan satisfies every protected limit and the other stated constraints. "
                "KUAN does not relax protected limits to produce a schedule; see the diagnostic.",
            }
        )
        if result.diagnostic:
            for rel in result.diagnostic.relaxations[:3]:
                rid = rel.get("receptor_id")
                if rel["row_kind"] in {"drawdown_limit", "budget_drawdown", "poly_drawdown"} and rid:
                    out.append(
                        {
                            "kind": "diagnostic",
                            "refs": rel,
                            "text": f"Diagnostic — not a recommendation: {rnames.get(str(rid), rid)}'s limit "
                            f"would have to rise by {float(rel['relaxation']):.3f} m for a plan to exist.",
                        }
                    )
        for rec in problem.unchecked_receptors:
            out.append(_unchecked(rec.name))
        out.append({"kind": "boundary", "refs": {}, "text": PHASE1_BOUNDARY})
        return out
    if not result.has_plan or result.q is None:
        out.append(
            {"kind": "no_plan", "refs": {}, "text": f"The solver returned '{result.solver_status}'. No plan is shown."}
        )
        return out

    q, ub, cap = result.q, problem.upper_bound, problem.capacity
    d, eta = problem.demand, problem.eta
    tol = 1e-6

    # Binding protected rows, most informative first (one sentence per receptor and binding scenario family)
    seen: set[tuple[str, str]] = set()
    for row, _slack in result.binding_rows():
        if row.kind == "fairness_cap":
            continue
        rid = str(row.receptor_id)
        sid = str(row.scenario_id)
        if (rid, sid) in seen:
            continue
        seen.add((rid, sid))
        reduced = [names[w] for i, w in enumerate(problem.well_ids) if q[i] < ub[i] - 1e-3]
        scen = labels.get(sid)
        where = (
            "the nominal scenario"
            if result.formulation == "det"
            else f"the worst case of the polyhedral uncertainty set ({sid})"
            if row.kind == "poly_drawdown"
            else (
                f"scenario {scen.label}"
                if scen
                else {"box_upper_bounds": "the coefficient-wise worst case"}.get(
                    sid, f"the budgeted set ({sid.replace('budget_gamma_', 'Γ = ')})"
                )
            )
        )
        hyp = ""
        if scen is not None:
            h = scen.parameters.get("connection_hypothesis") or {}
            if h.get("status") == "expert_assumed":
                hyp = f" (expert-assumed connection {h.get('hypothesis_id')})"
        limit = rlimits.get(rid)
        reduced_txt = f" Pumping at {', '.join(reduced)} is reduced below full demand." if reduced else ""
        out.append(
            {
                "kind": "drawdown_limit",
                "refs": {"receptor_id": rid, "scenario_id": sid},
                "text": f"In {where}{hyp}, {rnames.get(rid, rid)}'s modelled drawdown reaches its "
                f"{limit:.2f} m protected limit.{reduced_txt}"
                if limit is not None
                else "",
            }
        )
        if len(seen) >= 4:
            break

    for i, w in enumerate(problem.wells):
        if q[i] <= tol and d[i] > 0:
            out.append(
                {
                    "kind": "curtailed",
                    "refs": {"well_id": w.well_id},
                    "text": f"{w.name} is fully curtailed this week (normalized shortage 1.00). "
                    "Fairness options show the cost of sharing the shortage.",
                }
            )
        elif abs(q[i] - ub[i]) <= 1e-6 * max(1.0, ub[i]):
            if cap[i] < d[i] / eta[i] - 1e-9:
                out.append(
                    {
                        "kind": "capacity",
                        "refs": {"well_id": w.well_id},
                        "text": f"{w.name} is pumping at its stated limit of {_fmt(cap[i], 0)} m³/week "
                        f"({w.pump_rate_m3_per_h:g} m³/h × {w.allowed_hours_per_week:g} h).",
                    }
                )
            else:
                out.append(
                    {
                        "kind": "full_demand",
                        "refs": {"well_id": w.well_id},
                        "text": f"{w.name} receives its full usable demand ({_fmt(d[i], 0)} m³/week; pumped "
                        f"{_fmt(q[i])} m³ at delivery factor {eta[i]:g}).",
                    }
                )

    if any(r.kind == "fairness_cap" for r, _ in result.binding_rows()):
        tau = result.tau_star
        txt = (
            (
                f"No participant may receive less than {(1 - tau) * 100:.1f}% of their demand (min–max fairness "
                f"τ* = {tau:.4f})."
            )
            if tau is not None
            else "The selected fairness cap is binding."
        )
        out.append({"kind": "fairness_cap", "refs": {}, "text": txt})

    for rec in problem.unchecked_receptors:
        out.append(_unchecked(rec.name))

    if evaluation is not None:
        if result.formulation != "det":
            label = {
                "in_sample": "in-sample",
                "hold_out": "hold-out",
                "overlap": "partly in-sample",
                "stress": "stress",
            }[evaluation.evaluation_label]
            out.append(
                {
                    "kind": "robustness",
                    "refs": {"scenario_set_id": evaluation.scenario_set_id},
                    "text": f"{FORMULATION_LABELS[result.formulation]}: {evaluation.violations} of "
                    f"{evaluation.n_scenarios} documented scenarios exceed a protected limit "
                    f"({label} evaluation). Robustness is conditional on the documented scenarios and "
                    "the response approximation; it is not a guarantee for the real aquifer.",
                }
            )
        else:
            out.append(
                {
                    "kind": "robustness",
                    "refs": {"scenario_set_id": evaluation.scenario_set_id},
                    "text": f"The deterministic plan assumes one nominal response. Across the "
                    f"{evaluation.n_scenarios} documented scenarios it exceeds a protected limit in "
                    f"{evaluation.violations}.",
                }
            )
    statuses = sorted({s.calibration_status for s in scenario_set.scenarios})
    methods = sorted({s.response_method for s in scenario_set.scenarios})
    out.append(
        {
            "kind": "evidence",
            "refs": {"scenario_set_id": scenario_set.set_id},
            "text": f"Coefficients: {', '.join(methods)}; calibration status {', '.join(statuses)}. "
            + _evidence_note(statuses),
        }
    )
    out.append({"kind": "boundary", "refs": {}, "text": PHASE1_BOUNDARY})
    out.append({"kind": "governance", "refs": {}, "text": PROPOSES})
    return [e for e in out if e["text"]]


def _unchecked(name: str) -> dict[str, Any]:
    return {
        "kind": "unchecked_receptor",
        "refs": {"receptor": name},
        "text": f"{name} could not be checked: missing baseline, limit or threshold source. KUAN does not treat "
        "this receptor as protected.",
    }


def binding_summary(result: PlanResult) -> list[dict[str, Any]]:
    return [
        {
            "kind": r.kind,
            "receptor_id": r.receptor_id,
            "scenario_id": r.scenario_id,
            "well_id": r.well_id,
            "slack": float(np.round(s, 12)),
        }
        for r, s in result.binding_rows()
    ]
