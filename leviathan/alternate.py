"""Challenge all forced A1 cases and the reserve choice on the 312 branch."""

from __future__ import annotations

import argparse
from pathlib import Path

from threadpoolctl import threadpool_limits

from . import guard_study as trial
from . import indispensable, placement, planner, policy, remedy
from .evidence import CHECKS
from .records import digest, read


def design():
    cases = {}
    for key, example in (
        ("revised", placement.example("revised-five")),
        ("moved", remedy.example("moved-five")),
    ):
        result = indispensable.analyze(planner.parse(example), 8, ".55", 0)
        if result["status"] != "sufficient":
            raise ValueError("Incompatible panel")
        cases[key] = [int(row["world"]) for row in result["cells"] if row["action"] == "A1"]
    cases["alternative"] = read(CHECKS / "after-move.json")["branches"][1]["worlds"]
    ids = sorted(set().union(*cases.values()))
    return dict(
        source=trial.identity(),
        prior=digest(CHECKS / "after-move.json"),
        cases=cases,
        jobs=[[n, w, k] for n in (96, 144) for w in ids for k in (trial.HOLD, "A1")],
    )


def process(out, part=0, parts=1, finish=False):
    setup = design()
    if not 0 <= part < parts <= len(setup["jobs"]):
        raise ValueError("Invalid partition")
    if out.is_symlink() or (
        out.exists() and any(out.iterdir()) and not (out / "plan.json").is_file()
    ):
        raise ValueError("Use a dedicated directory")
    out.mkdir(exist_ok=True, parents=True)
    policy.record(out / "plan.json", setup)
    data = {96: [], 144: []}
    with threadpool_limits(1):
        for n, w, k in setup["jobs"] if finish else setup["jobs"][part::parts]:
            value = trial.lookup(out, setup["source"], n, w, k, not finish)
            print(n, w, k, value["inner"], flush=True)
            data[n].append(value)
    if finish or parts == 1:
        policy.record(
            out / "alternate.json",
            dict(**setup, coarse=trial.compare(data[96]), fine=trial.compare(data[144])),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--finish", action="store_true")
    a = p.parse_args()
    process(a.out, a.part, a.parts, a.finish)
