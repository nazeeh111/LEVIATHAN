"""Certificates for a declared family of possible seas.

The ordered-drop bound applies to every independent sign. Further observations
give a deterministic bound, including bounded sensor errors, via a dual
inequality. No distribution over the candidate seas is required.
"""

from __future__ import annotations

import numpy as np

from .twins import highest, packet


def ordered_drop(even, odd):
    """Exact worst earlier-to-later sampled drop and a constructive phase witness."""
    if len(even) < 2 or odd.ndim != 2 or len(even) != len(odd):
        raise ValueError("Need at least two samples")
    best = -np.inf
    for i in range(len(even) - 1):
        delta = even[i] - even[i + 1 :] + abs(odd[i] - odd[i + 1 :]).sum(1)
        j = int(delta.argmax())
        if delta[j] > best:
            best = float(delta[j])
            pair = (i, i + 1 + j)
    signs = np.where(odd[pair[0]] >= odd[pair[1]], 1, -1)
    witness = even + odd @ signs
    lower = highest(witness)[2]
    return dict(
        upper=best,
        lower=lower,
        exact=bool(abs(lower - best) < 1.0e-8),
        pair=pair,
        assignment=signs,
    )


def instruments(sea, positions, observed):
    """Observation rows for a set of sensors, after subtracting known even modes."""
    return np.vstack([sea.components(x, y, observed)[1] for x, y in positions])


def inverse_weights(a, odd, noise, penalty=1.0):
    # Ridge is just a way to choose a certificate. Any matrix is valid.
    u, s, vt = np.linalg.svd(a, full_matrices=False)
    reg = max(1.0e-7, noise * np.sqrt(len(a) / a.shape[1]) * penalty)
    return ((odd @ vt.T) * (s / (s**2 + reg**2))) @ u.T


def intervals(even, odd, a, measured, noise, *, penalty=1.0):
    """Enclose the unknown surface for any |measured - A s|∞ ≤ noise and |s|∞ ≤ 1."""
    if not np.isfinite(noise) or noise < 0 or not np.isfinite(measured).all():
        raise ValueError("Check observations and uniform absolute noise bound")
    w = inverse_weights(a, odd, noise, penalty)
    center = even + w @ measured
    radius = abs(odd - w @ a).sum(1) + noise * abs(w).sum(1)
    radius += 1.0e-9 * (1 + abs(w).sum(1))
    return center - radius, center + radius


def envelope(even, odd, a, measured, noise):
    return envelopes(even, odd, a, measured, [noise])[0]


def envelopes(even, odd, a, measured, budgets):
    if np.min(budgets) < 0 or not np.isfinite(budgets).all() or not np.isfinite(measured).all():
        raise ValueError("Measurements and nonnegative budgets must be finite")
    # The no-sensor branch also needs roundoff headroom. Without it a
    # sign-saturated BLAS dot can lie just outside a separately summed box.
    radius0 = np.sum(abs(odd), axis=1)
    reserve = (4 * odd.shape[1] + 8) * np.finfo(float).eps * (1 + abs(even) + radius0)
    lower = np.tile(even - radius0 - reserve, (len(budgets), 1))
    upper = np.tile(even + radius0 + reserve, (len(budgets), 1))
    # A fixed menu makes enclosures nested as the noise budget increases.
    u, s, vt = np.linalg.svd(a, full_matrices=False)
    for reg in (1.0e-7, 1.0e-5, 1.0e-4, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0):
        w = ((odd @ vt.T) * (s / (s**2 + reg**2))) @ u.T
        center = even + w @ measured
        radius = abs(odd - w @ a).sum(1) + np.outer(budgets, abs(w).sum(1))
        radius += 1.0e-9 * (1 + abs(w).sum(1))
        lower = np.maximum(lower, center - radius)
        upper = np.minimum(upper, center + radius)
    if np.any(upper + 1.0e-7 < lower):
        raise ValueError("Inconsistent with chosen model and error budget")
    return list(zip(lower, upper, strict=True))


def decision(lower, upper, hs):
    """Bound individual wave height using guaranteed and possible sign crossings."""
    worst = float(np.max(np.maximum.accumulate(upper)[:-1] - lower[1:]))
    # Guaranteed nonpositive before, positive after, and no possible intervening
    # upcrossing from the candidate crest to its following trough.
    before = np.maximum.accumulate(upper <= 0)
    after = np.maximum.accumulate((lower > 0)[::-1])[::-1]
    possible = np.r_[0, np.cumsum((lower[:-1] <= 0) & (upper[1:] > 0))]
    guaranteed = 0.0
    for i in np.flatnonzero(before & (lower > 0)):
        allowed = (possible[i + 1 :] == possible[i]) & after[i + 1 :] & (upper[i + 1 :] <= 0)
        if np.any(allowed):
            guaranteed = max(guaranteed, float(lower[i] - upper[i + 1 :][allowed].min()))
    return dict(
        upper_drop=max(worst, 0.0),
        lower_wave=guaranteed,
        confirms=bool(guaranteed >= 2 * hs),
        excludes=bool(worst < 2 * hs),
        max_width=np.max(upper - lower),
    )


def evaluate(sea=None):
    sea = sea or packet()
    future = np.arange(-18.0, 18.001, 0.125)
    even, odd = sea.components(0, sea.target, future)
    exact = ordered_drop(even, odd)
    observed = np.arange(-75.0, -29.9, 1.0)
    layouts = {
        "line": [(-96.0, 0.0)],
        "catalogue": [(-96.0, 138.0)],
        "pair": [(-320.0, 48.0), (-204.0, 96.0)],
        "fan": [(-400.0, 48.0), (-300.0, 102.0), (-218.0, 78.0), (-128.0, 138.0)],
        "curtain": [
            (x, y) for x in (-480.0, -330.0, -180.0, -30.0) for y in (36.0, 90.0, 144.0)
        ],
    }
    tests = []
    for name, positions in layouts.items():
        a = instruments(sea, positions, observed)
        budgets = [0.0, 0.001, 0.01, 0.03, 0.1]
        trials = [dict(error_m=v) for v in budgets]
        for world, s in (("A", 1), ("B", -1)):
            sign = np.full(len(sea.nx), s)
            bands = envelopes(even, odd, a, a @ sign, budgets)
            truth = even + odd @ sign
            for row, (lower, upper) in zip(trials, bands, strict=True):
                if np.max(lower - truth) > 1e-5 or np.max(truth - upper) > 1e-5:
                    raise ArithmeticError("Certificate lost the true input")
                result = decision(lower, upper, sea.hs)
                result["upper_drop"] = min(result["upper_drop"], exact["upper"])
                result["excludes"] = result["upper_drop"] < 2 * sea.hs
                row[world] = result
        tests.append(dict(name=name, positions=positions, results=trials))
    return dict(
        ordered=exact,
        layouts=tests,
        start=observed[0],
        end=observed[-1],
        window_start=future[0],
        window_end=future[-1],
    )
