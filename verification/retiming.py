"""Integer proof of two launch limits on a continuous space-time rectangle.

Only the Python standard library and the interval primitives in certify.py.
Proof search, sampled optimization and floating-point trigonometry are absent.
"""

from __future__ import annotations

import hashlib
import json
from fractions import Fraction
from functools import cache
from pathlib import Path

from certify import (
    AMP,
    K,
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
    root,
    rotate,
    sub,
    total,
)

HERE = Path(__file__).parent
LEVELS = 15
UNIT = 1 << LEVELS
GRID = 10**13
SCALE = GRID**2
check(S % SCALE == 0, "conversion between integer scales")


def waves(data):
    for nx, ny, phase, _ in data:
        x, y = mul(enc(nx), K), mul(enc(ny), K)
        k2 = add(mul(x, x), mul(y, y))
        omega = root(mul(enc("9.81"), root(k2)))
        yield x, y, omega, enc(phase)


def coefficients(wave, point):
    """A difference at a single interior point or the edge. y is relative to 72 m."""
    kx, ky, omega, phase = wave
    x, y, t, u = [Fraction(v) for v in point]
    check(max(abs(x), abs(y)) <= 12 and max(abs(t), abs(u)) <= 18, "outside box")
    scale = mul(AMP, circular(mul(ky, enc(y)))[0])
    phi = add(phase, mul(kx, enc(x)))
    c1, s1 = circular(sub(phi, mul(omega, enc(t))))
    c2, s2 = circular(sub(phi, mul(omega, enc(u))))
    return mul(scale, sub(c1, c2)), mul(scale, sub(s2, s1))


