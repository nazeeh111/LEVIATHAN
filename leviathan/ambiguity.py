"""Test the fixed alternative for every report compatible with either trigger."""

from __future__ import annotations

import argparse
from pathlib import Path

from threadpoolctl import threadpool_limits

from . import guard_study as trial
from . import policy, survey_menu
from .evidence import CHECKS, RECEIPTS
from .neighborhood import cover
from .planner import parse
from .records import digest, read, serialize

GRIDS = (96, 144)
ALTERNATIVE = "A2"


def design(coarse):
    failed = [(r["word"], r["command"]) for r in coarse if r["inner"] >= 8 or r["added"]]
    triggers = sorted(w for w, k in failed if k == "B2")
    if triggers != [4, 846]:
        raise ValueError("Check the original B2 challenge")
    names = ("co_design", "menus", "repair", "continuous", "sites", "array_limit", "joint")
    evidence = {key: read(CHECKS / RECEIPTS[key]) for key in names}
    evidence["control_check"] = {"vetoes": failed}
    table = parse(survey_menu.survey_csv("veto2", evidence))
    result = cover(table, [str(w) for w in triggers], 8, "0.55", 0)
    for w in triggers:
        expected = {ALTERNATIVE} if w == 4 else {ALTERNATIVE, "Unchanged"}
        if set(cover(table, [str(w)], 8, "0.55", 0)["actions"]) != expected:
            raise ValueError("Alternative changed")
    if len(result["worlds"]) != 13 or result["actions"] != [ALTERNATIVE]:
        raise ValueError("Trigger sets changed")
    return result


def plan(base):
    source = trial.identity()
    schedule = read(base / "plan.json")
    pressure, outside, jobs = trial.selection()
    if serialize(schedule) != serialize(
        dict(source=source, jobs=jobs, pressure=pressure, outside=outside)
    ):
        raise ValueError("Different base study")
    coarse = trial.compare([trial.lookup(base, source, 96, w, k, False) for w, k in jobs])
    prior = {96: set(jobs), 144: set(trial.refined(coarse))}
    result = design(coarse)
    moves = [
        (n, int(w), k)
        for n in GRIDS
        for w in result["worlds"]
        for k in (trial.HOLD, ALTERNATIVE)
    ]
    reuse = [(n, w, k) for n, w, k in moves if (w, k) in prior[n]]
    extra = [m for m in moves if m not in reuse]
    if len(extra) != 42:
        raise ValueError("Different study coverage")
    return dict(
        source=source,
        methods={
            key: digest(Path(__file__).with_name(key + ".py"))
            for key in ("ambiguity", "neighborhood", "planner", "survey_menu")
        },
        joint=digest(CHECKS / "joint-receipt.json"),
        design=result,
        reuse=reuse,
        extra=extra,
    )


def process(base, out, part=0, parts=1, finish=False, progress=print):
    if (
        not 0 <= part < parts <= 42
        or out.is_symlink()
        or base.is_symlink()
        or base.resolve() == out.resolve()
    ):
        raise ValueError("Check the partition and output directories")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()) and not (out / "plan.json").is_file():
        raise ValueError("Use a dedicated run directory")
    study = plan(base)
    policy.record(out / "plan.json", study)
    with threadpool_limits(limits=1):
        if not finish:
            todo = study["extra"][part::parts]
            for i, (n, w, k) in enumerate(todo):
                row = trial.lookup(out, study["source"], n, w, k, True)
                progress(f"{i + 1}/{len(todo)} {n} world {w} {k} inner {row['inner']:.5f} m")
        if finish or parts == 1:
            results = {}
            for n, key in zip(GRIDS, ("coarse", "fine"), strict=True):
                rows = []
                for name in study["design"]["worlds"]:
                    w = int(name)
                    for action in (trial.HOLD, ALTERNATIVE):
                        folder = base if (n, w, action) in study["reuse"] else out
                        rows.append(trial.lookup(folder, study["source"], n, w, action, False))
                results[key] = trial.compare(rows)
            if plan(base) != study:
                raise ValueError("Design changed")
            policy.record(out / "ambiguity.json", dict(**study, **results))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", type=Path, default=Path("runs/local/guarded"))
    p.add_argument("--out", type=Path, default=Path("runs/local/ambiguity"))
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--finish", action="store_true")
    args = p.parse_args()
    process(
        args.base,
        args.out,
        args.part,
        args.parts,
        args.finish,
        lambda msg: print(msg, flush=True),
    )
