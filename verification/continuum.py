"""Verify the partition and a cheaper middle-sample threshold analytically.

No search or learning code is used. All splits bisect the designated closed
rational coordinate and replace exactly one cell with both children.
"""

from __future__ import annotations

import json
from fractions import Fraction as F
from pathlib import Path

from certify import PI, S, add, check, circular, enc, fixed_text, mul, root
from structure import HEADER, cell

HERE = Path(__file__).parent


def initial():
    return {
        f"Band-{i}": ((F(30 + i, 40), F(31 + i, 40)), (F(9, 10), F(11, 10))) for i in range(100)
    }


def evaluate(box, ticks=(0, 2, 3, 6)):
    (a, b), (f, g) = box
    samples = []
    losses = []
    for tick in ticks:
        left, right = tick * a / 6, tick * b / 6
        bounds = [circular(mul(PI, enc(x)))[0] for x in (left, right)]
        for k in range(4):
            if left <= k <= right:
                bounds.append(enc((-1) ** k))
        r = min(q[0] for q in bounds), max(q[1] for q in bounds)
        samples.append(cell(*mul((enc(f)[0], enc(g)[1]), r)))
    for w in range(1, 4):
        ends = [(w * w - v * v) ** 2 for v in (a, b)]
        s = 0 if a <= w <= b else min(ends)
        t = max(ends)
        z = root(
            add(
                (enc(s)[0], enc(t)[1]),
                (enc((F(3, 100) * w * a) ** 2)[0], enc((F(5, 100) * w * b) ** 2)[1]),
            )
        )
        check(z[0] > 0, "unbounded response")
        losses.append(cell(enc(f)[0] * S // z[1], -(-enc(g)[1] * S // z[0])))
    return samples, losses


def as_csv(partition):
    lines = [HEADER]
    for name, box in partition.items():
        x, y = evaluate(box)
        lines.append(",".join([name, *x, *y]))
    return "\n".join(lines) + "\n"


def bound():
    # High failure implies nu > 2.81. Middle failure confines nu near 2.
    check(F("2.81") ** 2 < 9 - F("1.1"), "high range")
    near = []
    for f, g, d in [("0.9", "0.95", "0.254"), ("0.95", "1.1", "0.30")]:
        check((2 - F(d)) ** 2 < 4 - F(g) and (2 + F(d)) ** 2 > 4 + F(g), "middle range")
        near.append(mul(enc(-F(f)), circular(mul(PI, enc(F(d) / 2)))[0])[0:2])
    far = mul(enc("-1.1"), circular(mul(PI, enc(F("0.19") / 2)))[1])
    threshold = enc("-0.576")
    margin = enc("0.25")
    check(far[0] - margin[1] > threshold[1], "high threshold")
    check(max(r[1] for r in near) + margin[1] < threshold[0], "middle threshold")
    return dict(
        threshold="-0.576",
        unsafe_high_report_above=fixed_text(far[0] - margin[1], S, 9, False),
        unsafe_mid_report_below=fixed_text(max(r[1] for r in near) + margin[1], S, 9),
    )


def verify(path=HERE / "refinement.json"):
    data = json.loads(path.read_text())
    boxes = initial()
    check(
        as_csv(boxes) == json.loads((HERE / "structure.json").read_text())["bands"],
        "different initial partition",
    )
    for entry in data["search"]["splits"]:
        name, j = entry["parent"], entry["axis"]
        check(name in boxes and j in (0, 1), "unknown box or split")
        old = boxes.pop(name)
        left, right = old[j]
        at = (left + right) / 2
        for suffix, span in [("L", (left, at)), ("R", (at, right))]:
            boxes[name + suffix] = old[:j] + (span,) + old[j + 1 :]
    check(as_csv(boxes) == data["table"], "cells do not cover this partition")
    # Project the two potentially dangerous actions onto the Middle axis.
    danger = {1: [], 2: []}
    for row in data["table"].splitlines()[1:]:
        cells = row.split(",")
        for j in danger:
            if F(cells[5 + j].split("..")[-1]) >= 1:
                q = cells[3].split("..")
                danger[j].append((F(q[0]) - F(1, 4), F(q[-1]) + F(1, 4)))
    upper = max(r[1] for r in danger[1])
    lower = min(r[0] for r in danger[2])
    check(upper < lower, "no strict separating threshold from this partition")
    return dict(
        status="passed",
        cells=len(boxes),
        gap=str(lower - upper),
        cut=str((lower + upper) / 2),
        direct=bound(),
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", nargs="?", type=Path, default=HERE / "refinement.json")
    print(json.dumps(verify(p.parse_args().file), sort_keys=True))
