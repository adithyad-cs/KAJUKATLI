"""Export an offline snapshot of real engine runs for the demo fallback (docs/RENDER_DEPLOYMENT_RUNBOOK.md §11).

Runs the KUAN API in-process against a temporary SQLite database, seeds both demo clusters, computes the plans, and
stores the API responses (JSON) and field binaries under apps/web/public/snapshot/ (tracked, so every build and every
static deployment ships them). The web app uses them read-only when no live API is configured or reachable (auto
mode), or always when built with `npm run build:snapshot` (banner: "Offline snapshot — computed … UTC").

Usage:  uv run python scripts/export_snapshot.py
"""

from __future__ import annotations

import hashlib
import itertools
import json
import shutil
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from fastapi.testclient import TestClient

from kuan_api.main import create_app
from kuan_api.settings import Settings
from kuan_engine import ENGINE_VERSION

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "apps" / "web"
SNAP = WEB / "public" / "snapshot"
FORMULATIONS = ["det", "scn", "box", "bud", "poly", "fair"]
# (cluster, planning scenario): the Davanagere hybrid cluster (default in the web app) and the CALC-01 benchmark
CLUSTERS = [("davanagere-hybrid-01", "psc_davanagere_week"), ("clu_calc01_benchmark", "psc_demo_week")]
FIELD_IDS: set[str] = set()


def export_cluster(
    c: TestClient, get: Any, save: Any, index: dict[str, Any], cluster_id: str, planning_id: str
) -> None:
    """Every run, comparison, sweep, VoI analysis, borehole listing and 3D scene the workspace requests for a cluster.
    Runs are keyed per planning scenario ("<planning id>|<formulation>")."""
    get(f"/api/v1/clusters/{cluster_id}")
    get(f"/api/v1/clusters/{cluster_id}/planning-scenarios")
    get(f"/api/v1/planning-scenarios/{planning_id}")
    runs: dict[str, str] = {}
    for f in FORMULATIONS:
        r = c.post("/api/v1/optimization-runs", json={"planning_scenario_id": planning_id, "formulation": f})
        r.raise_for_status()
        body = r.json()
        runs[f] = body["run_id"]
        index["runs"][f"{planning_id}|{f}"] = save(body)
        get(f"/api/v1/optimization-runs/{body['run_id']}")
    get(f"/api/v1/clusters/{cluster_id}/optimization-runs")
    for n in range(2, len(FORMULATIONS) + 1):
        for combo in itertools.combinations(FORMULATIONS, n):
            get(f"/api/v1/comparisons?run_ids={','.join(runs[x] for x in combo)}")
    for kind, values in (
        ("fairness_frontier", [1.0, 0.9, 0.8, 0.7, "tau_star"]),
        ("kappa", [0, 0.25, 0.5, 0.75, 1, 1.25]),
    ):
        r = c.post(f"/api/v1/optimization-runs/{runs['scn']}/sweeps", json={"kind": kind, "values": values})
        r.raise_for_status()
        index["sweeps"][f"{runs['scn']}|{kind}"] = save(r.json())
    # Phase 3 "what to measure next": the default VoI analysis of the scenario-robust run (seeded, exact)
    r = c.post(f"/api/v1/optimization-runs/{runs['scn']}/voi", json={})
    r.raise_for_status()
    index["voi"][runs["scn"]] = save(r.json())
    # Phase 2 evidence: the cluster's logs and the sample-density gate
    get(f"/api/v1/clusters/{cluster_id}/boreholes")
    get(f"/api/v1/clusters/{cluster_id}/interpolation-readiness")
    scn_run = c.get(f"/api/v1/optimization-runs/{runs['scn']}").json()
    scenario_ids = [None] + [o["scenario_id"] for e in scn_run["evaluations"] for o in e["outcomes"]]
    pairs = [("scn", "det"), ("det", None), ("scn", None), ("det", "scn")]
    for a, b in pairs:
        for sid in scenario_ids:
            q = []
            if b:
                q.append(f"compare_run_id={runs[b]}")
            if sid:
                q.append(f"scenario_id={sid}")
            scene = get(f"/api/v1/clusters/{cluster_id}/scenes/{runs[a]}" + (f"?{'&'.join(q)}" if q else ""))
            FIELD_IDS.update(lyr["field_id"] for lyr in scene["layers"] if lyr.get("field_id"))


def key_for(method: str, path: str) -> str:
    parts = urlsplit(path)
    params = sorted(parse_qsl(parts.query), key=lambda kv: kv[0])
    q = ("?" + "&".join(f"{k}={v}" for k, v in params)) if params else ""
    return f"{method.upper()} {parts.path}{q}"


def main() -> int:
    if SNAP.exists():
        shutil.rmtree(SNAP)
    (SNAP / "r").mkdir(parents=True)
    (SNAP / "f").mkdir(parents=True)
    index: dict[str, dict[str, str] | dict[str, object]] = {
        "entries": {},
        "runs": {},
        "sweeps": {},
        "voi": {},
        "binary": {},
    }
    entries, binary = index["entries"], index["binary"]
    assert isinstance(entries, dict) and isinstance(binary, dict)

    def save(obj: object) -> str:
        raw = json.dumps(obj, separators=(",", ":")).encode()
        name = f"r/{hashlib.sha256(raw).hexdigest()[:20]}.json"
        (SNAP / name).write_bytes(raw)
        return name

    with tempfile.TemporaryDirectory() as tmp:
        app = create_app(
            Settings(
                database_url=f"sqlite:///{tmp}/snapshot.sqlite3", demo_run_rate_per_minute=10_000, log_level="warning"
            )
        )
        with TestClient(app) as c:

            def get(path: str) -> dict:  # type: ignore[type-arg]
                r = c.get(path)
                r.raise_for_status()
                body = r.json()
                entries[key_for("GET", path)] = save(body)
                return body  # type: ignore[no-any-return]

            for seed in ("demo", "davanagere-hybrid"):
                r = c.post(f"/api/v1/clusters/{seed}")
                r.raise_for_status()
                entries[key_for("POST", f"/api/v1/clusters/{seed}")] = save(r.json())
            get("/api/v1/clusters")
            for cluster_id, planning_id in CLUSTERS:
                export_cluster(c, get, save, index, cluster_id, planning_id)
            for fid in sorted(FIELD_IDS):
                get(f"/api/v1/fields/{fid}")
                data = c.get(f"/api/v1/fields/{fid}/data").content
                (SNAP / "f" / f"{fid}.bin").write_bytes(data)
                binary[f"/api/v1/fields/{fid}/data"] = f"f/{fid}.bin"

    index["meta"] = {
        "computed_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "engine_version": ENGINE_VERSION,
        "note": "Offline snapshot of real KUAN engine runs on the Davanagere hybrid cluster (cited regional priors, hypothetical layout) and the CALC-01 software-test benchmark. Read-only.",
        "default_cluster_id": CLUSTERS[0][0],
    }
    (SNAP / "index.json").write_text(json.dumps(index, indent=1))
    size = sum(p.stat().st_size for p in SNAP.rglob("*") if p.is_file())
    print(
        f"snapshot written to {SNAP.relative_to(ROOT)}: {len(entries)} responses, {len(binary)} fields, {size / 1e6:.1f} MB"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
