"""KUAN API v1 — M1 subset (docs/API_SPECIFICATION.md). Run locally with:

    uv run uvicorn kuan_api.main:app --app-dir services/api --port 8000

Authentication is not implemented in M1: all routes operate on software-test and hypothetical demo data in public-demo mode
(see docs/PROJECT_STATUS_AND_ACCEPTANCE_GATES.md §2).
"""

from __future__ import annotations

import json
import logging
import sys
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any, Literal

from alembic import command
from alembic.config import Config
from fastapi import Body, FastAPI, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from kuan_engine import ENGINE_VERSION, MODEL_VERSION

from .db import Database
from .exports import field_to_vti, run_report_html
from .ids import new_id
from .problems import Problem, problem_doc, problem_handler, request_validation_handler
from .service import KuanService, software_versions
from .settings import Settings, get_settings

API_DIR = Path(__file__).resolve().parent.parent
log = logging.getLogger("kuan.api")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        base = {"level": record.levelname.lower(), "logger": record.name, "message": record.getMessage()}
        base.update(getattr(record, "fields", {}))
        return json.dumps(base)


def _configure_logging(level: str) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger("kuan")
    root.handlers = [handler]
    root.setLevel(level.upper())
    root.propagate = False


def run_migrations(url: str) -> None:
    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_DIR / "kuan_api" / "migrations"))
    cfg.attributes["database_url"] = url
    command.upgrade(cfg, "head")


# ------------------------------------------------------------------------------------------------ request models


class PolyhedralSetIn(BaseModel):
    """P-POLY: U_j = {α ≥ 0 : D α ≤ g} for one receptor; one column of D per well id."""

    receptor_id: str = Field(..., max_length=40)
    well_ids: list[str] = Field(..., min_length=1, max_length=200)
    d: list[list[float]] = Field(..., min_length=1, max_length=5000, description="D (rows × wells), dimensionless")
    g: list[float] = Field(..., min_length=1, max_length=5000, description="g in m per (m³/week)")
    unit: str = Field("m_per_m3_per_week", max_length=40)
    label: str = Field("", max_length=200)
    row_labels: list[str] = Field(default_factory=list, max_length=5000)


class PlanOptionsIn(BaseModel):
    gamma: float = Field(2.0, ge=0, le=50, description="P-BUD budget Γ per receptor")
    fairness_cap: float | None = Field(None, ge=0, le=1, description="F4 cap on normalized shortage τ_cap")
    kappa: float = Field(1.0, ge=0, le=3, description="Bound-width multiplier around the nominal scenario")
    limit_offsets_m: dict[str, float] = Field(default_factory=dict, description="What-if Δ to protected limits (m)")
    polyhedral_sets: list[PolyhedralSetIn] | None = Field(
        None,
        max_length=200,
        description="P-POLY polyhedra, one per checkable receptor; omitted = ensemble box + pairwise caps",
    )
    pumping_cost_weight: float = Field(
        0.0, ge=0, le=1000, description="λ of the optional cost tie-breaker λ Σ c_i q_i (0 = off)"
    )
    pumping_cost: dict[str, float] = Field(
        default_factory=dict, description="c_i per well id (relative cost per m³; default 1)"
    )


class RunIn(BaseModel):
    planning_scenario_id: str
    formulation: Literal["det", "scn", "box", "bud", "poly", "fair"]
    scenario_set_id: str | None = None
    options: PlanOptionsIn = Field(default_factory=PlanOptionsIn)


class PlanningIn(BaseModel):
    name: str = Field("Planning scenario", min_length=1, max_length=200)
    overrides: dict[str, dict[str, float | None]] = Field(default_factory=dict)


class PlanningPatch(BaseModel):
    name: str | None = Field(None, max_length=200)
    overrides: dict[str, dict[str, float | None]] | None = None


class SweepIn(BaseModel):
    kind: Literal["fairness_frontier", "kappa", "limit"]
    values: list[float | Literal["tau_star"]] = Field(..., min_length=1, max_length=40)
    receptor_id: str | None = None


