"""Cover a forced oscillator continuum with 100 rectangular enclosures.

Standard library only. Angles are in half-turns until converted with the
enclosed value of pi. The steady-response expression uses positive intervals.
"""

import json
from fractions import Fraction as F

from certify import PI, S, add, check, circular, enc, fixed_text, mul, root

HEADER = (
    "world,read:Start:1:0,read:Early:3:2,read:Middle:2:3,read:Late:1:6,"
    "loss:Low,loss:Mid,loss:High"
)
AMPLITUDE = (enc("0.9")[0], enc("1.1")[1])


def cell(low, high):
    check(low <= high, "reversed interval")
    a, b = fixed_text(low, S, 6, False), fixed_text(high, S, 6)
    return a if a == b else f"{a}..{b}"


def force(a, b, tick, drift):
    left, right = a * tick / 6 - drift, b * tick / 6 + drift
    angles = [left, right]
    # cos(pi*x) has its only interior stationary points at integers.
    angles.extend(F(i) for i in range(left // 1, right // 1 + 1) if left <= i <= right)
    bounds = [circular(mul(PI, enc(z)))[0] for z in angles]
    return mul(AMPLITUDE, (min(x for x, _ in bounds), max(y for _, y in bounds)))


def amplitude(a, b, w):
    # The two squared terms attain extrema independently for a conservative box.
    c, d = F(w * w) - b * b, F(w * w) - a * a
    lo = 0 if c <= 0 <= d else min(c * c, d * d)
    hi = max(c * c, d * d)
    dissip = (2 * F("0.015") * w * a, 2 * F("0.025") * w * b)
    denom = root(
        add((enc(lo)[0], enc(hi)[1]), (enc(dissip[0] ** 2)[0], enc(dissip[1] ** 2)[1]))
    )
    check(denom[0] > 0, "denominator reaches zero")
    return AMPLITUDE[0] * S // denom[1], -(-AMPLITUDE[1] * S // denom[0])


def table(phase):
    lines = [HEADER]
    for i in range(100):
        a, b = F(30 + i, 40), F(31 + i, 40)
        lines.append(
            ",".join(
                [
                    "Band-" + str(i),
                    *(cell(*force(a, b, k, phase)) for k in (0, 2, 3, 6)),
                    *(cell(*amplitude(a, b, k)) for k in (1, 2, 3)),
                ]
            )
        )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(
        json.dumps(
            dict(bands=table(F(0)), drift=table(F(1, 8))), sort_keys=True, separators=(",", ":")
        )
    )
