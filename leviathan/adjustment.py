"""Matched cubic challenges for a single common change to two launch programs."""

from __future__ import annotations

import argparse
import hashlib
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from . import launch, policy, spillover
from .records import digest, read, save, serialize
from .retime import change
from .twins import sign_table

PAIR = 35
TRIALS = ("67", "68", "200")
TRANSFER = {8: "A", 16: "A", 128: "B", 515: "A"}
CASES = {5: ("B", (-72, 72)), 296: ("A", (288, -240))}
GRIDS = (96, 144)


def command(key):
    if key == "untreated":
        return np.zeros(48)
    if not key or key[0] not in ("A", "B") or key[1:] not in ("", *TRIALS):
        raise ValueError("Unknown survey program")
    values = [Decimal(v) for v in read(policy.SOURCE)["commands"][key[0]]]
    if key[1:]:
        values[PAIR] += Decimal(key[1:]) / 1000
    if len(values) != 48 or max(map(abs, values)) > Decimal("0.260"):
        raise ValueError("Delay cap exceeded")
    return np.array(values, float)


def identity():
    return {
        **launch.specification(),
        "commands": digest(policy.SOURCE),
        "adjustment": digest(Path(__file__)),
        "spillover": digest(Path(spillover.__file__)),
    }


def solve(word, key, grid):
    base, _ = launch.programs()
    signs = sign_table(base.groups)[word, base.group]
    sea = change(replace(base, split=base.split * signs), command(key))
    output = launch.simulate(sea, grid)
    return dict(
        word=word,
        command=key,
        grid=grid,
        height=output["wide"]["wave"]["values"],
        inner=output["patch"]["range"]["max"],
        target=output["target"]["wave"],
        drift=output["drift"],
        discrepancy=output["maximum_grid_discrepancy"],
    )


def jobs():
    for grid in GRIDS:
        for word, (key, _) in CASES.items():
            for action in ("untreated", key, *(key + n for n in TRIALS)):
                yield word, action, grid
        for word, key in TRANSFER.items():
            yield word, "untreated", grid
            yield word, key + "200", grid


def validate(row, job):
    if (row["word"], row["command"], row["grid"]) != job:
        raise ValueError("Wrong replay")
    heights = np.asarray(row["height"])
    if heights.shape != (25, 25) or not np.isfinite(heights).all() or heights.min() < 0:
        raise ValueError("Invalid survey field")
    if not np.isfinite([row[k] for k in ("inner", "target", "drift", "discrepancy")]).all():
        raise ValueError("Non-finite evolution")
    if (
        abs(row["target"] - heights[15, 12]) > 1e-10
        or row["target"] > row["inner"] + 1e-10
        or not 0 <= row["discrepancy"] <= 1e-10
    ):
        raise ValueError("Inconsistent replay")


def summary(rows):
    if len(rows) != len(list(jobs())):
        raise ValueError("Incomplete matched replay")
    result = []
    before = None
    for row, job in zip(rows, jobs(), strict=True):
        validate(row, job)
        word, key, grid = job
        if key == "untreated":
            before = row
        x, y = CASES[word][1] if word in CASES else (0, 72)
        heights = np.asarray(row["height"])
        result.append(
            dict(
                word=word,
                command=key,
                grid=grid,
                inner=row["inner"],
                location=[x, y],
                local=heights[(y + 288) // 24, (x + 288) // 24],
                maximum=heights.max(),
                changes=spillover.effect(before, row),
            )
        )
    return result


def checksum(data):
    return hashlib.sha256(serialize(data).encode()).hexdigest()


def replay(folder, progress=print):
    folder = Path(folder)
    tasks = list(jobs())
    paths = [folder / f"{g}-{w}-{k}.json" for w, k, g in tasks]
    final = folder / "adjustment.json"
    if folder.is_symlink() or (
        folder.exists()
        and any(p.is_symlink() or p not in [*paths, final] for p in folder.iterdir())
    ):
        raise ValueError("Use a dedicated output directory")
    origin = identity()
    rows = []
    with threadpool_limits(limits=1):
        for path, job in zip(paths, tasks, strict=True):
            if not path.exists():
                if final.exists():
                    raise ValueError("Missing member of a completed replay")
                progress(f"Computing {path.stem}")
                value = solve(*job)
                validate(value, job)
                if identity() != origin:
                    raise ValueError("Model changed during replay")
                save(path, dict(sources=origin, value=value, sha256=checksum([origin, value])))
            packet = read(path)
            row = packet["value"]
            if packet["sources"] != origin or packet["sha256"] != checksum([origin, row]):
                raise ValueError("Stale or damaged simulation")
            validate(row, job)
            rows.append(row)
            progress(f"{path.stem} · inner {row['inner']:.6f} m")
    study = dict(sources=origin, fields=rows, comparison=summary(rows))
    policy.record(final, study)
    return study


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("runs/local/adjustment"))
    result = replay(parser.parse_args().out, lambda item: print(item, flush=True))
    print(serialize(result["comparison"]))
