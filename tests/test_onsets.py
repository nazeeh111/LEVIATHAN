import datetime as dt

import numpy as np
import pytest

from leviathan.census import projection
from leviathan.euler import FreeSurface
from leviathan.observations import DAY, EPOCH
from leviathan.onsets import alerts, issue_year, leaf_cdf, policy
from leviathan.twins import packet


def test_sweep_against_exhaustive_under_cooldown_and_ties():
    rng = np.random.default_rng(167)
    for n in [1, 32, 400, 850]:
        for _ in range(12):
            slots = np.cumsum(rng.integers(1, 4, n))
            outcomes = rng.integers(-1, 7, n)
            p = np.round(rng.uniform(size=n), rng.choice([1, 2]))
            cuts = np.r_[np.nextafter(min(p), -np.inf), np.unique(p)]
            rules = [alerts(slots, outcomes, p, q) for q in cuts]
            assumption = max(
                (a for a in rules if a["false_per_week"] <= 1),
                key=lambda a: (a["hits"], -a["false"], a["threshold"]),
            )
            result = policy(slots, outcomes, p)
            assert result["threshold"] == assumption["threshold"]
            assert result["false"] == assumption["false"]
            assert result["hits"] == assumption["hits"]


def test_sparse_counterexample_to_quantile_search():
    slots = np.arange(20000)
    offsets = np.zeros(len(slots), dtype=int)
    offsets[100] = 6
    p = np.full(len(slots), 0.01)
    p[99:101] = [0.80, 0.90]
    result = policy(slots, offsets, p)
    assert (result["hits"], result["false"], result["threshold"]) == (1, 0, 0.8)


def test_first_passage_and_future_gap_never_veto_issue():
    begin = (dt.date(2019, 1, 1) - EPOCH).days * DAY
    index = begin + np.arange(100)
    x = np.tile([1.5, 2.1, 4.0, 8.0], (100, 1))
    x[31:34, 1] = 5.0
    slots, _, _, ok, offset, events = issue_year(index, x, 2019)
    assert list(events) == [index[31]]
    assert list(offset[(slots >= index[25]) & (slots < index[31])]) == [6, 5, 4, 3, 2, 1]
    # The archive ends before the calendar year. The last six issues still
    # happen even though their future is missing.
    np.testing.assert_array_equal(ok, slots <= index[-1] - 6)
    assert np.all(offset[~ok] == -1)
    altered = issue_year(np.delete(index, 29), np.delete(x, 29, axis=0), 2019)
    loc = np.flatnonzero(altered[0] == index[26])
    assert len(loc) == 1 and not altered[3][loc[0]] and altered[4][loc[0]] == -1
    assert alerts(np.array([7, 19, 31]), np.array([-1, 1, 3]), np.ones(3), 0.0)["false"] == 2


def test_leaf_cdf_normalized_empirical_probability():
    a = np.array([0, 0, 0, 1])
    u = np.array([1.0, 2.0, 1.5, 3.0])
    v = np.array([2.0, 2.0, 1.9, 3.0])
    q = np.array([0, 0, 1, 2])
    cuts = np.array([2.0, 1.4, 4.0, 2.0])
    out = leaf_cdf(a, u, v, q, cuts)
    for leaf, cut, p in zip(q, cuts, out, strict=True):
        pool = a == leaf
        if not pool.any():
            pool[:] = True
        assert p == pytest.approx(
            (np.sum((u[pool] < cut) & (v[pool] >= cut)) + 0.25) / (pool.sum() + 0.5)
        )


def test_fourier_readings_and_reflected_cases():
    sea = packet()
    for n in [64, 96]:
        solver = FreeSurface(n, sea.box)
        offsets = np.arange(-144, 145, 6)
        move = projection(solver, -96, offsets)
        signs = np.random.default_rng(901).choice([-1, 1], 48)
        z = solver.initial(sea, -75, signs)
        np.testing.assert_allclose(
            move(z[0]), sea.surface(-96, offsets, -75, signs), atol=1.0e-12
        )
        mirror = solver.initial(sea, -75, -signs)
        z = solver.step(z, 0.25)
        mirror = solver.step(mirror, 0.25)
        np.testing.assert_allclose(move(z[0]), move(mirror[0])[::-1], atol=1.0e-12)
