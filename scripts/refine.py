"""Use an interval model to refine a specified early observation."""

import argparse
import sys
from pathlib import Path

from leviathan.evidence import CHECKS
from leviathan.holdout import challenge
from leviathan.planner import Sensor, World, interval, parse, plan
from leviathan.records import digest, read, serialize
from leviathan.refinement import halves, refine

sys.path.insert(0, str(CHECKS))
from continuum import as_csv, evaluate, initial  # noqa: E402


def enclose(name, cell):
    samples, losses = evaluate(cell, (3,))
    return World(name, tuple(map(interval, samples)), tuple(map(interval, losses)))


def study(limit):
    domain = initial()
    _, result = refine(
        domain,
        enclose,
        (Sensor("Middle", 2, 3),),
        ("Low", "Mid", "High"),
        1,
        "0.25",
        max_splits=limit,
    )
    print("Refinement", result["status"], len(result["splits"]), flush=True)
    for event in result["splits"]:
        key = event["parent"]
        left, right = halves(domain.pop(key), event["axis"])
        domain[key + "L"] = left
        domain[key + "R"] = right
    text = as_csv(domain)
    table = parse(text)
    decisions = [plan(table, 1, "0.25", t, n) for t, n in [(3, 0), (6, 1)]]
    trials = parse(read(CHECKS / "transfer-study.json")["test"])
    tested = (
        challenge(table, decisions[0], trials)
        if decisions[0]["status"] == "guaranteed"
        else None
    )
    return dict(
        search=result,
        table=text,
        designs=decisions,
        transfer=tested,
        sources={k: digest(CHECKS / k) for k in ("structure.py", "continuum.py", "certify.py")},
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--steps", type=int, default=64)
    args = p.parse_args()
    if args.out.exists():
        p.error("Use a new output file")
    result = study(args.steps)
    with args.out.open("x", encoding="utf8") as f:
        f.write(serialize(result) + "\n")
    print(result["transfer"])
