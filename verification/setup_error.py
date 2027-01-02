"""Interval check of uncertain pilot installation and a two-gauge remedy.

The repeated launch keeps the original phases. The uncertainty applies
only to what the pilot reports, including its sample time.
"""

from __future__ import annotations

import itertools
import json
from fractions import Fraction as F
from functools import cache

import numpy as np
from certify import AMP, S, add, check, divide, enc, mul, neg, sub, total
from five_gauges import conflicts, digest, options, read, scores, separation
from menus import UNIT, bit, outside, waves
from placement import Surface, incompatible
from site_table import reduced

MOVES = [
    [[13, 141], [128, 388], [41, 99]],
    [[128, 388], [13, 133], [7, 549], [133, 277]],
    [[312, 824], [128, 388], [1, 8]],
    [[513, 515], [128, 388], [136, 302]],
    [[4, 5], [128, 388], [144, 209]],
]
OBSTACLES = [[128, 388], [136, 396], [48, 824], [312, 824], [7, 549], [12, 137, 180]]
EXTRA_MM = [[-126000, 468000], [468000, 66000]]


@cache
def modes():
    return list(waves(read("modes")["modes"]))


@cache
def components(x_mm, y_mm, us=0):
    """Enclose each mode pair and its three pilot derivatives at a point."""
    x, y, t = enc(F(x_mm, 1000)), enc(F(y_mm, 1000)), enc(F(75) - F(us, UNIT))
    pairs = []
    for kx, ky, omega, phase in modes():
        ca, sa = reduced(total([phase, mul(kx, x), mul(omega, t)]))
        vals = []
        for shift in (72, -72):
            cb, sb = reduced(mul(ky, sub(y, enc(shift))))
            h = mul(AMP, mul(ca, cb))
            u = mul(AMP, mul(sa, cb))
            v = mul(AMP, mul(ca, sb))
            vals.append((h, neg(mul(u, kx)), neg(mul(v, ky)), mul(u, omega)))
        pairs.append(vals)
    return pairs


def reading(site, word, us=0):
    return total(r[bit(word, i)][0] for i, r in enumerate(components(*site, us)))


def envelope(sites, mm, us):
    # The phase error of either travelling wave is bounded by
    # (|kx|+|ky|)*dx + omega*dt. AMP covers both waves together.
    r, t = enc(F(mm, 1000)), enc(F(us, UNIT))
    remainder = 0
    for kx, ky, w, _ in modes():
        check(min(kx[0], ky[0], w[0]) >= 0, "Mode sign")
        angle = add(mul(add(kx, ky), r), mul(w, t))
        remainder += divide(mul(AMP, mul(angle, angle)), 2)[1]
    levels = []
    for site in sites:
        pairs = components(*site)
        rows = []
        for word in range(1024):
            terms = [a[bit(word, i)] for i, a in enumerate(pairs)]
            z, dx, dy, dt = map(total, zip(*terms, strict=True))
            margin = remainder
            for derivative, epsilon in ((dx, r), (dy, r), (dt, t)):
                margin += max(map(abs, mul(derivative, epsilon)))
            rows.append(outside(z[0] - margin, z[1] + margin))
        levels.append(rows)
    return np.array(levels, dtype=np.int64)


def witness(sites, worlds, optimistic, delay=0):
    incompatible(worlds, optimistic)
    reports = []
    for site in sites:
        levels = [reading(site, w, delay) for w in worlds]
        a = max(v[1] for v in levels) - 550000 * (S // UNIT)
        b = min(v[0] for v in levels) + 550000 * (S // UNIT)
        mid = (a + b) // (2 * (S // UNIT))
        check(a <= mid * (S // UNIT) <= b, "No common report")
        reports.append(mid)
    return reports


def shift(sites, j, dx, dy):
    return [[x + dx * (j == i), y + dy * (j == i)] for i, (x, y) in enumerate(sites)]


def lower(sites, optimistic):
    surface = Surface()
    moves = []
    for j, groups in enumerate(MOVES):
        for group in groups:
            trial = sites
            if group == [128, 388] and j != 1:
                trial = shift(sites, 1, 10, 0)
            if group == [7, 549]:
                trial = shift(sites, 4, 0, -10)
            witness(trial[:j] + trial[j + 1 :], group, optimistic)
        moves.append(surface.prove_ceiling(groups, 1100000))
    # A fixed, uncalibrated pilot: all setup values in the uncertainty
    # set must use the same report-to-action map. Each state can exploit
    # a different point in this set. Use actual reachable level intervals.
    gaps = []
    for group in OBSTACLES:
        incompatible(group, optimistic)
        spreads = []
        for x, y in sites:
            reachable = []
            for w in group:
                levels = [
                    reading((x + a, y + b), w, c)
                    for a, b, c in itertools.product((-10, 10), (-10, 10), (-1000, 1000))
                ]
                # Continuity along the line between extremizing corners.
                lower = min(z[1] for z in levels)
                upper = max(z[0] for z in levels)
                check(lower <= upper, "Empty inner enclosure")
                reachable.append((lower, upper))
            spread = max(r[0] for r in reachable) - min(r[1] for r in reachable)
            spreads.append(-(-spread * UNIT // S))
        check(max(spreads) <= 1100000, "Retained instrument might suffice")
        gaps.append(max(spreads))
    return dict(
        moves=moves,
        groups=OBSTACLES,
        upper_um=gaps,
        addition=surface.prove_ceiling(OBSTACLES, 1100000),
    )


def verify():
    move = read("relocation")["sites_mm"]
    sites = move["demonstration"]
    loss = scores(True)
    loss[114][0] = [8000000] * 2
    optimistic = options(loss, 0)
    attacks = dict(
        west=witness(shift(sites, 1, -4, 0), [48, 824], optimistic),
        late=witness(sites, [48, 824], optimistic, 250),
        near=witness(shift(move["near"], 0, 0, -1), [129, 261, 518], optimistic),
    )
    denied = lower(sites, optimistic)
    # Challenge the construction even with one more loss of permission.
    loss[112][2] = [8000000] * 2
    groups = list(conflicts(options(loss, 1)))
    branches = read("after-move")["branches"]
    examples = {}
    for label, extra, mm, us, err in [
        ("precise", [], 200, 10000, 530000),
        ("balanced", [], 100, 5000, 540000),
        ("extended", EXTRA_MM, 50, 5000, 550000),
    ]:
        z = envelope(sites + extra, mm, us)
        gap = min(int(separation(z, g, False).min()) for g in groups)
        check(gap > 2 * err, f"Insufficient spread at {label}: {gap}")
        adjacent = []
        for branch in branches:
            trigger = branch["trigger"]
            delta = np.maximum(
                z[:, :, 0] - z[:, trigger : trigger + 1, 1],
                z[:, trigger : trigger + 1, 0] - z[:, :, 1],
            )
            ids = np.flatnonzero(delta.max(axis=0) <= 2 * err).tolist()
            adjacent.append(ids)
        examples[label] = dict(
            mm=mm,
            us=us,
            error_um=err,
            minimum_um=gap,
            sites_mm=sites + extra,
            levels_um=z.tolist(),
            compatible=adjacent,
        )
    return dict(
        sources={k: digest(k) for k in ("relocation", "after-move", "five-gauges")},
        attacks=attacks,
        lower=denied,
        layouts=examples,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