def harmonic_floor(a, b, lo, hi):
    """Lower bound A*cos + B*sin on an angle interval shorter than pi.

    A nonzero sinusoid has at most one stationary point on this interval.
    With a strictly positive left slope or strictly negative right slope,
    no interior minimum is possible. Otherwise use the negative amplitude.
    """
    check(0 <= hi[1] - lo[0] < 3 * S, "angle outside proved span")

    def sample(angle):
        c, s = circular(angle)
        return add(mul(a, c), mul(b, s)), sub(mul(b, c), mul(a, s))

    left, dl = sample(lo)
    right, dr = sample(hi)
    if dl[0] > 0 or dr[1] < 0:
        return min(left[0], right[0])
    # An upper bound on the amplitude suffices even for a nearly zero coefficient.
    sq = max(map(abs, a)) ** 2 + max(map(abs, b)) ** 2
    return -root((0, (sq + S - 1) // S))[1]


def unavoidable(modes, item, cap, active=48, split=None, side=None):
    """A convex combination of two signed differences lower-bounds the range."""
    weight = Fraction(item["weight"])
    check(0 <= weight <= 1 and len(item["points"]) == 2, "invalid convex weights")
    reductions = []
    unmoved = 0
    for index, wave in enumerate(modes):

        def mix(p, q):
            return add(mul(enc(weight), p), mul(enc(1 - weight), q))

        a0, b0 = coefficients(wave, item["points"][0])
        a1, b1 = coefficients(wave, item["points"][1])
        a, b = mix(a0, a1), mix(b0, b1)
        theta = mul(wave[2], enc(cap))
        lo = Z if index == split and side == 1 else neg(theta)
        hi = Z if index == split and side == -1 else theta
        bound = harmonic_floor(a, b, lo, hi)
        # For a switched index use its minimum. At all other indices use A.
        unmoved += a[0]
        reductions.append(max(0, a[0] - bound))
    return unmoved - sum(sorted(reductions, reverse=True)[:active])


def quantize(interval):
    """One compact factor differs from its exact value by at most two grid units."""
    v = interval[0] * GRID // S
    check(interval[1] * GRID <= (v + 2) * S, "indeterminate factor")
    check(-S <= interval[0] and interval[1] <= S or -GRID - 2 <= v <= GRID + 2, "factor range")
    return v


def oscillators(origins, steps):
    """Dyadic rotation table. Positive or negative coordinates in 1/UNIT mesh units."""

    @cache
    def step_matrix(tick):
        return [circular(mul(angle, enc(Fraction(tick, UNIT)))) for angle in steps]

    @cache
    def get(tick):
        if tick == 0:
            return [circular(x) for x in origins]
        # At exact grid points step once towards the origin. Between points
        # recur at the adjacent coarser dyadic parent.
        diff = min(UNIT, abs(tick) & -abs(tick)) * (1 if tick > 0 else -1)
        return [rotate(a, b) for a, b in zip(get(tick - diff), step_matrix(diff), strict=True)]

    return get


def continuous(modes, delays, limit):
    """Prove the full time range below limit at every location by adaptive interpolation."""
    phases = [add(w[3], mul(w[2], enc(d))) for w, d in zip(modes, delays, strict=True)]
    temporal = oscillators(phases, [neg(divide(w[2], 8)) for w in modes])
    east = oscillators([Z] * 48, [add(w[0], w[0]) for w in modes])
    north = oscillators([Z] * 48, [add(w[1], w[1]) for w in modes])
    remainder = total(
        divide(
            mul(AMP, add(mul(enc(4), add(mul(kx, kx), mul(ky, ky))), divide(mul(w, w), 64))), 4
        )
        for kx, ky, w, _ in modes
    )[1]

    # For y measured from 72 metres the response is even. The positive
    # half of the square suffices. Each x,y cell covers all pairs of times.
    @cache
    def spatial(x, y):
        col = []
        for (a, b), (c, _) in zip(east(x), north(y), strict=True):
            proj = mul(AMP, c)
            col.extend([quantize(mul(proj, a)), quantize(neg(mul(proj, b)))])
        return col

    @cache
    def row(t):
        return [quantize(v) for pair in temporal(t) for v in pair]

    @cache
    def value(x, y, t):
        return sum(a * b for a, b in zip(spatial(x, y), row(t), strict=True))

    # Every true factor has magnitude at most one. A product therefore
    # differs by <= 4/GRID + 4/GRID^2 <= 5/GRID. Two times, 96 products each.
    error = 2 * 96 * 5 * GRID * (S // SCALE)
    limit = enc(limit)[0]
    seen = []
    largest = -1

    def certify_cell(x, y, level, intervals):
        nonlocal largest
        if len(seen) <= level:
            seen.append(0)
        seen[level] += 1
        step = UNIT >> level
        check(step > 0 and 0 <= level <= LEVELS, "mesh exhausted")
        # Every spatial and temporal step halves together. Ceiling division
        # keeps the original second derivative allowance outward rounded.
        threshold = limit - error - ((remainder + (4**level) - 1) // (4**level))
        threshold = (threshold + S // SCALE - 1) // (S // SCALE)
        active = set()
        times = intervals | {i + step for i in intervals}
        for i in (x, x + step):
            for j in (y, y + step):
                v = {k: value(i, j, k) for k in times}
                lo, hi = min(v.values()), max(v.values())
                largest = max(largest, hi - lo)
                if hi - lo >= threshold:
                    for k, a in v.items():
                        if a - lo >= threshold or hi - a >= threshold:
                            if k in intervals:
                                active.add(k)
                            if k - step in intervals:
                                active.add(k - step)
        if not active:
            return
        # Any violating time pair must have a common spatial corner and two
        # time endpoints above this drop threshold. Keep every adjacent time
        # interval on either side of each such endpoint, in every spatial child.
        check(level < LEVELS, "unresolved continuous witness")
        half = step // 2
        finer = active | {a + half for a in active}
        for i in (x, x + half):
            for j in (y, y + half):
                certify_cell(i, j, level + 1, finer)

    intervals = set(range(-144 * UNIT, 144 * UNIT, UNIT))
    for i in range(-6, 6):
        for j in range(6):
            certify_cell(i * UNIT, j * UNIT, 0, intervals)
    result = dict(
        upper_m=fixed_text(limit, S, 12),
        lower_m=fixed_text(largest * (S // SCALE) - error, S, 12, up=False),
        samples=value.cache_info().currsize,
        cells_by_depth=seen,
    )
    for fn in (spatial, row, value, temporal, east, north):
        fn.cache_clear()
    return result


def verify(source, design):
    modes = list(waves(json.loads(source.read_text())["modes"]))
    check(len(modes) == 48, "need the 48 pairs")
    proposal = json.loads(design.read_text())
    sparse = list(map(Fraction, proposal["switches"]))
    dense = list(map(Fraction, proposal["dense"]))
    down, up = map(Fraction, [proposal["lower"], proposal["upper"]])
    check(0 < down < up < 1 and up - down <= Fraction(1, 10**9), "invalid cap bracket")
    check(len(dense) == len(sparse) == 48 and max(map(abs, dense)) <= up, "launch budget")
    check(
        sum(d != 0 for d in sparse) == 28 and max(map(abs, sparse)) <= Fraction(1, 4),
        "sparsity",
    )
    branch = proposal["boundary_pair"]
    check(0 <= branch < 48 and isinstance(branch, int), "bad split")
    floor = unavoidable(modes, proposal["sparse"], Fraction(1, 4), active=27)
    left = unavoidable(modes, proposal["negative"], down, split=branch, side=-1)
    right = unavoidable(modes, proposal["positive"], down, split=branch, side=1)
    check(min(floor, left, right) > 8 * S, "insufficient obstruction")
    return dict(
        status="passed",
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        witness_sha256=hashlib.sha256(design.read_bytes()).hexdigest(),
        min_changed_pairs_at_250ms=28,
        floor_m_with_at_most_27=fixed_text(floor, S, 12, up=False),
        timing_lower_s=proposal["lower"],
        timing_upper_s=proposal["upper"],
        floor_m_by_branch=[fixed_text(v, S, 12, up=False) for v in (left, right)],
        sparse=continuous(modes, sparse, "7.980"),
        dense=continuous(modes, dense, "7.999999998"),
    )


if __name__ == "__main__":
    print(json.dumps(verify(HERE / "modes.json", HERE / "launch.json"), indent=2))
