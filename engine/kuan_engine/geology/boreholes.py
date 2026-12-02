"""Boreholes and logged intervals with strict CRS and vertical-datum rules (Phase 2 foundation).

Rules (rule IDs are stable; blockers stop ingestion, warnings are stored with the record):

* V-BH-01  interval depths: 0 ≤ from < to, within the total depth; intervals sorted and not overlapping.
* V-BH-02  lithology code and weathering class from the controlled vocabularies.
* V-BH-03  water strike inside its interval.
* V-BH-04  provenance: source_type ∈ {observed, interpreted, hypothetical, software_test}; confidence ∈ [0, 1]; interpreted intervals name
           a (pseudonymous) interpreter_id.
* V-BH-05  gaps between logged intervals (warning: not interpolated, shown as unlogged).
* V-CRS-01 horizontal CRS required: ``EPSG:<code>`` for real data; the local frame ``KUAN-LOCAL-SYNTH`` only for
           all-software-test (CALC-01 benchmark) records.
* V-CRS-02 the borehole CRS must equal the cluster CRS. KUAN never reprojects silently; reproject with a documented tool
           before ingestion and record it.
* V-CRS-03 coordinates must be plausible for the declared CRS (supported codes: EPSG:4326, EPSG:32643, EPSG:32644).
* V-VD-01  vertical datum required for the collar elevation, from the controlled list; LOCAL_SYNTH only for the software-test benchmark.
* V-VD-02  one vertical datum per cluster; mixed datums are rejected (no silent conversion).

Depths are metres below ground level (mbgl) along the borehole, assumed vertical (no deviation survey in Phase 2).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Literal

from ..validation import Issue

SourceType = Literal["observed", "interpreted", "hypothetical", "software_test"]
SOURCE_TYPES: tuple[str, ...] = ("observed", "interpreted", "hypothetical", "software_test")
SOURCE_DATA_CLASS = {
    "observed": "measured",
    "interpreted": "interpreted",
    "hypothetical": "hypothetical",
    "software_test": "software_test",
}
LEGACY_SOURCE_TYPES = {"synthetic": "software_test"}  # stored before 2026-12-01; accepted on input, never emitted


def normalize_source_type(value: str) -> str:
    return LEGACY_SOURCE_TYPES.get(value, value)


# Controlled vocabulary for the hard-rock conceptual model (HYDROGEOLOGY_MODEL layers) plus common log entries.
LITHOLOGY_CODES: dict[str, str] = {
    "SOIL": "soil / top soil",
    "LAT": "laterite",
    "SAP": "saprolite (weathered zone)",
    "FIS": "fissured / fractured weathered rock",
    "BAS": "less-weathered to fresh basement (granite-gneiss)",
    "QTZ": "quartz vein",
    "DOL": "dolerite dyke",
    "CLAY": "clay",
    "SAND": "sand",
    "UNK": "not identified",
}
# ISRM weathering grades: W1 fresh … W6 residual soil.
WEATHERING_CLASSES: dict[str, str] = {
    "W1": "fresh",
    "W2": "slightly weathered",
    "W3": "moderately weathered",
    "W4": "highly weathered",
    "W5": "completely weathered",
    "W6": "residual soil",
}
SYNTHETIC_FRAME = "KUAN-LOCAL-SYNTH"
SUPPORTED_EPSG: dict[int, str] = {
    4326: "WGS 84 (geographic)",
    32643: "WGS 84 / UTM zone 43N",
    32644: "WGS 84 / UTM zone 44N",
}
VERTICAL_DATUMS: dict[str, str] = {
    "EGM2008": "EGM2008 geoid heights",
    "EGM96": "EGM96 geoid heights",
    "MSL_SOI": "mean sea level, Survey of India levelling",
    "WGS84_ELLIPSOID": "WGS 84 ellipsoidal heights",
    "LOCAL_SYNTH": "local benchmark datum (CALC-01 software-test data only)",
}
_EPSG = re.compile(r"^EPSG:(\d{4,5})$")


@dataclass(frozen=True)
class BoreholeInterval:
    from_depth_m: float
    to_depth_m: float
    lithology_code: str
    source_type: SourceType
    confidence: float
    weathering_class: str | None = None
    fracture_observed: bool | None = None
    water_strike_depth_m: float | None = None
    interpreter_id: str | None = None


@dataclass(frozen=True)
class Borehole:
    borehole_id: str
    name: str
    x: float
    y: float
    crs: str  # "EPSG:<code>" or KUAN-LOCAL-SYNTH
    ground_elevation_m: float | None
    vertical_datum: str | None
    total_depth_m: float | None
    intervals: tuple[BoreholeInterval, ...] = field(default_factory=tuple)

    @property
    def is_software_test(self) -> bool:
        return bool(self.intervals) and all(
            normalize_source_type(iv.source_type) == "software_test" for iv in self.intervals
        )


def _blocker(rule: str, bid: str | None, fld: str | None, message: str, fix: str) -> Issue:
    return Issue(rule, "blocker", "borehole", bid, fld, message, fix)


def _warning(rule: str, bid: str | None, fld: str | None, message: str, fix: str) -> Issue:
    return Issue(rule, "warning", "borehole", bid, fld, message, fix)


def parse_crs(crs: str | None) -> int | None:
    """EPSG code of ``EPSG:<code>``; None for the benchmark frame. Raises ValueError for anything else."""
    if crs == SYNTHETIC_FRAME:
        return None
    m = _EPSG.match(crs or "")
    if not m:
        raise ValueError(f"CRS '{crs}' is not of the form EPSG:<code>")
    return int(m.group(1))


def _finite(v: float | None) -> bool:
    return v is not None and isinstance(v, int | float) and math.isfinite(v)


def _crs_issues(bh: Borehole, cluster_crs: str) -> list[Issue]:
    bid = bh.borehole_id
    if not bh.crs:
        return [_blocker("V-CRS-01", bid, "crs", "Horizontal CRS missing", "Declare the CRS as EPSG:<code>")]
    try:
        code = parse_crs(bh.crs)
    except ValueError as exc:
        return [_blocker("V-CRS-01", bid, "crs", str(exc), "Declare the CRS as EPSG:<code>")]
    out: list[Issue] = []
    if code is None and not bh.is_software_test:
        out.append(
            _blocker(
                "V-CRS-01",
                bid,
                "crs",
                f"{SYNTHETIC_FRAME} is reserved for software-test benchmark records; this borehole has other intervals",
                "Give the real coordinates with an EPSG code",
            )
        )
    if bh.crs != cluster_crs:
        out.append(
            _blocker(
                "V-CRS-02",
                bid,
                "crs",
                f"Borehole CRS {bh.crs} differs from the cluster CRS {cluster_crs}; KUAN does not reproject silently",
                f"Reproject to {cluster_crs} with a documented tool before ingestion and record the transformation",
            )
        )
    if code is not None:
        if code not in SUPPORTED_EPSG:
            out.append(
                _blocker(
                    "V-CRS-03",
                    bid,
                    "crs",
                    f"EPSG:{code} is not a supported CRS ({sorted(SUPPORTED_EPSG)})",
                    "Use a supported CRS",
                )
            )
        elif not (_finite(bh.x) and _finite(bh.y)):
            out.append(_blocker("V-CRS-03", bid, "x", "Coordinates must be finite numbers", "Fix the coordinates"))
        elif code == 4326 and not (-180 <= bh.x <= 180 and -90 <= bh.y <= 90):
            out.append(
                _blocker(
                    "V-CRS-03",
                    bid,
                    "x",
                    "EPSG:4326 expects x = longitude in [-180, 180] and y = latitude in [-90, 90]",
                    "Check axis order and units",
                )
            )
        elif code in (32643, 32644) and not (100_000 <= bh.x <= 900_000 and 0 <= bh.y <= 9_330_000):
            out.append(
                _blocker(
                    "V-CRS-03",
                    bid,
                    "x",
                    "UTM north coordinates out of range (easting 100–900 km, northing 0–9330 km)",
                    "Check the zone and units (metres)",
                )
            )
    elif not (_finite(bh.x) and _finite(bh.y)):
        out.append(_blocker("V-CRS-03", bid, "x", "Coordinates must be finite numbers", "Fix the coordinates"))
    return out


def _datum_issues(bh: Borehole) -> list[Issue]:
    bid = bh.borehole_id
    if bh.ground_elevation_m is None:
        return []  # elevation unknown: depths stay usable in mbgl; nothing to reference
    if not bh.vertical_datum:
        return [
            _blocker(
                "V-VD-01",
                bid,
                "vertical_datum",
                "Collar elevation given without a vertical datum",
                "Declare the vertical datum",
            )
        ]
    if bh.vertical_datum not in VERTICAL_DATUMS:
        return [
            _blocker(
                "V-VD-01",
                bid,
                "vertical_datum",
                f"Unknown vertical datum '{bh.vertical_datum}'",
                f"Use one of {sorted(VERTICAL_DATUMS)}",
            )
        ]
    if bh.vertical_datum == "LOCAL_SYNTH" and not bh.is_software_test:
        return [
            _blocker(
                "V-VD-01",
                bid,
                "vertical_datum",
                "LOCAL_SYNTH is reserved for software-test benchmark records",
                "Use a real vertical datum",
            )
        ]
    if not _finite(bh.ground_elevation_m):
        return [
            _blocker(
                "V-VD-01", bid, "ground_elevation_m", "Collar elevation must be a finite number", "Fix the elevation"
            )
        ]
    return []


def _interval_issues(bh: Borehole) -> list[Issue]:
    bid = bh.borehole_id
    out: list[Issue] = []
    if not bh.intervals:
        out.append(_blocker("V-BH-01", bid, "intervals", "No logged intervals", "Add at least one interval"))
        return out
    if bh.total_depth_m is not None and not (_finite(bh.total_depth_m) and bh.total_depth_m > 0):
        out.append(
            _blocker("V-BH-01", bid, "total_depth_m", "Total depth must be a positive number", "Fix the total depth")
        )
    prev_to: float | None = None
    for k, iv in enumerate(bh.intervals):
        f = f"intervals[{k}]"
        if (
            not (_finite(iv.from_depth_m) and _finite(iv.to_depth_m))
            or iv.from_depth_m < 0
            or iv.to_depth_m <= iv.from_depth_m
        ):
            out.append(
                _blocker(
                    "V-BH-01", bid, f, "Interval depths must satisfy 0 ≤ from < to (m below ground)", "Fix the depths"
                )
            )
            continue
        if bh.total_depth_m is not None and _finite(bh.total_depth_m) and iv.to_depth_m > bh.total_depth_m + 1e-9:
            out.append(
                _blocker(
                    "V-BH-01",
                    bid,
                    f,
                    f"Interval ends below the total depth ({bh.total_depth_m} m)",
                    "Fix the depths or the total depth",
                )
            )
        if prev_to is not None:
            if iv.from_depth_m < prev_to - 1e-9:
                out.append(
                    _blocker(
                        "V-BH-01",
                        bid,
                        f,
                        "Intervals overlap or are not sorted by depth",
                        "Sort the intervals and remove overlaps",
                    )
                )
            elif iv.from_depth_m > prev_to + 1e-9:
                out.append(
                    _warning(
                        "V-BH-05",
                        bid,
                        f,
                        f"Unlogged gap {prev_to}–{iv.from_depth_m} m",
                        "Log the gap or confirm it was not recovered",
                    )
                )
        prev_to = iv.to_depth_m
        if iv.lithology_code not in LITHOLOGY_CODES:
            out.append(
                _blocker(
                    "V-BH-02",
                    bid,
                    f"{f}.lithology_code",
                    f"Unknown lithology code '{iv.lithology_code}'",
                    f"Use one of {sorted(LITHOLOGY_CODES)}",
                )
            )
        if iv.weathering_class is not None and iv.weathering_class not in WEATHERING_CLASSES:
            out.append(
                _blocker(
                    "V-BH-02",
                    bid,
                    f"{f}.weathering_class",
                    f"Unknown weathering class '{iv.weathering_class}'",
                    "Use W1–W6 (ISRM) or leave empty",
                )
            )
        if iv.water_strike_depth_m is not None and not (
            _finite(iv.water_strike_depth_m)
            and iv.from_depth_m - 1e-9 <= iv.water_strike_depth_m <= iv.to_depth_m + 1e-9
        ):
            out.append(
                _blocker(
                    "V-BH-03",
                    bid,
                    f"{f}.water_strike_depth_m",
                    "Water strike lies outside its interval",
                    "Record the strike in the interval that contains it",
                )
            )
        if normalize_source_type(iv.source_type) not in SOURCE_TYPES:
            out.append(
                _blocker(
                    "V-BH-04",
                    bid,
                    f"{f}.source_type",
                    f"Unknown source type '{iv.source_type}'",
                    f"Use one of {SOURCE_TYPES}",
                )
            )
        if not (_finite(iv.confidence) and 0.0 <= iv.confidence <= 1.0):
            out.append(
                _blocker("V-BH-04", bid, f"{f}.confidence", "Confidence must lie in [0, 1]", "Fix the confidence")
            )
        if iv.source_type == "interpreted" and not (iv.interpreter_id or "").strip():
            out.append(
                _blocker(
                    "V-BH-04",
                    bid,
                    f"{f}.interpreter_id",
                    "Interpreted intervals need an interpreter_id",
                    "Record a pseudonymous interpreter id",
                )
            )
    return out


def validate_borehole(bh: Borehole, cluster_crs: str) -> list[Issue]:
    """All issues for one borehole (blockers stop ingestion)."""
    return _crs_issues(bh, cluster_crs) + _datum_issues(bh) + _interval_issues(bh)


def validate_cluster_frame(crs: str | None, vertical_datum: str | None) -> list[Issue]:
    """Rules for creating a cluster: an explicit, supported EPSG CRS and a real vertical datum.

    The benchmark frame and datum are reserved for the CALC-01 software-test benchmark; nothing is reprojected."""

    def block(rule: str, fld: str, message: str, fix: str) -> Issue:
        return Issue(rule, "blocker", "cluster", None, fld, message, fix)

    out: list[Issue] = []
    if not crs:
        out.append(block("V-CRS-01", "crs", "Horizontal CRS missing", "Declare the CRS as EPSG:<code>"))
    elif crs == SYNTHETIC_FRAME:
        out.append(
            block(
                "V-CRS-01",
                "crs",
                f"{SYNTHETIC_FRAME} is reserved for the CALC-01 software-test benchmark",
                "Declare the real CRS as EPSG:<code>",
            )
        )
    else:
        try:
            code = parse_crs(crs)
        except ValueError as exc:
            out.append(block("V-CRS-01", "crs", str(exc), "Declare the CRS as EPSG:<code>"))
        else:
            if code not in SUPPORTED_EPSG:
                out.append(
                    block(
                        "V-CRS-03",
                        "crs",
                        f"EPSG:{code} is not a supported CRS ({sorted(SUPPORTED_EPSG)})",
                        "Use a supported CRS; KUAN does not reproject silently",
                    )
                )
    if not vertical_datum:
        out.append(
            block(
                "V-VD-01",
                "vertical_datum",
                "Vertical datum missing",
                f"Declare one of {sorted(d for d in VERTICAL_DATUMS if d != 'LOCAL_SYNTH')}",
            )
        )
    elif vertical_datum not in VERTICAL_DATUMS:
        out.append(
            block(
                "V-VD-01",
                "vertical_datum",
                f"Unknown vertical datum '{vertical_datum}'",
                f"Use one of {sorted(VERTICAL_DATUMS)}",
            )
        )
    elif vertical_datum == "LOCAL_SYNTH":
        out.append(
            block(
                "V-VD-01",
                "vertical_datum",
                "LOCAL_SYNTH is reserved for software-test benchmark records",
                "Use a real datum",
            )
        )
    return out


def validate_cluster_boreholes(
    boreholes: list[Borehole], cluster_crs: str, cluster_vertical_datum: str | None = None
) -> list[Issue]:
    """Per-borehole issues plus cluster-wide rules (one vertical datum — the cluster's, when declared — and unique
    ids). Heights are never converted between datums."""
    out: list[Issue] = []
    for bh in boreholes:
        out.extend(validate_borehole(bh, cluster_crs))
        if (
            cluster_vertical_datum
            and bh.ground_elevation_m is not None
            and bh.vertical_datum
            and bh.vertical_datum != cluster_vertical_datum
        ):
            out.append(
                _blocker(
                    "V-VD-02",
                    bh.borehole_id,
                    "vertical_datum",
                    f"Collar datum {bh.vertical_datum} differs from the cluster datum {cluster_vertical_datum}; "
                    "KUAN does not convert heights silently",
                    f"Convert the collar elevation to {cluster_vertical_datum} with a documented transformation",
                )
            )
    datums = sorted({bh.vertical_datum for bh in boreholes if bh.ground_elevation_m is not None and bh.vertical_datum})
    if len(datums) > 1:
        out.append(
            Issue(
                "V-VD-02",
                "blocker",
                "cluster",
                None,
                "vertical_datum",
                f"Mixed vertical datums in one cluster: {datums}; KUAN does not convert heights silently",
                "Convert all collar elevations to one datum with a documented transformation",
            )
        )
    ids = [bh.borehole_id for bh in boreholes]
    if len(ids) != len(set(ids)):
        out.append(
            Issue("V-BH-01", "blocker", "cluster", None, "borehole_id", "Duplicate borehole ids", "Use unique ids")
        )
    return out
