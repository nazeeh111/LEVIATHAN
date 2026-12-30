"""Optimize a finite-time wave forecast for a range of target positions."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from threadpoolctl import threadpool_limits

from .records import digest, read, save, serialize
from .recovery import CAP, LAYOUTS, MODES, SIDE, K, dictionary, direct, functional, gram

COARSE = np.linspace(60.0, 84.0, 9)
FINE = np.linspace(60.0, 84.0, 97)
DURATIONS = (180, 600)
NOISE = 0.01 * np.sqrt(2.0)
STARTS = ("difference_set", "nearby", "shifted")


def blind(offset):
    """Exact norm of the unresolved columns of the shifted uniform array."""
    m = np.arange(1, MODES + 1)
    n = np.array([4, 8, 12])
    omega = np.sqrt(9.81 * K * np.hypot(m[:, None], n))
    return CAP * np.sqrt(
        np.sum(4 * np.sin(K * n * offset) ** 2 * abs(1 - np.exp(5j * omega)) ** 2)
    )


def geometry(y, samples):
    """Produce the finite Gram and exact partial derivatives with respect to row offsets."""
    z = gram([0.0], samples)
    _, ell, _ = dictionary()
    change = 1j * K * (ell[None, :] - ell[:, None])
    contributions = np.exp(y[:, None, None] * change) / len(y)
    derivatives = z[None, :, :, :] * (change * contributions)[:, None, :, :]
    return z * contributions.sum(0), derivatives


def batch(y, samples, points=COARSE):
    """The envelope derivative uses the maximizing field, not derivatives of eigenvectors."""
    c = np.stack([functional(y=p) for p in points], axis=2)
    g, jac = geometry(np.asarray(y), samples)
    values, vec = np.linalg.eigh(g)
    small = vec.conj().transpose(0, 2, 1) @ c
    power = abs(small) ** 2
    a = 1 / CAP**2
    b = np.maximum(values[:, :, None], 0.0) / NOISE**2
    lo, hi = np.zeros(len(points)), np.ones(len(points))
    for _ in range(44):
        w = (lo + hi) * 0.5
        inv = (1 - w) * a + w * b
        derivative = np.sum(power * (a - b) / inv**2, axis=(0, 1))
        lo = np.where(derivative < 0, w, lo)
        hi = np.where(derivative < 0, hi, w)
    weight = lo
    q = (1 - weight) * a + weight * b
    support = np.sqrt(np.sum(power / q, axis=(0, 1)))
    p = vec @ (small / q)
    mv = jac @ p
    grad = np.sum(p.conj() * mv, axis=(1, 2)).real.T
    grad *= -weight[:, None] / (2 * NOISE**2 * support[:, None])
    return support, grad, weight, p


def plan(start, samples):
    """An epigraph search, with row offsets expressed in radians for scaling."""
    prev = None
    answer = None

    def query(vector):
        nonlocal prev, answer
        if prev is None or not np.array_equal(prev, vector[:-1]):
            prev = vector[:-1].copy()
            answer = batch(prev / K, samples)[:2]
        return answer

    init = np.r_[np.asarray(start) * K, 0.0]
    init[-1] = max(query(init)[0])

    def constraint(vec):
        return vec[-1] - query(vec)[0]

    def gradient(vec):
        return np.column_stack([-query(vec)[1] / K, np.ones(len(COARSE))])

    optimum = minimize(
        lambda x: x[-1],
        init,
        jac=lambda x: np.r_[np.zeros(4), 1.0],
        method="SLSQP",
        constraints=[dict(type="ineq", fun=constraint, jac=gradient)],
        options={"maxiter": 100, "ftol": 1e-8},
    )
    rows = optimum.x[:-1] / K
    rows = np.sort((rows + SIDE / 2) % SIDE - SIDE / 2)
    # Only the final offsets and independently recomputed criterion matter.
    value = batch(rows, samples)[0]
    return dict(
        rows=rows,
        score=value.max(),
        before=init[-1],
        iterations=optimum.nit,
        converged=bool(optimum.success),
        message=optimum.message,
    )


def check_grid(rows, n, points=FINE):
    """Evaluate independent lower witnesses and decoder residuals on literal samples."""
    support, _, w, p = batch(rows, n, points)
    t = direct(rows, n)
    c = np.stack([functional(y=y) for y in points], axis=2)
    data = t @ p
    lower = np.sum((c.conj() * p).real, axis=(0, 1)) / np.maximum(
        np.linalg.norm(p, axis=(0, 1)) / CAP, np.linalg.norm(data, axis=(0, 1)) / NOISE
    )
    decoder = data * (w / NOISE**2)
    residual = c - t.conj().transpose(0, 2, 1) @ decoder
    upper = CAP * np.linalg.norm(residual, axis=(0, 1)) + NOISE * np.linalg.norm(
        decoder, axis=(0, 1)
    )
    if np.max(abs(upper - lower)) > 1e-5 or np.max(abs(support - lower)) > 1e-5:
        raise ArithmeticError("Inconsistent moving-target bounds")
    # For each input, multilinearly interpolate the two scalar estimates.
    # The second derivative of c has the same norm at every y.
    _, ell, _ = dictionary()
    secant = (
        CAP * np.linalg.norm(functional() * (K * ell) ** 2) * np.max(np.diff(points)) ** 2 / 8
    )
    return dict(
        lower=lower,
        upper=upper,
        maximum=upper.max(),
        where=points[upper.argmax()],
        remainder=secant,
        continuous=upper.max() + secant,
        lower_max=lower.max(),
        center=upper[len(points) // 2],
    )


def study(progress=print):
    layouts = {k: y for k, y in LAYOUTS.items() if len(y) == 4}
    proposals = {}
    results = {}
    with threadpool_limits(limits=1):
        for n in DURATIONS:
            name = "design_" + str(n)
            trials = {}
            for key in STARTS:
                item = plan(layouts[key], n)
                progress(f"{name} from {key}: {item['score']:.6f} m, {item['converged']}")
                trials[key] = item
            selected = min(trials, key=lambda k: trials[k]["score"])
            proposals[name] = dict(trials=trials, selected=selected)
            layouts[name] = trials[selected]["rows"]
        for name, y in layouts.items():
            results[name] = {}
            for n in DURATIONS:
                item = check_grid(y, n)
                results[name][str(n)] = item
                progress(
                    f"{name} {n} s, worst {item['lower_max']:.6f} to {item['continuous']:.6f} m"
                )
    return dict(
        design=digest(Path(__file__)),
        recovery=digest(Path(__file__).with_name("recovery.py")),
        predictions=results,
        proposals=proposals,
        locations=layouts,
        targets=FINE,
        train=COARSE,
        blind=[blind(y - 72) for y in FINE],
        noise=NOISE / np.sqrt(2.0),
        durations=DURATIONS,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("runs/design.json"))
    path = p.parse_args().out
    result = study()
    if path.exists() and serialize(read(path)) != serialize(result):
        raise ValueError("Destination occupied")
    if not path.exists():
        save(path, result)
