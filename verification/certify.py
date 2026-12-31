"""Independent integer enclosures for LEVIATHAN's finite deep-water example.

Standard library only. The inputs specify exact decimal phases and delays.
All acceptance comparisons below are integer comparisons with outward bounds.
No solution arrays, optimizers, numpy or transcendental library are imported.
"""

from __future__ import annotations

import hashlib
import json
import math
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

S = 10**68
Q = 10**9
Z = (0, 0)
ONE = (S, S)


def check(test, why):
    if not test:
        raise ArithmeticError(why)


def enc(value):
    f = Fraction(value)
    p = f.numerator * S
    return p // f.denominator, -(-p // f.denominator)


def add(a, b):
    return a[0] + b[0], a[1] + b[1]


def neg(a):
    return -a[1], -a[0]


def sub(a, b):
    return a[0] - b[1], a[1] - b[0]


def mul(a, b):
    p = (a[0] * b[0], a[0] * b[1], a[1] * b[0], a[1] * b[1])
    return min(p) // S, -(-max(p) // S)


def divide(a, n):
    check(n > 0, "nonpositive divisor")
    return a[0] // n, -(-a[1] // n)


def root(a):
    check(a[0] >= 0, "negative square root")
    return math.isqrt(a[0] * S), math.isqrt(a[1] * S) + 1


def total(xs):
    value = Z
    for item in xs:
        value = add(value, item)
    return value


def arctan_reciprocal(n):
    # An alternating, decreasing series, with next term smaller than one unit.
    terms = 64
    check((2 * terms + 1) * n ** (2 * terms + 1) > S, "arctangent remainder")
    estimate = total(
        enc(Fraction((-1) ** k, (2 * k + 1) * n ** (2 * k + 1))) for k in range(terms)
    )
    return add(estimate, (-1, 1))


PI = sub(mul(enc(16), arctan_reciprocal(5)), mul(enc(4), arctan_reciprocal(239)))
K = divide(PI, 576)
AMP = divide(root(enc(48)), 24)  # twice the amplitude of a single plane wave


def rotate(a, b):
    """Multiply complex numbers whose real and imaginary parts are intervals."""
    return sub(mul(a[0], b[0]), mul(a[1], b[1])), add(mul(a[0], b[1]), mul(a[1], b[0]))


# Many positions and probes use identical interval factors. Cache exact
# immutable inputs and results, without rounding the argument.
@lru_cache(maxsize=16384)
def circular(angle):
    """cos and sin, Taylor on [-1/2,1/2], then six exact double angles."""
    check(max(map(abs, angle)) <= 32 * S, "angle outside reduction range")
    x = divide(angle, 64)
    arg = neg(mul(x, x))
    a, b = ONE, x
    ca, sa = a, b
    for i in range(1, 30):
        a = divide(mul(a, arg), (2 * i) * (2 * i - 1))
        b = divide(mul(b, arg), (2 * i + 1) * (2 * i))
        ca, sa = add(ca, a), add(sa, b)
    check(math.factorial(60) > S, "Taylor remainder")
    z = add(ca, (-1, 1)), add(sa, (-1, 1))
    for _ in range(6):
        z = rotate(z, z)
    return z


def compact(a):
    """Round down to Q grid and verify a two-unit absolute enclosure."""
    v = a[0] * Q // S
    check(a[1] * Q <= (v + 2) * S and -Q - 2 <= v <= Q + 2, "insufficient precision")
    return v


def time_basis(n, omega, phase, delay):
    angle = add(phase, mul(omega, add(enc(18), delay)))
    value = circular(angle)
    step = circular(neg(divide(omega, 8)))
    out = []
    for _ in range(n):
        out.append((compact(value[0]), compact(value[1])))
        value = rotate(value, step)
    return out


