"""Equal-energy counterfactual in an ideal directional wave tank.

Only phases change at launch. This is deliberately narrower than steering a
formed ocean wave. Every off-target diagnostic is kept, even when it worsens.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp

from .twins import highest, packet


def change(sea, delays):
    return replace(sea, phase=sea.phase + sea.omega * np.asarray(delays))


def coefficients(sea, positions, time):
    x, y = np.asarray(positions).T
    factor = 2 * sea.amplitude * np.cos(y[:, None] * sea.ky - sea.split)
    arg = x[:, None, None] * sea.kx - time[None, :, None] * sea.omega + sea.phase
    return factor[:, None, :] * np.exp(1j * arg)


def optimize(sea, positions, time, limit, seed=29):
    """Soft maximum over all sampled time differences at the protected gauges."""
    coef = coefficients(sea, positions, time)
    beta = 14.0

    def objective(delay):
        modes = coef * np.exp(1j * sea.omega * delay)
        z = modes.real.sum(2)
        high = logsumexp(beta * z, axis=1)
        low = logsumexp(-beta * z, axis=1)
        total = logsumexp(high + low)
        w = np.exp(high + low - total)
        slope = (np.exp(beta * z - high[:, None]) - np.exp(-beta * z - low[:, None])) * w[
            :, None
        ]
        grad = -sea.omega * np.einsum("st,stk->k", slope, modes.imag)
        penalty = 0.015
        return total / beta + penalty * np.mean(delay**2), grad + 2 * penalty * delay / len(
            delay
        )

    rng = np.random.default_rng(seed)
    trials = []
    for start in [np.zeros(len(sea.nx)), rng.uniform(-limit, limit, len(sea.nx))]:
        r = minimize(
            objective,
            start,
            jac=True,
            method="L-BFGS-B",
            bounds=[(-limit, limit)] * len(start),
            options={"ftol": 1.0e-11, "maxiter": 300},
        )
        if r.success:
            trials.append(r)
    if not trials:
        raise ArithmeticError("No converged launch solution")
    return min(trials, key=lambda item: item.fun).x


def stats(sea, positions, time):
    raw = sea.surface(positions[:, 0, None], positions[:, 1, None], time[None, :])
    i = np.argmax(np.ptp(raw, axis=1))
    # A twice differentiable function differs from its secant by at most M h²/8.
    curvature = np.sum(2 * sea.amplitude * sea.omega**2)
    interpolation = curvature * np.diff(time).max() ** 2 / 4
    return dict(
        drop=np.ptp(raw[i]),
        upper=np.ptp(raw[i]) + interpolation,
        target=highest(raw[0])[2],
        worst=positions[i],
        interpolation=interpolation,
    )


def lower_bound(sea, limit, t1, t2):
    """Unavoidable range at the selected target, even with independent delays."""
    m = coefficients(sea, np.array([[0, sea.target]]), np.array([t1, t2]))[0]
    v = m[0] - m[1]
    theta = abs(np.angle(v))
    return float(np.sum(abs(v) * np.cos(np.minimum(np.pi, theta + limit * sea.omega))))


def rectangle(sea, spacing=2.0, dt=0.125):
    """Upper bound on continuous-time excursions throughout a 24 m square.

    Trilinear interpolation is a convex combination of corner samples. At a
    fixed position, the weights on spatial corners agree at both selected
    times. Allow the sum of the three univariate secant errors at each time.
    """
    if spacing <= 0 or dt <= 0 or spacing > 24 or dt > 36:
        raise ValueError("Invalid mesh spacing")
    edge = np.linspace(-12, 12, 1 + int(np.ceil(24 / spacing)))
    time = np.linspace(-18, 18, 1 + int(np.ceil(36 / dt)))
    highest_range = 0.0
    where = None
    for offset in edge:
        z = sea.surface(edge[:, None], sea.target + offset, time)
        ranges = np.ptp(z, axis=1)
        if max(ranges) > highest_range:
            highest_range = float(max(ranges))
            where = (float(edge[ranges.argmax()]), float(sea.target + offset))
    error = 0.5 * np.sum(
        sea.amplitude
        * (
            (sea.kx**2 + sea.ky**2) * np.diff(edge).max() ** 2
            + sea.omega**2 * np.diff(time).max() ** 2
        )
    )
    return dict(
        grid_range=highest_range,
        where=where,
        remainder=error,
        upper=highest_range + error,
        cells=len(edge) - 1,
        steps=len(time) - 1,
        halfwidth=12.0,
    )


def survey(sea, modified):
    """Coarse spatial cost, including nearby and remote extremes."""
    time = np.arange(-34.0, 34.01, 0.5)
    grid = np.arange(-288.0, 288.1, 24.0)
    x, y = np.meshgrid(grid, grid)
    xyz = np.column_stack([x.ravel(), y.ravel()])
    out = []
    for world in [sea, modified]:
        heights = []
        for block in np.array_split(xyz, 25):
            z = world.surface(block[:, 0, None], block[:, 1, None], time)
            heights.extend(highest(row)[2] for row in z)
        out.append(np.array(heights))
    delta = out[1] - out[0]
    k = int(delta.argmax())
    return dict(
        grid=grid,
        before=out[0].reshape(x.shape),
        after=out[1].reshape(x.shape),
        increased=int((delta > 0).sum()),
        crossed_up=int(((out[0] < 2 * sea.hs) & (out[1] >= 2 * sea.hs)).sum()),
        crossed_down=int(((out[0] >= 2 * sea.hs) & (out[1] < 2 * sea.hs)).sum()),
        max_increase=delta[k],
        where=xyz[k],
        peaks=[float(a.max()) for a in out],
        dt=0.5,
        window=[-34, 34],
    )


def control(sea=None, progress=print, nonlinear=True):
    sea = sea or packet()
    positions = np.array(
        [(x, sea.target + y) for x in [0.0, -12.0, 12.0] for y in [0.0, -12.0, 12.0]]
    )
    design = np.arange(-18.0, 18.01, 0.25)
    check = np.arange(-18.0, 18.001, 0.0625)
    before = stats(sea, positions, check)
    z = sea.surface(0, sea.target, check)
    t1, t2 = check[z.argmax()], check[z.argmin()]
    results = []
    for limit in (0.25, 0.5, 0.75, 1.0, 1.25, 1.5):
        delay = optimize(sea, positions, design, limit)
        modified = change(sea, delay)
        outcome = stats(modified, positions, check)
        uniform = stats(change(sea, np.full(len(delay), limit)), positions, check)
        bound = lower_bound(sea, limit, t1, t2)
        results.append(
            dict(
                budget=limit,
                delays=delay,
                outcome=outcome,
                uniform=uniform,
                necessary=bound,
                rms=np.mean(delay**2) ** 0.5,
            )
        )
        progress(f"Timing cap {limit:.2f} s, worst range ≤ {outcome['upper']:.3f} m")
    # Choose the first sufficient cap on the stated grid, without claiming global optimality.
    hit = next((i for i, r in enumerate(results) if r["outcome"]["upper"] < 2 * sea.hs), None)
    selected = results[hit if hit is not None else -1]
    modified = change(sea, selected["delays"])
    region = rectangle(modified)
    error_room = max(0, 2 * sea.hs - region["upper"]) / (4 * np.sum(sea.amplitude * sea.omega))
    # Impossibility bracket for the stronger target of a whole-window range cap.
    low, high = 0.0, 1.5
    for _ in range(44):
        mid = (low + high) / 2
        if lower_bound(sea, mid, t1, t2) > 2 * sea.hs:
            low = mid
        else:
            high = mid
    rng = np.random.default_rng(991)
    random = []
    basis = coefficients(sea, positions, check)
    for _ in range(96):
        shuffle = rng.permutation(selected["delays"])
        raw = (basis * np.exp(1j * sea.omega * shuffle)).real.sum(2)
        random.append(float(np.ptp(raw, axis=1).max()))
    result = dict(
        hs=sea.hs,
        positions=positions,
        before=before,
        attempts=results,
        selected=hit,
        lag_tolerance=error_room,
        shuffle=random,
        rectangle=region,
        minimum_budget_lower=low,
        minimum_budget_upper=selected["budget"] if region["upper"] < 2 * sea.hs else None,
        survey=survey(sea, modified),
        pair=[t1, t2],
    )
    if nonlinear:
        from .euler import propagate

        check_trace, _ = propagate(modified, size=96, dt=0.125)
        result["nonlinear"] = check_trace
    return result
