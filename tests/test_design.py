import numpy as np

from leviathan.design import NOISE, batch, blind, check_grid
from leviathan.recovery import LAYOUTS, functional, gram, solve


def test_design_agrees_with_single_position_and_derivative():
    y = np.array(LAYOUTS["difference_set"])
    points = [60.0, 72.0, 84.0]
    duration = 180
    support, grad, _, _ = batch(y, duration, points)
    for j, z in enumerate(points):
        predicted = solve(gram(y, duration), functional(y=z), NOISE)
        assert abs(predicted["objective"] - support[j]) < 1e-7
    for i in range(4):
        delta = np.eye(4)[i] * 0.002
        numeric = (
            batch(y + delta, duration, points)[0] - batch(y - delta, duration, points)[0]
        ) / 0.004
        np.testing.assert_allclose(grad[:, i], numeric, atol=8e-6, rtol=8e-5)


def test_shifted_alias_lower_bound_and_secant():
    y = LAYOUTS["shifted"]
    assert blind(0) == 0 and 1.392 < blind(1) < 1.394
    points = np.linspace(71, 73, 9)
    result = check_grid(y, 180, points)
    assert np.all(result["upper"] >= [blind(t - 72) for t in points])
    fine = batch(y, 180, np.linspace(71, 73, 41))[0]
    assert max(fine) <= result["continuous"]
