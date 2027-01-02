"""Resolve the wave behind the compulsory A1 failure by perturbation order."""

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

SITES = ((168, -72), (192, -72), (216, -72))
CASES = ((1, 144, 8), (2, 144, 8), (3, 96, 8), (3, 144, 8), (3, 144, 16))
JOBS = [(*spec, k) for spec in CASES for k in ("untreated", "A1")]


def inputs():
    return dict(
        source=trial.identity(),
        code=digest(Path(__file__)),
        original=digest(CHECKS / "forced.json"),
        sites=SITES,
        word=114,
        jobs=JOBS,
    )


def generate(order, n, hz, key):
    base, _ = launch.programs()
    sea = change(
        replace(base, split=base.split * sign_table(base.groups)[114, base.group]),
        trial.delays(key),
    )
    times = np.arange(-18 * hz, 18 * hz + 1) / hz
    change_in_energy = None
    if order == 1:
        curves = np.array([sea.surface(x, y, times) for x, y in SITES])
    else:
        engine = FreeSurface(n, base.box, order)
        if order == 2:
            engine.keep &= FreeSurface(n, base.box, 3).keep
        state = engine.initial(sea, launch.START)
        before = engine.energy(state)
        sites = np.array(SITES)
        index = np.rint(sites * n / base.box).astype(int)
        if not np.array_equal(index * base.box / n, sites):
            raise ValueError("Site outside grid")
        rows = []
        for tick in range(launch.START * hz, 18 * hz + 1):
            if tick >= -18 * hz:
                surface = irfft2(state[0])
                rows.append(surface[index[:, 1], index[:, 0]])
            if tick < 18 * hz:
                state = engine.step(state, 1 / hz)
        curves = np.array(rows).T
        change_in_energy = engine.energy(state) / before - 1
    if curves.shape != (3, len(times)) or not np.isfinite(curves).all():
        raise ValueError("Invalid elevation series")
    return dict(order=order, grid=n, hz=hz, command=key, levels=curves, drift=change_in_energy)


def peak(signal):
    start, end, height = highest(signal)
    if start == end:
        raise ValueError("No complete wave at this location")
    return dict(
        start=start,
        stop=end,
        crest=start + int(np.argmax(signal[start:end])),
        trough=start + int(np.argmin(signal[start:end])),
        height=height,
    )


def process(out, part=0, parts=1, finish=False):
    if not 0 <= part < parts <= len(JOBS):
        raise ValueError("Bad partition")
    if out.is_symlink() or (
        out.exists() and any(out.iterdir()) and not (out / "plan.json").is_file()
    ):
        raise ValueError("Use a dedicated run directory")
    out.mkdir(exist_ok=True, parents=True)
    plan = inputs()
    policy.record(out / "plan.json", plan)
    records = []
    with threadpool_limits(1):
        for job in JOBS if finish else JOBS[part::parts]:
            path = out / ("-".join(map(str, job)) + ".json")
            if path.is_symlink():
                raise ValueError("Linked record")
            if not path.exists():
                if finish:
                    raise ValueError("Complete all wave replays")
                row = generate(*job)
                data = dict(plan=plan, value=row)
                if inputs() != plan:
                    raise ValueError("Source changed")
                policy.record(
                    path,
                    dict(
                        data=data, sha256=hashlib.sha256(serialize(data).encode()).hexdigest()
                    ),
                )
            packet = read(path)
            saved = packet["data"]
            value = saved["value"]
            if (
                packet["sha256"] != hashlib.sha256(serialize(saved).encode()).hexdigest()
                or serialize(saved["plan"]) != serialize(plan)
                or tuple(value[k] for k in ("order", "grid", "hz", "command")) != job
            ):
                raise ValueError("Wrong replay")
            value["waves"] = [peak(r) for r in value["levels"]]
            if job[2] == 16:
                value["thinned"] = [peak(r[::2]) for r in value["levels"]]
            records.append(value)
            print(job, [round(x["height"], 6) for x in value["waves"]], flush=True)
    if finish or parts == 1:
        policy.record(out / "outside-wave.json", dict(**plan, records=records))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--finish", action="store_true")
    args = p.parse_args()
    process(args.out, args.part, args.parts, args.finish)
