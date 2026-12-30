from itertools import combinations

import numpy as np
import pytest

from leviathan.design import batch
from leviathan.recovery import BASE, spectral_geometry
from leviathan.spectral import Placement, canonical, classes


def test_all_resolved_optima_including_lifts_and_reflection():
    unique = classes()
    assert len(unique) == 16 and set(unique.values()) == {52}
    reference = np.sqrt(3) / 4
    total = 0
    for q in combinations(range(26), 4):
        best = spectral_geometry(np.array(q) * BASE)["coherence"].max()
        assert best >= reference - 1e-12
        if best < reference + 1e-12:
            assert canonical(q) in unique
            total += 1
    assert total == 832


def test_scan_matches_direct_solution_and_encloses_all_centers_of_a_bin():
    shape = (0, 1, 8, 10)
    item = Placement(shape, 180)
    report, knots, minima = item.screen()
    for k in [0, 170, 249, 1151, int(report["center"])]:
        included = np.arange(k - 11, k + 13)
        pts = item.score(included)
        assert pts.max() == pytest.approx(minima[k], abs=1e-8)
        for half in [0.0, 0.2, 0.5, 1.0]:
            center = k + half
            shifted = item.placement(center)
            assert (abs(included - center) <= 12).all()
            grid = batch(shifted, 180, 72 + included - center)[0]
            np.testing.assert_allclose(pts, grid, atol=1e-6)
            assert minima[k] <= grid.max() + 1e-7
    assert len(knots) == 1152


def test_common_reflection_is_a_unitary_relabelling():
    rows = np.array([0, 1, 3, -4]) * BASE
    y = np.linspace(60, 84, 9)
    for n in [180, 600]:
        a = batch(rows, n, y)[0]
        b = batch(144 - rows, n, y)[0]
        np.testing.assert_allclose(a, b[::-1], atol=1e-7)
