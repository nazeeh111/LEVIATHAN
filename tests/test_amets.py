import numpy as np
import pytest

from leviathan.amets import (
    exposure,
    history,
    joined,
    local_rows,
    minute,
    outcomes,
    rules,
)


def table(start, count=28, offset=0):
    times = start + np.arange(count) * 30 + offset
    values = np.ones((count, 4)) * [1.5, 5.0, 8.0, 290.0]
    return times, values, (54.0, -10.0)


def test_clock_offsets_do_not_leak():
    start = minute("2022-03-01")
    other = table(start, offset=3)
    t = np.array([start + 30 * 15])
    here = table(start)
    history_x, _, _ = history(here, t, start)
    data = dict(
        part=np.array([2]),
        t=t,
        h=history_x,
        other=other,
        geometry=(9000, -5000, 10300),
        local=np.ones((1, 1)),
        depth=100.0,
    )
    early = joined(data, 0)
    later = joined(data, 5)
    assert early["last"] == t - 27 and later["last"] == t + 3
    other[1][15, 0] += 6
    np.testing.assert_array_equal(joined(data, 0)["raw"], early["raw"])
    np.testing.assert_array_equal(joined(data, 0)["physical"], early["physical"])
    assert not np.array_equal(joined(data, 5)["raw"], later["raw"])
    other[1][12, 0] = np.nan
    assert not joined(data, 5)["ok"][0]
    assert joined(data, 5)["last"][0] == -1


def test_clock_targets_and_issue_support():
    t0 = minute("2021-09-01")
    times, x, p = table(t0)
    current = np.array([times[13]])
    orig = local_rows((times, x, p), 0)[0]
    times[15] += 2
    assert outcomes((times, x, p), current, 60)[0] == 1.5
    times[15] += 1
    assert np.isnan(outcomes((times, x, p), current, 60)[0])
    assert current[0] in local_rows((times, x, p), 0)[0]
    mask = times != times[14]
    assert current[0] in local_rows((times[mask], x[mask], p), 0)[0]
    assert not history((times[mask], x[mask], p), np.array([times[18]]), t0)[2][0]
    assert not history((times, x, p), current, t0 + 90)[2][0]
    assert not history((times, x, p), np.array([times[-1] + 46]), t0)[2][0]
    assert orig[0] == t0 + 330
    with pytest.raises(ValueError):
        minute("2021-09-01T01:00:00+01:00")


def test_threshold_ties_late_and_lost():
    case = exposure(
        np.arange(5),
        np.array([1, 1, 1, 0, 1], bool),
        np.array([[2, 3], [3, 4], [np.nan, 5], [1, 4], [2, 4]]),
        np.array([3, 4, 5, 6, 2]),
        2,
    )
    assert case["eligible"] == 4 and case["verified"] == 3
    assert case["hits"] == case["misses"] == case["unresolved"] == case["false"] == 1
    assert case["alerts"] == 3 and case["false_per_336"] == 168
    negative = np.zeros(672, dtype=bool)
    score = np.r_[7.0, 6.0, 6.0, np.ones(669)]
    cutoff = rules(negative, ~negative, score)
    assert cutoff == 6 and (score > cutoff).sum() == 1
