"""Recompute the test list after the newly observed A2 counterexample."""

import argparse
from pathlib import Path

from threadpoolctl import threadpool_limits

from . import alternate, indispensable, planner, policy, remedy
from . import guard_study as trial
from .evidence import CHECKS
from .records import digest

PANELS = {
    "patch-five": ".55",
    "balanced-five": ".54",
    "precise-five": ".53",
    "extended-seven": ".55",
}


def design():
    cases = {}
    for name, error in PANELS.items():
        data = planner.parse(remedy.example(name))
        result = indispensable.analyze(data, 8, error, 0)
        if result["status"] != "sufficient":
            raise ValueError("Conflicting permissions")
        cases[name] = [int(c["world"]) for c in result["cells"] if c["action"] == "A1"]
    previous = alternate.design()["cases"]
    ids = sorted(set().union(*cases.values()) - set().union(*previous.values()))
    return dict(
        source=trial.identity(),
        inputs={
            k: digest(CHECKS / (k + ".json")) for k in ("setup-error", "patch", "after-move")
        },
        cases=cases,
        jobs=[[n, w, k] for n in (96, 144) for w in ids for k in (trial.HOLD, "A1")],
    )


def process(out, part=0, parts=1, finish=False):
    plan = design()
    if not 0 <= part < parts <= len(plan["jobs"]):
        raise ValueError("Invalid partition")
    if out.is_symlink() or (
        out.exists() and any(out.iterdir()) and not (out / "plan.json").is_file()
    ):
        raise ValueError("Use a dedicated directory")
    out.mkdir(exist_ok=True, parents=True)
    policy.record(out / "plan.json", plan)
    data = {96: [], 144: []}
    with threadpool_limits(1):
        for n, w, k in plan["jobs"] if finish else plan["jobs"][part::parts]:
            value = trial.lookup(out, plan["source"], n, w, k, not finish)
            print(n, w, k, value["inner"], flush=True)
            data[n].append(value)
    if finish or parts == 1:
        policy.record(
            out / "retest.json",
            dict(**plan, coarse=trial.compare(data[96]), fine=trial.compare(data[144])),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--finish", action="store_true")
    a = p.parse_args()
    process(a.out, a.part, a.parts, a.finish)
