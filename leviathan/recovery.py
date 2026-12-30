"""Worst-case recovery of one signed height difference over a continuous amplitude ball.

Independent of the grouped phase catalogue. Spatial and temporal frequencies
are fixed, but all complex modal amplitudes are free. The lower and upper
witnesses allow an independent check of the numerical solution at each setting.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .records import digest, read, save, serialize

SIDE = 1152.0
K = 2 * np.pi / SIDE
MODES = 12
CAP = np.sqrt(2.0)
TIMES = (46, 180, 600, 1800)
ERRORS = (0.001, 0.01, 0.05, 0.10)
BASE = SIDE / 26
LAYOUTS = {
    "single": [0.0],
    "parallel": [0.0, BASE],
    "difference_set": [0.0, BASE, 3 * BASE, -4 * BASE],
    "uniform": [0.0, 144.0, 288.0, 432.0],
    # Added after the first comparison. Same aliases but the target is a visible functional.
    "shifted": [216.0, 360.0, 504.0, 648.0],
    "nearby": [0.0, BASE, 2 * BASE, 3 * BASE],
}


def spectral_geometry(y, max_index=MODES):
    """Normalized smallest singular value for each resolvable signed pair."""
    y = np.asarray(y, float)
    if y.ndim != 1 or not y.size or not np.isfinite(y).all():
        raise ValueError("Expected finite cross offsets")
    r = np.arange(1, max_index + 1)
    corr = abs(np.exp(2j * K * r[:, None] * y).mean(1))
    singular = np.sqrt(np.maximum(0, 1 - corr))
    return dict(coherence=corr, minimum=singular.min(), singular=singular)


def dictionary(modes=MODES):
    if not isinstance(modes, int) or not 1 <= modes <= MODES:
        raise ValueError("Choose one through twelve indices per axis")
    m = np.arange(1, modes + 1)
    signed = np.r_[-m, m]
    ell = np.tile(signed, 2)
    omega = np.sqrt(9.81 * K * np.hypot(m[:, None], ell))
    angular = omega * np.repeat([-1, 1], len(signed))
    return m, ell, angular


def direct(y, samples, modes=MODES):
    """A coefficient per nonzero along-line index after a spatial Fourier transform."""
    _, ell, w = dictionary(modes)
    t = np.arange(-29 - samples, -29)
    p = np.exp(1j * K * np.outer(y, ell))
    q = np.exp(1j * t[None, :, None] * w[:, None, :])
    return (q[:, :, None, :] * p).reshape(modes, -1, len(ell)) / np.sqrt(len(y) * samples)


def gram(y, samples, modes=MODES):
    """Block Gram from a geometric sum. Time ends at −30 s, inclusive."""
    y = np.asarray(y, float)
    if (
        not isinstance(samples, int)
        or samples < 1
        or y.ndim != 1
        or len(y) < 1
        or not np.isfinite(y).all()
    ):
        raise ValueError("Need finite rows and a positive observation count")
    _, ell, w = dictionary(modes)
    diff = w[:, None, :] - w[:, :, None]
    center = -30 - (samples - 1) / 2
    temporal = (
        np.exp(1j * diff * center)
        * np.sinc(diff * samples / (2 * np.pi))
        / np.sinc(diff / (2 * np.pi))
    )
    p = np.exp(1j * K * np.outer(y, ell))
    return temporal * (p.conj().T @ p / len(y))


def functional(x=0.0, y=72.0, t=0.0, u=5.0, modes=MODES):
    """The signed drop is Re(c* b)."""
    m, ell, w = dictionary(modes)
    phase = K * (m[:, None] * x + ell * y)
    return np.exp(-1j * phase) * (np.exp(-1j * w * t) - np.exp(-1j * w * u))


def solve(matrix, target, noise, cap=CAP):
    """Dual estimator and feasible indistinguishable pair for two Euclidean balls.

    The interpolation weight is found via monotone bisection on the derivative
    of the squared support bound. No inverse singular values are needed unless
    only the measurement constraint is active.
    """
    if (
        noise <= 0
        or not np.isfinite(noise)
        or cap <= 0
        or not np.isfinite(cap)
        or matrix.ndim != 3
        or matrix.shape[:2] != target.shape
        or matrix.shape[1] != matrix.shape[2]
        or not np.isfinite(matrix).all()
        or not np.isfinite(target).all()
        or np.linalg.norm(target) == 0
    ):
        raise ValueError("Require finite, nonzero target, positive noise and compatible Gram")
    if not np.allclose(matrix, matrix.swapaxes(1, 2).conj(), atol=1e-11, rtol=0):
        raise ValueError("Expected Hermitian blocks")
    vals, vec = np.linalg.eigh(matrix)
    if vals.min() < -1e-10:
        raise ValueError("Nonpositive Gram")
    return from_eigen(np.maximum(vals, 0.0), vec, target, noise, cap)


def from_eigen(vals, vec, target, noise, cap=CAP):
    c = (vec.conj().swapaxes(1, 2) @ target[:, :, None]).squeeze(-1)
    energy = abs(c) ** 2
    a = 1 / cap**2
    b = vals / noise**2
    left, right = 0.0, 1.0
    for _ in range(60):
        z = (left + right) / 2
        if z == left or z == right:
            break
        q = (1 - z) * a + z * b
        deriv = np.sum(energy * (a - b) / q**2)
        if deriv < 0:
            left = z
        else:
            right = z
    weight = left
    q = (1 - weight) * a + weight * b
    optimum = np.sqrt(np.sum(energy / q))
    proposal = (vec @ (c / q)[:, :, None]).squeeze(-1)
    hidden = proposal / optimum
    # Estimator applied to data h is Re[ (T estimator)* h ].
    estimator = proposal * (weight / noise**2)
    return dict(weight=weight, objective=optimum, hidden=hidden, estimator=estimator)


def verify(operator, target, solution, noise, cap=CAP):
    """Recompute the two witnesses on literal samples without the Gram summation."""

    def obs(z):
        return (operator @ z[:, :, None]).squeeze(-1)

    hidden = solution["hidden"]
    energy = np.linalg.norm(hidden)
    discrepancy = np.linalg.norm(obs(hidden))
    factor = max(energy / cap, discrepancy / noise, 1.0)
    feasible = hidden / factor
    low = np.vdot(target, feasible).real
    weights = obs(solution["estimator"])
    corr = (operator.conj().swapaxes(1, 2) @ weights[:, :, None]).squeeze(-1)
    upper = cap * np.linalg.norm(target - corr) + noise * np.linalg.norm(weights)
    if low > upper + 1e-8 or upper - low > 2e-6 * max(1.0, upper):
        raise ArithmeticError(f"Witness discrepancy: {low} to {upper}")
    return dict(
        lower=low,
        upper=upper,
        weight=solution["weight"],
        signal_rms=np.linalg.norm(feasible) / np.sqrt(2),
        reading_rms=np.linalg.norm(obs(feasible)) / np.sqrt(2),
    )


def field(b, x, y, t):
    """Physical surface at broadcast-compatible coordinates."""
    m, ell, w = dictionary(b.shape[0])
    x, y, t = np.broadcast_arrays(x, y, t)
    phase = (
        K * (x[..., None, None] * m[:, None] + y[..., None, None] * ell)
        + t[..., None, None] * w
    )
    return np.real(np.sum(np.exp(1j * phase) * b, axis=(-2, -1)))


def study(progress=print):
    target = functional()
    grid = {}
    with threadpool_limits(limits=1):
        for key, y in LAYOUTS.items():
            rows = []
            for n in TIMES:
                vals, vec = np.linalg.eigh(gram(y, n))
                measured = direct(y, n)
                tests = []
                for error in ERRORS:
                    noise = error * np.sqrt(2.0)
                    solution = from_eigen(np.maximum(vals, 0.0), vec, target, noise)
                    tests.append(verify(measured, target, solution, noise))
                rows.append(tests)
                progress(f"{key}, {n} epochs. 1 cm error gives {tests[1]['upper']:.6f} m")
            grid[key] = dict(y=y, spectral=spectral_geometry(y), tests=rows)
    return dict(
        method=digest(Path(__file__)),
        side=SIDE,
        modes=MODES,
        times=TIMES,
        errors=ERRORS,
        layout=grid,
        prior_only=CAP * np.linalg.norm(target),
        end=-30,
        point=[0, 72],
        future=[0, 5],
        gauges_per_row=25,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("runs/recovery.json"))
    path = parser.parse_args().out
    result = study()
    if path.exists() and serialize(read(path)) != serialize(result):
        raise ValueError("Existing output differs")
    if not path.exists():
        save(path, result)
