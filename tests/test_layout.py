from itertools import combinations

import numpy as np
import pytest

from leviathan.layout import analyze, hitting_set


def test_exact_hitting_set_including_impossible_and_tied():
    rng = np.random.default_rng(61)
    for n in range(1, 9):
        for _ in range(35):
            masks = rng.integers(0, 2**n, size=rng.integers(0, 45))
            proposal = hitting_set(masks)
            possible = [i for i in range(2**n) if np.all(i & masks)]
            if not possible:
                assert proposal is None
            else:
                assert len(proposal) == min(i.bit_count() for i in possible)
                assert np.all(sum(1 << v for v in proposal) & masks)


def test_earliest_time_and_design_match_exhaustive():
    rng = np.random.default_rng(81)
    y = np.arange(15) % 2 == 0
    offsets = np.arange(6)
    times = np.arange(1, 9)
    data = rng.integers(0, 6, size=(15, 6, 8))
    radii = [0, 1, 1.49, 1.5, 2, 2.5]
    r = analyze(data, y, offsets, times, 2, radii=radii)
    choices = {}
    delta = abs(data[y][:, None] - data[~y][None, :])
    for k in range(1, 7):
        for ids in combinations(offsets, k):
            choices[ids] = min(delta[:, :, ids, :].max(axis=(2, 3)).flat) / 2
    for key in ("single", "pair", "all", "probe"):
        layout = r["layouts"][key]
        ids = layout["sensors"]
        for t, value in zip(times, layout["curve"], strict=True):
            assert value == delta[:, :, ids, :t].max(axis=(2, 3)).min() / 2
        for radius, first in zip(radii, layout["first"], strict=True):
            assert first == next((t for t in times if layout["curve"][t - 1] > radius), None)
    for radius, sensors in zip(radii, r["minimum"], strict=True):
        eligible = [ids for ids, v in choices.items() if v > radius]
        if not eligible:
            assert sensors is None
        else:
            assert len(sensors) == min(map(len, eligible))
            assert choices[tuple(sensors)] > radius
    with pytest.raises(ValueError):
        analyze(data, y, offsets, times[::-1], 2)


def test_one_mechanism_cannot_resolve_other_at_launch():
    cases = np.zeros((2, 3, 5))
    cases[1, 0, 3] = 0.25
    r = analyze(cases, [0, 1], [0, 1, 2], np.arange(-5, 0), 1, [0, 0.1, 0.125])
    assert r["layouts"]["all"]["first"] == [-2, -2, None]
    assert r["layouts"]["probe"]["first"] == [None, None, None]
