"""Two smooth records agree at every initial observation and disagree on height.

One extra sample certifies the high case for *every* compatible interpolant
with the stated second-derivative bound. No acquisition policy is imported.
"""

from __future__ import annotations

import hashlib
import json
from fractions import Fraction as F

import numpy as np
from certify import PI, S, add, check, circular, enc, fixed_text, mul, neg
from continuous_waves import BASE, complete, exact, factors, phases
from decision import HERE, SCALE, SQUARE
from repair import programs
from retiming import UNIT, waves

EXTRA = 12678
CURVATURE = F("4.2")
SHIFT = F(27, 4)
AMOUNT = F(1, 2000)
NM = 10**9


def disturbance(t):
    """-0.5 mm sin(8 pi u) cos(4 pi u / 19), with u=t-6.75 s."""
    u = t - SHIFT
    a = circular(mul(PI, enc((8 * u) % 2)))[1]
    b = circular(mul(PI, enc((4 * u / 19) % 2)))[0]
    return neg(mul(enc(AMOUNT), mul(a, b)))


def force(samples):
    # Only signs, the two bracketing crossings and the two recorded levels
    # are used. All inequalities use nanometres, with +/- 1 nm rounding.
    values = samples[::64]
    check(len(values) == 289, "missing observations")
    selected = list(range(178 * 64, 258 * 64, 64)) + [EXTRA]
    selected.sort()
    upward = []
    for i, j in zip(selected[:-1], selected[1:], strict=True):
        a, b = samples[i], samples[j]
        check(min(abs(a), abs(b)) > 1, "uncertain sample sign")
        rise = CURVATURE * NM * F(j - i, 512) ** 2 / 2
        monotone = abs(b - a) - 2 > rise
        if a * b < 0:
            check(monotone, "unresolved crossing")
            if a < 0:
                upward.append((i, j))
        else:
            check(monotone or min(abs(a), abs(b)) - 1 > rise / 4, "hidden zero")
    check(upward == [(178 * 64, 179 * 64), (256 * 64, 257 * 64)], "wrong wave")
    trough = 236 * 64
    check(179 * 64 < EXTRA < trough < 256 * 64, "sample outside wave")
    low = samples[EXTRA] - samples[trough] - 2
    check(low > 8 * NM, "one new value was insufficient")
    return low


def verify():
    src = HERE / "sampling-trace.json"
    record = json.loads(src.read_text())
    modes = list(waves(json.loads((HERE / "modes.json").read_text())["modes"]))
    delays = programs(json.loads((HERE / "decision.json").read_text())["commands"])["A67"]
    check(
        (record["word"], record["site_m"], record["command"], record["hz"], record["error_nm"])
        == (296, [288, -240], "A67", 512, 1),
        "wrong reference",
    )
    levels = record["elevation_nm"]
    check(len(levels) == 36 * 512 + 1 and SQUARE % NM == 0, "time grid")
    # At every initial sample 8*(t-6.75) is integral. The added sine
    # therefore vanishes identically, independent of numerical precision.
    check(
        all((8 * (F(i - 144, 8) - SHIFT)).denominator == 1 for i in range(289)),
        "mismatched nodes",
    )
    # Product-to-sum gives the mean of two squared angular frequencies.
    extra = mul(enc(AMOUNT * (64 + F(16, 361))), mul(PI, PI))
    bound = add(enc(record["curvature"]), extra)
    check(bound[1] <= enc(CURVATURE)[0], "curvature budget")
    spatial = factors(modes, 288, -240)
    clock = phases(modes, delays)
    row = np.array(levels[::64], np.int64) * (SQUARE // NM)
    grid_error = -(-enc(CURVATURE)[1] // (512 * SCALE))

    def evaluate(tick):
        _, lo, hi = exact(spatial, clock, 296, tick)
        a, b = disturbance(F(tick, 8 * UNIT))
        return tick, lo + a // SCALE, hi - (-b // SCALE)

    lower, upper = complete(row, evaluate, grid_error, True)
    check(upper < BASE, "alternative is not below threshold")
    result = force(levels)
    return dict(
        status="passed",
        reference=hashlib.sha256(src.read_bytes()).hexdigest(),
        alternative_height_m=[
            fixed_text(lower, SQUARE, 9, False),
            fixed_text(upper, SQUARE, 9),
        ],
        alternative_curvature=fixed_text(bound[1], S, 8),
        bound="4.2",
        original_lower_nm=result,
        initial_count=289,
        extra_index=EXTRA,
        extra_time_s=fixed_text(EXTRA - 18 * 512, 512, 8),
        trough_s="11.5",
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
