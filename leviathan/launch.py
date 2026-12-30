"""Sensitivity of the three certified linear schedules to changed propagation."""

from __future__ import annotations

import argparse
import hashlib
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.fft import irfft2
from threadpoolctl import threadpool_limits

from .euler import FreeSurface
from .evidence import CHECKS
from .records import digest, read, save, serialize
from .retime import change
from .twins import highest, packet

GRIDS = [96, 144]
START = -75
STEP = 0.125
WINDOW = [-18, 18]
PATCH = np.arange(-12.0, 12.01, 2.0)
WIDE = np.arange(-288.0, 288.01, 24.0)


def programs():
    """Use public decimal inputs. The seed generator checks their mode ordering."""
    sea = packet()
    modes = read(CHECKS / "modes.json")["modes"]
    witness = read(CHECKS / "launch.json")
    nx, ny, phases, times = zip(*modes, strict=True)
    if not np.array_equal(nx, sea.nx) or not np.array_equal(ny, sea.ny):
        raise ValueError("Incident mode order differs from the certificate")
    sea = replace(sea, phase=np.asarray(phases, dtype=float))
    plans = {
        "original": np.zeros(len(phases)),
        "margin": np.asarray(times, dtype=float),
        "sparse": np.asarray(witness["switches"], dtype=float),
        "dense": np.asarray(witness["dense"], dtype=float),
    }
    return sea, plans


def local_projection(engine, target):
    """Partial inverse discrete Fourier transform at the 169 fixed positions."""
    n = engine.size
    east = np.exp(PATCH[:, None] * engine.dx[0]) / n
    east[:, 1:-1] *= 2
    north = np.exp((target + PATCH[:, None]) * engine.dy[:, 0]) / n
    return lambda eta: (north @ eta @ east.T).real


def summarize(surface, axis, center=0.0):
    """Each interval uses two times at the same position."""
    excursion = np.ptp(surface, axis=0)
    wave = np.array([highest(a)[2] for a in surface.reshape(len(surface), -1).T])
    wave = wave.reshape(excursion.shape)
    result = {}
    for key, grid in [("range", excursion), ("wave", wave)]:
        i, j = np.unravel_index(grid.argmax(), grid.shape)
        result[key] = dict(
            max=grid[i, j],
            where=[axis[j], axis[i] + center],
            exceeding=np.count_nonzero(grid >= 8),
            count=grid.size,
            values=grid,
        )
    return result


def simulate(sea, grid):
    engine = FreeSurface(grid, sea.box, 3)
    z = engine.initial(sea, START)
    before = engine.energy(z)
    project = local_projection(engine, sea.target)
    dx = sea.box / grid
    indices = np.rint(WIDE / dx).astype(int)
    if not np.allclose(indices * dx, WIDE):
        raise ValueError("Misaligned survey grid")
    local = np.isclose((PATCH / dx) % 1, 0)
    nearest = np.rint(PATCH[local] / dx).astype(int)
    patch, ocean = [], []
    discrepancy = 0.0
    ticks = round((WINDOW[1] - START) / STEP)
    for i in range(ticks + 1):
        t = START + i * STEP
        if t >= WINDOW[0]:
            surface = irfft2(z[0])
            small = project(z[0])
            actual = surface[np.ix_(nearest + round(sea.target / dx), nearest)]
            error = np.max(abs(actual - small[np.ix_(local, local)]))
            discrepancy = max(discrepancy, error)
            patch.append(small)
            ocean.append(surface[np.ix_(indices, indices)])
        if i < ticks:
            z = engine.step(z, STEP)
    if discrepancy > 1e-10:
        raise ArithmeticError("Nonlinear Fourier interpolation mismatch")
    target = np.stack(patch)[:, len(PATCH) // 2, len(PATCH) // 2]
    return dict(
        grid=grid,
        maximum_grid_discrepancy=discrepancy,
        drift=engine.energy(z) / before - 1,
        patch=summarize(np.stack(patch), PATCH, sea.target),
        wide=summarize(np.stack(ocean), WIDE),
        target=dict(wave=highest(target)[2], excursion=np.ptp(target), trace=target),
    )


def specification():
    return {
        **{
            k: digest(Path(__file__).with_name(k + ".py"))
            for k in ("launch", "twins", "retime", "euler")
        },
        **{k: digest(CHECKS / k) for k in ("launch.json", "modes.json")},
    }


def replay(out, progress=print):
    sea, commands = programs()
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    files = specification()
    result = dict(
        sources=files,
        start=START,
        step=STEP,
        window=WINDOW,
        patch_m=PATCH,
        wide_m=WIDE,
        commands=commands,
        runs={},
    )
    with threadpool_limits(limits=1):
        for grid in GRIDS:
            for name, d in commands.items():
                key = f"{name}-{grid}"
                path = out / f"{key}.json"
                if path.is_symlink():
                    raise ValueError(f"Linked result: {path}")
                if not path.exists():
                    progress(f"Computing {key}")
                    data = simulate(change(sea, d), grid)
                    if specification() != files:
                        raise ValueError("Launch inputs changed")
                    body = dict(key=key, sources=files, result=data)
                    save(
                        path,
                        dict(
                            **body, sha256=hashlib.sha256(serialize(body).encode()).hexdigest()
                        ),
                    )
                saved = read(path)
                check = saved.pop("sha256")
                if (
                    saved["key"] != key
                    or saved["sources"] != files
                    or hashlib.sha256(serialize(saved).encode()).hexdigest() != check
                ):
                    raise ValueError(f"Stale or damaged launch record: {path}")
                item = saved["result"]
                progress(
                    f"{key} sampled range {item['patch']['range']['max']:.5f} m, wave {item['patch']['wave']['max']:.5f} m"
                )
                result["runs"][key] = item
    final = out / "replay.json"
    if final.exists() and serialize(read(final)) != serialize(result):
        raise ValueError("Output occupied. Choose an empty directory.")
    if not final.exists():
        save(final, result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("runs/launch"))
    replay(parser.parse_args().out)
