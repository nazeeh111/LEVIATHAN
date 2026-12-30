"""Can a pilot launch identify an intervention without identifying the event?

Replay the fixed rules under ideal and cubic dynamics. The independent
decision checker establishes the continuous *linear* inequalities. This
module only supplies sampled diagnostics and a nonlinear transfer test.
"""

from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .catalogue import ordered_runs
from .census import OBSERVED, OFFSETS, REPRESENTATIVES, load
from .evidence import CHECKS
from .launch import PATCH, programs, simulate
from .records import digest, read, save, serialize
from .retime import change
from .twins import catalogue, sign_table

TIMES = np.arange(-18.0, 18.01, 0.125)
SOURCE = CHECKS / "decision.json"
WORDS = np.arange(2 * REPRESENTATIVES)


def identity():
    return {
        **{
            name: digest(Path(__file__).with_name(name + ".py"))
            for name in ("policy", "launch", "catalogue", "census", "euler", "twins", "retime")
        },
        "commands": digest(SOURCE),
        "modes": digest(CHECKS / "modes.json"),
    }


def choices(readings, rule):
    """All commands consistent with each closed observation interval."""
    cuts = np.asarray(rule["cuts_m"], float)
    error = float(rule["uncertainty_m"])
    high = np.r_[cuts, np.inf]
    low = np.r_[-np.inf, cuts]
    x = np.asarray(readings, float)
    if x.ndim != 1 or not np.all(np.isfinite(x)) or error < 0 or np.any(np.diff(cuts) <= 0):
        raise ValueError("Invalid decision specification")
    return {
        name: (x + error >= a) & (x - error <= b)
        for name, a, b in zip(rule["choose"], low, high, strict=True)
    }


def pilot(sea, signs, point):
    x, y, t = point
    even, odd = sea.components(x, y, t)
    return even + signs @ odd


def mesh(sea, signs, delays):
    """A direct floating point grid distinct from the exact checker."""
    factors = np.cos(sea.ky * (PATCH[:, None, None] + sea.target) - signs * sea.split)
    response = np.zeros(len(signs))
    for x in PATCH:
        phase = sea.phase + x * sea.kx + delays * sea.omega
        incident = 2 * sea.amplitude * np.cos(phase - TIMES[:, None] * sea.omega)
        for north in factors:
            np.maximum(response, np.ptp(north @ incident.T, axis=1), out=response)
    return response


def readings(rule, history):
    x, y, t = rule["pilot"]
    if x != -96:
        raise ValueError("Location outside saved history")
    i = int(np.flatnonzero(OFFSETS == y).item())
    j = int(np.flatnonzero(OBSERVED == t).item())
    return history[:, i, j]


def lift(data, table, ranges, linear_height):
    allowed = choices(data, table)
    labels = linear_height >= 8
    grid = []
    for name, use in allowed.items():
        worst = np.where(use, ranges[name], -np.inf)
        grid.append(
            dict(
                name=name,
                count=int(sum(use)),
                word=int(worst.argmax()),
                height=float(max(worst)),
                positive=int(np.sum(labels & use)),
            )
        )
    return grid


