"""Periodic deep-water free surface, through cubic order in steepness.

Zakharov variables are elevation and velocity potential on the moving surface.
The cubic cutoff is strict (4K < N). No clipping or wave breaking parameter.
"""

from __future__ import annotations

import numpy as np
from scipy.fft import irfft2, rfft2

from .twins import G, Sea, highest, packet


class FreeSurface:
    def __init__(self, size, box, order=3):
        if size % 2 or order not in (1, 2, 3) or size < 16:
            raise ValueError("Require an even grid and order 1, 2 or 3")
        self.size = size
        self.box = box
        self.order = order
        a = np.fft.rfftfreq(size) * size
        b = np.fft.fftfreq(size) * size
        kx, ky = np.meshgrid(a, b)
        self.keep = np.maximum(abs(kx), abs(ky)) < size / (order + 1)
        self.keep[0, 0] = False
        self.dx = 2j * np.pi * kx / box
        self.dy = 2j * np.pi * ky / box
        self.k = np.hypot(kx, ky) * 2 * np.pi / box
        self.k2 = self.k**2

    def initial(self, sea: Sea, t, sign=1):
        if self.box != sea.box or not self.keep[sea.ny, sea.nx].all():
            raise ValueError("Incident mode lies outside the dealiased grid")
        z = np.zeros((2, *self.k.shape), dtype=complex)
        for side in [-1, 1]:
            phases = sea.phase - sea.omega * t - sign * side * sea.split
            coef = sea.amplitude * self.size**2 / 2 * np.exp(1j * phases)
            z[0, side * sea.ny, sea.nx] = coef
            z[1, side * sea.ny, sea.nx] = -1j * G / sea.omega * coef
        return z

    def rhs(self, z):
        eta, psi = z
        w1k = self.k * psi
        out = np.stack([w1k, -G * eta])
        if self.order == 1:
            return out
        h, hx, hy, px, py, w1, q = irfft2(
            np.stack(
                [
                    eta,
                    self.dx * eta,
                    self.dy * eta,
                    self.dx * psi,
                    self.dy * psi,
                    w1k,
                    self.k2 * psi,
                ]
            )
        )
        psi2 = -rfft2(h * w1)
        dpsi2 = irfft2(self.k * psi2)
        w2 = dpsi2 + h * q
        vertical = w2 - hx * px - hy * py
        dynamic = 0.5 * (w1 * w1 - px * px - py * py)
        if self.order == 3:
            psi3 = -rfft2(h * dpsi2 + 0.5 * h * h * q)
            dpsi3, ddpsi2, dddpsi = irfft2(
                np.stack([self.k * psi3, self.k2 * psi2, self.k2 * w1k])
            )
            w3 = dpsi3 + h * ddpsi2 + 0.5 * h * h * dddpsi
            vertical += w3 + (hx * hx + hy * hy) * w1
            dynamic += w1 * w2
        out += rfft2(np.stack([vertical, dynamic])) * self.keep
        return out

    def step(self, z, dt):
        k1 = self.rhs(z)
        k2 = self.rhs(z + (0.5 * dt) * k1)
        k3 = self.rhs(z + (0.5 * dt) * k2)
        k4 = self.rhs(z + dt * k3)
        return z + (dt / 6) * (k1 + 2 * k2 + 2 * k3 + k4)

    def energy(self, z):
        h, psi = irfft2(z)
        dot = irfft2(self.rhs(z)[0])
        return float(0.5 * np.mean(G * h * h + psi * dot))


def propagate(sea: Sea, sign=1, *, size=96, dt=0.25, start=-48.0, end=18.0, order=3):
    solver = FreeSurface(size, sea.box, order)
    z = solver.initial(sea, start, sign)
    idx = int(round(sea.target * size / sea.box))
    if abs(idx * sea.box / size - sea.target) > 1e-8:
        raise ValueError("Target must coincide with a grid point")
    before = solver.energy(z)
    line = []
    trace = []
    steepness = []
    time = np.arange(start, end + 0.25 * dt, dt)
    for i, _ in enumerate(time):
        surface = irfft2(z[0])
        line.append(surface[0].copy())
        trace.append(surface[idx, 0])
        if i % 8 == 0 or i == len(time) - 1:
            hx, hy = irfft2(np.stack([solver.dx * z[0], solver.dy * z[0]]))
            steepness.append(np.hypot(hx, hy).max())
        if i + 1 < len(time):
            z = solver.step(z, dt)
    if not np.isfinite(z).all():
        raise ArithmeticError("Non-finite evolution")
    height = highest(np.array(trace)[time >= -18])[2]
    return dict(
        size=size,
        step=dt,
        order=order,
        times=time,
        trace=np.array(trace),
        max_sampled_slope=max(steepness),
        height=height,
        ratio=height / sea.hs,
        energy_change=(solver.energy(z) - before) / before,
    ), np.array(line)


def verify_evolution(sea=None, progress=print):
    sea = sea or packet()
    result = []
    for grid, step, order in [(96, 0.25, 1), (96, 0.25, 3), (96, 0.125, 3), (144, 0.125, 3)]:
        progress(f"Order {order}, grid {grid}, dt {step}")
        a, la = propagate(sea, 1, size=grid, dt=step, order=order)
        b, lb = propagate(sea, -1, size=grid, dt=step, order=order)
        error = float(np.max(np.abs(la - lb)))
        progress(f"Ratios {a['ratio']:.4f}, {b['ratio']:.4f}. Line mismatch {error:.3g} m")
        result.append(dict(a=a, b=b, line_error=error))
    linear_error = float(
        np.max(
            np.abs(
                result[0]["a"]["trace"] - sea.surface(0, sea.target, result[0]["a"]["times"])
            )
        )
    )
    time_rmse = max(
        float(np.mean((result[1][w]["trace"] - result[2][w]["trace"][::2]) ** 2) ** 0.5)
        for w in ("a", "b")
    )
    grid_rmse = max(
        float(np.mean((result[2][w]["trace"] - result[3][w]["trace"]) ** 2) ** 0.5)
        for w in ("a", "b")
    )
    return dict(
        runs=result,
        linear_max_error=linear_error,
        time_step_rmse=time_rmse,
        grid_rmse=grid_rmse,
    )
