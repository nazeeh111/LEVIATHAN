"""Stress tests and a second experiment to make power contrasts measurable.

Matching a launch with its complex conjugate implements time reversal in the
lossless envelope equation. The diagnostic uses measured intensities only.
"""

from __future__ import annotations

import numpy as np

from .envelope import Medium, evolve, grid, numbers, paired_images, pulses
from .scientist import DT, LEVELS, experiment, identify, kernels, library, pool


def conjugate_images(x, a, levels, medium, interval=0.025, frames=13, phase_error=0.0):
    lo, hi = levels
    pair = np.stack([np.sqrt(lo) * a, np.sqrt(hi) * a * np.exp(1j * phase_error * np.cos(x))])
    initial = np.stack([pair, pair.conj()])
    return abs(evolve(x, initial, medium, interval, frames, substeps=10)) ** 2


def weights(time, degree=2):
    """Minimum-norm stencil cancelling even orders up to 2 degree.

    The difference at launch is identically zero for matched profiles.
    """
    t = np.asarray(time)
    if t[0] != 0 or np.any(np.diff(t) <= 0) or not 1 <= degree < len(t):
        raise ValueError("Expected increasing times from zero and a valid degree")
    mat = np.column_stack([(t / t[-1]) ** (2 * k) for k in range(1, degree + 1)])
    return 2 * np.linalg.pinv(mat)[0] / t[-1] ** 2


def coupled_experiment(x, images, levels, interval=0.025, degree=2):
    """images axes are time, conjugate, power, profile, position."""
    if images.ndim != 5 or images.shape[1:3] != (2, 2) or images.shape[-1] != len(x):
        raise ValueError("Check conjugate image dimensions")
    lo, hi = levels
    time = np.arange(len(images)) * interval
    z = images.mean(axis=1)
    rho = (z[0, 0] / lo + z[0, 1] / hi) / 2
    diff = (z[:, 1] / hi - z[:, 0] / lo) / (hi - lo)
    response = np.einsum("i,ijk->jk", weights(time, degree), diff)
    return library(x, rho, levels), (response @ kernels(x)[0].T).ravel()


def inverse_estimate(x, images, times, degree=5):
    """One launch, no phase replay. Project out unknown constant flux.

    Uses a fitted temporal derivative, periodic data and strictly positive
    intensity. Returns the dispersion × cubic coefficient product, not either
    factor in isolation. No phase, phase derivative or true flux is supplied.
    """
    images = np.asarray(images)
    if images.ndim != 2 or images.shape != (len(times), len(x)) or np.min(images) <= 1.0e-5:
        raise ValueError("A positive resolved background is required")
    if times[0] != 0 or np.any(np.diff(times) <= 0) or degree >= len(times) or degree < 2:
        raise ValueError("Time fit needs increasing samples from the launch")
    time_basis = np.vander(times / times[-1], degree + 1, increasing=True)
    coeff = np.linalg.lstsq(time_basis, images, rcond=None)[0]
    rho = images[0]
    velocity = coeff[1] / times[-1]
    accel = 2 * coeff[2] / times[-1] ** 2
    k = numbers(x)
    rx = np.fft.ifft(np.fft.fft(rho) * (1j * k)).real
    flux = np.zeros_like(k, dtype=complex)
    flux[1:] = -np.fft.fft(velocity)[1:] / (1j * k[1:])
    j = np.fft.ifft(flux).real
    # Periodic low-frequency windows are a well-conditioned test basis.
    freqs = np.arange(1, 25) * k[1]
    theta = freqs[:, None] * x
    w = np.vstack([np.cos(theta), np.sin(theta)]) / len(x)
    modes = np.tile(freqs, 2)[:, None]
    d2 = -(modes**2) * w
    d4 = modes**4 * w
    nuisance = np.column_stack(
        [d2 @ (rx * rx / rho) - d4 @ rho, d2 @ (2 * j / rho), d2 @ (1 / rho)]
    )
    v = d2 @ (rho * rho)
    q = v - nuisance @ np.linalg.lstsq(nuisance, v, rcond=1.0e-9)[0]
    sensitivity = np.linalg.norm(q)
    if sensitivity < 1.0e-7 or sensitivity < 0.001 * np.linalg.norm(v):
        return dict(status="unresolved", sensitivity=sensitivity, estimate=None)
    observed = w @ accel - d2 @ (j * j / rho)
    return dict(
        status="resolved",
        sensitivity=sensitivity,
        estimate=-float(q @ observed / (q @ v)),
        fraction=sensitivity / np.linalg.norm(v),
    )


def coefficient(pair, index=20):
    a, y = pair
    col = a[:, index]
    return float(col @ y / (col @ col))