def fixed_text(v, scale, places=8, up=True):
    """Outward decimal formatting for the receipt only."""
    sign = -1 if up else 1
    b = sign * ((v * 10**places * sign) // scale)
    return (
        ("-" if b < 0 else "")
        + str(abs(b) // 10**places)
        + "."
        + str(abs(b) % 10**places).zfill(places)
    )


def independent_signs(incident, mirror):
    """All ordered drops. Signs are independent and can attain the max at each pair."""
    a, b = incident, mirror
    best = -1
    pair = None
    for j in range(1, len(a)):
        for i in range(j):
            drop = sum(
                max(u - v, w - z) for u, v, w, z in zip(a[i], a[j], b[i], b[j], strict=True)
            )
            if drop > best:
                best = drop
                pair = i, j
    i, j = pair
    return best, pair, [int(a[i][m] - a[j][m] < b[i][m] - b[j][m]) for m in range(48)]


def wave_bounds(rows, error):
    signal = [sum(row) for row in rows]
    check(min(map(abs, signal)) > error, "sample has uncertain sign")
    edges = [i for i in range(1, len(signal)) if signal[i - 1] < 0 < signal[i]]
    height = max(
        max(signal[i:j]) - min(signal[i:j]) for i, j in zip(edges[:-1], edges[1:], strict=True)
    )
    return height - 2 * error, height + 2 * error


def verify(path: Path):
    data = json.loads(path.read_text())
    modes = data["modes"]
    check(
        len(modes) == len({(a, b) for a, b, _, _ in modes}) == 48, "duplicate or missing mode"
    )
    check(
        all(
            isinstance(a, int) and isinstance(b, int) and a > 0 and b > 0
            for a, b, _, _ in modes
        ),
        "integer spatial frequencies required",
    )
    even, mirrored, delayed = [], [], []
    curvature = timing = Z
    budget = enc("0.18")
    lower = Z
    spatial = []
    for nx, ny, phase, delay in modes:
        check(
            isinstance(phase, str)
            and isinstance(delay, str)
            and abs(Fraction(delay)) <= Fraction(1, 4),
            "timing or decimal convention",
        )
        phase, delay = enc(phase), enc(delay)
        kx, ky = mul(K, enc(nx)), mul(K, enc(ny))
        k2 = add(mul(kx, kx), mul(ky, ky))
        omega2 = mul(enc("9.81"), root(k2))
        omega = root(omega2)
        # Sum of the three linear interpolation remainders for a difference.
        curvature = add(
            curvature, divide(mul(AMP, add(mul(enc(4), k2), divide(omega2, 64))), 4)
        )
        timing = add(timing, mul(mul(enc(2), AMP), omega))
        # Universal range lower bound at the original target for any smaller retiming.
        # For a cos(omega*d) + b sin(omega*d), cos >= cos(omega*budget) > 0.
        v1 = circular(sub(phase, mul(omega, enc("-0.625"))))
        v2 = circular(sub(phase, mul(omega, enc("-5.5"))))
        a = mul(AMP, sub(v1[0], v2[0]))
        b = mul(AMP, sub(v2[1], v1[1]))
        c, s = circular(mul(omega, budget))
        check(0 <= omega[1] * budget[1] < S * S, "sine monotonicity")
        p = min(a[0], mul(a, c)[0]) - (-(-(max(map(abs, b)) * s[1]) // S))
        lower = add(lower, (p, p))
        t = time_basis(289, omega, phase, Z)
        coeff = compact(AMP)
        coeff_mirror = compact(mul(AMP, circular(mul(ky, enc(144)))[0]))
        even.append([x * coeff for x, _ in t])
        mirrored.append([x * coeff_mirror for x, _ in t])
        moved = time_basis(289, omega, phase, delay)
        delayed.extend([[v[0] for v in moved], [v[1] for v in moved]])
        columns = [circular(mul(kx, enc(x))) for x in range(-12, 13, 2)]
        rows = [mul(AMP, circular(mul(ky, enc(y)))[0]) for y in range(-12, 13, 2)]
        spatial.extend(
            [
                [compact(mul(r, cos)) for r in rows for cos, _ in columns],
                [compact(neg(mul(r, sin))) for r in rows for _, sin in columns],
            ]
        )
    # Each compact factor differs by <= 2/Q. True magnitude <=1. Each product
    # therefore has error <= 4/Q+4/Q² <= 5/Q. Python integers do not overflow.
    scale = Q * Q
    allowed = 48 * 5 * Q
    a = list(zip(*even, strict=True))
    b = list(zip(*mirrored, strict=True))
    high = wave_bounds(a, allowed)
    low = wave_bounds(b, allowed)
    check(high[0] > 8 * scale > low[1], "twins do not straddle the threshold")
    maximum, pair, choices = independent_signs(a, b)
    witness = wave_bounds(
        [[(b if use else a)[j][m] for m, use in enumerate(choices)] for j in range(len(a))],
        allowed,
    )
    check(
        witness[0] > 15 * scale and maximum + 2 * allowed - witness[0] < scale // 100000,
        "drop bound did not close",
    )
    temporal = list(zip(*delayed, strict=True))
    worst = 0
    for col in zip(*spatial, strict=True):
        series = [sum(x * y for x, y in zip(row, col, strict=True)) for row in temporal]
        worst = max(worst, max(series) - min(series))
    grid_upper = worst + 2 * 96 * 5 * Q
    bound = grid_upper * (S // scale) + curvature[1]
    adverse = bound + mul(timing, enc(".028"))[1]
    check(bound * 2 < 15 * S and adverse < 8 * S, "continuous range test failed")
    check(lower[0] > 8 * S, "necessity test failed")
    return dict(
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        status="passed",
        sample_step_s="0.125",
        time_window_s=[-18, 18],
        box_m=[[-12, 12], [60, 84]],
        wave_A_m=[fixed_text(high[0], scale, up=False), fixed_text(high[1], scale)],
        wave_B_m=[fixed_text(low[0], scale, up=False), fixed_text(low[1], scale)],
        largest_wave_m=[
            fixed_text(witness[0], scale, up=False),
            fixed_text(maximum + 2 * allowed, scale),
        ],
        witness_pair=pair,
        witness_bits="".join(map(str, choices)),
        unavoidable_range_m_at_180ms=fixed_text(lower[0], S, up=False),
        grid_upper_m=fixed_text(grid_upper, scale),
        interpolation_allowance_m=fixed_text(curvature[1], S),
        continuous_upper_m_at_250ms=fixed_text(bound, S),
        upper_with_28ms_jitter_m=fixed_text(adverse, S),
    )


if __name__ == "__main__":
    print(json.dumps(verify(Path(__file__).with_name("modes.json")), indent=2))
