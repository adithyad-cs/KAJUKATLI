"""T-RESP-01 (E1 accuracy) and T-RESP-02 (T0 generator properties)."""

from __future__ import annotations

import numpy as np
import pytest
from scipy.special import exp1

from kuan_engine.response.theis import e1, theis_alpha


def test_e1_tabulated_values() -> None:
    np.testing.assert_allclose(e1([0.1, 1.0, 2.0]), [1.8229239584, 0.2193839344, 0.0489005107], atol=1e-8)


def test_e1_matches_reference_across_range() -> None:
    u = np.logspace(-10, 2, 400)
    np.testing.assert_allclose(e1(u), exp1(u), rtol=1e-12, atol=1e-300)


def test_e1_rejects_non_positive() -> None:
    with pytest.raises(ValueError):
        e1([0.0])


def test_alpha_properties() -> None:
    r = np.array([50.0, 100.0, 200.0, 400.0, 800.0])
    a = theis_alpha(r, 30.0, 0.005)
    assert np.all(a >= 0)
    assert np.all(np.diff(a) < 0)  # decreases with distance
    assert theis_alpha(200.0, 30.0, 0.002) > theis_alpha(200.0, 30.0, 0.01)  # decreases with storativity
    # unit check: α = W(u)/(4πT·7) with u = r²S/(4T·7)
    u = 200.0**2 * 0.005 / (4 * 30.0 * 7)
    assert float(theis_alpha(200.0, 30.0, 0.005)) == pytest.approx(float(exp1(u)) / (4 * np.pi * 30.0 * 7), rel=1e-12)


def test_symmetry_in_homogeneous_aquifer() -> None:
    """Swapping pumping well and receptor gives the same coefficient (distance only)."""
    from kuan_engine.response.theis import distance_m

    d1 = distance_m(0, 0, 260, 260)
    d2 = distance_m(260, 260, 0, 0)
    assert theis_alpha(d1, 15.0, 0.002) == theis_alpha(d2, 15.0, 0.002)
