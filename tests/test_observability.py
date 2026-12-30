from itertools import product

import numpy as np
import pytest

from leviathan.catalogue import basis, nearest, ordered_runs, reflection
from leviathan.observability import certificate, distances, frontier, robust_readings
from leviathan.twins import catalogue, packet


def test_finite_decisions_agree_with_exhaustive_protection():
    rng = np.random.default_rng(19)
    for _ in range(64):
        edges = rng.random((6, 7)) < rng.random()
        result = certificate(edges)
        choices = []
        for select in product([False, True], repeat=6):
            good = np.count_nonzero(select)
            false = np.any(edges[list(select)], axis=0).sum()
            choices.append((6 - good + false, good, false))
        expected = min(v[0] for v in choices)
        assert len(result["matching"]) == expected
        brief = frontier(np.where(edges, 0.0, 1.0), [0.1])["curve"][0]
        assert brief["min_errors"] == expected
        assert brief["zero_false"] == max(v[1] for v in choices if v[2] == 0)
        assert brief["one_false"] == max(v[1] for v in choices if v[2] <= 1)


def test_closed_balls_and_datum_offset():
    a = np.array([[1.0, 2.0, -3.0]])
    b = a + 0.5
    inputs = np.concatenate([a, b])
    labels = [True, False]
    assert distances(inputs, labels)[0, 0] == 0.5
    assert distances(inputs, labels, True)[0, 0] == 0.0
    midpoint = (a + b) / 2
    assert frontier(distances(inputs, labels), [0.25])["curve"][0]["zero_false"] == 0
    assert robust_readings(a, b, midpoint, 0.25)[0] == -1
    assert robust_readings(a, b, a, 0.2)[0] == 1
    assert robust_readings(a, b, b, 0.2)[0] == 0
    assert robust_readings(a, b, a + 10.0, 0.25)[0] == -1


def test_reflection_ordering_and_primary_sensor():
    d = {
        "history": np.array([[[0], [7]], [[1], [6]], [[2], [5]], [[3], [4]]]),
        "trace": np.arange(8).reshape(4, 2),
        "height": np.arange(8).reshape(4, 2),
    }
    assert np.array_equal(ordered_runs(d)["history"][:, 0], np.arange(8))
    sea = packet()
    signs, r = catalogue(sea, np.arange(-18.0, 18.001, 0.125))
    histories = basis(sea, signs)
    assert np.array_equal(histories[:, 0], histories[0:1, 0].repeat(len(signs), 0))
    ids, error = nearest(histories[:, 23], histories[[0, 1023], 23])
    assert np.array_equal(ids, [0, 1023])
    assert np.max(error) < 1.0e-12
    assert reflection(r >= 2)["discordant"] > 0
    assert frontier(distances(histories[:, 23], r >= 2))["radius"] == pytest.approx(
        0.2542, abs=0.0001
    )
