"""Smoke suite S1–S10 (docs/RENDER_DEPLOYMENT_RUNBOOK.md §5) against a running KUAN stack.

Usage:  uv run python scripts/smoke.py [--api http://127.0.0.1:8000] [--web http://127.0.0.1:5173]

Writes to the target: S5 seeds the CALC-01 benchmark and the Davanagere hybrid cluster (idempotent) and S6 creates one scenario-robust run.
Checks that do not apply to the M1 local configuration are reported as SKIP or PARTIAL with the reason; they are
never counted as passed. Exit code 1 if any check fails.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

# Documented golden value [CALC-01] (docs/MATHEMATICAL_OPTIMIZATION_MODEL.md §13). The API must compute it.
GOLDEN_SCN_FULFILMENT_PCT = 73.59
DEMO_CLUSTER = "clu_calc01_benchmark"
HYBRID_CLUSTER = "davanagere-hybrid-01"
DEMO_PLANNING_SCENARIO = "psc_demo_week"
TOLERANCE_M = 1e-6


def call(method: str, url: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, str], bytes]:
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()


def get_json(url: str) -> Any:
    status, _, raw = call("GET", url)
    if status != 200:
        raise RuntimeError(f"GET {url} -> {status}")
    return json.loads(raw)


def main() -> int:
    ap = argparse.ArgumentParser(description="KUAN smoke suite S1–S10")
    ap.add_argument("--api", default="http://127.0.0.1:8000", help="API origin")
    ap.add_argument("--web", default="http://127.0.0.1:5173", help="web origin")
    args = ap.parse_args()
    api = args.api.rstrip("/") + "/api/v1"
    web = args.web.rstrip("/")
    results: list[tuple[str, str, str]] = []
    state: dict[str, Any] = {}

    def run(sid: str, fn: Callable[[], tuple[str, str]]) -> None:
        try:
            outcome, detail = fn()
        except Exception as exc:  # a check that cannot run is a failure, not a pass
            outcome, detail = "FAIL", f"{type(exc).__name__}: {exc}"
        results.append((sid, outcome, detail))

    def s1() -> tuple[str, str]:
        status, _, _ = call("GET", f"{api}/health/live")
        return ("PASS" if status == 200 else "FAIL"), f"HTTP {status}"

    def s2() -> tuple[str, str]:
        status, _, raw = call("GET", f"{api}/health/ready")
        return ("PASS" if status == 200 else "FAIL"), f"HTTP {status} {raw.decode()[:80]}"

    def s3() -> tuple[str, str]:
        v = get_json(f"{api}/meta/version")
        ok = bool(v.get("engine_version")) and bool(v.get("software", {}).get("solver"))
        commit = v.get("commit") or "n/a (nothing committed or deployed)"
        modflow = v.get("modflow6") or "n/a (Phase 2+)"
        return ("PASS" if ok else "FAIL"), (
            f"engine {v.get('engine_version')}, solver {v.get('software', {}).get('solver')}, "
            f"commit {commit}, MODFLOW {modflow}"
        )

    def s4() -> tuple[str, str]:
        status, _, raw = call("GET", f"{web}/")
        ok = status == 200 and b'id="root"' in raw
        return ("PARTIAL" if ok else "FAIL"), (
            f"HTTP {status}; landing HTML served. Rendering and ENTER KUAN are checked by Playwright J1, not here"
        )

    def s5() -> tuple[str, str]:
        status, _, _ = call("POST", f"{api}/clusters/demo")
        h_status, _, _ = call("POST", f"{api}/clusters/davanagere-hybrid")
        h = get_json(f"{api}/clusters/{HYBRID_CLUSTER}")
        c = get_json(f"{api}/clusters/{DEMO_CLUSTER}")
        wells = get_json(f"{api}/clusters/{DEMO_CLUSTER}/wells")
        receptors = get_json(f"{api}/clusters/{DEMO_CLUSTER}/receptors")
        n_w = len(wells.get("items", wells)) if isinstance(wells, dict) else len(wells)
        n_r = len(receptors.get("items", receptors)) if isinstance(receptors, dict) else len(receptors)
        ok = (
            status in (200, 201)
            and h_status in (200, 201)
            and c.get("is_software_test") is True
            and h.get("cluster_kind") == "cited_prior_hybrid"
            and n_w > 0
            and n_r > 0
        )
        return ("PASS" if ok else "FAIL"), (
            f"seed HTTP {status}/{h_status}; benchmark is_software_test={c.get('is_software_test')}; "
            f"hybrid kind={h.get('cluster_kind')}; {n_w} wells, {n_r} receptors"
        )

    def s6() -> tuple[str, str]:
        body = {"planning_scenario_id": DEMO_PLANNING_SCENARIO, "formulation": "scn"}
        status, _, raw = call("POST", f"{api}/optimization-runs", body)
        r = json.loads(raw)
        state["run_id"] = r.get("run_id")
        f = (r.get("metrics") or {}).get("fulfilment_pct")
        ok = status in (200, 201) and r.get("solver_status") == "optimal" and f is not None
        ok = ok and abs(f - GOLDEN_SCN_FULFILMENT_PCT) < 0.005
        return ("PASS" if ok else "FAIL"), f"HTTP {status}; solver_status={r.get('solver_status')}; fulfilment {f} %"

    def s7() -> tuple[str, str]:
        if not state.get("run_id"):
            return "FAIL", "no run from S6"
        scene = get_json(f"{api}/clusters/{DEMO_CLUSTER}/scenes/{state['run_id']}")
        layer = next(lyr for lyr in scene["layers"] if lyr.get("field_id") and "drawdown" in lyr["id"])
        status, headers, raw = call("GET", f"{api}/fields/{layer['field_id']}")
        m = json.loads(raw)
        manifest_ok = (
            status == 200
            and headers.get("content-type", "").startswith("application/vnd.kuan.kfb+json")
            and m.get("kfb_version") == "1.0"
            and bool(m.get("data_class"))
            and all({"name", "dtype", "units", "sha256", "byte_offset", "byte_length"} <= set(a) for a in m["arrays"])
        )
        status, headers, data = call("GET", f"{api}/fields/{layer['field_id']}/data")
        etag = headers.get("etag", "").strip('"')
        hash_ok = status == 200 and hashlib.sha256(data).hexdigest() == etag
        arrays_ok = all(
            hashlib.sha256(data[a["byte_offset"] : a["byte_offset"] + a["byte_length"]]).hexdigest() == a["sha256"]
            for a in m["arrays"]
        )
        errs = [v["max_abs_error_m"] for c in scene.get("consistency", {}).values() for v in c.values()]
        cons_ok = bool(errs) and max(errs) <= TOLERANCE_M
        ok = manifest_ok and hash_ok and arrays_ok and cons_ok
        return ("PASS" if ok else "FAIL"), (
            f"layer {layer['id']}: manifest {'ok' if manifest_ok else 'INVALID'}; binary sha256 = ETag: {hash_ok}; "
            f"array hashes: {arrays_ok}; max field–optimizer error {max(errs) if errs else 'n/a'} m"
        )

    def s8() -> tuple[str, str]:
        return "SKIP", "full configuration only; M1 has no background worker (runs execute inline)"

    def s9() -> tuple[str, str]:
        status, _, raw = call("GET", f"{web}/app/aquifer")
        ok = status == 200 and b'id="root"' in raw
        return ("PASS" if ok else "FAIL"), f"HTTP {status}; deep link served by the SPA fallback"

    def s10() -> tuple[str, str]:
        _, api_headers, _ = call("GET", f"{api}/health/live")
        _, web_headers, _ = call("GET", f"{web}/")
        api_ok = api_headers.get("x-content-type-options") == "nosniff"
        csp = "content-security-policy" in web_headers
        if not api_ok:
            return "FAIL", "API responses lack X-Content-Type-Options: nosniff"
        if csp:
            return "PASS", "API nosniff present; web CSP present"
        return (
            "PARTIAL",
            "API nosniff present; web CSP absent (set by Render static-site headers, not configured locally)",
        )

    for sid, fn in [
        ("S1", s1), ("S2", s2), ("S3", s3), ("S4", s4), ("S5", s5),
        ("S6", s6), ("S7", s7), ("S8", s8), ("S9", s9), ("S10", s10),
    ]:  # fmt: skip
        run(sid, fn)

    width = max(len(d) for _, _, d in results)
    print(f"KUAN smoke suite — api {args.api}  web {args.web}")
    for sid, outcome, detail in results:
        print(f"  {sid:<4} {outcome:<8} {detail[:width]}")
    counts = {k: sum(1 for _, o, _ in results if o == k) for k in ("PASS", "PARTIAL", "SKIP", "FAIL")}
    print("  " + ", ".join(f"{v} {k.lower()}" for k, v in counts.items()))
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