def phase_blind(seed=11863):
    x = grid()
    times = np.linspace(0, 0.05, 11)
    rng = np.random.default_rng(seed)
    a = pulses(x, 10, seed)
    # A nonzero carrier with random winding makes the omitted mean current nontrivial.
    waves = rng.integers(-5, 6, size=(len(a), 1))
    initial = (1.35 + 0.42 * a) * np.exp(1j * waves * numbers(x)[1] * x)
    rows = []
    for medium in [
        Medium(0.5, 1.0),
        Medium(0.75, -0.6),
        Medium(0.35, 0.0),
        Medium(0.5, 1.0, -0.25),
    ]:
        images = abs(evolve(x, initial, medium, times[1], len(times), substeps=6)) ** 2
        test = [inverse_estimate(x, images[:, i], times) for i in range(len(initial))]
        values = np.array([r["estimate"] for r in test if r["status"] == "resolved"])
        expected = medium.dispersion * medium.cubic
        rows.append(
            dict(
                expected=expected,
                quintic=medium.quintic,
                estimates=values,
                max_error=float(abs(values - expected).max()) if len(values) else None,
                resolved=len(values),
                n=len(initial),
            )
        )
    plane = inverse_estimate(x, np.ones((len(times), len(x))), times)
    return dict(rows=rows, plane=plane)


def lattice(x, u, v, levels, gamma=0.38, dt=DT):
    """Dimensionless periodic chain of unit masses and hardening local springs.

    q'' = c² Δq − q − gamma q³. Integrated by velocity Verlet. Only q² is observed.
    """
    h = dt / 24
    q = np.sqrt(levels)[:, None, None] * u[None]
    p = np.sqrt(levels)[:, None, None] * v[None]

    def acceleration(z):
        lap = (np.roll(z, -1, -1) + np.roll(z, 1, -1) - 2 * z) / (x[1] - x[0]) ** 2
        return 0.16 * lap - z - gamma * z**3

    rows = [q * q]
    for _ in range(4):
        for _ in range(24):
            p += h / 2 * acceleration(q)
            q += h * p
            p += h / 2 * acceleration(q)
        rows.append(q * q)
    return np.array(rows)


def transfer(seed=278):
    """Test whether the same change to an experiment has the same local law."""
    from .scientist import assess, frames

    x = grid()
    a = pulses(x, 20, seed)
    first, second = (0.5, 1.5), (1.0, 2.2)
    water = identify(
        *pool(frames(x, a[:6], Medium(), first), frames(x, a[6:12], Medium(), second))
    )

    def trial(fields, levels):
        return experiment(x, lattice(x, fields.real, fields.imag, levels), levels)

    law = identify(*pool(trial(a[:6], first), trial(a[6:12], second)))
    test = trial(a[12:], (0.63, 1.26))
    return dict(
        n=8, transfer=assess(water, test), replacement=law, retest=assess(law, test), gamma=0.38
    )


def robustness(seed=7019, reps=32):
    """Use unseen profiles for a redesign after the fragile five-frame pilot."""
    x = grid()
    rng = np.random.default_rng(seed)
    a = pulses(x, 12, seed)
    levels = LEVELS
    dt = 0.025
    short = paired_images(x, a, levels, Medium())
    long = conjugate_images(x, a, levels, Medium())
    mismatch = conjugate_images(x, a, levels, Medium(), phase_error=0.3)
    rows = []
    for scale in [0.0, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2]:
        observations = []
        for _ in range(reps if scale else 1):
            z = short + rng.normal(0, scale, size=short.shape)
            b = long + rng.normal(0, scale, size=long.shape)
            observations.append(
                [
                    coefficient(experiment(x, z, levels)),
                    coefficient(coupled_experiment(x, b, levels, dt)),
                ]
            )
        methods = {}
        for name, array in zip(("forward", "conjugate"), np.array(observations).T, strict=True):
            methods[name] = dict(
                median=np.median(array),
                rmse=np.mean((array + 0.5) ** 2) ** 0.5,
                lower=np.quantile(array, 0.025),
                upper=np.quantile(array, 0.975),
                correct_sign=np.mean(array < 0),
            )
        rows.append(dict(sigma=scale, **methods))
    # Re-run unconstrained selection with images from two distinct launch powers.
    new = []
    for pair in (levels, (1.0, 2.2)):
        z = conjugate_images(x, pulses(x, 16, seed + len(new) + 1), pair, Medium())
        new.append(coupled_experiment(x, z + rng.normal(0, 0.001, size=z.shape), pair, dt))
    solution = identify(*pool(*new), max_terms=1)
    return dict(
        seed=seed,
        replicates=reps,
        profiles=len(a),
        levels=levels,
        errors=rows,
        coefficient_under_phase_error=coefficient(coupled_experiment(x, mismatch, levels, dt)),
        noisy_selection=solution,
        stencil=weights(np.arange(long.shape[0]) * dt),
        single_launch=phase_blind(),
        structure=transfer(),
    )
