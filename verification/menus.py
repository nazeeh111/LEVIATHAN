"""Outward bounds for every decision in the grouped tank.

Run from the project root with Python and NumPy. No forecasting or
decision-design code is used here. Integers represent micrometres.
"""

import argparse
import hashlib
import json

from certify import AMP, S, add, check, circular, divide, enc, mul, neg, rotate, total
from decision import ERR, HERE, SCALE, WORLDS, N, bit, fields, waves

UNIT = 1_000_000
PILOTS = [(60, -31), (66, -36), (42, -45), (126, -45), (138, -30), (72, -60)]


def outside(lo, hi):
    return [lo * UNIT // S, -(-hi * UNIT // S)]


def pilot(modes, y, time, x=-96):
    """One extra angle doubling keeps the earlier observations inside Taylor's range."""
    pairs = []
    for kx, ky, omega, phase in modes:
        half = circular(neg(divide(mul(omega, enc(time)), 2)))
        angle = rotate(circular(add(phase, mul(kx, enc(x)))), rotate(half, half))
        pairs.append(
            [mul(mul(AMP, angle[0]), circular(mul(ky, enc(y - 72 + z)))[0]) for z in (0, 144)]
        )
    return [
        outside(*total(pair[bit(w, j)] for j, pair in enumerate(pairs))) for w in range(WORLDS)
    ]


def calculate():
    inputs = HERE / "modes.json"
    choices = HERE / "decision.json"
    modes = list(waves(json.loads(inputs.read_text())["modes"]))
    commands = json.loads(choices.read_text())["commands"]
    check(len(modes) == N and set(commands) == set("ABCD"), "unexpected tank")
    correction = total(
        divide(
            mul(AMP, add(mul(enc(4), add(mul(kx, kx), mul(ky, ky))), divide(mul(w, w), 64))), 4
        )
        for kx, ky, w, _ in modes
    )[1]
    table = {}
    for y, time in PILOTS:
        table[str(y)] = dict(
            time=time,
            values=pilot(modes, y, time),
        )
    ranges, _ = fields(modes, [[0] * N, *commands.values()])
    outcomes = {
        name: [
            outside((int(value) - 2 * ERR) * SCALE, (int(value) + 2 * ERR) * SCALE + correction)
            for value in series
        ]
        for name, series in zip(["untreated", *commands], ranges, strict=True)
    }
    for word, necessary in [(0, "C"), (24, "D"), (517, "B")]:
        for name in "BCD":
            lo, hi = outcomes[name][word]
            check(hi < 8 * UNIT if name == necessary else lo >= 8 * UNIT, "choice check")
    return dict(
        modes=hashlib.sha256(inputs.read_bytes()).hexdigest(),
        schedules=hashlib.sha256(choices.read_bytes()).hexdigest(),
        unit=UNIT,
        worlds=WORLDS,
        pilots=table,
        loss=outcomes,
    )


if __name__ == "__main__":
    from pathlib import Path

    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--out", type=Path)
    out = args.parse_args().out
    result = calculate()
    if out:
        with out.open("x", encoding="utf8") as stream:
            stream.write(json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n")
    else:
        print(json.dumps(result, separators=(",", ":")))
