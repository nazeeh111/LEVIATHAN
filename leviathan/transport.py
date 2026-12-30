"""Linear projections with dispersive and empirical wave covariances.

The only inputs are an ordered block of prior signals and the instrument
positions estimated from it. Target values are never passed to this module.
"""

from __future__ import annotations

import numpy as np
from scipy.linalg import solve

LEADS = np.array([2, 5, 10, 15])
RATE = 2
HISTORY = 120 * RATE
LAGS = 32
REGULARIZATION = 0.15
WEIGHT = 0.75
DEPTH = 95.0
FREQUENCY = np.arange(9, 81) / 200.0
OMEGA = 2 * np.pi * FREQUENCY
BEARINGS = np.arange(36) * np.pi / 18
DIRECTIONS = np.column_stack((np.cos(BEARINGS), np.sin(BEARINGS)))
Z = 0


def dispersion(omega, depth=DEPTH):
    """Solve g k tanh(k d) = omega^2 for positive k via Newton iteration."""
    omega = np.asarray(omega)
    if np.any(omega <= 0) or depth <= 0:
        raise ValueError("Positive frequencies and depth required")
    rhs = omega**2 / 9.81
    k = np.maximum(rhs, np.sqrt(rhs / depth))
    for _ in range(8):
        th = np.tanh(k * depth)
        k -= (k * th - rhs) / (th + depth * k * (1 - th**2))
    if not np.allclose(k * np.tanh(k * depth), rhs, rtol=1e-10, atol=0):
        raise ArithmeticError("Dispersion solver did not converge")
    return k


