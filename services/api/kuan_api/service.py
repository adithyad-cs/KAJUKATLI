"""Application services connecting the API to the scientific engine. No scientific numbers are produced here:
every value comes from kuan_engine and is stored with its manifest."""

from __future__ import annotations

import copy
import hashlib
import platform
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any, cast

import numpy as np
import scipy
from sqlalchemy import select
from sqlalchemy.orm import Session

from kuan_engine import ENGINE_VERSION, MODEL_VERSION
from kuan_engine import davanagere_hybrid as dvg
from kuan_engine.bundle import bundle_to_problem, problem_to_bundle, sha256_hex
from kuan_engine.domain import PlanningProblem, ScenarioSet, normalize_data_class
from kuan_engine.evaluation import PlanEvaluation, evaluate_plan, price_of_robustness_pct
from kuan_engine.explain import PHASE1_BOUNDARY, binding_summary, explain
from kuan_engine.fields import (
    DEFAULT_FRAME,
    DisplayFrame,
    FieldBundle,
    difference_surface,
    drawdown_envelope,
    drawdown_surface,
    mean_water_table,
    synthetic_boreholes,
    terrain_and_layers,
)
from kuan_engine.geology import Borehole as GeoBorehole
from kuan_engine.geology import BoreholeInterval as GeoInterval
from kuan_engine.geology import interpolation_gate, validate_cluster_boreholes, validate_cluster_frame
from kuan_engine.geology.boreholes import (
    LITHOLOGY_CODES,
    SOURCE_DATA_CLASS,
    WEATHERING_CLASSES,
    normalize_source_type,
)
from kuan_engine.geology.density import RECOMMENDATION
from kuan_engine.optimization.formulations import (
    FORMULATION_LABELS,
    Formulation,
    PlanOptions,
    PlanResult,
    finite_difference_shadow_price,
    kappa_sweep,
    limiting_factors,
    solve_plan,
)
from kuan_engine.optimization.polyhedral import PolyhedralSetError, PolyhedralUncertainty, vertex_check
from kuan_engine.synthetic.demo_cluster import demo_cluster, demo_voi_candidates
from kuan_engine.validation import validate_bundle
from kuan_engine.voi import Candidate, VoiInputError, VoiSettings, analyse, generate_candidates, merge_candidates

from .db import (
    AuditEvent,
    Borehole,
    BoreholeInterval,
    Cluster,
    Database,
    FieldArtifact,
    OptimizationRun,
    PlanningScenario,
    utcnow,
)
from .ids import new_id
from .problems import Problem

DEMO_CLUSTER_ID = "clu_calc01_benchmark"  # CALC-01 software-test benchmark (was clu_demo_synthetic before 0004)
DEMO_PLANNING_ID = "psc_demo_week"
HYBRID_CLUSTER_ID = dvg.CLUSTER_ID
HYBRID_PLANNING_ID = dvg.PLANNING_ID
BENCHMARK_NOTICE = (
    "Software-test benchmark (CALC-01): every value is a software-test value chosen to exercise the engine; "
    "not field data and not a real site."
)
PROVENANCE_LABELS = {
    "cited_prior": "Cited regional prior · CGWB/NAQUIM",
    "hypothetical": "Hypothetical layout",
    "derived": "Derived",
    "software_test": "Software-test benchmark",
}
LIMIT_TOLERANCE_M = 1e-6
OVERRIDE_KEYS = {
    "demand_m3_per_week": ("demands", "well_id", "demand_value"),
    "delivery_factor": ("demands", "well_id", "delivery_factor"),
    "allowed_hours_per_week": ("wells", "well_id", "allowed_hours_per_week"),
    "pump_rate_m3_per_h": ("wells", "well_id", "pump_rate_m3_per_h"),
    "protected_limit_m": ("receptors", "receptor_id", "protected_limit_m"),
    "baseline_drawdown_m": ("receptors", "receptor_id", "baseline_drawdown_m"),
}


def _f(v: Any) -> Any:
    """JSON-safe conversion of numpy values."""
    if isinstance(v, dict):
        return {k: _f(x) for k, x in v.items()}
    if isinstance(v, list | tuple):
        return [_f(x) for x in v]
    if isinstance(v, np.ndarray):
        return [_f(x) for x in v.tolist()]
    if isinstance(v, np.floating | float):
        f = float(v)
        return f if np.isfinite(f) else None
    if isinstance(v, np.integer):
        return int(v)
    return v


def _fd(v: dict[str, Any]) -> dict[str, Any]:
    return cast(dict[str, Any], _f(v))


LEGACY_IDS = {"clu_demo_synthetic": "clu_calc01_benchmark"}
CLASS_KEYS = {"data_class", "calibration_status", "source_type"}
# Free text written before 0004 used "synthetic" for what is now called software-test (same meaning, new term).
LEGACY_WORDS = (("SYNTHETIC", "SOFTWARE-TEST"), ("Synthetic", "Software-test"), ("synthetic", "software-test"))


def _legacy_text(v: str) -> str:
    v = LEGACY_IDS.get(v, v)
    for old, new in LEGACY_WORDS:
        v = v.replace(old, new)
    return v


def _relabel(v: Any) -> Any:
    """Read stored records written before migration 0004 in today's vocabulary (legacy "synthetic" →
    "software_test" in class fields and "software-test" in text, is_synthetic → is_software_test, the old benchmark
    cluster id). Stored rows, and the hashes that cover them, stay exactly as written."""
    if isinstance(v, dict):
        out: dict[str, Any] = {}
        for k, x in v.items():
            key = "is_software_test" if k == "is_synthetic" else k
            out[key] = normalize_data_class(x) if k in CLASS_KEYS else _relabel(x)
        return out
    if isinstance(v, list):
        return [_relabel(x) for x in v]
    if isinstance(v, str):
        return _legacy_text(v)
    return v


def iso_utc(dt: datetime) -> str:
    """ISO 8601 with an explicit UTC offset. Every timestamp is written in UTC (db.utcnow); SQLite returns it without
    the offset, and a bare local-looking string would be read as local time by clients."""
    return (dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)).isoformat()


def options_json(options: PlanOptions) -> dict[str, Any]:
    """JSON form of the plan options (P-POLY sets as plain lists) for results and manifests."""
    o = dict(options.__dict__)
    o["polyhedral"] = options.polyhedral.as_dict() if options.polyhedral is not None else None
    return _fd(o)


def _pairs(v: Any) -> tuple[tuple[str, float], ...]:
    """(key, value) pairs from a mapping (requests) or a list of pairs (stored manifests)."""
    items = v.items() if isinstance(v, dict) else (v or [])
    return tuple((str(k), float(x)) for k, x in items)


def options_from(o: dict[str, Any]) -> PlanOptions:
    """Plan options from a request or a stored manifest (missing keys take the defaults, so M1 manifests still load)."""
    poly = o.get("polyhedral")
    return PlanOptions(
        gamma=float(o.get("gamma", 2.0)),
        fairness_cap=o.get("fairness_cap"),
        kappa=float(o.get("kappa", 1.0)),
        limit_offsets_m=_pairs(o.get("limit_offsets_m")),
        polyhedral=PolyhedralUncertainty.from_dict(poly) if poly else None,
        pumping_cost_weight=float(o.get("pumping_cost_weight", 0.0)),
        pumping_cost=_pairs(o.get("pumping_cost")),
    )


CONFIDENCE_BASIS = {
    "observed": "logger's confidence in the description",
    "interpreted": "interpreter's confidence in the interpretation",
    "hypothetical": "not applicable: hypothetical illustrative log, not a field confidence",
    "software_test": "not applicable: software-test generator output, not a field confidence",
}
DEMO_DATUM = "LOCAL_SYNTH"


def _demo_log_borehole(hole: dict[str, Any]) -> GeoBorehole:
    """M2 borehole record for one benchmark log (fields.synthetic_boreholes, sampled from the conceptual layers).

    Weathering grades are given only where the unit defines them (soil = W6 residual soil, saprolite = W5 completely
    weathered). The interval keeps the shallowest software-test water-strike marker it contains."""
    code_map = {"SOI": "SOIL"}
    grade = {"SOIL": "W6", "SAP": "W5"}
    strikes = sorted(float(s["depth_mbgl"]) for s in hole.get("water_strikes", []))
    ivs = []
    for iv in hole["intervals"]:
        code = code_map.get(iv["unit_code"], iv["unit_code"])
        inside = [s for s in strikes if iv["from_mbgl"] <= s <= iv["to_mbgl"]]
        ivs.append(
            GeoInterval(
                from_depth_m=float(iv["from_mbgl"]),
                to_depth_m=float(iv["to_mbgl"]),
                lithology_code=code,
                source_type="software_test",
                confidence=1.0,
                weathering_class=grade.get(code),
                fracture_observed=None,
                water_strike_depth_m=inside[0] if inside else None,
            )
        )
    return GeoBorehole(
        borehole_id=f"bh_demo_{hole['name']}",
        name=f"{hole['name']} (software-test log)",
        x=float(hole["x_m"]),
        y=float(hole["y_m"]),
        crs="KUAN-LOCAL-SYNTH",
        ground_elevation_m=float(hole["collar_masl"]),
        vertical_datum=DEMO_DATUM,
        total_depth_m=float(hole["total_depth_m"]),
        intervals=tuple(ivs),
    )