class BoreholeIntervalIn(BaseModel):
    from_depth_m: float = Field(..., description="m below ground level")
    to_depth_m: float = Field(..., description="m below ground level")
    lithology_code: str = Field(..., max_length=16)
    weathering_class: str | None = Field(None, max_length=4)
    fracture_observed: bool | None = None
    water_strike_depth_m: float | None = None
    source_type: str = Field(..., max_length=16, description="observed | interpreted | hypothetical | software_test")
    confidence: float = Field(..., description="0–1")
    interpreter_id: str | None = Field(
        None, max_length=64, description="pseudonymous; required for interpreted intervals"
    )


class BoreholeIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    x: float = Field(..., description="original coordinate in `crs` (never reprojected)")
    y: float
    crs: str | None = Field(
        None, max_length=64, description="EPSG:<code>; KUAN-LOCAL-SYNTH only for software-test records"
    )
    ground_elevation_m: float | None = None
    vertical_datum: str | None = Field(None, max_length=32)
    total_depth_m: float | None = None
    intervals: list[BoreholeIntervalIn] = Field(default_factory=list, max_length=500)


class ClusterIn(BaseModel):
    """A user cluster frame. The CRS and vertical datum are stored as given; nothing is reprojected."""

    name: str = Field(..., min_length=1, max_length=200)
    crs: str | None = Field(
        None, max_length=64, description="EPSG:<code> (supported: EPSG:4326, EPSG:32643, EPSG:32644); required"
    )
    vertical_datum: str | None = Field(
        None, max_length=32, description="EGM2008 | EGM96 | MSL_SOI | WGS84_ELLIPSOID; required"
    )


class VoiCandidateIn(BaseModel):
    action_id: str = Field(..., pattern=r"^[A-Za-z0-9_.-]{1,40}$")
    kind: str = Field(..., max_length=32, description="pumping_test | observation_period")
    label: str = Field("", max_length=200)
    well_id: str | None = Field(None, max_length=40, description="pumping_test: pumped well")
    receptor_id: str = Field(..., max_length=40, description="observed receptor")
    rate_m3_per_day: float = Field(100.0, gt=0, le=10_000)
    duration_days: float = Field(1.0, gt=0, le=60)
    pumping_m3_per_week: dict[str, float] | None = Field(
        None, description="observation_period: monitored pumping (omitted = the current robust plan)"
    )
    sigma_m: float = Field(0.02, gt=0, le=10, description="observation error (m)")
    cost: float | None = Field(None, ge=0, description="user-entered cost (KUAN does not invent prices)")
    cost_unit: str | None = Field(None, max_length=20)
    feasible: bool = True
    infeasible_reason: str | None = Field(None, max_length=300)
    addresses: str = Field("", max_length=300)


class VoiIn(BaseModel):
    candidates: list[VoiCandidateIn] | None = Field(
        None, max_length=12, description="omitted = documented demo candidates (if any) + generated candidates"
    )
    include_generated: bool | None = Field(None, description="add binding-constraint candidates (default: if omitted)")
    rho_m3eq_per_m: float = Field(10_000.0, ge=0, le=1e7, description="stakeholder penalty per metre of exceedance")
    lr_keep: float = Field(0.05, gt=0, le=1, description="likelihood-ratio bound κ of the credible subset")
    n_noise: int = Field(200, ge=10, le=1000, description="noise draws per true scenario")
    seed: int = Field(20261129, ge=0, le=2**32 - 1)
    decision_horizon_weeks: float = Field(1.0, gt=0, le=52)
    prior_weights: dict[str, float] | None = Field(None, description="explicit prior weights per scenario id")
    prior_rationale: str | None = Field(None, max_length=500)
    value_per_m3eq: float | None = Field(None, ge=0, description="agreed conversion of 1 m³-eq into the cost unit")
    value_unit: str | None = Field(None, max_length=20)


class FieldIn(BaseModel):
    kind: Literal["drawdown_surface", "drawdown_envelope", "difference_surface", "conceptual_layers"]
    run_id: str | None = None
    compare_run_id: str | None = None
    scenario_id: str | None = None
    cluster_id: str | None = None


