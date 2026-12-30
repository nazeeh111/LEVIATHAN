"""Reflected seas that agree on TWO entire perpendicular, intersecting lines."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import numpy as np
from scipy.fft import irfft2
from threadpoolctl import threadpool_limits

from .euler import FreeSurface
from .records import digest, read, save, serialize
from .twins import G, highest

LENGTH = 1152.0
A = np.sqrt(2.0)
INDICES = np.array([[4, 6], [6, 4], [7, 1], [1, 7]])
K = 2 * np.pi / LENGTH
OMEGA = np.sqrt(G * K * np.hypot(*INDICES.T))
START = -75.0
DT = 0.125


def exact(x, y, t, sign=1):
    """Cosine standing modes and the odd sine product, in metres."""
    u = np.asarray(x)[..., None] * K * INDICES[:, 0]
    v = np.asarray(y)[..., None] * K * INDICES[:, 1]
    products = np.where(np.arange(4) < 2, np.cos(u) * np.cos(v), sign * np.sin(u) * np.sin(v))
    return -A * (products * np.cos(np.asarray(t)[..., None] * OMEGA)).sum(-1)


def initial(engine, sign, at=START):
    """Direct Fourier coefficients in the free-surface variables, not a fitted transform."""
    if not engine.keep[INDICES[:, 1], INDICES[:, 0]].all() or abs(sign) != 1:
        raise ValueError("Unresolved incident band or unknown partner")
    z = np.zeros((2, *engine.k.shape), complex)
    for index, ((kx, ky), w) in enumerate(zip(INDICES, OMEGA, strict=True)):
        for side in (-1, 1):
            # cos x cos y gives +1/4 for all; sin x sin y gives -side/4 for kx>0.
            amplitude = -A * engine.size**2 / 4 * (1 if index < 2 else -sign * side)
            z[0, side * ky, kx] = amplitude * np.cos(w * at)
            z[1, side * ky, kx] = -amplitude * G * np.sin(w * at) / w
    return z


def solve(size, sign, order=3):
    engine = FreeSurface(size, LENGTH, order)
    q = size // 4
    times = np.arange(START, 18.001, DT)
    z = initial(engine, sign)
    initial_energy = engine.energy(z)
    target = []
    lines = []
    probe = []
    slope = 0.0
    errors = []
    for i, _t in enumerate(times):
        eta = irfft2(z[0])
        target.append(eta[q, q])
        lines.append(np.stack((eta[0, :], eta[:, 0])))
        probe.append(eta[q // 2, q])
        if i % 8 == 0:
            dx, dy = irfft2(np.stack((engine.dx * z[0], engine.dy * z[0])))
            slope = max(slope, np.hypot(dx, dy).max())
            errors.append(abs(engine.energy(z) / initial_energy - 1))
        if i + 1 < len(times):
            z = engine.step(z, DT)
    segment = np.array(target)[times >= -18]
    if not np.isfinite(target).all() or not np.isfinite(errors).all():
        raise ArithmeticError("Non-finite simulation")
    return dict(
        height=highest(segment)[2],
        range=np.ptp(segment),
        max_abs_drift=max(errors),
        max_slope=slope,
        target=segment,
        probe=np.array(probe)[:361:8],
    ), np.stack(lines)


def model(size, order=3):
    a, x = solve(size, 1, order)
    b, y = solve(size, -1, order)
    err = abs(x - y).max(axis=(0, 2))
    if max(err) > 1e-9:
        raise ArithmeticError("Lost reflection invariance")
    return dict(
        grid=size,
        order=order,
        a=a,
        b=b,
        line_errors=err,
        max_probe_split=np.max(abs(a["probe"] - b["probe"])),
        axis=x[:361:8, 0, size // 8],
    )


def source_files():
    return {
        p: digest(Path(__file__).with_name(p + ".py")) for p in ("crossing", "twins", "euler")
    }


def study(folder):
    folder.mkdir(exist_ok=True, parents=True)
    t = np.arange(-18, 18.001, DT)
    observations = np.arange(-75, -29)
    a = exact(288, 288, t)
    b = exact(288, 288, t, -1)
    baseline = dict(
        a=highest(a)[2],
        b=highest(b)[2],
        times=t,
        first=a,
        second=b,
        ceiling_b=4 * A * 18 * abs(OMEGA[0] - OMEGA[2]),
        same_line=exact(144, 0, observations),
        difference=exact(288, 144, observations) - exact(288, 144, observations, -1),
    )
    runs = []
    manifest = source_files()
    with threadpool_limits(limits=1):
        for n, order in [(96, 1), (96, 3), (144, 3)]:
            path = folder / f"crossing-{n}-{order}.json"
            if not path.exists():
                print("Computing grid", n, "order", order, flush=True)
                sample = model(n, order)
                if source_files() != manifest:
                    raise ValueError("Changed code during simulation")
                body = dict(inputs=manifest, case=sample)
                save(
                    path,
                    dict(**body, sha256=hashlib.sha256(serialize(body).encode()).hexdigest()),
                )
            record = read(path)
            marker = record.pop("sha256")
            if (
                marker != hashlib.sha256(serialize(record).encode()).hexdigest()
                or record["inputs"] != manifest
            ):
                raise ValueError(f"Wrong run or corruption at {path}")
            r = record["case"]
            if r["grid"] != n or r["order"] != order:
                raise ValueError("Mismatched simulation record")
            print(n, order, r["a"]["height"], r["b"]["height"], r["line_errors"], flush=True)
            runs.append(r)
    final = folder / "crossing.json"
    report = dict(
        inputs=manifest,
        length=LENGTH,
        indices=INDICES,
        omega=OMEGA,
        amplitudes=A,
        dt=DT,
        start=START,
        hs=4,
        linear=baseline,
        runs=runs,
        observed=observations,
    )
    if final.exists():
        if serialize(read(final)) != serialize(report):
            raise ValueError("Changed crossing report")
    else:
        save(final, report)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("runs/crossing"))
    study(p.parse_args().out)