def _voi_candidate(c: dict[str, Any]) -> Candidate:
    pattern = c.get("pumping_m3_per_week")
    return Candidate(
        action_id=c["action_id"],
        kind=c["kind"],
        label=c.get("label") or c["action_id"],
        well_id=c.get("well_id"),
        receptor_id=c.get("receptor_id"),
        rate_m3_per_day=float(c.get("rate_m3_per_day", 100.0)),
        duration_days=float(c.get("duration_days", 1.0)),
        pumping_m3_per_week=tuple((str(k), float(v)) for k, v in pattern.items()) if pattern is not None else None,
        sigma_m=float(c.get("sigma_m", 0.02)),
        cost=c.get("cost"),
        cost_unit=c.get("cost_unit"),
        feasible=bool(c.get("feasible", True)),
        infeasible_reason=c.get("infeasible_reason"),
        origin="user",
        addresses=c.get("addresses") or "",
    )


def _poly_problem(exc: PolyhedralSetError) -> Problem:
    return Problem(
        "validation-error",
        "The polyhedral uncertainty set was rejected before solving (it must be non-empty, bounded and well-formed)",
        errors=[i.as_dict() for i in exc.issues],
    )


def software_versions() -> dict[str, str]:
    return {
        "kuan_engine": ENGINE_VERSION,
        "model_version": MODEL_VERSION,
        "scipy": scipy.__version__,
        "numpy": np.__version__,
        "solver": "HiGHS via scipy.optimize.linprog(method='highs')",
        "python": platform.python_version(),
    }


