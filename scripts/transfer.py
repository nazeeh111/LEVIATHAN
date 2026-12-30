"""A fixed challenge in an oscillator family, using unrounded latent parameters."""

import argparse
import math
import random
from pathlib import Path

from leviathan.evidence import CHECKS
from leviathan.holdout import challenge
from leviathan.planner import parse, plan
from leviathan.records import digest, read, serialize
from leviathan.scenarios import resonance


def test_points():
    rng = random.Random(28137)
    lines = [resonance().splitlines()[0]]
    for k in range(1000):
        freq = rng.uniform(0.75, 3.25)
        amplitude = rng.uniform(0.9, 1.1)
        damping = rng.uniform(0.015, 0.025)
        phase = rng.uniform(-math.pi / 8, math.pi / 8)
        cells = [f"Trial-{k}"]
        for tick in (0, 2, 3, 6):
            true = amplitude * math.cos(freq * tick * math.pi / 6 + phase)
            measured = true + rng.uniform(-0.24999, 0.24999)
            cells.append(f"{measured:.6f}")
        for w in (1, 2, 3):
            response = amplitude / math.hypot(w * w - freq * freq, 2 * damping * freq * w)
            cells.append(f"{response - 0.000001:.6f}..{response + 0.000001:.6f}")
        lines.append(",".join(cells))
    return "\n".join(lines) + "\n"


def study():
    table = resonance()
    text = test_points()
    test = parse(text)
    reports = {}
    for key, src in dict(resonance=table, **read(CHECKS / "structure.json")).items():
        t = parse(src)
        record = plan(t, 1, "0.25")
        result = challenge(t, record, test)
        early = plan(t, 1, "0.25", by=3)
        reports[key] = dict(
            test=result,
            plans=[record, plan(t, 1, "0.25", missing=1)],
            early=early,
            early_test=challenge(t, early, test) if early["status"] == "guaranteed" else None,
        )
    return dict(resonance=table, test=text, results=reports, source=digest(Path(__file__)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    report = study()
    with args.out.open("x", encoding="utf8") as stream:
        stream.write(serialize(report) + "\n")
    for key, row in report["results"].items():
        print(key, row["test"])
