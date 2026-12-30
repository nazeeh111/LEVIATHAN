import numpy as np
import pytest

from leviathan.latency import estimate
from leviathan.transport import (
    DIRECTIONS,
    HISTORY,
    LAGS,
    LEADS,
    OMEGA,
    RATE,
    dispersion,
    empirical,
    forecasts,
    observed_power,
    physical,
)


def test_synchronous_limit_is_exact():
    rng = np.random.default_rng(2835)
    block, xy = rng.normal(size=(HISTORY, 3, 3)), rng.normal(size=(3, 2))
    for operation, data in [(physical, (block, xy)), (empirical, (block,))]:
        before = operation(*data)
        after = operation(*data, ages=np.zeros(3, int))
        for a, b in zip(before, after, strict=True):
            np.testing.assert_allclose(a, b, atol=1e-13)
    expected = forecasts(block, xy, hybrid_only=True)["hybrid"]
    np.testing.assert_allclose(estimate(block, xy, [0, 0, 0]), expected)
    with pytest.raises(ValueError):
        estimate(block, xy, [-1, 0, 0])


def test_asynchronous_lag_sign_in_space_and_time():
    rng = np.random.default_rng(391)
    block = rng.normal(size=(HISTORY, 2, 3))
    xy = np.array([[3.5, -1.8], [102.8, 31.2]])
    mass = observed_power(block)
    ages = np.array([0, 16])
    g, c = physical(block, xy, ages)
    k = dispersion(OMEGA)
    phase = k[:, None] * (DIRECTIONS @ (xy[1] - xy[0]))
    for lag in [0, LAGS - 1]:
        place = 6 * lag + 3
        for older in range(2):
            delay = (lag + 16 - older) / RATE
            observed = np.sum(mass * np.cos(phase + OMEGA[:, None] * delay))
            assert g[place, 6 * older] == pytest.approx(observed)
        for i, h in enumerate(LEADS):
            duration = h + (lag + 17) / RATE
            future = np.sum(mass * np.cos(phase + OMEGA[:, None] * duration))
            assert c[place, 2 * i] == pytest.approx(future)


def test_every_historical_target_uses_the_correct_clock():
    data = np.arange(HISTORY * 6, dtype=float).reshape(HISTORY, 2, 3)
    age = np.array([16, 0])
    _, c = empirical(data, age, 16)
    expected = []
    pairs = range(LAGS - 1, HISTORY - 1 - RATE * max(LEADS) - 16)
    assert len(pairs) == 162
    for i in pairs:
        x = data[i - LAGS + 1 : i + 1][::-1].ravel()
        y = [data[i + 1 + RATE * h + age[j], j, 0] for h in LEADS for j in (0, 1)]
        expected.append(np.outer(x, y))
    np.testing.assert_allclose(c, np.mean(expected, axis=0))
    with pytest.raises(ValueError):
        empirical(data, age, 15)
