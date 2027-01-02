"""Run a matched spatial stress test of both possible commands after relocation."""

from __future__ import annotations

import argparse
import hashlib
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.fft import irfft2
from threadpoolctl import threadpool_limits

from . import guard_study as trial
from . import launch, policy
from .euler import FreeSurface
from .evidence import CHECKS
from .records import digest, read, serialize
from .retime import change
from .twins import highest, sign_table

KEYS = (trial.HOLD, "A1", "A2")
CASES = ((96, 8), (144, 8), (192, 8), (192, 16))
JOBS = [(n, hz, key) for n, hz in CASES for key in KEYS]


def protocol():
    after = read(CHECKS / "after-move.json")
    worst = max((r for r in after["fine"] if r["command"] == "A2"), key=lambda r: r["wide_max"])
    if (worst["word"], worst["peak"]) != (112, 244):
        raise ValueError("Different stress point")
    return dict(
        word=112,
        center=[168, -72],
        jobs=JOBS,
        source=trial.identity(),
        code=digest(Path(__file__)),
        previous=digest(CHECKS / "after-move.json"),
    )


def fields(n, hz, key):
    base, _ = launch.programs()
    sea = change(
        replace(base, split=base.split * sign_table(base.groups)[112, base.group]),
        trial.delays(key),
    )
    engine = FreeSurface(n, sea.box, 3)
    state = engine.initial(sea, launch.START)
    initial = engine.energy(state)
    offsets = np.arange(-12, 13)
    x = offsets + 168
    y = offsets - 72
    east = np.exp(x[:, None] * engine.dx[0]) / n
    east[:, 1:-1] *= 2
    north = np.exp(y[:, None] * engine.dy[:, 0]) / n
    aligned = np.flatnonzero(offsets % (1152 // n) == 0)
    reference = np.ix_(y[aligned] * n // 1152, x[aligned] * n // 1152)
    frames = []
    discrepancy = 0.0
    for tick in range(launch.START * hz, 18 * hz + 1):
        if tick >= -18 * hz:
            patch = (north @ state[0] @ east.T).real
            residual = patch[np.ix_(aligned, aligned)] - irfft2(state[0])[reference]
            discrepancy = max(discrepancy, float(np.max(abs(residual))))
            frames.append(patch.ravel())
        if tick < 18 * hz:
            state = engine.step(state, 1 / hz)
    series = np.asarray(frames).T
    if (
        series.shape != (625, 36 * hz + 1)
        or not np.isfinite(series).all()
        or discrepancy > 1e-10
    ):
        raise ValueError("Invalid patch")
    return dict(
        grid=n,
        hz=hz,
        command=key,
        series=series,
        discrepancy=discrepancy,
        drift=engine.energy(state) / initial - 1,
    )


def process(folder, part=0, parts=1, finish=False):
    if not 0 <= part < parts <= len(JOBS):
        raise ValueError("Bad partition")
    if folder.is_symlink() or (
        folder.exists() and any(folder.iterdir()) and not (folder / "plan.json").is_file()
    ):
        raise ValueError("Use a dedicated directory")
    plan = protocol()
    folder.mkdir(exist_ok=True, parents=True)
    policy.record(folder / "plan.json", plan)
    records = []
    for n, hz, key in JOBS if finish else JOBS[part::parts]:
        path = folder / f"{n}-{hz}-{key}.json"
        if path.is_symlink():
            raise ValueError("Linked field")
        if not path.exists():
            if finish:
                raise ValueError("Incomplete trial")
            with threadpool_limits(1):
                data = dict(plan=plan, field=fields(n, hz, key))
            if plan != protocol():
                raise ValueError("Changed setup")
            policy.record(
                path,
                dict(data=data, sha256=hashlib.sha256(serialize(data).encode()).hexdigest()),
            )
        packet = read(path)
        data = packet["data"]
        field = data["field"]
        if (
            hashlib.sha256(serialize(data).encode()).hexdigest() != packet["sha256"]
            or serialize(data["plan"]) != serialize(plan)
            or (field["grid"], field["hz"], field["command"]) != (n, hz, key)
        ):
            raise ValueError("Changed field")
        series = field.pop("series")
        field["height"] = [highest(z)[2] for z in series]
        if hz == 16:
            field["thinned"] = [highest(z[::2])[2] for z in series]
        print(n, hz, key, field["height"][312], max(field["height"]), flush=True)
        records.append(field)
    if finish or parts == 1:
        policy.record(folder / "patch.json", dict(**plan, records=records))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--finish", action="store_true")
    a = p.parse_args()
    process(a.out, a.part, a.parts, a.finish)
