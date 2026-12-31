"""Prove sensor limits on the continuous startup surface.

For disjoint action sets, at least one instrument must distinguish the
two worlds. A weighted family of such requirements bounds the number of
sensors. A separate extremum controls the tolerance even with all sites.
"""

from __future__ import annotations

import hashlib
import itertools
import json
from fractions import Fraction as F
from functools import cache

import numpy as np
from certify import AMP, S, add, check, enc, mul, sub, total
from cover import BUDGET, STEP, Q, curvature, slab
from menus import HERE, UNIT, waves
from repair import allowed
from site_table import generate, reduced

LOW = "0.645940044"
HIGH = "0.645940045"
NEAR = ("338.7275", "397.0332")


def corners(grid):
    sides = np.maximum(abs(grid[:, :-1]), abs(grid[:, 1:]))
    return np.maximum(sides[:-1], sides[1:])


def ceiling(modes, grid):
    """Bound the amplitude of the odd component of group zero everywhere."""
    group = modes[::10]
    check(len(group) == 5, "mode grouping")
    lo = enc(LOW)[1] * 2
    hi = enc(HIGH)[0] * 2
    second = curvature(group)

    @cache
    def east(x):
        return [
            mul(AMP, reduced(add(add(p, mul(w, enc(75))), mul(kx, enc(x))))[0])
            for kx, _, w, p in group
        ]

    @cache
    def north(y):
        return [
            sub(reduced(mul(ky, enc(y - 72)))[0], reduced(mul(ky, enc(y + 72)))[0])
            for _, ky, _, _ in group
        ]

    @cache
    def value(x, y):
        return total(mul(u, v) for u, v in zip(east(x), north(y), strict=True))

    v = value(*map(F, NEAR))
    check(v[0] > lo or v[1] < -lo, "insufficient attained separation")
    # The coarse grid uses 5 products for group 0. Each has error <=7/Q.
    unit = S // (Q * Q)
    check(S % (Q * Q) == 0 and hi > second, "scale")
    cutoff = (hi - second - 1) // unit - 5 * 7 * Q
    candidates = np.argwhere(corners(grid[0]) > cutoff)
    stack = [(F(-576) + int(i) * STEP, int(j) * STEP, 0) for i, j in candidates]
    visits = 0
    deepest = 0
    while stack:
        x, y, depth = stack.pop()
        visits += 1
        deepest = max(deepest, depth)
        step = STEP / (2**depth)
        estimate = max(
            max(map(abs, value(a, b)))
            for a, b in itertools.product((x, x + step), (y, y + step))
        )
        if estimate + (-(-second // (4**depth))) >= hi:
            check(depth < 24, "upper bound was too small")
            stack.extend(
                (a, b, depth + 1)
                for a, b in itertools.product((x, x + step / 2), (y, y + step / 2))
            )
    return dict(
        pair=[0, 1],
        near_m=list(NEAR),
        lower_m=LOW,
        upper_m=HIGH,
        initial_cells=int(corners(grid[0]).size),
        refined_cells=visits,
        deepest=deepest,
    )


def packing(modes, grid, actions, weights):
    """Give each necessary separation a price and bound each site's contribution."""
    width = grid.shape[1] - 1
    height = grid.shape[2] - 1
    total_weight = sum(c for _, _, c in weights)
    check(0 < total_weight < 2**62, "weight overflow")
    score = np.zeros((width, height), np.int64)
    tolerance = (2 * BUDGET * S // UNIT - curvature(modes)) // (S // (Q * Q)) - 48 * 7 * Q
    check(tolerance > 0, "interpolation error")
    for a, b, c in weights:
        check(
            all(type(i) is int for i in (a, b, c))
            and c > 0
            and 0 <= a < 1024
            and 0 <= b < 1024
            and not set(actions[a]) & set(actions[b]),
            "not a necessary separation",
        )
        delta = np.zeros(grid.shape[1:], np.int64)
        for j in range(10):
            d = ((b >> j) & 1) - ((a >> j) & 1)
            if d:
                delta += d * grid[j]
        score[corners(delta) > tolerance] += c
    bound = int(score.max())
    check(0 < bound and total_weight > 3 * bound, "insufficient packing")
    return dict(
        pairs=len(weights),
        mass=total_weight,
        capacity=bound,
        cells=score.size,
        lower_count=-(-total_weight // bound),
        error_um=BUDGET,
    )


def conflicts(actions):
    """Three actions give only singleton, pair and triangle obstructions."""
    buckets = {}
    for i, keys in enumerate(actions):
        check(bool(keys), "action unavailable")
        buckets.setdefault(frozenset(keys), []).append(i)
    for n in (2, 3):
        for masks in itertools.combinations(buckets, n):
            if set.intersection(*map(set, masks)):
                continue
            if n == 3 and any(not (a & b) for a, b in itertools.combinations(masks, 2)):
                continue
            yield np.asarray(list(itertools.product(*(buckets[k] for k in masks))), np.int64)


def quantized(site):
    table = generate(*map(F, site)).splitlines()[1:]
    result = []
    for i, line in enumerate(table):
        word, num, *_ = line.split(",")
        check(int(word) == i, "world numbers")
        bounds = [F(v) * UNIT for v in num.split("..")]
        check(all(q.denominator == 1 for q in bounds), "measurement scale")
        result.append([int(bounds[0]), int(bounds[-1])])
    check(len(result) == 1024, "incomplete measurements")
    return result


def inspect_panel(sites, actions, sharp=False):
    readings = [quantized(p) for p in sites]
    data = np.asarray(readings, dtype=np.int64)
    counts = [0, 0]
    lower = other = 2**62
    same = 0
    nearest = []
    for ids in conflicts(actions):
        counts[ids.shape[1] - 2] += len(ids)
        main = np.zeros(len(ids), np.int64)
        extra = np.zeros(len(ids), np.int64)
        for j, values in enumerate(data):
            gap = values[ids, 0].max(axis=1) - values[ids, 1].min(axis=1)
            np.maximum(main, gap, out=main)
            if j:
                np.maximum(extra, gap, out=extra)
        i = int(main.argmin())
        if main[i] < lower:
            lower = int(main[i])
            nearest = ids[i].tolist()
        if sharp:
            special = np.zeros(len(ids), bool)
            for p, q in itertools.combinations(range(ids.shape[1]), 2):
                special |= (ids[:, p] ^ ids[:, q]) == 1
            same += int(special.sum())
            if not special.all():
                other = min(other, int(extra[~special].min()))
    result = dict(
        sites=sites, levels_um=readings, conflicts=counts, twice_open_um=lower, limiting=nearest
    )
    check(lower > 2 * BUDGET, "insufficient design")
    if sharp:
        check(other * S > 2 * enc(HIGH)[1] * UNIT and same > 0, "other conflicts can bind")
        check(lower > 2 * 645939, "rounded table gap")
        result.update(special=same, other_twice_open_um=other)
    return result


def verify():
    modes = list(waves(json.loads((HERE / "modes.json").read_text())["modes"]))
    path = HERE / "continuous-receipt.json"
    witness = HERE / "array-witness.json"
    data = json.loads(path.read_text())
    design = json.loads(witness.read_text())
    check(len(design["compact"]) == 6 and len(design["other"]) == 8, "panel sizes")
    # The continuous-wave reader and its predecessor independently check
    # the command, comparison and patch data used here.
    inner = {**json.loads((HERE / "menus.json").read_text())["loss"], **data["inner_um"]}
    choices = ("A68", "B68", "untreated")
    optimistic = allowed(inner, data["hits"], choices, 0)
    conservative = allowed(inner, data["hits"], choices, 1)
    check(optimistic[:2] == [["A68"], ["B68"]], "lost the conflicting pair")
    grid = slab(modes)
    return dict(
        status="passed",
        continuous=hashlib.sha256(path.read_bytes()).hexdigest(),
        witness=hashlib.sha256(witness.read_bytes()).hexdigest(),
        ceiling=ceiling(modes, grid),
        packing=packing(modes, grid, optimistic, design["weights"]),
        compact=inspect_panel(design["compact"], conservative),
        sharp=inspect_panel([list(NEAR), *design["other"]], conservative, True),
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
