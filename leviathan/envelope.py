"""A dimensionless envelope wave tank. Dynamics live outside the inference code."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Medium:
    dispersion: float = 0.5
    cubic: float = 1.0
    quintic: float = 0.0
    dissipation: float = 0.0


def grid(n=256, length=40.0):
    return np.arange(-n // 2, n // 2) * length / n


def numbers(x):
    return 2 * np.pi * np.fft.fftfreq(len(x), d=x[1] - x[0])


def pulses(x, n, seed, *, background=0.0):
    """Smooth superpositions, varying chirp, asymmetry, width and spectrum."""
    rng = np.random.default_rng(seed)
    width = rng.uniform(1.0, 2.6, size=(n, 1))
    loc = rng.uniform(-2.0, 2.0, size=(n, 1))
    phase = rng.uniform(-0.45, 0.45, size=(n, 1))
    a = np.exp(-(0.5 + 1j * phase) * ((x - loc) / width) ** 2)
    for sign in (-1, 1):
        r = (x - loc + sign * rng.uniform(1, 4, size=(n, 1))) / rng.uniform(
            1.0, 2.0, size=(n, 1)
        )
        arg = rng.uniform(-np.pi, np.pi, size=(n, 1)) + rng.normal(0, 0.55, size=(n, 1)) * x
        a += rng.uniform(0.1, 0.52, size=(n, 1)) * np.exp(-0.5 * r**2 + 1j * arg)
    a += background
    return a * rng.uniform(0.7, 1.2, (n, 1)) / np.max(abs(a), axis=1, keepdims=True)


def evolve(x, initial, medium, interval, frames, substeps=8):
    """Symmetric split-step Fourier evolution. Last axis is periodic space."""
    if substeps < 1 or frames < 1:
        raise ValueError("At least one frame and one substep required")
    dt = interval / substeps
    a = np.array(initial, dtype=complex, copy=True)
    if a.shape[-1] != len(x) or not np.isfinite(a).all():
        raise ValueError("Check initial envelope and grid")
    multiplier = np.exp((-1j * medium.dispersion * numbers(x) ** 2 - medium.dissipation) * dt)

    def rotate(z, scale):
        rho = abs(z) ** 2
        return z * np.exp(1j * scale * (medium.cubic * rho + medium.quintic * rho**2))

    out = [a]
    for _ in range(frames - 1):
        a = rotate(a, dt / 2)
        for j in range(substeps):
            a = np.fft.ifft(np.fft.fft(a) * multiplier)
            a = rotate(a, dt if j < substeps - 1 else dt / 2)
        out.append(a)
    return np.stack(out)


def paired_images(
    x, pulses, levels, medium, dt=0.0125, substeps=12, phase_defect=0.0, noise=0.0, seed=7
):
    """Two independent launches. Only intensities go to the scientist."""
    lo, hi = levels
    if not 0 < lo < hi:
        raise ValueError("Require distinct ordered positive power levels")
    initial = np.stack(
        [np.sqrt(lo) * pulses, np.sqrt(hi) * pulses * np.exp(1j * phase_defect * np.cos(x))]
    )
    images = abs(evolve(x, initial, medium, dt, 5, substeps)) ** 2
    if noise:
        images += np.random.default_rng(seed).normal(0, noise, size=images.shape)
    return images


def contrast(images, levels, dt):
    """Forward five-frame second derivative at launch, third-order accurate."""
    lo, hi = levels
    stencil = np.array([35.0, -104.0, 114.0, -56.0, 11.0]) / (12 * dt**2)
    if images.shape[:2] != (5, 2) or not np.isfinite(images).all():
        raise ValueError("Expected five intensity frames at each of two powers")
    d2 = np.einsum("i,ijkl->jkl", stencil, images)
    return (d2[1] / hi - d2[0] / lo) / (hi - lo)
