"""Compare a world and a saved command, including outside the objective.

For example, run python -m scripts.compare 152 B --grid 144 --out case.json.
This can deliberately select a command that would never be issued by a
given rule. No claim of eligibility is made.
"""

import argparse
from pathlib import Path

from threadpoolctl import threadpool_limits

from leviathan.records import serialize
from leviathan.spillover import WIDE, effect, identity, replay


def experiment(word, program, grid):
    if not 0 <= word < 1024 or program not in ("A", "B", "C", "D") or grid not in (96, 144):
        raise ValueError("Check the world, stored program and grid")
    stamp = identity()
    with threadpool_limits(1):
        before = replay(word, "untreated", grid)
        after = replay(word, program, grid)
    if identity() != stamp:
        raise ArithmeticError("Methods changed while calculating")
    return dict(
        identity=stamp, axis=WIDE, before=before, after=after, summary=effect(before, after)
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("word", type=int)
    p.add_argument("program", choices=list("ABCD"))
    p.add_argument("--grid", type=int, choices=(96, 144), default=96)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        p.error("Use a new path")
    obs = experiment(args.word, args.program, args.grid)
    with args.out.open("x", encoding="utf-8") as f:
        f.write(serialize(obs) + "\n")
    print(obs["summary"])
