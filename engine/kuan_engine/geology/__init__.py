"""Phase 2 hydrogeology foundation: boreholes, logged intervals, CRS / vertical-datum rules and the sample-density gate.

Pure Python (no web or database imports). Nothing here interpolates; the density gate decides whether interpolation may
be attempted at all.
"""

from .boreholes import (
    LITHOLOGY_CODES,
    SOURCE_TYPES,
    SYNTHETIC_FRAME,
    VERTICAL_DATUMS,
    WEATHERING_CLASSES,
    Borehole,
    BoreholeInterval,
    parse_crs,
    validate_borehole,
    validate_cluster_boreholes,
    validate_cluster_frame,
)
from .density import MIN_SAMPLES, InterpolationBlocked, InterpolationGate, interpolation_gate, require_interpolation

__all__ = [
    "LITHOLOGY_CODES",
    "MIN_SAMPLES",
    "SOURCE_TYPES",
    "SYNTHETIC_FRAME",
    "VERTICAL_DATUMS",
    "WEATHERING_CLASSES",
    "Borehole",
    "BoreholeInterval",
    "InterpolationBlocked",
    "InterpolationGate",
    "interpolation_gate",
    "parse_crs",
    "require_interpolation",
    "validate_borehole",
    "validate_cluster_boreholes",
    "validate_cluster_frame",
]
