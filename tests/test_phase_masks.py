from fractions import Fraction

import numpy as np
import pytest

from leviathan.evidence import CHECKS
from leviathan.phase_masks import K, M, alias, choose, launch, quadratic, solve
from leviathan.records import read
from verification.masks import corner_bound, full_upper, inverse, verify


def test_rank_three_is_necessary_even_with_perfect_acceleration():
    X = np.array([[0.2, 0, 0], [0, 0.1, -0.1], [0, 0.1, -0.1]])
    with pytest.raises(ValueError):
        solve(X, np.zeros(4))
    # h lies in the null space of X M. Shift the unknown H to
    # compensate for the change in phase at the zero mask.
    h = 0.02 * np.linalg.svd(X @ M)[2][-1]
    a = np.array([0.04, 0.11, -0.13])
    phase = np.vstack((a, a + h))
    H = np.array([0.27, 0.27 + quadratic(a + h) - quadratic(a)])
    masks = np.vstack((np.zeros(3), X))
    y = K + quadratic(phase[:, None, :] + masks) - H[:, None]
    assert abs(H[0] - H[1]) > 0.001
    np.testing.assert_allclose(y[0], y[1], atol=1.0e-12)


def test_inversion_and_signed_error_bound():
    masks = np.asarray(choose()["chosen"]["masks"])
    cert = verify()
    assert cert["best_proven"]
    bound = float(Fraction(cert["selected_upper"]))
    assert bound == pytest.approx(0.007003578317901235)
    rng = np.random.default_rng(1502)
    unknown = rng.uniform(-0.2, 0.2, (500, 3))
    H = rng.normal(size=500)
    shifts = np.vstack((np.zeros(3), masks))
    readout = K + quadratic(unknown[:, None, :] + shifts) - H[:, None]
    phase, response = solve(masks, readout)
    np.testing.assert_allclose(phase, unknown, atol=1e-12)
    np.testing.assert_allclose(response, H, atol=1e-12)
    _, test = solve(masks, readout + rng.uniform(-0.001, 0.001, readout.shape))
    assert np.max(abs(test - H)) <= bound


def test_symmetric_design_is_also_optimal():
    # Optimization is against a finite menu. Do not promote a tiny
    # improvement in a loose triangle bound to an improvement in error.
    eye = inverse(((2, 0, 0), (0, 2, 0), (0, 0, 2)))
    assert full_upper(eye, corner_bound(eye)) == Fraction(726131, 103680000)


def test_deceptive_contrast_and_masked_recovery():
    from leviathan.constitutive import truth

    data = read(CHECKS / "mask-study.json")
    p = np.asarray(data["selection"]["chosen"]["masks"])
    masks = np.vstack([np.zeros(3), p])
    idx = np.array([4, 9, 14, 19])
    levels = 0.25 * 2 ** (idx / 5)
    envelope = np.zeros((4, 4, 4))
    envelope[:, :, :3] = masks
    envelope[:, :, 2] += alias(idx)[:, None]
    y = launch(np.repeat(levels[:, None], 4, axis=1), envelope, False, True)
    _, response = solve(p, y)
    np.testing.assert_allclose(response, truth(levels, False), atol=1e-5)
    assert np.all(response > 0) and np.all(truth(levels, True) < 0)
