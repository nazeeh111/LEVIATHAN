"""Apply linear observation claims to a changed forward model and record where they fail."""

from __future__ import annotations

import numpy as np
from scipy.fft import fft, irfft2

from .euler import FreeSurface
from .retime import change
from .twins import catalogue, grouped, highest, packet


def sample_column(surface, x_index, y, box):
    """Periodic Fourier interpolation along y at a grid-aligned x."""
    ny = surface.shape[0]
    phases = np.exp(2j * np.pi * np.fft.fftfreq(ny) * ny * y / box)
    return float((fft(surface[:, x_index]) @ phases).real / ny)


def simulate(sea, size=96, dt=0.125):
    engine = FreeSurface(size, sea.box, 3)
    z = engine.initial(sea, -75.0)
    before = engine.energy(z)
    probe = []
    heights = []
    times = np.arange(-75.0, 18.0 + dt * 0.25, dt)
    edge = sea.box / size
    if (96 / edge) % 1 or (12 / edge) % 1 or (1 / dt) % 1:
        raise ValueError("Use aligned sensor and patch grids")
    ix = round(-96 / edge)
    around = [round(a / edge) for a in (0.0, -12.0, 12.0)]
    y = round(72 / edge)
    for i, t in enumerate(times):
        if t <= -30 and i % round(1 / dt) == 0:
            surface = irfft2(z[0])
            probe.append([sample_column(surface, ix, v, sea.box) for v in (138.0, -138.0)])
        if t >= -18:
            grid = irfft2(z[0])
            heights.append([grid[y + k, j] for k in around for j in around] + [grid[-y, 0]])
        if i + 1 < len(times):
            z = engine.step(z, dt)
    after = engine.energy(z)
    heights = np.array(heights)
    return dict(
        probe=np.array(probe).T,
        target=[highest(heights[:, i])[2] for i in (0, -1)],
        nine_max_range=np.max(np.ptp(heights[:, :9], axis=0)),
        energy_change=after / before - 1,
    )


def challenge(control, progress=print):
    """Change initialization time and include third-order interactions.

    The reflection identity obtains B from y → -y. No observation noise is added.
    """
    sea = packet()
    times = np.arange(-75.0, -29.0)
    e, o = sea.components(-96, 138, times)
    signs, ratios = catalogue(sea, np.arange(-18.0, 18.001, 0.125))
    histories = e + signs @ grouped(o, sea).T
    progress("Third-order probe check from -75 s")
    real = simulate(sea)
    tests = []
    for k, word in enumerate((0, len(histories) - 1)):
        signal = real["probe"][k]
        residual = abs(histories - signal).max(1)
        nearest = int(residual.argmin())
        tests.append(
            dict(
                assignment=word,
                max_error=residual[word],
                rms_error=np.mean((histories[word] - signal) ** 2) ** 0.5,
                within_certificate=bool(residual[word] <= 0.015),
                nearest=nearest,
                nearest_ratio=ratios[nearest],
                nearest_distance=residual[nearest],
                observed_ratio=real["target"][k] / sea.hs,
            )
        )
    progress("Third-order retimed launch from -75 s")
    corrected = simulate(change(sea, control["attempts"][control["selected"]]["delays"]))
    return dict(
        start=-75.0,
        size=96,
        dt=0.125,
        readings=times,
        baseline=real,
        tests=tests,
        retimed=corrected,
        linear=histories[[0, -1]],
    )
