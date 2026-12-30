from pathlib import Path

import numpy as np
import pytest

from leviathan.arraytrial import history, interpolate, truth
from leviathan.clocks import channels, lift, timing
from leviathan.transport import (
    BEARINGS,
    DEPTH,
    DIRECTIONS,
    HISTORY,
    LAGS,
    LEADS,
    OMEGA,
    RATE,
    dispersion,
    forecasts,
    observed_power,
    physical,
)


def synthetic():
    rng = np.random.default_rng(252)
    t = np.arange(HISTORY) / RATE
    xy = np.array([[0.0, 0], [32, 90.0], [175, -18.0]])
    omega = np.array([0.64, 0.83, 1.12])
    k = dispersion(omega)
    direction = np.array([[0.8, 0.6], [1.0, 0], [0.6, 0.8]])
    q = (xy @ direction.T) * k - t[:, None, None] * omega
    a = np.column_stack((np.ones(3), omega[:, None] * direction))
    block = np.cos(q) @ a + rng.normal(0, 0.04, (HISTORY, 3, 3))
    return block, xy


def test_joint_moments_match_direct_sum_with_correct_time_sign():
    block, xy = synthetic()
    p = observed_power(block)
    assert np.sum(p) == pytest.approx(1)
    assert np.sum(p * np.cos(BEARINGS)) > 0.6
    gram, cross = physical(block, xy)
    k = dispersion(OMEGA)
    np.testing.assert_allclose(9.81 * k * np.tanh(k * DEPTH), OMEGA**2)
    np.testing.assert_allclose(gram, gram.T, atol=1e-12)
    np.testing.assert_allclose(np.diag(gram), 1)
    np.linalg.cholesky(gram + 1e-10 * np.eye(len(gram)))
    for lag in [0, 1, LAGS - 1]:
        for i, h in enumerate(LEADS):
            spatial = (DIRECTIONS @ (xy[1] - xy[2])) * k[:, None]
            phase = spatial + OMEGA[:, None] * (h + (lag + 1) / RATE)
            assert cross[lag * 9 + 3, i * 3 + 2] == pytest.approx(np.sum(p * np.cos(phase)))


def test_physical_position_and_sensor_permutation_equivariance():
    signal, xy = synthetic()
    shift = np.array([202, 18])
    order = [2, 0, 1]
    before = forecasts(signal, xy)
    after = forecasts(signal[:, order], xy[order] + shift)
    for key in before:
        assert np.isfinite(before[key]).all()
        np.testing.assert_allclose(before[key][:, order], after[key], atol=1e-10)


def test_time_conversion_rejects_missing_anchors():
    ticks = np.array([40001, 200000, 399999])
    anchors = np.array([0, 200000, 400000])
    utc = np.array([430000, 630500, 830012])
    np.testing.assert_array_equal(lift(ticks, anchors, utc), [470001, 630500, 830499])
    with pytest.raises(ValueError):
        lift(np.array([-1]), anchors, utc)


def test_interpolation_excludes_future_value_and_status():
    data = np.arange(10.0)
    valid = np.ones(len(data), bool)
    valid[6:8] = False
    at = np.array([0.2, 5.5, 6.5])
    with pytest.raises(ValueError):
        interpolate(data, data, at, valid, cutoff=7)
    v, result = interpolate(data, data, at, valid, cutoff=7, hold=True)
    assert result["held"] == 2 and result["last"] == 5.0
    np.testing.assert_allclose(v[:, 0], [0.2, 5.0, 5.0])


@pytest.mark.skipif(
    not Path("work/raw/ExampleData1_processedData.mat").exists(), reason="fetch swift"
)
def test_archive_audit_and_counterfactual_future_changes():
    audit = timing(Path("work/raw"))
    assert audit["negative"] == 306 and audit["rows"] == 408
    assert audit["warm_negative"] == 219 and audit["warm_rows"] == 292
    for c in (1, 2):
        a = channels(Path("work/raw"), c)
        issue = 294
        base = history(a, issue)
        y = truth(a, issue)
        for sensor in a:
            sensor.heave[sensor.t > issue] += 1000
            sensor.velocity[sensor.velocity_t > issue] += 1000
            sensor.location[sensor.position_t > issue] += 2
        for b, d in zip(base, history(a, issue), strict=True):
            np.testing.assert_array_equal(b, d)
        np.testing.assert_allclose(truth(a, issue), y + 1000)
        assert base[2][:, 0].min() >= 0
