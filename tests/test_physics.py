import itertools
from dataclasses import replace

import numpy as np
import pytest

from leviathan.bounds import decision, envelopes, ordered_drop
from leviathan.euler import FreeSurface, propagate
from leviathan.retime import change, lower_bound, rectangle
from leviathan.twins import catalogue, distinguish, highest, packet, sign_table, worst_range


def test_line_invariance_including_independent_sign_flips():
    s = packet()
    rng = np.random.default_rng(441)
    x, t = rng.normal(size=(2, 111)) * 90
    reference = s.surface(x, 0, t)
    for _ in range(11):
        signs = rng.choice([-1, 1], size=len(s.nx))
        direct = sum(
            (
                s.amplitude
                * np.cos(
                    x[:, None] * s.kx
                    + side * (0 - signs * s.split)
                    - s.omega * t[:, None]
                    + s.phase
                )
            ).sum(1)
            for side in (-1, 1)
        )
        np.testing.assert_allclose(direct, reference, atol=1e-12)
        assert np.array_equal(s.surface(x, 0, t, signs), reference)
    y = rng.normal(size=len(x)) * 100
    np.testing.assert_allclose(s.surface(x, -y, t), s.surface(x, y, t, -1), atol=1e-10)
    assert not np.allclose(s.surface(x, y, t, 1), s.surface(x, y, t, -1))


def test_reference_and_wave_contract():
    s = packet()
    grid = np.arange(64) * s.box / 64
    assert 4 * s.surface(grid[:, None], grid[None, :], -30).std() == pytest.approx(
        s.hs, abs=1e-11
    )
    assert highest([-4, 0, 1, 2, 0, -1, 2, -5]) == (2, 6, 3.0)
    assert highest([-2, 2, -1]) == (0, 0, 0.0)
    t = np.arange(-18, 18.01, 0.125)
    assert highest(s.surface(0, s.target, t))[2] > 8 > highest(s.surface(0, s.target, t, -1))[2]
    assert np.count_nonzero(catalogue(s, t)[1] >= 2) == 37


def test_exact_support_vs_exhaustive_sign_search():
    rng = np.random.default_rng(712)
    e, o = rng.normal(size=22), rng.normal(size=(22, 8))
    traces = e + sign_table(8) @ o.T
    upper, _, w = worst_range(e, o)
    assert upper == pytest.approx(np.ptp(traces, axis=1).max())
    assert np.ptp(e + o @ w) == pytest.approx(upper)
    result = ordered_drop(e, o)
    exact = max(
        (tr[i] - tr[j] for tr in traces for i, j in itertools.combinations(range(len(e)), 2))
    )
    assert result["upper"] == pytest.approx(exact)
    assert max(highest(tr)[2] for tr in traces) <= exact + 1e-9


def test_history_discrimination_is_tight():
    signs = sign_table(6)
    a = np.random.default_rng(6302).normal(size=(11, 6))
    labels = signs.sum(1) > 0
    radius, (i, j) = distinguish(a, signs, labels)
    assert labels[i] and not labels[j]
    midpoint = a @ (signs[i] + signs[j]) * 0.5
    assert np.max(np.abs(a @ signs[i] - midpoint)) == pytest.approx(radius)
    assert np.max(np.abs(a @ signs[j] - midpoint)) == pytest.approx(radius)
    assert radius == pytest.approx(
        0.5 * min(np.max(abs(a @ (p - n))) for p in signs[labels] for n in signs[~labels])
    )


def test_observation_bounds_enclose_all_compatible_worlds():
    rng = np.random.default_rng(4)
    s = sign_table(6)
    a = rng.normal(size=(8, 6))
    e, o = rng.normal(size=50), rng.normal(size=(50, 6))
    report = a @ s[5] + rng.uniform(-0.05, 0.05, 8)
    budgets = [0.05, 0.5, 4, 12]
    bands = envelopes(e, o, a, report, budgets)
    previous = None
    for (lo, hi), d in zip(bands, budgets, strict=True):
        if previous:
            assert np.all(lo <= previous[0] + 1e-10)
            assert np.all(hi >= previous[1] - 1e-10)
        previous = lo, hi
        verdict = decision(lo, hi, 3)
        feasible = s[np.max(abs(s @ a.T - report), axis=1) <= d]
        for signs in feasible:
            z = e + o @ signs
            assert np.all(z >= lo) and np.all(z <= hi)
            assert verdict["lower_wave"] - 1e-8 <= highest(z)[2] <= verdict["upper_drop"] + 1e-8
    with pytest.raises(ValueError):
        envelopes(e, o, a, report, [-1])


def test_free_surface_rhs_and_linear_convergence():
    s = packet()
    z = FreeSurface(64, s.box, 1).initial(s, -2)
    h = np.fft.irfft2(z[0])
    grid = np.arange(64) * s.box / 64
    np.testing.assert_allclose(h, s.surface(grid[None, :], grid[:, None], -2), atol=1e-11)
    errors = []
    for dt in (0.5, 0.25):
        r, _ = propagate(s, size=64, dt=dt, start=-2, end=2, order=1)
        errors.append(np.max(abs(r["trace"] - s.surface(0, s.target, r["times"]))))
    assert errors[1] < errors[0] / 10


def test_cubic_solver_preserves_reflection_and_mean():
    s = packet()
    solver = FreeSurface(64, s.box, 3)
    z = solver.initial(s, 0)
    assert np.all(solver.rhs(z)[:, 0, 0] == 0)
    a, line1 = propagate(s, size=64, dt=0.125, start=-1, end=1)
    b, line2 = propagate(s, -1, size=64, dt=0.125, start=-1, end=1)
    assert np.max(abs(line1 - line2)) < 1e-12
    assert abs(a["energy_change"]) < 1e-4
    assert not np.allclose(a["trace"], b["trace"])
    with pytest.raises(ValueError):
        FreeSurface(32, s.box, 3).initial(s, 0)


def test_equal_energy_launch_enclosures():
    s = packet()
    assert np.allclose(change(s, np.full(48, 0.4)).surface(5, 6, 0), s.surface(5, 6, -0.4))
    rng = np.random.default_rng(712)
    t = np.arange(-18, 18.001, 0.05)
    for limit in [0.0, 0.25, 0.6]:
        moved = change(s, rng.uniform(-limit, limit, 48))
        lower = lower_bound(s, limit, -0.625, -5.5)
        assert np.ptp(moved.surface(0, s.target, t)) >= lower - 1e-10
        bound = rectangle(moved, spacing=6.0, dt=0.25)
        pos = rng.uniform(-12.0, 12.0, size=(22, 1))
        assert np.ptp(moved.surface(pos, s.target - pos, t), axis=1).max() <= bound["upper"]
    assert np.array_equal(replace(s, phase=np.zeros(48)).amplitude, s.amplitude)