# ------------------------------------------------------------------------------------------------ application


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    _configure_logging(settings.log_level)
    log.info(
        "cors",
        extra={"fields": {"allowed_origins": settings.cors_origins, "ignored_entries": settings.cors_ignored_entries}},
    )
    db = Database(settings.resolved_database_url)
    service = KuanService(db)
    buckets: dict[str, deque[float]] = defaultdict(deque)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> Any:
        run_migrations(settings.resolved_database_url)
        log.info("startup", extra={"fields": {"env": settings.kuan_env, "db": db.engine.dialect.name}})
        yield

    app = FastAPI(
        title="KUAN API",
        version="0.1.0",
        lifespan=lifespan,
        description="M1 subset. Demo data is software-test (CALC-01) or cited priors on a hypothetical layout (Davanagere hybrid); nothing is a field record. The software proposes; people decide.",
    )
    app.state.service = service
    app.add_exception_handler(Problem, problem_handler)
    app.add_exception_handler(RequestValidationError, request_validation_handler)
    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type", "Idempotency-Key", "X-Request-ID"],
        expose_headers=["ETag"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next: Any) -> Response:
        request.state.request_id = request.headers.get("X-Request-ID") or new_id("req")
        started = time.perf_counter()
        path = request.url.path
        if request.method == "POST" and (
            path == "/api/v1/optimization-runs"
            or (path.startswith("/api/v1/optimization-runs/") and path.endswith("/voi"))
        ):
            ip = request.client.host if request.client else "unknown"
            window = buckets[ip]
            now = time.monotonic()
            while window and now - window[0] > 60:
                window.popleft()
            if len(window) >= settings.demo_run_rate_per_minute:
                return await problem_handler(request, Problem("rate-limited"))
            window.append(now)
        response: Response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        log.info(
            "request",
            extra={
                "fields": {
                    "request_id": request.state.request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": round(1000 * (time.perf_counter() - started), 2),
                }
            },
        )
        return response

    p = "/api/v1"

    # ---------------------------------------------------------------- platform
    @app.get(f"{p}/health/live", tags=["platform"])
    def live() -> dict[str, str]:
        return {"status": "live"}

    @app.get(f"{p}/health/ready", tags=["platform"])
    def ready() -> dict[str, str]:
        try:
            db.ping()
        except Exception as exc:  # database unreachable
            raise Problem("dependency-unavailable") from exc
        return {"status": "ready", "database": db.engine.dialect.name}

    @app.get(f"{p}/meta/version", tags=["platform"])
    def version() -> dict[str, Any]:
        return {
            "app": "kuan-api",
            "app_version": "0.1.0",
            "engine_version": ENGINE_VERSION,
            "model_version": MODEL_VERSION,
            "software": software_versions(),
            "modflow6": None,
            "schema_revision": "0004_provenance_vocabulary",
            "environment": settings.kuan_env,
            "database": db.engine.dialect.name,
            "job_executor": settings.job_executor,
            "auth": "not implemented in M1 (public demo data only)",
        }

    @app.get(f"{p}/problems/{{code}}", tags=["platform"])
    def problems(code: str) -> dict[str, Any]:
        return problem_doc(code)

    # ---------------------------------------------------------------- clusters
    @app.post(f"{p}/clusters/demo", tags=["clusters"], status_code=200)
    def seed_demo(response: Response) -> dict[str, Any]:
        out = service.seed_demo()
        response.status_code = 201 if out["created"] else 200
        return out

    @app.post(f"{p}/clusters/davanagere-hybrid", tags=["clusters"], status_code=200)
    def seed_davanagere(response: Response) -> dict[str, Any]:
        """Davanagere hybrid scenario cluster: cited CGWB/NAQUIM regional priors applied to a hypothetical 500 m
        layout (idempotent: 201 when created, 200 when it already exists)."""
        out = service.seed_davanagere()
        response.status_code = 201 if out["created"] else 200
        return out

    @app.post(f"{p}/clusters", tags=["clusters"], status_code=201)
    def cluster_create(body: ClusterIn) -> dict[str, Any]:
        return service.create_cluster(body.model_dump())

    @app.get(f"{p}/clusters", tags=["clusters"])
    def clusters() -> dict[str, Any]:
        return {"items": service.list_clusters(), "next_cursor": None}

    @app.get(f"{p}/clusters/{{cluster_id}}", tags=["clusters"])
    def cluster(cluster_id: str) -> dict[str, Any]:
        return service.get_cluster(cluster_id)

    @app.get(f"{p}/clusters/{{cluster_id}}/wells", tags=["clusters"])
    def wells(cluster_id: str) -> dict[str, Any]:
        return {"items": service.get_cluster(cluster_id)["wells"], "next_cursor": None}

    @app.get(f"{p}/clusters/{{cluster_id}}/receptors", tags=["clusters"])
    def receptors(cluster_id: str) -> dict[str, Any]:
        return {"items": service.get_cluster(cluster_id)["receptors"], "next_cursor": None}

    @app.get(f"{p}/clusters/{{cluster_id}}/response-scenario-sets", tags=["response"])
    def response_sets(cluster_id: str) -> dict[str, Any]:
        return {"items": service.get_cluster(cluster_id)["scenario_sets"], "next_cursor": None}

    @app.get(f"{p}/response-scenario-sets/{{set_id}}", tags=["response"])
    def response_set(set_id: str) -> dict[str, Any]:
        return service.get_response_set(set_id)

    # ---------------------------------------------------------------- planning scenarios
    @app.get(f"{p}/clusters/{{cluster_id}}/planning-scenarios", tags=["planning"])
    def planning_list(cluster_id: str) -> dict[str, Any]:
        return {"items": service.list_planning(cluster_id), "next_cursor": None}

    @app.post(f"{p}/clusters/{{cluster_id}}/planning-scenarios", tags=["planning"], status_code=201)
    def planning_create(cluster_id: str, body: PlanningIn) -> dict[str, Any]:
        return service.create_planning(cluster_id, body.name, body.overrides)

    @app.get(f"{p}/planning-scenarios/{{ps_id}}", tags=["planning"])
    def planning_get(ps_id: str) -> dict[str, Any]:
        return service.get_planning(ps_id)

    @app.patch(f"{p}/planning-scenarios/{{ps_id}}", tags=["planning"])
    def planning_patch(ps_id: str, body: PlanningPatch) -> dict[str, Any]:
        return service.update_planning(ps_id, body.name, body.overrides)

    @app.post(f"{p}/planning-scenarios/{{ps_id}}/validate", tags=["planning"])
    def planning_validate(ps_id: str) -> dict[str, Any]:
        return service.validate_planning(ps_id)

    # ---------------------------------------------------------------- optimization
    @app.post(f"{p}/optimization-runs", tags=["optimization"], status_code=201)
    def run_create(
        body: RunIn, response: Response, idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None
    ) -> dict[str, Any]:
        payload = body.model_dump()
        payload["options"] = body.options.model_dump()
        result, created = service.create_run(payload, idempotency_key)
        response.status_code = 201 if created else 200
        return result

    @app.get(f"{p}/clusters/{{cluster_id}}/optimization-runs", tags=["optimization"])
    def run_list(cluster_id: str) -> dict[str, Any]:
        return {"items": service.list_runs(cluster_id), "next_cursor": None}

    @app.get(f"{p}/optimization-runs/{{run_id}}", tags=["optimization"])
    def run_get(run_id: str) -> dict[str, Any]:
        return service.get_run(run_id)

    @app.get(f"{p}/optimization-runs/{{run_id}}/manifest", tags=["optimization"])
    def run_manifest(run_id: str) -> dict[str, Any]:
        return service.get_manifest(run_id)

    @app.post(f"{p}/optimization-runs/{{run_id}}/rerun", tags=["optimization"])
    def run_rerun(run_id: str) -> dict[str, Any]:
        return service.rerun(run_id)

    @app.post(f"{p}/optimization-runs/{{run_id}}/voi", tags=["voi"])
    def run_voi(run_id: str, body: VoiIn | None = None) -> dict[str, Any]:
        payload = (body or VoiIn()).model_dump()
        if body is not None and body.candidates is not None:
            payload["candidates"] = [c.model_dump() for c in body.candidates]
        return service.run_voi(run_id, payload)

    @app.post(f"{p}/optimization-runs/{{run_id}}/sweeps", tags=["optimization"])
    def run_sweep(run_id: str, body: SweepIn) -> dict[str, Any]:
        return service.sweep(run_id, body.kind, list(body.values), body.receptor_id)

    @app.get(f"{p}/optimization-runs/{{run_id}}/report", tags=["reports"], response_class=HTMLResponse)
    def run_report(run_id: str, format: Literal["html", "json"] = "html") -> Response:
        run = service.get_run(run_id)
        manifest = service.get_manifest(run_id)
        if format == "json":
            return JSONResponse(
                {"run": run, "manifest": manifest},
                headers={"Content-Disposition": f'attachment; filename="{run_id}.json"'},
            )
        return HTMLResponse(run_report_html(run, manifest))

    @app.get(f"{p}/comparisons", tags=["optimization"])
    def comparisons(run_ids: Annotated[str, Query(description="Comma-separated run IDs")]) -> dict[str, Any]:
        return service.compare([r for r in run_ids.split(",") if r])

    # ---------------------------------------------------------------- fields and scenes
    @app.get(f"{p}/clusters/{{cluster_id}}/scenes/{{run_id}}", tags=["3d"])
    def scene(
        cluster_id: str, run_id: str, compare_run_id: str | None = None, scenario_id: str | None = None
    ) -> dict[str, Any]:
        return service.scene(cluster_id, run_id, compare_run_id, scenario_id)

    @app.post(f"{p}/fields", tags=["3d"], status_code=201)
    def field_create(body: Annotated[FieldIn, Body()]) -> dict[str, Any]:
        return service.field(body.kind, body.run_id, body.compare_run_id, body.scenario_id, body.cluster_id)

    @app.get(f"{p}/fields/{{field_id}}", tags=["3d"])
    def field_get(field_id: str) -> Response:
        return JSONResponse(service.field_manifest(field_id), media_type="application/vnd.kuan.kfb+json")

    @app.get(f"{p}/fields/{{field_id}}/data", tags=["3d"])
    def field_data(field_id: str, request: Request) -> Response:
        data, etag = service.field_data(field_id)
        if request.headers.get("If-None-Match") == f'"{etag}"':
            return Response(status_code=304, headers={"ETag": f'"{etag}"'})
        return Response(
            data,
            media_type="application/octet-stream",
            headers={"ETag": f'"{etag}"', "Cache-Control": "private, max-age=3600"},
        )

    @app.get(f"{p}/fields/{{field_id}}/export", tags=["3d"])
    def field_export(field_id: str, format: Literal["vti"] = "vti") -> Response:
        manifest = service.field_manifest(field_id)
        data, _ = service.field_data(field_id)
        return Response(
            field_to_vti(manifest, data),
            media_type="application/xml",
            headers={"Content-Disposition": f'attachment; filename="{field_id}.vti"'},
        )

    # ---------------------------------------------------------------- Phase 2: boreholes and interpolation readiness
    @app.post(f"{p}/clusters/{{cluster_id}}/boreholes", tags=["geology"], status_code=201)
    def borehole_create(cluster_id: str, body: BoreholeIn) -> dict[str, Any]:
        return service.create_borehole(cluster_id, body.model_dump())

    @app.get(f"{p}/clusters/{{cluster_id}}/boreholes", tags=["geology"])
    def borehole_list(cluster_id: str) -> dict[str, Any]:
        return {**service.list_boreholes(cluster_id), "next_cursor": None}

    @app.get(f"{p}/boreholes/{{borehole_id}}", tags=["geology"])
    def borehole_get(borehole_id: str) -> dict[str, Any]:
        return service.get_borehole(borehole_id)

    @app.get(f"{p}/clusters/{{cluster_id}}/interpolation-readiness", tags=["geology"])
    def interpolation_readiness(cluster_id: str) -> dict[str, Any]:
        return service.interpolation_readiness(cluster_id)

    @app.get(f"{p}/audit-events", tags=["platform"])
    def audit(limit: int = Query(50, ge=1, le=200)) -> dict[str, Any]:
        return {"items": service.audit_events(limit), "next_cursor": None}

    return app


app = create_app()
