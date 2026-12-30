"""Batched census of third-order solutions with verified per-orbit restart records."""

from __future__ import annotations

import hashlib
import os
import time
from pathlib import Path

import numpy as np
from scipy.fft import irfft2
from threadpoolctl import threadpool_limits

from .euler import FreeSurface
from .records import digest, read, save, serialize
from .twins import highest, packet, sign_table

OBSERVED = np.arange(-75, -29)
OFFSETS = np.arange(0, 150, 6)
REPRESENTATIVES = 512


def projection(engine, x, offsets):
    """Evaluate a dealiased real field's rFFT at arbitrary y coordinates on a transect."""
    xphasor = np.exp(engine.dx[0] * x) / engine.size
    xphasor[1:-1] *= 2
    yphasor = np.exp(np.asarray(offsets)[:, None] * engine.dy[None, :, 0]) / engine.size

    def apply(z):
        return (yphasor @ (z @ xphasor)).real

    return apply


def simulate(word, grid=64, step=0.25):
    if not 0 <= word < REPRESENTATIVES or grid % 16 or step not in (0.125, 0.25):
        raise ValueError("Check representative, target grid and step")
    sea = packet()
    engine = FreeSurface(grid, sea.box, 3)
    signs = sign_table(sea.groups)[word, sea.group]
    z = engine.initial(sea, -75.0, signs)
    energy0 = engine.energy(z)
    target = round(72 * grid / sea.box)
    acquire = projection(engine, -96, np.r_[OFFSETS, -OFFSETS])
    readings = []
    waves = []
    peak = 0.0
    freq = round(1 / step)
    for n in range(93 * freq + 1):
        if n <= 45 * freq and n % freq == 0:
            readings.append(acquire(z[0]).reshape(2, -1))
        if n >= 57 * freq:
            waves.append(irfft2(z[0])[[target, -target], 0])
        if n % 8 == 0 or n == 93 * freq:
            dx, dy = irfft2(np.stack([engine.dx * z[0], engine.dy * z[0]]))
            peak = max(peak, np.max(np.hypot(dx, dy)))
        if n < 93 * freq:
            z = engine.step(z, step)
    drift = engine.energy(z) / energy0 - 1
    trace = np.array(waves).T
    if not np.isfinite(drift) or not np.isfinite(trace).all():
        raise ArithmeticError(f"Unstable solution for assignment {word}")
    return dict(
        history=np.array(readings).transpose(1, 2, 0),
        trace=trace,
        height=np.array([highest(row)[2] for row in trace]),
        drift=drift,
        slope=peak,
    )


def identity(grid, step):
    hashes = {
        name: digest(Path(__file__).with_name(name + ".py"))
        for name in ("census", "euler", "twins")
    }
    return hashlib.sha256(serialize([grid, step, hashes]).encode()).hexdigest()


def cached(folder: Path, word, grid, step, version):
    path = folder / f"word-{word:03}.npz"
    meta = path.with_suffix(".json")
    if meta.exists():
        item = read(meta)
        if (
            item.get("id") != version
            or item.get("word") != word
            or not path.is_file()
            or item.get("sha256") != digest(path)
        ):
            raise ValueError(
                f"Stale or incomplete record for {word}. Choose a fresh directory."
            )
        with np.load(path, allow_pickle=False) as f:
            selected = {k: f[k] for k in f.files}
        if selected["history"].shape != (2, len(OFFSETS), len(OBSERVED)):
            raise ValueError("Invalid probe shape")
        return selected
    if path.exists():
        raise ValueError(f"Uncommitted file {path}. Inspect and preserve it before retrying.")
    result = simulate(word, grid, step)
    temp = path.with_suffix(".partial")
    with temp.open("wb") as f:
        np.savez(f, **result)
    with np.load(temp, allow_pickle=False) as f:
        if not all(np.array_equal(f[key], value) for key, value in result.items()):
            raise ArithmeticError("Orbit readback failed")
    os.replace(temp, path)
    save(meta, dict(word=word, id=version, sha256=digest(path)))
    return result


def compute(folder, words=None, grid=64, step=0.25, progress=print):
    """One job, one thread. Each output also supplies its exact reflected counterpart."""
    directory = Path(folder) / f"grid{grid}-hz{round(1 / step)}"
    directory.mkdir(parents=True, exist_ok=True)
    if words is None:
        blind = np.random.default_rng(32501).choice(REPRESENTATIVES, 8, replace=False)
        words = list(dict.fromkeys([0, *blind.tolist(), *range(REPRESENTATIVES)]))
    version = identity(grid, step)
    start = time.monotonic()
    with threadpool_limits(limits=1):
        for i, word in enumerate(words):
            result = cached(directory, int(word), grid, step, version)
            if i < 4 or (i + 1) % 8 == 0 or i + 1 == len(words):
                progress(
                    f"{i + 1}/{len(words)} orbit pairs. Last word {word}, "
                    f"heights {np.round(result['height'], 3)}, {time.monotonic() - start:.1f} s"
                )


def load(folder, words, grid=64, step=0.25):
    directory = Path(folder) / f"grid{grid}-hz{round(1 / step)}"
    version = identity(grid, step)
    results = []
    for word in words:
        if not (directory / f"word-{word:03}.json").is_file():
            raise ValueError(f"Missing orbit {word}")
        results.append(cached(directory, int(word), grid, step, version))
    return {key: np.asarray([r[key] for r in results]) for key in results[0]}
