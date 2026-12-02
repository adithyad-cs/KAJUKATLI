"""Exports: HTML run report (printable to PDF from the browser) and VTK XML ImageData (.vti) for fields."""

from __future__ import annotations

import struct
from html import escape
from typing import Any


def _n(v: Any, nd: int = 1) -> str:
    if v is None:
        return "–"
    return f"{float(v):,.{nd}f}"


def run_report_html(run: dict[str, Any], manifest: dict[str, Any]) -> str:
    data_class = run.get("data_class")
    software_test = bool(run.get("is_software_test")) or data_class == "software_test"
    m = run.get("metrics") or {}
    rows = "".join(
        f"<tr><td>{escape(w['name'])}</td><td>{_n(w['pumping_m3_per_week'])}</td><td>{_n(w['demand_m3_per_week'])}</td>"
        f"<td>{_n(w['unmet_m3_per_week'])}</td><td>{_n(w['normalized_shortage'], 3)}</td>"
        f"<td>{escape(w['limited_by'].replace('_', ' '))}</td></tr>"
        for w in run.get("schedule", [])
    )
    recs = "".join(
        f"<tr><td>{escape(r['name'])}</td><td>{escape(r['status'])}</td><td>{_n(r.get('protected_limit_m'), 3)}</td>"
        f"<td>{_n(r.get('nominal_drawdown_m'), 3)}</td><td>{_n(r.get('worst_drawdown_m'), 3)}</td></tr>"
        for r in run.get("receptors", [])
    )
    evals = "".join(
        f"<tr><td>{escape(e['name'])}</td><td>{escape(e['evaluation_label'].replace('_', '-'))}</td>"
        f"<td>{e['violations']} of {e['n_scenarios']}</td></tr>"
        for e in run.get("evaluations", [])
    )
    expl = "".join(f"<li>{escape(e['text'])}</li>" for e in run.get("explanations", []))
    lims = "".join(f"<li>{escape(x)}</li>" for x in run.get("limitations", []))
    banner = (
        '<p class="banner">SOFTWARE-TEST BENCHMARK — software-test values, not field data or advice.</p>'
        if software_test
        else (
            '<p class="banner">DERIVED FROM CITED REGIONAL PRIORS ON A HYPOTHETICAL LAYOUT — not calibrated to any '
            "well; not field data or advice.</p>"
        )
    )
    diag = ""
    if run.get("diagnostic"):
        diag = (
            f"<h2>Diagnostic — not a recommendation</h2><p>{escape(run['diagnostic']['message'])}</p>"
            "<p>No schedule can be exported for an infeasible run.</p>"
        )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>KUAN run report {escape(run["run_id"])}</title>
<style>
body{{font-family:system-ui,sans-serif;color:#12171C;margin:32px;max-width:960px}}h1{{font-weight:500}}
table{{border-collapse:collapse;width:100%;margin:8px 0 20px}}td,th{{border-bottom:1px solid #ccc;padding:4px 8px;text-align:left;
font-variant-numeric:tabular-nums}}.banner{{border:2px solid #8A5A10;color:#8A5A10;padding:8px;font-weight:600}}
.mono{{font-family:ui-monospace,monospace;font-size:12px;color:#5D6B78}}
@media print{{.banner{{-webkit-print-color-adjust:exact}}}}
body::after{{content:"{"SOFTWARE TEST" if software_test else "NOT CALIBRATED"}";position:fixed;top:40%;left:15%;font-size:120px;color:rgba(138,90,16,.08);
transform:rotate(-24deg);pointer-events:none}}
</style></head><body>
{banner}
<h1>KUAN — weekly allocation report</h1>
<p class="mono">Run {escape(run["run_id"])} · {escape(run["formulation_label"])} · solver status {escape(run["solver_status"])} ·
created {escape(run["created_at"])}<br>Input snapshot {escape(str(run["input_snapshot_hash"]))} · output {escape(str(manifest.get("output_hash")))}</p>
<h2>Summary</h2>
<p>Demand fulfilment {_n(m.get("fulfilment_pct"), 2)}% · total pumping {_n(m.get("total_pumping_m3_per_week"))} m³/week ·
unmet {_n(m.get("total_unmet_m3_per_week"))} m³/week · price of robustness {_n(m.get("price_of_robustness_pct"), 2)}%</p>
{diag}
<h2>Schedule (m³/week)</h2><table><tr><th>Well</th><th>Pumping</th><th>Demand</th><th>Unmet</th><th>Normalized shortage</th><th>Limited by</th></tr>{rows}</table>
<h2>Protected receptors (m)</h2><table><tr><th>Receptor</th><th>Status</th><th>Limit</th><th>Nominal drawdown</th><th>Worst drawdown</th></tr>{recs}</table>
<h2>Evaluation</h2><table><tr><th>Scenario set</th><th>Label</th><th>Scenarios exceeding a limit</th></tr>{evals}</table>
<h2>Why this plan</h2><ul>{expl}</ul>
<h2>Limitations</h2><ul>{lims}</ul>
<p><strong>The software proposes; people decide.</strong> Robust results are conditional on the documented scenarios and the
response approximation; they are not a guarantee for the real aquifer.</p>
</body></html>"""


def field_to_vti(manifest: dict[str, Any], data: bytes) -> str:
    """VTK XML ImageData with every array as point data (ASCII), for ParaView interoperability."""
    g = manifest["geometry"]
    nx, ny, nz = g["dimensions"]
    ox, oy, oz = g["origin"]
    sx, sy, sz = g["spacing"]
    arrays = []
    for a in manifest["arrays"]:
        chunk = data[a["byte_offset"] : a["byte_offset"] + a["byte_length"]]
        values = struct.unpack(f"<{len(chunk) // 4}f", chunk)
        body = " ".join(f"{v:.7g}" for v in values)
        arrays.append(f'<DataArray type="Float32" Name="{escape(a["name"])}" format="ascii">{body}</DataArray>')
    extent = f"0 {nx - 1} 0 {ny - 1} 0 {nz - 1}"
    return (
        '<?xml version="1.0"?>\n<VTKFile type="ImageData" version="1.0" byte_order="LittleEndian">\n'
        f'<ImageData WholeExtent="{extent}" Origin="{ox} {oy} {oz}" Spacing="{sx} {sy} {sz}">\n'
        f'<Piece Extent="{extent}"><PointData Scalars="{escape(manifest.get("display_array", ""))}">'
        + "".join(arrays)
        + "</PointData></Piece>\n</ImageData>\n</VTKFile>\n"
    )
