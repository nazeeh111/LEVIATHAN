"""Can a noisy pilot measurement select a safe command in the grouped model?

Only integer comparisons decide coverage. NumPy batches signed int64 sums.
The earlier interval primitives enclose all transcendental factors. Each
temporal range is local in space. Read docs/decisions.md for the scope.
"""

from __future__ import annotations

import hashlib
import json
from fractions import Fraction
from pathlib import Path

import numpy as np
from certify import (
    AMP,
    S,
    Z,
    add,
    check,
    circular,
    divide,
    enc,
    fixed_text,
    mul,
    neg,
    rotate,
    sub,
    total,
    wave_bounds,
)
from retiming import UNIT, harmonic_floor, oscillators, waves

HERE = Path(__file__).parent
GRID = 10**8
SQUARE = GRID**2
SPAN = range(-12, 13, 2)
N = 48
WORLDS = 1024
# Each range subtracts two sums of 96 signed products.
check(2 * 2 * N * (GRID + 2) ** 2 < 2**63 and S % SQUARE == 0, "unsafe int64 bound")
ERR = 2 * N * 5 * GRID
SCALE = S // SQUARE


def compact(v):
    q = v[0] * GRID // S
    check(v[1] * GRID <= (q + 2) * S and abs(q) <= GRID + 2, "uncertain factor")
    return q


def bit(word, j):
    return word >> (j % 10) & 1


def basis(modes, x, y, t):
    """Interval pilot history at a single point prior to any re-timing."""
    rows = []
    for kx, ky, omega, phase in modes:
        a = rotate(circular(add(phase, mul(kx, enc(x)))), circular(neg(mul(omega, enc(t)))))[0]
        rows.append(
            [mul(mul(AMP, a), circular(mul(ky, enc(y - 72 + shift)))[0]) for shift in (0, 144)]
        )
    return [total(row[bit(word, i)] for i, row in enumerate(rows)) for word in range(WORLDS)]


def entailed(modes, cap, points):
    """A weighted average valid independently of the command choice."""
    check(sum(Fraction(q["weight"]) for q in points) == 1, "bad witness weights")
    bound = 0
    for index, (kx, ky, w, phase) in enumerate(modes):
        a, b = Z, Z
        for item in points:
            x, y, t, u = map(Fraction, item["at"])
            check(
                abs(x) <= 12 and abs(y) <= 12 and abs(t) <= 18 and abs(u) <= 18,
                "outside protected region",
            )
            weight = Fraction(item["weight"])
            check(weight >= 0, "negative weight")
            if "word" in item:
                check(0 <= item["word"] < WORLDS, "invalid assignment")
                mirror = bit(item["word"], index)
            else:
                check(
                    len(item["assignment"]) == N and set(item["assignment"]) <= {"0", "1"},
                    "bad independent assignment",
                )
                mirror = int(item["assignment"][index])
            factor = mul(mul(AMP, enc(weight)), circular(mul(ky, enc(y + 144 * mirror)))[0])
            origin = add(phase, mul(kx, enc(x)))
            c1, s1 = circular(sub(origin, mul(w, enc(t))))
            c2, s2 = circular(sub(origin, mul(w, enc(u))))
            a = add(a, mul(factor, sub(c1, c2)))
            b = add(b, mul(factor, sub(s2, s1)))
        theta = mul(w, enc(cap))
        bound += harmonic_floor(a, b, neg(theta), theta)
    return bound


def traces(modes, command):
    """x and time factors, independent of the transverse sign choices."""
    origin = [
        add(phase, mul(w, enc(delay)))
        for (_, _, w, phase), delay in zip(modes, command, strict=True)
    ]
    temporal = oscillators(origin, [neg(divide(mode[2], 8)) for mode in modes])
    return np.array(
        [[[compact(c), compact(s)] for c, s in temporal(k * UNIT)] for k in range(-144, 145)],
        dtype=np.int64,
    )


def spatial(modes, x, y):
    rows = []
    for kx, ky, _, _ in modes:
        c, s = circular(mul(kx, enc(x)))
        row = []
        for north in (y, y + 144):
            factor = mul(AMP, circular(mul(ky, enc(north)))[0])
            row.append([compact(mul(factor, c)), compact(mul(factor, neg(s)))])
        rows.append(row)
    return np.array(rows, dtype=np.int64)


def fields(modes, commands):
    """For each command, every 10-bit choice, every node and every time."""
    mesh = {(x, y): spatial(modes, x, y) for x in SPAN for y in SPAN}
    check(len(mesh) == 169, "patch changed")
    maximum = np.zeros((len(commands), WORLDS), dtype=np.int64)
    center = {}
    for j, command in enumerate(commands):
        clock = traces(modes, command)
        check(clock.shape == (289, 48, 2), "timing grid")
        for (x, y), space in mesh.items():
            # Two product terms per mode. Each block adds a previously
            # unused residue class. Adjacent halves differ in the next bit.
            both = (
                clock[:, :, 0, None] * space[None, :, :, 0]
                + clock[:, :, 1, None] * space[None, :, :, 1]
            )
            signal = np.zeros((1, 289), np.int64)
            for i in range(10):
                parts = both[:, i::10, :].sum(axis=1)
                signal = np.concatenate([signal + parts[:, 0], signal + parts[:, 1]])
            check(signal.shape == (WORLDS, 289) and signal.dtype == np.int64, "sign order")
            np.maximum(maximum[j], np.ptp(signal, axis=1), out=maximum[j])
            if (x, y) == (0, 0):
                center[j] = signal
    return maximum, center