def observed_power(block):
    """Estimate a smooth directional density from heave-velocity co-spectra.

    Input uses metres and metres per second. East and north velocities must
    retain their relative scale to estimate a direction.
    """
    n = 60 * RATE
    tapers = np.hanning(n)
    at = np.arange(n) / RATE
    transform = np.exp(-1j * OMEGA[:, None] * at) * tapers
    frames = np.stack([block[a : a + n] for a in range(0, HISTORY - n + 1, n // 2)])
    frames -= frames.mean(1, keepdims=True)
    n_sensor = block.shape[1]
    coeff = transform @ frames.transpose(1, 0, 2, 3).reshape(n, -1)
    coeff = coeff.reshape(len(OMEGA), 3 * n_sensor, 3)
    heave = coeff[:, :, Z]
    vel = coeff[:, :, 1:]
    variance = (abs(heave) ** 2).sum(1)
    kinetic = (abs(vel) ** 2).sum((1, 2))
    if np.sum(variance) <= 0:
        raise ValueError("Need varying heave")
    cross = (heave[:, :, None].conj() * vel).real.sum(1)
    r = cross / np.sqrt(np.maximum(variance * kinetic, 1e-24))[:, None]
    strength = np.minimum(np.linalg.norm(r, axis=1), 0.995)
    concentration = np.minimum(25, strength * (2 - strength**2) / (1 - strength**2))
    direction = cross / np.maximum(np.linalg.norm(cross, axis=1, keepdims=True), 1e-12)
    density = np.exp(concentration[:, None] * (direction @ DIRECTIONS.T))
    # Retain 3% isotropic power. Finite data cannot rule out counter-propagation.
    density = 0.97 * density / density.sum(1, keepdims=True) + 0.03 / len(BEARINGS)
    return density * (variance / variance.sum())[:, None]


def cross_spectrum(xy, power):
    """Cross spectra across all gauges and channels, normalized to unit variance."""
    xy = np.asarray(xy)
    k = dispersion(OMEGA)
    phase = k[:, None, None] * (DIRECTIONS @ (xy - xy[:1]).T)[None, :, :]
    factor = OMEGA / np.tanh(k * DEPTH)
    response = np.ones((len(k), len(BEARINGS), 3))
    response[:, :, 1:] = factor[:, None, None] * DIRECTIONS
    modes = np.exp(1j * phase)[:, :, :, None] * response[:, :, None, :]
    modes = modes.reshape(len(k), len(BEARINGS), -1) * np.sqrt(power[:, :, None])
    cross = modes.transpose(0, 2, 1) @ modes.conj()
    diagonal = np.sqrt(np.diagonal(cross.sum(0).real))
    return cross / (diagonal[:, None] * diagonal)


def physical(block, xy, ages=None):
    """Unit-variance moment matrices at observed and future phases."""
    f = cross_spectrum(xy, observed_power(block))
    channels = f.shape[1]
    lags = np.arange(LAGS)
    extent = LAGS + (int(np.max(ages)) if ages is not None else 0)
    shift = np.arange(-extent - RATE * max(LEADS), extent)
    basis = np.exp(-1j * OMEGA[None, :] * shift[:, None] / RATE)
    kernel = (basis @ f.reshape(len(OMEGA), -1)).real.reshape(-1, channels, channels)
    # Ages in half-second samples. The same phase difference enters the
    # observed covariance and the cross terms to unshifted future targets.
    if ages is not None:
        lag = (lags[:, None] + np.repeat(ages, 3)[None, :]).ravel()
        channel = np.tile(np.arange(channels), LAGS)
        g = kernel[lag[None, :] - lag[:, None] - shift[0], channel[:, None], channel[None, :]]
        c = kernel[-lag[:, None] - 1 - RATE * LEADS[None, :] - shift[0], channel[:, None], Z::3]
        return g, c.reshape(len(g), -1)
    # Row at -0.5*(lag+1), column at -0.5*(other+1) or +lead.
    gram = kernel[lags[None, :] - lags[:, None] - shift[0]]
    cross = kernel[-lags[:, None] - 1 - RATE * LEADS[None, :] - shift[0], :, Z::3]
    return (
        gram.transpose(0, 2, 1, 3).reshape(LAGS * channels, -1),
        cross.transpose(0, 2, 1, 3).reshape(LAGS * channels, -1),
    )


def empirical(block, ages=None, trim=0):
    """Direct multi-horizon regression pairs, with every outcome inside the past block."""
    ids = np.arange(LAGS - 1, len(block) - 1 - RATE * max(LEADS) - trim)
    x = block[ids[:, None] - np.arange(LAGS)[None, :]].reshape(len(ids), -1)
    at = ids[:, None] + 1 + RATE * LEADS[None, :]
    if ages is None:
        y = block[at, :, Z].reshape(len(ids), -1)
    else:
        if np.max(ages) > trim or np.min(ages) < 0 or not len(ids):
            raise ValueError("Insufficient paired history after accounting for sample ages")
        targets = at[:, :, None] + np.asarray(ages)[None, None, :]
        y = block[targets, np.arange(len(ages)), Z].reshape(len(ids), -1)
    return (x.T @ x) / len(x), (x.T @ y) / len(y)


def moments(physical_moments, empirical_moments):
    return tuple(
        WEIGHT * p + (1 - WEIGHT) * e
        for p, e in zip(physical_moments, empirical_moments, strict=True)
    )


def predict(pair, recent, take=None):
    g, c = pair
    if take is not None:
        g = g[np.ix_(take, take)]
        c = c[take]
        recent = recent[take]
    k = g + REGULARIZATION * np.eye(len(g))
    # One positive-definite solve, shared by every target and lead.
    return (solve(k, recent, assume_a="pos") @ c).reshape(len(LEADS), -1)


def forecasts(block, xy, hybrid_only=False):
    """Emit forecasts of displacement at all targets using exclusively prior samples."""
    block, xy = np.asarray(block, float), np.asarray(xy, float)
    if (
        block.ndim != 3
        or block.shape[0] != HISTORY
        or block.shape[2] != 3
        or xy.shape != (block.shape[1], 2)
        or not np.isfinite(block).all()
        or not np.isfinite(xy).all()
    ):
        raise ValueError("Need a complete two-minute, 2 Hz heave and velocity history")
    mean, std = block.mean(0), block.std(0)
    if np.any(std <= 1e-10):
        raise ValueError("A constant channel has no scale")
    signal = (block - mean) / std
    recent = signal[-LAGS:][::-1].reshape(-1)
    physics = physical(block, xy)
    observed = empirical(signal)
    pred = {"hybrid": predict(moments(physics, observed), recent)}
    if not hybrid_only:
        pred["physical"] = predict(physics, recent)
        pred["empirical"] = predict(observed, recent)
        pred["heave_array"] = predict(observed, recent, np.arange(0, len(recent), 3))
        for key in ["local", "local_motion", "local_physical"]:
            pred[key] = np.empty_like(pred["hybrid"])
        for j in range(len(xy)):
            take = np.arange(len(recent)).reshape(LAGS, len(xy), 3)[:, j]
            pred["local"][:, j] = predict(observed, recent, take[:, Z])[:, j]
            pred["local_motion"][:, j] = predict(observed, recent, take.ravel())[:, j]
            kernel = physical(block[:, j : j + 1], xy[j : j + 1])
            pred["local_physical"][:, j] = predict(kernel, recent[take.ravel()])[:, 0]
    result = {key: p * std[:, Z] + mean[:, Z] for key, p in pred.items()}
    if not hybrid_only:
        result["zero"] = np.zeros_like(result["hybrid"])
        result["persistence"] = np.broadcast_to(block[-1, :, Z], result["hybrid"].shape)
    return result
