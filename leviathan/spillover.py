"""Matched untreated and controlled surveys for the wider-grid follow-up."""

from __future__ import annotations

import argparse
import hashlib
from dataclasses import replace
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from . import policy, startup
from .launch import WIDE, programs, simulate
from .records import digest, read, save, serialize
from .retime import change
from .twins import sign_table


def selected(original, signed):
    required = {(0, "A"), (30, "A")}
    for r in [*original, *signed]:
        if r["wider"] >= 8:
            required.add((r["word"], r["command"]))
    peak = max(signed, key=lambda r: r["inner"])
    required.add((peak["word"], peak["command"]))
    order = sorted(signed, key=lambda r: -r["wider"])[:2]
    return [[w, k, 96] for w, k in sorted(required)] + [
        [r["word"], r["command"], 144] for r in order
    ]


def load_design(first, second):
    p = read(first / "design.json")
    s = read(second / "design.json")
    if p["identity"] != policy.identity() or serialize(s) != serialize(startup.plan(p)):
        raise ValueError("The intervention studies have changed")
    originals = {}
    for w, k in p["jobs"]:
        record = read(first / f"96-{w}-{k}.json")
        if record["identity"] != p["identity"]:
            raise ValueError("Changed original challenge")
        value = record["value"]
        startup.audit(value, w, k, 96)
        originals[w, k] = value
    additional = {}
    for w, k in s["jobs"]:
        additional[w, k] = originals.get((w, k)) or startup.get(
            second, s["identity"], (w, k), 96, False
        )
    cases = selected(list(originals.values()), list(additional.values()))
    return cases, {**originals, **additional}


def replay(word, key, grid):
    base, _ = programs()
    signs = sign_table(base.groups)[word, base.group]
    sea = replace(base, split=base.split * signs)
    if key != "untreated":
        sea = change(sea, np.asarray(read(policy.SOURCE)["commands"][key], float))
    output = simulate(sea, grid)
    field = output["wide"]["wave"]
    return dict(
        word=word,
        command=key,
        grid=grid,
        height=field["values"],
        maximum=field["max"],
        location=field["where"],
        range=output["patch"]["range"]["max"],
        target=output["target"]["wave"],
        drift=output["drift"],
        discrepancy=output["maximum_grid_discrepancy"],
    )


def effect(before, after):
    a, b = np.asarray(before["height"]), np.asarray(after["height"])
    if a.shape != (25, 25) or b.shape != a.shape or not np.all(np.isfinite([a, b])):
        raise ValueError("Survey dimensions")
    x, y = a >= 8, b >= 8

    def count(mask):
        return int(np.count_nonzero(mask))

    return dict(
        before=count(x),
        after=count(y),
        added=count(~x & y),
        removed=count(x & ~y),
        retained=count(x & y),
        largest_increase=float(np.max(b - a)),
        largest_decrease=float(np.max(a - b)),
    )


def identity():
    return {**startup.identity(), "spillover": digest(Path(__file__))}


def checked(folder, ident, w, k, n):
    file = folder / f"{n}-{w}-{k}.json"
    if file.is_symlink():
        raise ValueError("Unexpected survey path")
    if not file.exists():
        row = replay(w, k, n)
        if identity() != ident:
            raise ValueError("Source changed during simulation")
        save(
            file,
            dict(
                identity=ident,
                value=row,
                sha256=hashlib.sha256(serialize(row).encode()).hexdigest(),
            ),
        )
    data = read(file)
    row = data["value"]
    if (
        data["identity"] != ident
        or hashlib.sha256(serialize(row).encode()).hexdigest() != data["sha256"]
    ):
        raise ValueError("Changed survey")
    if [row["word"], row["command"], row["grid"]] != [w, k, n] or row["discrepancy"] > 1e-10:
        raise ValueError("Invalid survey identity")
    return row


def study(first, second, folder):
    jobs, expected = load_design(first, second)
    print(f"{len(jobs)} matched cases", flush=True)
    ident = identity()
    if folder.is_symlink() or (
        folder.exists() and any(folder.iterdir()) and not (folder / "design.json").is_file()
    ):
        raise ValueError("Choose a dedicated survey folder")
    folder.mkdir(parents=True, exist_ok=True)
    policy.record(folder / "design.json", dict(identity=ident, jobs=jobs))
    rows = []
    for i, (word, key, n) in enumerate(jobs, 1):
        baseline = checked(folder, ident, word, "untreated", n)
        controlled = checked(folder, ident, word, key, n)
        if n == 96 and abs(controlled["maximum"] - expected[word, key]["wider"]) > 1e-9:
            raise ArithmeticError("Wider maximum differs from the earlier calculation")
        summary = effect(baseline, controlled)
        rows.append(dict(before=baseline, after=controlled, summary=summary))
        print(f"{i}/{len(jobs)} · {word} {key} · {n} · {summary}", flush=True)
    result = dict(axis=WIDE, jobs=jobs, identity=ident, pairs=rows)
    policy.record(folder / "survey.json", result)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--policy", type=Path, default=Path("runs/local/policy"))
    p.add_argument("--startup", type=Path, default=Path("runs/local/startup"))
    p.add_argument("--out", type=Path, default=Path("runs/local/spillover"))
    args = p.parse_args()
    with threadpool_limits(1):
        study(args.policy, args.startup, args.out)