def apply_overrides(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    bundle = copy.deepcopy(base)
    for key, values in (overrides or {}).items():
        if key not in OVERRIDE_KEYS:
            raise Problem(
                "validation-error",
                f"Unknown override '{key}'",
                errors=[{"rule_id": "REQUEST", "field": key, "message": "unknown override"}],
            )
        section, id_field, target = OVERRIDE_KEYS[key]
        records = {r[id_field]: r for r in bundle[section]}
        for rid, value in (values or {}).items():
            if rid not in records:
                raise Problem(
                    "validation-error",
                    f"Override refers to unknown {id_field} '{rid}'",
                    errors=[{"rule_id": "REQUEST", "field": f"{key}.{rid}", "message": "unknown id"}],
                )
            records[rid][target] = value
            if target == "demand_value":
                records[rid]["demand_unit"] = "m3_per_week"
            records[rid]["data_class"] = normalize_data_class(records[rid].get("data_class", "hypothetical"))
    return bundle


class KuanService:
    def __init__(self, db: Database):
        self.db = db

    # ------------------------------------------------------------------ audit
    def _audit(self, s: Session, event_type: str, subject_id: str | None, detail: str) -> None:
        s.add(AuditEvent(id=new_id("aud"), event_type=event_type, subject_id=subject_id, detail=detail))

    # ------------------------------------------------------------------ clusters
    def seed_demo(self) -> dict[str, Any]:
        demo = demo_cluster()
        base = problem_to_bundle(demo.problem, [demo.optimization_set, demo.stress_set], demo.crs)
        base["boreholes"] = synthetic_boreholes(demo.problem)
        with self.db.session() as s:
            created = s.get(Cluster, DEMO_CLUSTER_ID) is None
            if created:
                s.add(
                    Cluster(
                        id=DEMO_CLUSTER_ID,
                        name=demo.name,
                        crs=demo.crs,
                        vertical_datum=DEMO_DATUM,
                        is_software_test=True,
                        base_bundle=base,
                    )
                )
                s.flush()
                report = validate_bundle(base)
                s.add(
                    PlanningScenario(
                        id=DEMO_PLANNING_ID,
                        cluster_id=DEMO_CLUSTER_ID,
                        name="Demo week (CALC-01 inputs)",
                        status="validated" if report.valid else "draft",
                        overrides={},
                        bundle=base,
                        validation=report.as_dict(),
                        input_snapshot_hash=sha256_hex(base) if report.valid else None,
                    )
                )
                self._audit(s, "demo_seeded", DEMO_CLUSTER_ID, "CALC-01 software-test benchmark cluster created")
            cluster = self._cluster(s, DEMO_CLUSTER_ID)
            if cluster.vertical_datum is None:
                cluster.vertical_datum = DEMO_DATUM
            self._ensure_demo_logs(s, base["boreholes"])
        out = self.get_cluster(DEMO_CLUSTER_ID)
        out["created"] = created
        return out

    def _ensure_demo_logs(self, s: Session, logs: dict[str, Any]) -> None:
        """Store the benchmark logs as M2 borehole records once (idempotent; older databases gain them on seed)."""
        added = 0
        for hole in logs["boreholes"]:
            geo = _demo_log_borehole(hole)
            if s.get(Borehole, geo.borehole_id) is not None:
                continue
            blockers = [i for i in validate_cluster_boreholes([geo], "KUAN-LOCAL-SYNTH") if i.severity == "blocker"]
            if blockers:  # the generator and the rules disagree: never store a record that fails validation
                raise RuntimeError(f"benchmark log {geo.borehole_id} failed validation: {blockers}")
            self._store_borehole(s, DEMO_CLUSTER_ID, geo, "software_test", [])
            added += 1
        if added:
            self._audit(s, "demo_logs_seeded", DEMO_CLUSTER_ID, f"{added} software-test borehole logs stored")

    def seed_davanagere(self) -> dict[str, Any]:
        """Create the Davanagere hybrid scenario cluster once (idempotent): cited regional priors applied to a
        hypothetical 500 m layout in EPSG:32643. Every coefficient is computed forward (Theis T0); nothing is fitted."""
        hc = dvg.hybrid_cluster()
        base = problem_to_bundle(hc.problem, [hc.optimization_set, hc.stress_set], hc.crs)
        base["boreholes"] = dvg.borehole_features()
        base["cluster_meta"] = {
            "cluster_kind": "cited_prior_hybrid",
            "data_class": "hypothetical",
            "notice": dvg.NOTICE,
            "display_frame": hc.frame.as_dict(),
            "regional_priors": list(dvg.REGIONAL_PRIORS),
            "layout": dvg.layout_records(),
            "provenance_labels": [
                {
                    "key": "cited_prior",
                    "label": PROVENANCE_LABELS["cited_prior"],
                    "applies_to": "aquifer parameters T, S and depth ranges",
                },
                {
                    "key": "hypothetical",
                    "label": PROVENANCE_LABELS["hypothetical"],
                    "applies_to": "wells, receptors, pumps, crops, demands, logs",
                },
                {
                    "key": "derived",
                    "label": PROVENANCE_LABELS["derived"],
                    "applies_to": "response coefficients, plans, fields and EVSI",
                },
            ],
        }
        with self.db.session() as s:
            created = s.get(Cluster, HYBRID_CLUSTER_ID) is None
            if created:
                issues = validate_cluster_frame(hc.crs, hc.vertical_datum)
                if issues:  # the module and the frame rules disagree: never store an invalid cluster
                    raise RuntimeError(f"hybrid cluster frame failed validation: {issues}")
                s.add(
                    Cluster(
                        id=HYBRID_CLUSTER_ID,
                        name=hc.name,
                        crs=hc.crs,
                        vertical_datum=hc.vertical_datum,
                        is_software_test=False,
                        base_bundle=base,
                    )
                )
                s.flush()
                report = validate_bundle(base)
                s.add(
                    PlanningScenario(
                        id=HYBRID_PLANNING_ID,
                        cluster_id=HYBRID_CLUSTER_ID,
                        name="Pre-monsoon week (hypothetical crop schedule)",
                        status="validated" if report.valid else "draft",
                        overrides={},
                        bundle=base,
                        validation=report.as_dict(),
                        input_snapshot_hash=sha256_hex(base) if report.valid else None,
                    )
                )
                logs = dvg.hypothetical_logs()
                blockers = [
                    i for i in validate_cluster_boreholes(logs, hc.crs, hc.vertical_datum) if i.severity == "blocker"
                ]
                if blockers:
                    raise RuntimeError(f"hypothetical logs failed validation: {blockers}")
                for geo in logs:
                    self._store_borehole(s, HYBRID_CLUSTER_ID, geo, "hypothetical", [])
                self._audit(
                    s,
                    "hybrid_seeded",
                    HYBRID_CLUSTER_ID,
                    "Davanagere hybrid cluster created (cited priors, hypothetical layout)",
                )
        out = self.get_cluster(HYBRID_CLUSTER_ID)
        out["created"] = created
        return out

    def create_cluster(self, body: dict[str, Any]) -> dict[str, Any]:
        """A user cluster (not a software-test benchmark) with an explicit EPSG CRS and vertical datum. Nothing is reprojected; wells,
        receptors and response scenarios are added by later import steps."""
        crs, datum = body.get("crs"), body.get("vertical_datum")
        issues = validate_cluster_frame(crs, datum)
        if issues:
            raise Problem(
                "validation-error",
                "The cluster frame failed validation; nothing was stored",
                errors=[i.as_dict() for i in issues],
            )
        cid = new_id("clu")
        bundle = problem_to_bundle(PlanningProblem((), (), ()), [], str(crs))
        with self.db.session() as s:
            s.add(
                Cluster(
                    id=cid,
                    name=body["name"],
                    crs=str(crs),
                    vertical_datum=str(datum),
                    is_software_test=False,
                    base_bundle=bundle,
                )
            )
            self._audit(s, "cluster_created", cid, f"{crs}, {datum}")
        out = self.get_cluster(cid)
        out["created"] = True
        return out

    def list_clusters(self) -> list[dict[str, Any]]:
        with self.db.session() as s:
            rows = s.scalars(select(Cluster).order_by(Cluster.created_at)).all()
            return [
                {
                    "cluster_id": c.id,
                    "name": _legacy_text(c.name),
                    "crs": c.crs,
                    "vertical_datum": c.vertical_datum,
                    **self._cluster_kind(c),
                    "well_count": len(c.base_bundle["wells"]),
                    "receptor_count": len(c.base_bundle["receptors"]),
                }
                for c in rows
            ]

    def _cluster(self, s: Session, cluster_id: str) -> Cluster:
        c = s.get(Cluster, cluster_id)
        if c is None:
            raise Problem("not-found", f"Cluster {cluster_id} not found")
        return c

    def get_cluster(self, cluster_id: str) -> dict[str, Any]:
        with self.db.session() as s:
            c = self._cluster(s, cluster_id)
            b = c.base_bundle
            demands = {d["well_id"]: d for d in b["demands"]}
            wells = []
            for w in b["wells"]:
                cap = (w["pump_rate_m3_per_h"] or 0) * (w["allowed_hours_per_week"] or 0)
                d = demands[w["well_id"]]
                wells.append(
                    {
                        **w,
                        "capacity_m3_per_week": cap,
                        "demand_m3_per_week": d["demand_value"],
                        "delivery_factor": d["delivery_factor"],
                        "demand_source": d["source"],
                    }
                )
            return {
                "cluster_id": c.id,
                "name": _legacy_text(c.name),
                "crs": c.crs,
                "vertical_datum": c.vertical_datum,
                **self._cluster_kind(c),
                "display_frame": self._frame(c).as_dict(),
                "regional_priors": (b.get("cluster_meta") or {}).get("regional_priors"),
                "layout": (b.get("cluster_meta") or {}).get("layout"),
                "provenance_labels": (b.get("cluster_meta") or {}).get("provenance_labels")
                or (
                    [{"key": "software_test", "label": PROVENANCE_LABELS["software_test"], "applies_to": "every value"}]
                    if c.is_software_test
                    else []
                ),
                "wells": [_relabel(w) for w in wells],
                "receptors": [_relabel(r) for r in b["receptors"]],
                "scenario_sets": [
                    {
                        "set_id": x["set_id"],
                        "name": x["name"],
                        "role": x["role"],
                        "nominal_scenario_id": x["nominal_scenario_id"],
                        "scenario_count": len(x["scenarios"]),
                    }
                    for x in b["scenario_sets"]
                ],
                "boreholes": _relabel(b.get("boreholes")),
                "notice": (b.get("cluster_meta") or {}).get("notice")
                or (
                    BENCHMARK_NOTICE
                    if c.is_software_test
                    else (
                        None
                        if b["wells"]
                        else "No wells, receptors or response scenarios yet: boreholes can be logged now; "
                        "the hydraulic inputs are imported in a later phase."
                    )
                ),
            }

    @staticmethod
    def _cluster_kind(c: Cluster) -> dict[str, Any]:
        meta = c.base_bundle.get("cluster_meta") or {}
        kind = meta.get("cluster_kind") or ("software_test_benchmark" if c.is_software_test else "user")
        return {
            "is_software_test": bool(c.is_software_test),
            "cluster_kind": kind,
            "data_class": "software_test" if c.is_software_test else meta.get("data_class"),
        }

    @staticmethod
    def _frame(c: Cluster) -> DisplayFrame:
        meta = c.base_bundle.get("cluster_meta") or {}
        return DisplayFrame.from_dict(meta.get("display_frame")) if meta.get("display_frame") else DEFAULT_FRAME

    def get_response_set(self, set_id: str) -> dict[str, Any]:
        with self.db.session() as s:
            for c in s.scalars(select(Cluster)).all():
                for x in c.base_bundle["scenario_sets"]:
                    if x["set_id"] == set_id:
                        return {
                            **{k: v for k, v in x.items() if k != "scenarios"},
                            "cluster_id": c.id,
                            "scenarios": [self._contract(_relabel(sc)) for sc in x["scenarios"]],
                        }
        raise Problem("not-found", f"Response scenario set {set_id} not found")

    @staticmethod
    def _contract(sc: dict[str, Any]) -> dict[str, Any]:
        """Response-scenario contract form (HYDRAULIC §10) with coefficients as records."""
        coeffs = [
            {"receptor_id": r, "pumping_well_id": w, "value": sc["alpha_m_per_m3_per_week"][j][i], "unit": sc["unit"]}
            for j, r in enumerate(sc["receptor_ids"])
            for i, w in enumerate(sc["well_ids"])
        ]
        out = {k: v for k, v in sc.items() if k not in {"alpha_m_per_m3_per_week"}}
        out["coefficients"] = coeffs
        out["software"] = {"kuan_engine": ENGINE_VERSION}
        out["checks"] = {"non_negative": all(c["value"] >= 0 for c in coeffs), "superposition": "not checked (T0)"}
        return out

    # ------------------------------------------------------------------ planning scenarios
    def _ps(self, s: Session, ps_id: str) -> PlanningScenario:
        ps = s.get(PlanningScenario, ps_id)
        if ps is None:
            raise Problem("not-found", f"Planning scenario {ps_id} not found")
        return ps

    @staticmethod
    def _ps_out(ps: PlanningScenario) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            _relabel(
                {
                    "planning_scenario_id": ps.id,
                    "cluster_id": ps.cluster_id,
                    "name": ps.name,
                    "status": ps.status,
                    "overrides": ps.overrides,
                    "validation": ps.validation,
                    "input_snapshot_hash": ps.input_snapshot_hash,
                    "created_at": iso_utc(ps.created_at),
                    "updated_at": iso_utc(ps.updated_at),
                    "bundle": ps.bundle,
                }
            ),
        )

    def list_planning(self, cluster_id: str) -> list[dict[str, Any]]:
        with self.db.session() as s:
            self._cluster(s, cluster_id)
            rows = s.scalars(
                select(PlanningScenario)
                .where(PlanningScenario.cluster_id == cluster_id)
                .order_by(PlanningScenario.created_at)
            ).all()
            return [{k: v for k, v in self._ps_out(p).items() if k != "bundle"} for p in rows]

    def create_planning(self, cluster_id: str, name: str, overrides: dict[str, Any]) -> dict[str, Any]:
        with self.db.session() as s:
            c = self._cluster(s, cluster_id)
            bundle = apply_overrides(c.base_bundle, overrides)
            ps = PlanningScenario(
                id=new_id("psc"),
                cluster_id=cluster_id,
                name=name,
                status="draft",
                overrides=overrides,
                bundle=bundle,
                validation=None,
                input_snapshot_hash=None,
            )
            s.add(ps)
            s.flush()
            return self._ps_out(ps)

    def update_planning(self, ps_id: str, name: str | None, overrides: dict[str, Any] | None) -> dict[str, Any]:
        with self.db.session() as s:
            ps = self._ps(s, ps_id)
            if ps.status != "draft":
                raise Problem("conflict", "A validated planning scenario is frozen; create a new draft to change it")
            c = self._cluster(s, ps.cluster_id)
            if overrides is not None:
                ps.overrides = overrides
                ps.bundle = apply_overrides(c.base_bundle, overrides)
            if name:
                ps.name = name
            ps.updated_at = utcnow()
            return self._ps_out(ps)

    def get_planning(self, ps_id: str) -> dict[str, Any]:
        with self.db.session() as s:
            return self._ps_out(self._ps(s, ps_id))

    def validate_planning(self, ps_id: str) -> dict[str, Any]:
        with self.db.session() as s:
            ps = self._ps(s, ps_id)
            report = validate_bundle(ps.bundle)
            ps.validation = report.as_dict()
            if report.valid:
                ps.status = "validated"
                ps.input_snapshot_hash = sha256_hex(ps.bundle)
            ps.updated_at = utcnow()
            self._audit(s, "planning_validated", ps.id, f"valid={report.valid} blockers={len(report.blockers)}")
            return self._ps_out(ps)

    # ------------------------------------------------------------------ runs
    def _solve_and_serialize(
        self,
        run_id: str,
        ps: PlanningScenario,
        formulation: Formulation,
        options: PlanOptions,
        scenario_set_id: str | None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        problem, sets = bundle_to_problem(ps.bundle)
        opt_set = self._optimization_set(sets, scenario_set_id)
        try:
            result = solve_plan(problem, formulation, opt_set, options)
        except PolyhedralSetError as exc:
            raise _poly_problem(exc) from exc
        except ValueError as exc:  # e.g. pumping costs for unknown wells
            raise Problem("validation-error", str(exc)) from exc
        if result.poly is not None and result.poly.uncertainty is not None:
            options = replace(options, polyhedral=result.poly.uncertainty)  # record the resolved sets for reruns
        evaluations: list[PlanEvaluation] = []
        if result.has_plan and result.q is not None:
            src = set(result.source_scenario_ids)
            evaluations = [evaluate_plan(problem, result.q, sset, src) for sset in sets.values()]
        main_eval = next((e for e in evaluations if e.scenario_set_id == opt_set.set_id), None)
        payload = self._result_json(
            run_id, ps, problem, sets, opt_set, formulation, options, result, evaluations, main_eval
        )
        manifest = {
            "run_id": run_id,
            "created_at": payload["created_at"],
            "cluster_id": ps.cluster_id,
            "planning_scenario_id": ps.id,
            "input_snapshot_hash": ps.input_snapshot_hash,
            "formulation": formulation,
            "options": options_json(options),
            "response_scenario_set_ids": list(sets),
            "optimization_scenario_set_id": opt_set.set_id,
            "uncertainty_set": {
                "type": {
                    "det": "nominal",
                    "scn": "finite_scenarios",
                    "box": "box_from_scenarios",
                    "bud": "budgeted_from_scenarios",
                    "poly": "polyhedral",
                    "fair": "finite_scenarios",
                }[formulation],
                "source_scenario_ids": result.source_scenario_ids,
                "enforced_row_sets": result.enforced_scenario_ids,
            },
            "model_version": MODEL_VERSION,
            "engine_version": ENGINE_VERSION,
            "software": software_versions(),
            "random_seed": None,
            "data_class": payload["data_class"],
            "output_hash": sha256_hex(_f({"schedule": payload["schedule"], "status": payload["solver_status"]})),
            "limitations": payload["limitations"],
        }
        return payload, manifest

    @staticmethod
    def _optimization_set(sets: dict[str, ScenarioSet], scenario_set_id: str | None) -> ScenarioSet:
        if scenario_set_id:
            if scenario_set_id not in sets:
                raise Problem("validation-error", f"Unknown scenario set {scenario_set_id}")
            return sets[scenario_set_id]
        for sset in sets.values():
            if sset.role == "optimization":
                return sset
        raise Problem("not-assessable", "No optimization scenario set in the planning scenario")

    def _result_json(
        self,
        run_id: str,
        ps: PlanningScenario,
        problem: PlanningProblem,
        sets: dict[str, ScenarioSet],
        opt_set: ScenarioSet,
        formulation: Formulation,
        options: PlanOptions,
        result: PlanResult,
        evaluations: list[PlanEvaluation],
        main_eval: PlanEvaluation | None,
    ) -> dict[str, Any]:
        software_test = any(normalize_data_class(s.data_class) == "software_test" for s in opt_set.scenarios)
        out: dict[str, Any] = {
            "run_id": run_id,
            "cluster_id": ps.cluster_id,
            "planning_scenario_id": ps.id,
            "planning_scenario_name": ps.name,
            "formulation": formulation,
            "formulation_label": FORMULATION_LABELS[formulation],
            "solver_status": result.solver_status,
            "solver_message": result.message,
            "created_at": datetime.now(UTC).isoformat(),
            "input_snapshot_hash": ps.input_snapshot_hash,
            "is_software_test": software_test,
            "data_class": "software_test" if software_test else "derived",
            "options": options_json(options),
            "scenario_set_id": opt_set.set_id,
            "scenario_set_name": opt_set.name,
            "boundary_statement": PHASE1_BOUNDARY,
            "limitations": sorted({lim for sc in opt_set.scenarios for lim in sc.limitations}),
            "unchecked_receptor_ids": result.unchecked_receptor_ids,
            "solve_time_s": result.solve_time_s,
            "explanations": explain(problem, result, opt_set, main_eval),
            "diagnostic": None,
            "schedule": [],
            "metrics": None,
            "evaluations": [],
            "receptors": [],
            "shadow_prices": None,
            "binding_rows": [],
            "fairness": None,
            "manifest_url": f"/api/v1/optimization-runs/{run_id}/manifest",
            "polyhedral": None,
        }
        if result.poly is not None and result.poly.uncertainty is not None:
            out["polyhedral"] = {
                "name": result.poly.uncertainty.name,
                "source": result.poly.uncertainty.source,
                "n_rows": {s.receptor_id: len(s.g) for s in result.poly.uncertainty.sets},
                "max_sum_alpha_m_per_m3_per_week": result.poly.max_sum_alpha,
                "worst_case_drawdown_m": result.poly.worst_case_drawdown_m,
                "method": "LP strong duality; the worst case is re-checked from the primal side at the returned plan",
                "vertex_check": vertex_check(problem, result.poly.uncertainty, result.q)
                if result.has_plan and result.q is not None
                else None,
            }
        if result.diagnostic is not None:
            out["diagnostic"] = {
                "label": result.diagnostic.label,
                "message": result.diagnostic.message,
                "relaxations": _f(result.diagnostic.relaxations),
                "exportable": False,
            }
        if not result.has_plan or result.q is None or main_eval is None:
            return out
        q, ub, cap, d, eta = result.q, problem.upper_bound, problem.capacity, problem.demand, problem.eta
        limits = limiting_factors(problem, result)
        for i, w in enumerate(problem.wells):
            limited = limits[i]
            out["schedule"].append(
                {
                    "well_id": w.well_id,
                    "name": w.name,
                    "owner_alias": w.owner_alias,
                    "pumping_m3_per_week": float(q[i]),
                    "upper_bound_m3_per_week": float(ub[i]),
                    "capacity_m3_per_week": float(cap[i]),
                    "demand_m3_per_week": float(d[i]),
                    "delivery_factor": float(eta[i]),
                    "usable_supply_m3_per_week": float(min(eta[i] * q[i], d[i])),
                    "unmet_m3_per_week": main_eval.unmet_m3[w.well_id],
                    "normalized_shortage": main_eval.normalized_shortage[w.well_id],
                    "limited_by": limited,
                    "pumping_hours_equivalent_h_per_week": float(q[i] / w.pump_rate_m3_per_h)
                    if w.pump_rate_m3_per_h
                    else None,
                }
            )
        por = None
        if formulation != "det" and opt_set.nominal_scenario_id:
            det = solve_plan(problem, "det", opt_set)
            if det.has_plan and det.q is not None:
                por = price_of_robustness_pct(problem, det.q, q)
        out["metrics"] = {
            "fulfilment_pct": main_eval.fulfilment_pct,
            "total_pumping_m3_per_week": main_eval.total_pumping_m3,
            "usable_supply_m3_per_week": main_eval.usable_supply_m3,
            "total_demand_m3_per_week": main_eval.total_demand_m3,
            "total_unmet_m3_per_week": main_eval.total_unmet_m3,
            "max_normalized_shortage": main_eval.max_normalized_shortage,
            "shortage_spread": main_eval.shortage_spread,
            "objective_m3_equivalent": result.objective_m3,
            "price_of_robustness_pct": por,
            "price_of_robustness_reference": "P-DET on identical inputs" if por is not None else None,
        }
        for ev in evaluations:
            sset = sets[ev.scenario_set_id]
            out["evaluations"].append(
                {
                    "scenario_set_id": ev.scenario_set_id,
                    "name": sset.name,
                    "role": sset.role,
                    "evaluation_label": ev.evaluation_label,
                    "n_scenarios": ev.n_scenarios,
                    "violations": ev.violations,
                    "worst_drawdown_m": ev.worst_drawdown_m,
                    "worst_margin_m": ev.worst_margin_m,
                    "nominal_drawdown_m": ev.nominal_drawdown_m,
                    "outcomes": [
                        {
                            "scenario_id": o.scenario_id,
                            "label": o.label,
                            "drawdown_m": o.drawdown_m,
                            "margin_m": o.margin_m,
                            "violated_receptor_ids": list(o.violated_receptor_ids),
                        }
                        for o in ev.outcomes
                    ],
                }
            )
        for rec in problem.receptors:
            if not rec.checkable:
                out["receptors"].append({"receptor_id": rec.receptor_id, "name": rec.name, "status": "unchecked"})
                continue
            wm = main_eval.worst_margin_m[rec.receptor_id]
            status = "violated" if wm < -LIMIT_TOLERANCE_M else ("binding" if wm <= LIMIT_TOLERANCE_M else "within")
            out["receptors"].append(
                {
                    "receptor_id": rec.receptor_id,
                    "name": rec.name,
                    "kind": rec.kind,
                    "baseline_drawdown_m": rec.baseline_drawdown_m,
                    "protected_limit_m": rec.protected_limit_m,
                    "nominal_drawdown_m": (main_eval.nominal_drawdown_m or {}).get(rec.receptor_id),
                    "worst_drawdown_m": main_eval.worst_drawdown_m[rec.receptor_id],
                    "worst_margin_m": wm,
                    "status": status,
                    "threshold_source": rec.threshold_source,
                }
            )
        fd: dict[str, float | None] = {}
        if formulation != "fair":
            for rec in problem.checkable_receptors:
                fd[rec.receptor_id] = finite_difference_shadow_price(
                    problem, formulation, opt_set, rec.receptor_id, options=options
                )
        out["shadow_prices"] = {
            "unit": "m3_usable_per_m_of_limit",
            "finite_difference_0_01m": fd or None,
            "lp_duals": result.shadow_prices_m3_per_m,
            "note": "Finite differences (+0.01 m) give the realised gain. LP duals can differ at degenerate vertices.",
        }
        out["binding_rows"] = binding_summary(result)
        if formulation == "fair":
            out["fairness"] = {"tau_star": result.tau_star, "rule": "min–max normalized shortage, then lexicographic"}
        return _fd(out)

    def create_run(self, body: dict[str, Any], idempotency_key: str | None) -> tuple[dict[str, Any], bool]:
        with self.db.session() as s:
            if idempotency_key:
                existing = s.scalars(
                    select(OptimizationRun).where(OptimizationRun.idempotency_key == idempotency_key)
                ).first()
                if existing is not None:
                    return existing.result, False
            ps = self._ps(s, body["planning_scenario_id"])
            if ps.status != "validated" or not ps.input_snapshot_hash:
                report = validate_bundle(ps.bundle).as_dict()
                raise Problem(
                    "not-assessable",
                    "Validate the planning scenario before running (blockers must be fixed)",
                    validation=report,
                )
            opts = dict(body.get("options") or {})
            if opts.get("polyhedral_sets") and body["formulation"] != "poly":
                raise Problem(
                    "validation-error",
                    "polyhedral_sets are only used by the polyhedral formulation (formulation = poly)",
                    errors=[
                        {
                            "rule_id": "V-POLY-01",
                            "severity": "blocker",
                            "entity": "optimization_run",
                            "entity_id": None,
                            "field": "options.polyhedral_sets",
                            "message": f"Formulation {body['formulation']} ignores polyhedral sets",
                            "fix": "Use formulation poly or remove polyhedral_sets",
                        }
                    ],
                )
            if opts.get("polyhedral_sets"):
                opts["polyhedral"] = {
                    "name": "request polyhedra",
                    "source": "explicit",
                    "sets": opts["polyhedral_sets"],
                }
            options = options_from(opts)
            run_id = new_id("run")
            payload, manifest = self._solve_and_serialize(
                run_id, ps, body["formulation"], options, body.get("scenario_set_id")
            )
            s.add(
                OptimizationRun(
                    id=run_id,
                    cluster_id=ps.cluster_id,
                    planning_scenario_id=ps.id,
                    formulation=body["formulation"],
                    solver_status=payload["solver_status"],
                    input_snapshot_hash=ps.input_snapshot_hash,
                    idempotency_key=idempotency_key,
                    request=_f(body),
                    result=payload,
                    manifest=_f(manifest),
                )
            )
            self._audit(s, "optimization_run", run_id, f"{body['formulation']} → {payload['solver_status']}")
            return payload, True

    def _run(self, s: Session, run_id: str) -> OptimizationRun:
        r = s.get(OptimizationRun, run_id)
        if r is None:
            raise Problem("not-found", f"Run {run_id} not found")
        return r

    def get_run(self, run_id: str) -> dict[str, Any]:
        with self.db.session() as s:
            return cast(dict[str, Any], _relabel(self._run(s, run_id).result))

    # ------------------------------------------------------------------ Phase 2: boreholes
    @staticmethod
    def _geo(bh: Borehole, intervals: list[BoreholeInterval]) -> GeoBorehole:
        return GeoBorehole(
            borehole_id=bh.id,
            name=bh.name,
            x=bh.x,
            y=bh.y,
            crs=bh.crs,
            ground_elevation_m=bh.ground_elevation_m,
            vertical_datum=bh.vertical_datum,
            total_depth_m=bh.total_depth_m,
            intervals=tuple(
                GeoInterval(
                    from_depth_m=iv.from_depth_m,
                    to_depth_m=iv.to_depth_m,
                    lithology_code=iv.lithology_code,
                    source_type=cast(Any, normalize_source_type(iv.source_type)),
                    confidence=iv.confidence,
                    weathering_class=iv.weathering_class,
                    fracture_observed=iv.fracture_observed,
                    water_strike_depth_m=iv.water_strike_depth_m,
                    interpreter_id=iv.interpreter_id,
                )
                for iv in sorted(intervals, key=lambda r: r.seq)
            ),
        )

    @staticmethod
    def _bh_out(bh: Borehole, intervals: list[BoreholeInterval]) -> dict[str, Any]:
        return cast(dict[str, Any], _relabel(KuanService._bh_record(bh, intervals)))

    @staticmethod
    def _bh_record(bh: Borehole, intervals: list[BoreholeInterval]) -> dict[str, Any]:
        return _fd(
            {
                "borehole_id": bh.id,
                "cluster_id": bh.cluster_id,
                "name": bh.name,
                "x": bh.x,
                "y": bh.y,
                "crs": bh.crs,
                "ground_elevation_m": bh.ground_elevation_m,
                "vertical_datum": bh.vertical_datum,
                "total_depth_m": bh.total_depth_m,
                "data_class": normalize_data_class(bh.data_class),
                "depth_reference": "m below ground level, borehole assumed vertical",
                "provenance": {
                    "source_types": {
                        k: sum(1 for iv in intervals if normalize_source_type(iv.source_type) == k)
                        for k in ("observed", "interpreted", "hypothetical", "software_test")
                    },
                    "reprojected": False,
                },
                "warnings": bh.warnings,
                "intervals": [
                    {
                        "seq": iv.seq,
                        "from_depth_m": iv.from_depth_m,
                        "to_depth_m": iv.to_depth_m,
                        "lithology_code": iv.lithology_code,
                        "lithology_name": LITHOLOGY_CODES.get(iv.lithology_code),
                        "weathering_class": iv.weathering_class,
                        "weathering_name": WEATHERING_CLASSES.get(iv.weathering_class or ""),
                        "fracture_observed": iv.fracture_observed,
                        "water_strike_depth_m": iv.water_strike_depth_m,
                        "source_type": normalize_source_type(iv.source_type),
                        "data_class": SOURCE_DATA_CLASS.get(
                            normalize_source_type(iv.source_type), normalize_source_type(iv.source_type)
                        ),
                        "confidence": iv.confidence,
                        "confidence_basis": CONFIDENCE_BASIS.get(normalize_source_type(iv.source_type)),
                        "interpreter_id": iv.interpreter_id,
                    }
                    for iv in sorted(intervals, key=lambda r: r.seq)
                ],
                "created_at": iso_utc(bh.created_at) if bh.created_at else None,
            }
        )

    def _cluster_boreholes(self, s: Session, cluster_id: str) -> list[tuple[Borehole, list[BoreholeInterval]]]:
        rows = s.scalars(select(Borehole).where(Borehole.cluster_id == cluster_id).order_by(Borehole.created_at)).all()
        out = []
        for bh in rows:
            ivs = list(s.scalars(select(BoreholeInterval).where(BoreholeInterval.borehole_id == bh.id)).all())
            out.append((bh, ivs))
        return out

    def _store_borehole(
        self, s: Session, cluster_id: str, geo: GeoBorehole, data_class: str, warnings: list[dict[str, Any]]
    ) -> tuple[Borehole, list[BoreholeInterval]]:
        bh = Borehole(
            id=geo.borehole_id,
            cluster_id=cluster_id,
            name=geo.name,
            x=geo.x,
            y=geo.y,
            crs=geo.crs,
            ground_elevation_m=geo.ground_elevation_m,
            vertical_datum=geo.vertical_datum,
            total_depth_m=geo.total_depth_m,
            data_class=data_class,
            warnings=warnings,
        )
        s.add(bh)
        s.flush()
        ivs = []
        for k, iv in enumerate(geo.intervals):
            row = BoreholeInterval(
                id=new_id("bhi"),
                borehole_id=geo.borehole_id,
                seq=k,
                from_depth_m=iv.from_depth_m,
                to_depth_m=iv.to_depth_m,
                lithology_code=iv.lithology_code,
                weathering_class=iv.weathering_class,
                fracture_observed=iv.fracture_observed,
                water_strike_depth_m=iv.water_strike_depth_m,
                source_type=iv.source_type,
                confidence=iv.confidence,
                interpreter_id=iv.interpreter_id,
            )
            s.add(row)
            ivs.append(row)
        s.flush()
        return bh, ivs

    def create_borehole(self, cluster_id: str, body: dict[str, Any]) -> dict[str, Any]:
        """Validate against the cluster CRS and datum and the existing boreholes; store nothing if any blocker is found.
        The response carries the sample-density gate after the new record."""
        with self.db.session() as s:
            cluster = self._cluster(s, cluster_id)
            bid = new_id("bh")
            geo = GeoBorehole(
                borehole_id=bid,
                name=body["name"],
                x=float(body["x"]),
                y=float(body["y"]),
                crs=body.get("crs") or "",
                ground_elevation_m=body.get("ground_elevation_m"),
                vertical_datum=body.get("vertical_datum"),
                total_depth_m=body.get("total_depth_m"),
                intervals=tuple(
                    GeoInterval(**{**iv, "source_type": normalize_source_type(str(iv.get("source_type")))})
                    for iv in body.get("intervals") or []
                ),
            )
            existing = [self._geo(b, ivs) for b, ivs in self._cluster_boreholes(s, cluster_id)]
            issues = [
                i
                for i in validate_cluster_boreholes([*existing, geo], cluster.crs, cluster.vertical_datum)
                if i.entity_id in (bid, None)
            ]
            blockers = [i.as_dict() for i in issues if i.severity == "blocker"]
            warnings = [i.as_dict() for i in issues if i.severity != "blocker"]
            if blockers:
                raise Problem(
                    "validation-error",
                    "The borehole failed validation; nothing was stored",
                    errors=blockers,
                    warnings=warnings,
                )
            classes = {SOURCE_DATA_CLASS[iv.source_type] for iv in geo.intervals}
            bh, ivs = self._store_borehole(
                s, cluster_id, geo, classes.pop() if len(classes) == 1 else "mixed", warnings
            )
            self._audit(s, "borehole_created", bid, f"{len(ivs)} intervals, {bh.data_class}")
            out = self._bh_out(bh, ivs)
            out["interpolation_gate"] = self._readiness(s, cluster)
            return out

    def list_boreholes(self, cluster_id: str) -> dict[str, Any]:
        with self.db.session() as s:
            cluster = self._cluster(s, cluster_id)
            return {
                "items": [self._bh_out(b, ivs) for b, ivs in self._cluster_boreholes(s, cluster_id)],
                "interpolation_gate": self._readiness(s, cluster),
            }

    def get_borehole(self, borehole_id: str) -> dict[str, Any]:
        with self.db.session() as s:
            bh = s.get(Borehole, borehole_id)
            if bh is None:
                raise Problem("not-found", f"Borehole {borehole_id} not found")
            ivs = list(s.scalars(select(BoreholeInterval).where(BoreholeInterval.borehole_id == bh.id)).all())
            return self._bh_out(bh, ivs)

    def _readiness(self, s: Session, cluster: Cluster) -> dict[str, Any]:
        """Sample-density gate over the cluster's borehole locations. The mapped area is the convex hull of the
        cluster's wells and receptors; without them coverage cannot be checked, which blocks interpolation."""
        pts = [(b.x, b.y) for b, _ in self._cluster_boreholes(s, cluster.id)]
        b = cluster.base_bundle
        domain = [(w["x_m"], w["y_m"]) for w in b["wells"]] + [(r["x_m"], r["y_m"]) for r in b["receptors"]]
        gate = interpolation_gate(
            np.array(pts, dtype=float).reshape(-1, 2), np.array(domain, dtype=float) if len(domain) >= 3 else None
        )
        out = gate.as_dict()
        extra: list[dict[str, Any]] = []
        if len(domain) < 3:
            extra.append(
                {
                    "rule_id": "V-SD-03",
                    "severity": "blocker",
                    "entity": "interpolation",
                    "entity_id": cluster.id,
                    "field": "domain",
                    "message": "No mapping domain (wells and receptors) yet: coverage cannot be checked",
                    "fix": "Add the cluster's wells and receptors before interpolating",
                }
            )
        if cluster.crs == "EPSG:4326":
            extra.append(
                {
                    "rule_id": "V-SD-04",
                    "severity": "blocker",
                    "entity": "interpolation",
                    "entity_id": cluster.id,
                    "field": "crs",
                    "message": "Geographic CRS: distances in degrees are not valid variogram lags",
                    "fix": "Use a projected CRS (for example EPSG:32643)",
                }
            )
        if extra:
            out["issues"] = [*out["issues"], *extra]
            out["allowed"] = False
            out["status"] = "blocked"
            out["recommendation"] = RECOMMENDATION
            out["diagnostic_label"] = "Diagnostic — interpolation blocked"
        out["cluster_id"] = cluster.id
        out["crs"] = cluster.crs
        out["sample_source_types"] = sorted(
            {normalize_source_type(iv.source_type) for _, ivs in self._cluster_boreholes(s, cluster.id) for iv in ivs}
        )
        return cast(dict[str, Any], _f(out))

    def interpolation_readiness(self, cluster_id: str) -> dict[str, Any]:
        with self.db.session() as s:
            return self._readiness(s, self._cluster(s, cluster_id))

    # ------------------------------------------------------------------ Phase 3: value of information
    def run_voi(self, run_id: str, body: dict[str, Any]) -> dict[str, Any]:
        """Preposterior EVSI of candidate measurements for the run's planning scenario (decision rule: P-SCN over the
        credible subset). Deterministic for a given seed; nothing is stored except an audit event."""
        with self.db.session() as s:
            run = self._run(s, run_id)
            ps = self._ps(s, run.planning_scenario_id)
            cluster_id = run.cluster_id
            input_hash = ps.input_snapshot_hash
            bundle = ps.bundle
            set_id = run.manifest.get("optimization_scenario_set_id")
            base_formulation = run.formulation
        problem, sets = bundle_to_problem(bundle)
        opt_set = self._optimization_set(sets, set_id)
        include_generated = body.get("include_generated")
        if body.get("candidates") is None:
            documented = {DEMO_CLUSTER_ID: demo_voi_candidates, HYBRID_CLUSTER_ID: dvg.voi_candidates}
            base = documented[cluster_id]() if cluster_id in documented else []
            base = [c for c in base if c.well_id in problem.well_ids and c.receptor_id in problem.receptor_ids]
            include_generated = True if include_generated is None else include_generated
        else:
            base = [_voi_candidate(c) for c in body["candidates"]]
            include_generated = bool(include_generated)
        generated: list[Candidate] = []
        if include_generated:
            prior = solve_plan(problem, "scn", opt_set)
            if prior.has_plan and prior.q is not None:
                generated = generate_candidates(problem, opt_set, prior.q)
        candidates = merge_candidates(base, generated)
        if not candidates:
            raise Problem("validation-error", "No candidate measurements: give candidates or allow generated ones")
        weights = body.get("prior_weights")
        settings = VoiSettings(
            rho_m3eq_per_m=float(body.get("rho_m3eq_per_m", 10_000.0)),
            lr_keep=float(body.get("lr_keep", 0.05)),
            n_noise=int(body.get("n_noise", 200)),
            seed=int(body.get("seed", 20261129)),
            decision_horizon_weeks=float(body.get("decision_horizon_weeks", 1.0)),
            prior_weights=tuple((str(k), float(v)) for k, v in weights.items()) if weights else (),
            prior_rationale=body.get("prior_rationale"),
            value_per_m3eq=body.get("value_per_m3eq"),
            value_unit=body.get("value_unit"),
        )
        try:
            result = analyse(problem, opt_set, candidates, settings)
        except VoiInputError as exc:
            raise Problem(
                "validation-error",
                "The value-of-information request was rejected",
                errors=[i.as_dict() for i in exc.issues],
            ) from exc
        out = result.as_dict()
        request_record = {
            "input_snapshot_hash": input_hash,
            "scenario_set_id": opt_set.set_id,
            "settings": settings.as_dict(),
            "candidates": [c.as_dict() for c in candidates],
        }
        out.update(
            {
                "run_id": run_id,
                "cluster_id": cluster_id,
                "planning_scenario_id": ps.id,
                "input_snapshot_hash": input_hash,
                "base_run_formulation": base_formulation,
                "base_run_note": None
                if base_formulation == "scn"
                else (
                    f"EVSI is computed for KUAN's operational rule (P-SCN over the credible subset), not for this "
                    f"run's formulation ({FORMULATION_LABELS[cast(Formulation, base_formulation)]})"
                ),
                "analysis_hash": sha256_hex(request_record),
                "computed_at": datetime.now(UTC).isoformat(),
                "engine_version": ENGINE_VERSION,
                "is_software_test": out["data_class"] == "software_test",
            }
        )
        with self.db.session() as s:
            top = (out.get("recommendation") or {}).get("action_id")
            self._audit(s, "voi_computed", run_id, f"{len(candidates)} candidates; top {top}; {result.status}")
        return cast(dict[str, Any], _f(out))

    def list_runs(self, cluster_id: str) -> list[dict[str, Any]]:
        with self.db.session() as s:
            rows = s.scalars(
                select(OptimizationRun)
                .where(OptimizationRun.cluster_id == cluster_id)
                .order_by(OptimizationRun.created_at.desc())
                .limit(100)
            ).all()
            return [
                {
                    "run_id": r.id,
                    "formulation": r.formulation,
                    "solver_status": r.solver_status,
                    "planning_scenario_id": r.planning_scenario_id,
                    "created_at": iso_utc(r.created_at),
                    "fulfilment_pct": (r.result.get("metrics") or {}).get("fulfilment_pct"),
                    "input_snapshot_hash": r.input_snapshot_hash,
                }
                for r in rows
            ]

    def get_manifest(self, run_id: str) -> dict[str, Any]:
        with self.db.session() as s:
            return cast(dict[str, Any], _relabel(self._run(s, run_id).manifest))

    def rerun(self, run_id: str) -> dict[str, Any]:
        """Re-run from the stored manifest and frozen bundle; report the reproducibility delta (FR-P1-050)."""
        with self.db.session() as s:
            run = self._run(s, run_id)
            ps = self._ps(s, run.planning_scenario_id)
            if sha256_hex(ps.bundle) != run.input_snapshot_hash:
                raise Problem("conflict", "The planning bundle no longer matches the run's input hash")
            options = options_from(run.manifest["options"])
            payload, manifest = self._solve_and_serialize(
                "rerun",
                ps,
                cast(Formulation, run.formulation),
                options,
                run.manifest["optimization_scenario_set_id"],
            )
            a = np.array([w["pumping_m3_per_week"] for w in run.result["schedule"]] or [0.0])
            b = np.array([w["pumping_m3_per_week"] for w in payload["schedule"]] or [0.0])
            delta = float(np.max(np.abs(a - b))) if a.shape == b.shape else None
            return {
                "run_id": run_id,
                "input_snapshot_hash": run.input_snapshot_hash,
                "original_output_hash": run.manifest["output_hash"],
                "rerun_output_hash": manifest["output_hash"],
                "max_abs_pumping_delta_m3_per_week": delta,
                "reproduced": delta is not None and delta <= 1e-6 and payload["solver_status"] == run.solver_status,
            }

    def sweep(self, run_id: str, kind: str, values: list[Any], receptor_id: str | None) -> dict[str, Any]:
        with self.db.session() as s:
            run = self._run(s, run_id)
            ps = self._ps(s, run.planning_scenario_id)
            problem, sets = bundle_to_problem(ps.bundle)
            opt_set = sets[run.manifest["optimization_scenario_set_id"]]
            formulation = cast(Formulation, run.formulation)
            points = []
            if kind == "fairness_frontier":
                tau = solve_plan(problem, "fair", opt_set).tau_star
                for v in values:
                    cap = round(tau, 4) if v == "tau_star" and tau is not None else float(v)
                    res = solve_plan(problem, "scn", opt_set, PlanOptions(fairness_cap=cap))
                    points.append(self._point(problem, opt_set, res, cap))
            elif kind == "kappa":
                for v, res in zip(
                    values, kappa_sweep(problem, formulation, opt_set, [float(x) for x in values]), strict=True
                ):
                    points.append(self._point(problem, opt_set, res, float(v)))
            elif kind == "limit":
                if receptor_id is None:
                    raise Problem("validation-error", "receptor_id is required for a limit sweep")
                for v in values:
                    res = solve_plan(
                        problem, formulation, opt_set, PlanOptions(limit_offsets_m=((receptor_id, float(v)),))
                    )
                    points.append(self._point(problem, opt_set, res, float(v)))
            else:
                raise Problem("validation-error", f"Unknown sweep kind '{kind}'")
            return _fd(
                {
                    "run_id": run_id,
                    "kind": kind,
                    "receptor_id": receptor_id,
                    "base_formulation": formulation,
                    "points": points,
                    "data_class": run.result.get("data_class"),
                    "note": "In-sample evaluation on the optimization scenario set.",
                }
            )

    @staticmethod
    def _point(problem: PlanningProblem, opt_set: ScenarioSet, res: PlanResult, value: float) -> dict[str, Any]:
        if not res.has_plan or res.q is None:
            return {"value": value, "solver_status": res.solver_status}
        ev = evaluate_plan(problem, res.q, opt_set, set(res.source_scenario_ids))
        return {
            "value": value,
            "solver_status": res.solver_status,
            "fulfilment_pct": ev.fulfilment_pct,
            "total_unmet_m3_per_week": ev.total_unmet_m3,
            "max_normalized_shortage": ev.max_normalized_shortage,
            "violations": ev.violations,
            "n_scenarios": ev.n_scenarios,
            "pumping_m3_per_week": [float(x) for x in res.q],
        }

    def compare(self, run_ids: list[str]) -> dict[str, Any]:
        if len(run_ids) < 2:
            raise Problem("validation-error", "Provide at least two run_ids")
        with self.db.session() as s:
            runs = [self._run(s, r) for r in run_ids]
            hashes = {r.input_snapshot_hash for r in runs}
            if len(hashes) != 1:
                raise Problem(
                    "comparison-input-mismatch",
                    "Runs were built from different inputs",
                    input_snapshot_hashes={r.id: r.input_snapshot_hash for r in runs},
                )
            items = []
            for r in runs:
                res = r.result
                items.append(
                    {
                        "run_id": r.id,
                        "formulation": r.formulation,
                        "formulation_label": res["formulation_label"],
                        "solver_status": r.solver_status,
                        "metrics": res.get("metrics"),
                        "evaluations": [{k: v for k, v in e.items() if k != "outcomes"} for e in res["evaluations"]],
                        "schedule": res["schedule"],
                        "receptors": res["receptors"],
                    }
                )
            out = {
                "input_snapshot_hash": hashes.pop(),
                "runs": items,
                "data_class": runs[0].result.get("data_class"),
                "fair_comparison": "identical wells, demand, capacities, receptors and scenario sets",
            }
            return cast(dict[str, Any], _relabel(out))

    # ------------------------------------------------------------------ fields and scenes
    def _store_field(
        self, s: Session, cluster_id: str, cache_key: str, factory: Callable[[], FieldBundle]
    ) -> dict[str, Any]:
        existing = s.scalars(select(FieldArtifact).where(FieldArtifact.cache_key == cache_key)).first()
        if existing is not None:
            return existing.manifest
        fb = factory()  # computed only on a cache miss
        manifest = _fd(fb.manifest)
        fid = manifest["field_id"]
        manifest["binary_url"] = f"/api/v1/fields/{fid}/data"
        data = fb.binary()
        s.add(
            FieldArtifact(
                id=fid,
                cluster_id=cluster_id,
                kind=manifest["kind"],
                cache_key=cache_key,
                manifest=manifest,
                data=data,
                sha256=hashlib.sha256(data).hexdigest(),
            )
        )
        s.flush()
        return manifest

    def field(
        self,
        kind: str,
        run_id: str | None,
        compare_run_id: str | None,
        scenario_id: str | None,
        cluster_id: str | None = None,
    ) -> dict[str, Any]:
        with self.db.session() as s:
            if kind == "conceptual_layers":
                if cluster_id is None:
                    raise Problem("validation-error", "cluster_id is required for conceptual layers")
                c = self._cluster(s, cluster_id)
                frame = self._frame(c)
                grid = frame.grid()
                return self._store_field(
                    s,
                    c.id,
                    sha256_hex(["layers", c.id, str(grid), frame.as_dict(), ENGINE_VERSION]),
                    lambda: terrain_and_layers(c.crs, grid, frame),
                )
            if run_id is None:
                raise Problem("validation-error", "run_id is required")
            run = self._run(s, run_id)
            if not run.result.get("schedule"):
                raise Problem("conflict", f"Run {run_id} has no plan ({run.solver_status}); no field can be generated")
            ps = self._ps(s, run.planning_scenario_id)
            c = self._cluster(s, run.cluster_id)
            problem, sets = bundle_to_problem(ps.bundle)
            opt_set = sets[run.manifest["optimization_scenario_set_id"]]
            q = np.array([w["pumping_m3_per_week"] for w in run.result["schedule"]])
            frame = self._frame(c)
            grid = frame.grid()
            wt = mean_water_table(grid, frame)
            all_sc = {sc.scenario_id: (sc, sset) for sset in sets.values() for sc in sset.scenarios}
            sid = scenario_id or opt_set.nominal_scenario_id or opt_set.scenarios[0].scenario_id
            if sid not in all_sc:
                raise Problem("validation-error", f"Unknown scenario {sid}")
            sc, sset = all_sc[sid]
            if kind == "drawdown_surface":
                key = sha256_hex(["dd", run_id, sid, str(grid), ENGINE_VERSION])
                return self._store_field(
                    s, c.id, key, lambda: drawdown_surface(problem, sc, sset, q, run_id, wt, c.crs, grid)
                )
            if kind == "drawdown_envelope":
                key = sha256_hex(["env", run_id, opt_set.set_id, str(grid), ENGINE_VERSION])
                return self._store_field(
                    s, c.id, key, lambda: drawdown_envelope(problem, opt_set, q, run_id, wt, c.crs, grid)
                )
            if kind == "difference_surface":
                if compare_run_id is None:
                    raise Problem("validation-error", "compare_run_id is required for a difference surface")
                other = self._run(s, compare_run_id)
                if other.input_snapshot_hash != run.input_snapshot_hash:
                    raise Problem("comparison-input-mismatch", "Runs were built from different inputs")
                if not other.result.get("schedule"):
                    raise Problem("conflict", f"Run {compare_run_id} has no plan")
                qb = np.array([w["pumping_m3_per_week"] for w in other.result["schedule"]])
                key = sha256_hex(["diff", run_id, compare_run_id, sid, str(grid), ENGINE_VERSION])
                return self._store_field(
                    s,
                    c.id,
                    key,
                    lambda: difference_surface(problem, sc, sset, q, qb, run_id, compare_run_id, wt, c.crs, grid),
                )
            raise Problem("validation-error", f"Unknown field kind '{kind}'")

    def field_manifest(self, field_id: str) -> dict[str, Any]:
        with self.db.session() as s:
            f = s.get(FieldArtifact, field_id)
            if f is None:
                raise Problem("not-found", f"Field {field_id} not found")
            return cast(dict[str, Any], _relabel(f.manifest))

    def field_data(self, field_id: str) -> tuple[bytes, str]:
        with self.db.session() as s:
            f = s.get(FieldArtifact, field_id)
            if f is None:
                raise Problem("not-found", f"Field {field_id} not found")
            return f.data, f.sha256

    def scene(
        self, cluster_id: str, run_id: str, compare_run_id: str | None, scenario_id: str | None
    ) -> dict[str, Any]:
        cluster = self.get_cluster(cluster_id)
        run = self.get_run(run_id)
        if run["cluster_id"] != cluster_id:
            raise Problem("validation-error", "Run does not belong to this cluster")
        layers_field = self.field("conceptual_layers", None, None, None, cluster_id)
        bench = bool(cluster["is_software_test"])
        frame = DisplayFrame.from_dict(cluster["display_frame"])
        grid = frame.grid()
        bh = cluster.get("boreholes") or {}
        layers: list[dict[str, Any]] = [
            {
                "id": "terrain",
                "kind": "field",
                "field_id": layers_field["field_id"],
                "array": "ground_masl",
                "data_class": "software_test" if bench else "conceptual",
                "source_artifact": layers_field["field_id"],
                "phase": 1,
                "visible": True,
                "caption": "Software-test terrain (not a real site)"
                if bench
                else "Conceptual terrain passed through the hypothetical receptor ground levels (not a surveyed surface)",
            },
            {
                "id": "conceptual-layers",
                "kind": "field",
                "field_id": layers_field["field_id"],
                "data_class": "conceptual",
                "source_artifact": layers_field["field_id"],
                "phase": 1,
                "visible": True,
                "caption": layers_field["provenance"]["limitations"][0],
            },
            {
                "id": "wells",
                "kind": "features",
                "data_class": cluster["data_class"],
                "source_artifact": cluster_id,
                "phase": 1,
                "visible": True,
                "features": cluster["wells"],
            },
            {
                "id": "boreholes",
                "kind": "features",
                "data_class": bh.get("data_class") or cluster["data_class"],
                "source_artifact": cluster_id,
                "phase": 1,
                "visible": True,
                "features": bh.get("boreholes", []),
                "caption": "; ".join(bh.get("limitations") or []) or None,
            },
            {
                "id": "receptors",
                "kind": "features",
                "data_class": cluster["data_class"],
                "source_artifact": run_id,
                "phase": 1,
                "visible": True,
                "features": [
                    {**r, **next((x for x in run["receptors"] if x["receptor_id"] == r["receptor_id"]), {})}
                    for r in cluster["receptors"]
                ],
            },
        ]
        consistency: dict[str, Any] = {}
        resolved_scenario_id: str | None = None
        if run.get("schedule"):
            dd = self.field("drawdown_surface", run_id, None, scenario_id)
            resolved_scenario_id = dd["provenance"]["scenario_id"]
            env = self.field("drawdown_envelope", run_id, None, None)
            for lid, f in (("drawdown-surface", dd), ("drawdown-envelope", env)):
                ok = bool(f["consistency"]["float64"]["passed"])
                consistency[lid] = f["consistency"]
                layers.append(
                    {
                        "id": lid,
                        "kind": "field",
                        "field_id": f["field_id"],
                        "data_class": f["data_class"],
                        "source_artifact": f["field_id"],
                        "phase": 1,
                        "visible": lid == "drawdown-surface",
                        "blocked": not ok,
                        "caption": "Depth-averaged analytical (Theis T0) drawdown — "
                        + ("software-test benchmark" if bench else "derived from cited regional priors"),
                        "legend": f["legend"],
                        "provenance": f["provenance"],
                    }
                )
            if compare_run_id:
                diff = self.field("difference_surface", run_id, compare_run_id, scenario_id)
                consistency["difference"] = diff["consistency"]
                layers.append(
                    {
                        "id": "difference",
                        "kind": "field",
                        "field_id": diff["field_id"],
                        "data_class": diff["data_class"],
                        "source_artifact": diff["field_id"],
                        "phase": 1,
                        "visible": False,
                        "blocked": not diff["consistency"]["float64"]["passed"],
                        "caption": "Plan A − plan B drawdown difference",
                        "legend": diff["legend"],
                        "provenance": diff["provenance"],
                    }
                )
        return _fd(
            {
                "scene_key": f"{run_id}{'..' + compare_run_id if compare_run_id else ''}@{scenario_id or 'nominal'}",
                "cluster_id": cluster_id,
                "is_software_test": bench,
                "cluster_kind": cluster["cluster_kind"],
                "crs": cluster["crs"],
                "vertical_exaggeration_default": 5,
                "grid": {
                    "origin": [grid.origin_x_m, grid.origin_y_m],
                    "spacing_m": grid.spacing_m,
                    "dimensions": [grid.nx, grid.ny],
                },
                "run": {
                    "run_id": run_id,
                    "formulation": run["formulation"],
                    "formulation_label": run["formulation_label"],
                    "solver_status": run["solver_status"],
                },
                "compare_run_id": compare_run_id,
                "scenario_id": scenario_id,
                "resolved_scenario_id": resolved_scenario_id,
                "layers": layers,
                "consistency": consistency,
                "labels": [
                    "SOFTWARE-TEST BENCHMARK" if bench else "CITED PRIORS · HYPOTHETICAL LAYOUT",
                    "depth-averaged",
                    "Phase 1 analytical response",
                ],
            }
        )

    def audit_events(self, limit: int = 50) -> list[dict[str, Any]]:
        with self.db.session() as s:
            rows = s.scalars(select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit)).all()
            return [
                {
                    "event_type": a.event_type,
                    "subject_id": a.subject_id,
                    "detail": a.detail,
                    "created_at": iso_utc(a.created_at),
                }
                for a in rows
            ]
