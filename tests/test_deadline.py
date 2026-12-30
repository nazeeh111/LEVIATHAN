from itertools import combinations

import pytest

from leviathan.deadline import ready, replay


def test_arrival_exactly_at_deadline_is_still_possible():
    assert not ready(0, -15, 5, 20)
    assert ready(0, -14, 5, 20)
    assert not ready(0, None, 5, 20)
    assert ready(5, None, 5, 20)
    assert replay([-15, 5, 26], [0]) == [(5, 1)]
    assert replay([-14, 6], [0]) == [(0, 0)]
    assert replay([-27, 3], [0]) == [(3, 1)]
    assert replay([], [0]) == [(5, -1)]
    with pytest.raises(ValueError):
        replay([0, 19], [0])
    with pytest.raises(ValueError):
        ready(0, 1, 5, 20)


def test_all_hypothetical_streams_with_same_prefix():
    # Given the visible prefix, show the release identity is forced.
    # At each earlier tick a different admissible ending exists.
    for gap in range(1, 5):
        sequences = []
        for n in range(10):
            for series in combinations(range(-3, 6), n):
                if all(y - x >= gap for x, y in zip(series[:-1], series[1:], strict=True)):
                    sequences.append(series)
        possible = {}
        for seq in sequences:
            last = seq[-1] if seq else None
            for now in range(6):
                prior = tuple(t for t in seq if t <= now)
                possible.setdefault((now, prior), set()).add(last)
        for seq in sequences:
            [(time, _)] = replay(seq, [0], 5, gap)
            for now in range(time + 1):
                prior = tuple(t for t in seq if t <= now)
                assert (len(possible[now, prior]) == 1) == (now == time)
