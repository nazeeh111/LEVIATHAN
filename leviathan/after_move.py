"""Two frozen response branches after a one-gauge relocation."""

from __future__ import annotations

import argparse
from pathlib import Path

from threadpoolctl import threadpool_limits

from . import guard_study as trial
from . import placement, policy
from .evidence import CHECKS
from .records import digest, read

KEYS = ((114, "untreated"), (312, "A2"))
GRIDS = ((96, "coarse"), (144, "fine"))


def plan():
    study = placement.study()
    panel = study["five"]["layouts"]["revised"]["levels_um"].copy()
    move = read(CHECKS / "relocation.json")
    if move["sites_mm"]["demonstration"][0] != [-289500, 441000]:
        raise ValueError("Unknown demonstration layout")
    panel[0] = move["first_levels_um"]["demonstration"]
    loss = placement.costs(study, True)
    loss[114][0] = [placement.LIMIT] * 2
    branches = []
    jobs = set()
    for w, command in KEYS:
        active = [
            i
            for i in range(1024)
            if all(max(s[i][0], s[w][0]) - min(s[i][1], s[w][1]) <= 1100000 for s in panel)
        ]
        choices = [
            k
            for j, k in enumerate(placement.COMMANDS)
            if all(loss[i][j][1] < placement.LIMIT for i in active)
        ]
        if command not in choices or any(i != w and i in active for i, _ in KEYS):
            raise ValueError("Ambiguous trigger or no shared response")
        branches.append(dict(trigger=w, worlds=active, command=command, options=choices))
        jobs.update((i, k) for i in active for k in (trial.HOLD, command))
    if [len(b["worlds"]) for b in branches] != [17, 11]:
        raise ValueError("Branch membership changed")
    previous = ("guarded", "ambiguity", "forced")
    existing = set()
    for name in previous:
        original = read(CHECKS / (name + ".json"))
        for n, label in GRIDS:
            existing.update((n, r["word"], r["command"]) for r in original[label])
    ordered = sorted(jobs, key=lambda job: (job[0], job[1] != trial.HOLD, job[1]))
    pairs = [[n, i, k] for n, _ in GRIDS for i, k in ordered]
    return dict(
        branches=branches,
        source=trial.identity(),
        implementation=digest(Path(__file__)),
        table=digest(Path(placement.__file__)),
        inputs={
            k: digest(CHECKS / (k + ".json"))
            for k in (*previous, "relocation", "five-gauges", "control-check")
        },
        jobs=pairs,
        prior=[r for r in pairs if tuple(r) in existing],
    )


def process(out, part=0, parts=1, plan_only=False, finish=False):
    if out.is_symlink() or (
        out.exists() and any(out.iterdir()) and not (out / "plan.json").is_file()
    ):
        raise ValueError("Use a dedicated output directory")
    setup = plan()
    out.mkdir(parents=True, exist_ok=True)
    policy.record(out / "plan.json", setup)
    if not 0 <= part < parts <= len(setup["jobs"]):
        raise ValueError("Incorrect partition")
    if plan_only:
        print(setup["branches"], len(setup["jobs"]), len(setup["prior"]))
        return
    jobs = setup["jobs"] if finish else setup["jobs"][part::parts]
    records = {n: [] for n, _ in GRIDS}
    with threadpool_limits(limits=1):
        for index, (n, w, k) in enumerate(jobs, 1):
            field = trial.lookup(out, setup["source"], n, w, k, not finish)
            records[n].append(field)
            print(
                f"{index}/{len(jobs)} {n} world {w} {k} inner {field['inner']:.5f} m",
                flush=True,
            )
    if parts == 1 or finish:
        if setup != plan():
            raise ValueError("Study changed during replay")
        policy.record(
            out / "after-move.json",
            dict(**setup, **{label: trial.compare(records[n]) for n, label in GRIDS}),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--part", type=int, default=0)
    parser.add_argument("--parts", type=int, default=1)
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--finish", action="store_true")
    args = parser.parse_args()
    process(args.out, args.part, args.parts, args.plan, args.finish)
