"""Acquisition interface for laboratory intensity measurements."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .envelope import Medium, grid, paired_images, pulses
from .records import digest
from .scientist import DT, TERMS, candidates, choose, experiment, identify, pool

POWER_MENU = (
    (0.25, 0.75),
    (0.4, 1.2),
    (0.5, 1.5),
    (0.5, 2.0),
    (0.7, 1.5),
    (0.8, 2.0),
    (1.0, 2.2),
    (0.4, 2.2),
)


def example(path: Path, seed=732):
    """Demonstration of the same identifiability problem with fresh pulse shapes."""
    x = grid()
    a = pulses(x, 8, seed)
    levels = np.array([0.5, 1.5])
    images = paired_images(x, a, levels, Medium(), dt=DT)
    with path.open("xb") as f:
        np.savez_compressed(f, x=x, levels=levels, dt=DT, intensity=images)


def load(path: Path):
    data = np.load(path, allow_pickle=False)
    if not isinstance(data, np.lib.npyio.NpzFile):
        raise ValueError("Expected a NumPy .npz archive")
    with data:
        required = ("x", "dt", "intensity", "levels")
        if not set(required).issubset(data.files):
            raise ValueError("Require x, dt, intensity and levels in each trial")
        values = [data[name] for name in required]
        if any(v.dtype.kind not in "fiu" for v in values) or values[1].ndim != 0:
            raise ValueError("Require real numeric arrays and one scalar dt")
        x, interval, images, levels = (v.astype(float) for v in values)
        dt = float(interval.item())
    if (
        x.ndim != 1
        or len(x) < 64
        or len(x) % 2
        or not np.all(np.isfinite(x))
        or not np.allclose(np.diff(x), x[1] - x[0])
        or x[1] <= x[0]
        or x[0] > -12
        or x[-1] < 12
    ):
        raise ValueError("Expected an even, uniform grid covering at least [-12,12]")
    if (
        images.ndim != 4
        or images.shape[:2] != (5, 2)
        or images.shape[2] < 1
        or images.shape[-1] != len(x)
        or not np.isfinite(images).all()
    ):
        raise ValueError("Expected a [5,2,profiles,positions] intensity array")
    if (
        not np.isfinite(dt)
        or dt <= 0
        or levels.shape != (2,)
        or not np.all(np.isfinite(levels))
        or not 0 < levels[0] < levels[1]
    ):
        raise ValueError("Require two distinct positive powers and positive dt")
    pair = experiment(x, images, levels, dt)
    return x, images[0, 0] / levels[0], tuple(levels), pair


def learn(paths, menu=POWER_MENU):
    raw = [load(p) for p in paths]
    if not raw:
        raise ValueError("Supply at least one trial")
    x, density = raw[-1][:2]
    design, target = pool(*(a[-1] for a in raw))
    coef, error = candidates(design, target)
    law = identify(design, target)
    contenders = np.flatnonzero(error <= error.min() + 0.003)
    unseen = [tuple(v) for v in menu if tuple(v) not in [a[2] for a in raw]]
    if any(len(v) != 2 or not 0 < v[0] < v[1] or not np.isfinite(v).all() for v in unseen):
        raise ValueError("Require positive ordered power pairs")
    proposal = None
    if len(contenders) > 1 and unseen and len(law["terms"]) == 1:
        proposal = choose(x, density, coef, contenders, unseen)[0]
    return dict(
        inputs=[dict(file=p.name, sha256=digest(p)) for p in paths],
        law=law,
        terms=len(TERMS),
        single_term_ties=len(contenders),
        next_simulation=proposal,
        note="Only compare calibrated dimensionless launch powers within the same medium. "
        "An adequate fit need not identify a unique law. Suggestions are model units.",
    )