def design(cache):
    sea, _ = programs()
    specification = read(SOURCE)
    signs, ratios = catalogue(sea, TIMES)
    height = ratios * sea.hs
    signs = signs[:, sea.group]
    ranges = {
        name: mesh(sea, signs, np.array(delays, float))
        for name, delays in specification["commands"].items()
    }
    pilot_trials = {}
    series = {"linear": None}
    for label, n, h in [("coarse", 64, 0.25), ("fine", 96, 0.125)]:
        tested = load(cache, range(REPRESENTATIVES), n, h)
        series[label] = ordered_runs(tested)["history"]
    for cap, rule in specification["rules"].items():
        z = pilot(sea, signs, rule["pilot"])
        allowed = choices(z, rule)
        report = {}
        for key, history in series.items():
            measured = z if key == "linear" else readings(rule, history)
            here = choices(measured, rule)
            new = np.logical_or.reduce([here[name] & ~valid for name, valid in allowed.items()])
            moved = np.logical_or.reduce(
                [here[name] != valid for name, valid in allowed.items()]
            )
            selected = np.searchsorted(np.array(rule["cuts_m"], float), measured)
            original = np.searchsorted(np.array(rule["cuts_m"], float), z)
            report[key] = dict(
                worst_change=np.max(abs(measured - z)),
                changed=int(moved.sum()),
                new=int(new.sum()),
                outside=np.flatnonzero(new),
                central_switch=int(np.sum(selected != original)),
                ambiguous=int(np.sum(np.sum(list(here.values()), axis=0) > 1)),
                results=lift(measured, rule, ranges, height),
                readings=measured,
            )
        pilot_trials[cap] = report
    selected = {0, 778, 24, 517, 40}
    near = np.flatnonzero(abs(height - 8) <= 0.30)
    selected.update(map(int, near))
    trial = specification["rules"]["260"]
    priority = {}
    for name in ("linear", "fine"):
        can = choices(pilot_trials["260"][name]["readings"], trial)
        for key, allowed in can.items():
            ids = np.flatnonzero(allowed)
            largest = ids[np.argsort(-ranges[key][ids], kind="stable")[:4]]
            priority[name + "-" + key] = largest
            selected.update(map(int, largest))
    fine = choices(pilot_trials["260"]["fine"]["readings"], trial)
    jobs = [(i, k) for i in sorted(selected) for k in sorted(fine) if fine[k][i]]
    return dict(
        identity=identity(),
        pilots=pilot_trials,
        sampled=ranges,
        near=near,
        largest=priority,
        selected=sorted(selected),
        jobs=jobs,
    )


def launch(word, name, grid):
    sea, _ = programs()
    if not 0 <= word < 1024 or grid not in (96, 144):
        raise ValueError("Unsupported nonlinear challenge")
    signs = sign_table(sea.groups)[word, sea.group]
    commands = read(SOURCE)["commands"]
    controlled = change(replace(sea, split=sea.split * signs), np.array(commands[name], float))
    report = simulate(controlled, grid)
    return dict(
        word=word,
        command=name,
        grid=grid,
        target=report["target"]["wave"],
        inner=report["patch"]["range"]["max"],
        where=report["patch"]["range"]["where"],
        local_wave=report["patch"]["wave"]["max"],
        count=report["patch"]["range"]["exceeding"],
        wider=report["wide"]["wave"]["max"],
        wide_count=report["wide"]["wave"]["exceeding"],
        drift=report["drift"],
        disagreement=report["maximum_grid_discrepancy"],
    )


def stage(folder, plan, n, jobs, progress):
    measured = []
    for i, (word, key) in enumerate(jobs):
        file = folder / f"{n}-{word}-{key}.json"
        if file.is_symlink():
            raise ValueError("Unsafe replay path")
        if not file.exists():
            result = launch(word, key, n)
            if identity() != plan["identity"]:
                raise ArithmeticError("Implementation changed during computation")
            save(file, dict(identity=plan["identity"], value=result))
        row = read(file)
        value = row["value"]
        if (
            row["identity"] != plan["identity"]
            or value["word"] != word
            or value["command"] != key
            or value["grid"] != n
            or value["disagreement"] > 1e-10
        ):
            raise ArithmeticError("Inconsistent policy replay")
        measured.append(value)
        progress(f"{n} grid · {i + 1}/{len(jobs)} · {word} {key}: {value['inner']:.6f} m")
    return measured


def record(file, expected):
    if file.is_symlink() or (file.exists() and serialize(read(file)) != serialize(expected)):
        raise ValueError("Different study already present. Choose a new run directory.")
    if not file.exists():
        save(file, expected)


def study(cache, folder, progress=print):
    if folder.is_symlink() or (
        folder.exists() and any(folder.iterdir()) and not (folder / "design.json").is_file()
    ):
        raise ValueError("Use a dedicated policy run folder")
    folder.mkdir(exist_ok=True, parents=True)
    with threadpool_limits(1):
        plan = design(cache)
        record(folder / "design.json", plan)
        progress(f"{len(plan['jobs'])} selected simulations")
        fine = stage(folder, plan, 96, plan["jobs"], progress)
        hardest = sorted(fine, key=lambda r: -r["inner"])[:4]
        extra = stage(folder, plan, 144, [(r["word"], r["command"]) for r in hardest], progress)
        result = dict(**plan, runs=fine, refined=extra)
        record(folder / "policy.json", result)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orbits", type=Path, default=Path("runs/local/orbits"))
    parser.add_argument("--out", type=Path, default=Path("runs/local/policy"))
    args = parser.parse_args()
    study(args.orbits, args.out, lambda s: print(s, flush=True))