def allowed(q, reads):
    """Closed bins at each cut, so ties are checked in both adjacent bins."""
    limit = enc(q["uncertainty_m"])[1]
    cuts = [enc(v) for v in q["cuts_m"]]
    check(
        limit >= 0 and all(a[1] < b[0] for a, b in zip(cuts[:-1], cuts[1:], strict=True)),
        "malformed bins",
    )
    check(len(q["choose"]) == len(cuts) + 1, "missing action")
    answer = []
    for lo, hi in reads:
        answer.append(
            [
                label
                for k, label in enumerate(q["choose"])
                if (k == 0 or hi + limit >= cuts[k - 1][0])
                and (k == len(cuts) or lo - limit <= cuts[k][1])
            ]
        )
    check(all(answer), "uncovered pilot value")
    return answer


def verify(src=HERE / "decision.json"):
    data = json.loads(src.read_text())
    inputs = HERE / "modes.json"
    modes = list(waves(json.loads(inputs.read_text())["modes"]))
    check(len(modes) == N, "wrong number of modes")
    proof = data["conflict"]
    check({item["word"] for item in proof} == {24, 517}, "grouped conflict")
    lower = entailed(modes, "0.26", proof)
    ungrouped = entailed(modes, "0.26", [data["independent"]])
    check(min(lower, ungrouped) > 8 * S, "insufficient impossibility bound")
    error = total(
        divide(
            mul(AMP, add(mul(enc(4), add(mul(kx, kx), mul(ky, ky))), divide(mul(w, w), 64))), 4
        )
        for kx, ky, w, _ in modes
    )[1]
    speed = total(mul(mul(enc(2), AMP), w) for _, _, w, _ in modes)[1]
    names = list(data["commands"])
    commands = list(data["commands"].values())
    raw, center = fields(modes, [[0] * N, *commands])
    out = {}
    check(set(data["rules"]) == {"250", "260"}, "both timing budgets required")
    for cap, rule in data["rules"].items():
        check(
            rule["pilot"] == ([-96, 60, -31] if cap == "260" else [-96, 66, -36]),
            "pilot position or time",
        )
        check(
            rule["uncertainty_m"] == ("0.39" if cap == "260" else "0.05"),
            "observation error budget",
        )
        check(len(rule["choose"]) == (2 if cap == "260" else 3), "number of settings")
        for name in rule["choose"]:
            d = data["commands"][name]
            check(
                len(d) == N and max(abs(Fraction(x)) for x in d) <= Fraction(int(cap), 1000),
                "out-of-budget shift",
            )
        readings = basis(modes, *rule["pilot"])
        choices = allowed(rule, readings)
        entries = [
            (int(raw[names.index(name) + 1, i]), i, name)
            for i, possible in enumerate(choices)
            for name in possible
        ]
        worst, i, name = max(entries)
        upper = (worst + 2 * ERR) * SCALE + error
        check(upper < 8 * S, "reachable command does not certify the square")
        guaranteed_microseconds = (8 * S - upper - 1) * 10**6 // speed
        out[cap] = dict(
            words=len(choices),
            checks=len(entries),
            at_risk=i,
            command=name,
            grid_upper_m=fixed_text(worst + 2 * ERR, SQUARE, 8),
            upper_m=fixed_text(upper, S, 8),
            added_jitter_us=guaranteed_microseconds,
        )
        if cap == "260":
            # Unmodified sampled wave heights straddle the threshold yet
            # these pilot intervals share an exact possible measurement.
            shared = enc("-2.335")
            delta = enc("0.005")[0]
            examples = []
            for word in (0, 778):
                lo, hi = readings[word]
                check(max(hi - shared[0], shared[1] - lo) <= delta, "different pilot values")
                row = center[0][word].tolist()
                height = wave_bounds([[v] for v in row], ERR)
                limit = (int(raw[0, word]) + 2 * ERR) * SCALE + error
                if word == 0:
                    check(height[0] > 8 * SQUARE, "expected a large wave")
                else:
                    check(height[1] < 8 * SQUARE, "expected a small wave")
                examples.append(
                    dict(
                        word=word,
                        pilot_m=[fixed_text(lo, S, 8, False), fixed_text(hi, S)],
                        height_m=[
                            fixed_text(height[0], SQUARE, 6, False),
                            fixed_text(height[1], SQUARE, 6),
                        ],
                        square_upper_m=fixed_text(limit, S),
                    )
                )
    return dict(
        status="passed",
        sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
        modes_sha256=hashlib.sha256(inputs.read_bytes()).hexdigest(),
        floor_m_at_260ms=fixed_text(lower, S, 9, False),
        independent_floor_m=fixed_text(ungrouped, S, 8, False),
        interpolation_m=fixed_text(error, S),
        rules=out,
        ambiguous=examples,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
