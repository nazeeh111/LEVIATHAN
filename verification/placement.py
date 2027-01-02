"""Cover every real startup position by cells, then verify a finite branching proof.

For the placement lower bound, grant optimistic actions. A cell may separate
different pairs at different locations. This favors the hypothetical controller.
For a single replacement and for one additional gauge, refine surviving cells.
"""

from __future__ import annotations

import itertools
import json
from functools import cache

import numpy as np
from array_limit import corners, quantized
from certify import AMP, S, add, check, enc, mul, neg, sub, total
from cover import STEP, Q, curvature, slab
from five_gauges import WIDTH, digest, options, point, read, scores
from menus import UNIT, waves
from repair import allowed
from site_table import reduced

CELLS = 768 * 384
FLOOR = 530000
EXTRA_LO = 2921531
EXTRA_HI = 2921532


def reject_cover(sets, traversal, slots, cells):
    """Each node names an unsatisfied requirement. Expand every possible owner."""
    check(1 <= slots <= 4 and cells > 0, "Invalid cover parameters")
    full = (1 << cells) - 1
    check(sets and all(type(s) is int and 0 < s < full for s in sets), "Invalid cell set")
    check(type(traversal) is list and 0 < len(traversal) <= 100000, "Invalid proof length")
    stack = [(full,) * slots]
    leaves = depth = 0
    heights = [0]
    for index in traversal:
        check(stack and type(index) is int and 0 <= index < len(sets), "Invalid proof node")
        domains, level = stack.pop(), heights.pop()
        depth = max(depth, level)
        candidates = sets[index]
        children = []
        for j, domain in enumerate(domains):
            narrowed = domain & candidates
            if not narrowed:
                continue
            check(narrowed != domain, "Requirement already assigned")
            children.append((*domains[:j], narrowed, *domains[j + 1 :]))
            # All unused slots are interchangeable. A proper intersection
            # never becomes full again, so these form a suffix by induction.
            if domain == full:
                check(all(d == full for d in domains[j:]), "Broken slot symmetry")
                break
        if not children:
            leaves += 1
        stack.extend(reversed(children))
        heights.extend([level + 1] * len(children))
    check(not stack and leaves, "Incomplete proof")
    return dict(nodes=len(traversal), leaves=leaves, depth=depth)


def differences(a, b):
    # The modes depend on a state only through the sign of each group.
    return tuple(((b >> j) & 1) - ((a >> j) & 1) for j in range(10))


def incompatible(group, actions):
    check(
        type(group) is list
        and 2 <= len(group) <= 5
        and all(type(x) is int and 0 <= x < 1024 for x in group)
        and group == sorted(set(group)),
        "Invalid state group",
    )
    check(not set.intersection(*(set(actions[j]) for j in group)), "Shared action")


class Surface:
    """Outward upper bounds on the separation of two point elevations."""

    def __init__(self):
        self.modes = list(waves(read("modes")["modes"]))
        self.grid = slab(self.modes)
        self.east = cache(self.east)
        self.north = cache(self.north)
        self.point_groups = cache(self.point_groups)
        self.bend = [curvature(self.modes[j::10]) for j in range(10)]
        self.count = [len(self.modes[j::10]) for j in range(10)]
        check(self.grid.shape == (10, 769, 385) and sum(self.count) == 48, "Grid size")
        check(S % (Q * Q) == S % UNIT == 0, "Inexact scales")

    def possible(self, delta, limit):
        active = [j for j, sign in enumerate(delta) if sign]
        bound = sum(self.bend[j] for j in active)
        # Each compact product contributes at most 7/Q rounding error.
        roundoff = sum(self.count[j] for j in active) * 7 * Q
        cutoff = (limit * S // UNIT - bound) // (S // (Q * Q)) - roundoff
        check(active and cutoff > 0, "Invalid threshold")
        z = sum(delta[j] * self.grid[j] for j in active)
        return corners(z) > cutoff

    def east(self, x):
        return [
            mul(AMP, reduced(add(add(phase, mul(w, enc(75))), mul(kx, enc(x))))[0])
            for kx, _, w, phase in self.modes
        ]

    def north(self, y):
        return [
            sub(reduced(mul(ky, enc(y - 72)))[0], reduced(mul(ky, enc(y + 72)))[0])
            for _, ky, _, _ in self.modes
        ]

    def point_groups(self, x, y):
        rows = [mul(u, v) for u, v in zip(self.east(x), self.north(y), strict=True)]
        return tuple(total(rows[i::10]) for i in range(10))

    def value(self, delta, x, y):
        row = self.point_groups(x, y)
        return total(row[j] if t == 1 else neg(row[j]) for j, t in enumerate(delta) if t)

    def prove_ceiling(self, groups, limit):
        """Exclude every cell for the minimum of the group spreads.

        For a given group it suffices to bound every pair. Different
        groups may provide this obstruction on different cells.
        """
        check(groups, "Missing constraints")
        needed = [[differences(a, b) for a, b in itertools.combinations(g, 2)] for g in groups]
        left = np.ones((768, 384), bool)
        for axes in needed:
            left &= np.logical_or.reduce([self.possible(d, limit) for d in axes])
        threshold = limit * S // UNIT
        stack = [(int(i) * STEP - 576, int(j) * STEP, 0) for i, j in np.argwhere(left)]
        roots = len(stack)
        visits = deepest = 0
        while stack:
            x, y, k = stack.pop()
            visits += 1
            deepest = max(k, deepest)
            side = STEP / 2**k
            box = list(itertools.product((x, x + side), (y, y + side)))

            def might_separate(d, box=box, depth=k):
                bound = sum(b for b, t in zip(self.bend, d, strict=True) if t)
                high = max(max(map(abs, self.value(d, u, v))) for u, v in box)
                return high + -(-bound // (4**depth)) > threshold

            if all(any(might_separate(d) for d in axes) for axes in needed):
                check(k < 20 and visits < 50000, "Ceiling remains unproved")
                stack.extend(
                    (u, v, k + 1)
                    for u, v in itertools.product((x, x + side / 2), (y, y + side / 2))
                )
        return dict(roots=roots, refined=visits, depth=deepest)


def lower_bound(surface, plan):
    check(type(plan["error_um"]) is int and plan["error_um"] == FLOOR, "Pilot allowance")
    loss = read("menus")["loss"]
    compact = read("continuous-receipt")
    narrow = allowed(
        {**loss, **compact["inner_um"]},
        compact["hits"],
        ["A68", "B68", "untreated"],
        0,
    )
    pooled = options(scores(False), 0)
    masks = []
    pairs = plan["pairs"]
    check(len(pairs) == 355, "Changed witness")
    for group in pairs:
        incompatible(group, pooled)
        incompatible(group, narrow)
        check(len(group) == 2, "Not a pair")
        row = surface.possible(differences(*group), 2 * FLOOR)
        masks.append(int.from_bytes(np.packbits(row, bitorder="little"), "little"))
    check(len(set(map(tuple, pairs))) == len(pairs), "Repeated pair")
    bound = reject_cover(masks, plan["preorder"], 4, CELLS)
    return dict(**bound, cells=CELLS, pairs=len(masks), excluded=4, error_um=FLOOR)


def moves(surface, plan, initial, viable):
    """If four original sites remain, no fifth fixed point repairs the exclusions."""
    results = []
    for j, item in enumerate(plan["excluded_moves"]):
        check(type(item["moved"]) is int and item["moved"] == j, "Incorrect move")
        groups = item["groups"]
        for g in groups:
            incompatible(g, viable)
            for k, levels in enumerate(initial):
                if k == j:
                    continue
                spread = max(levels[w][1] for w in g) - min(levels[w][0] for w in g)
                check(spread <= WIDTH, "A retained gauge might separate the states")
        results.append(dict(groups=groups, **surface.prove_ceiling(groups, WIDTH)))
    check(len(results) == 5, "Missing move")
    return results


def additional(surface, plan, groups, viable):
    """Enclose twice the best open error threshold of one added gauge."""
    position = point(plan["extra_mm"])
    readings = quantized(position)
    lower = []
    for g in groups:
        incompatible(g, viable)
        best = 0
        for a, b in itertools.combinations(g, 2):
            lo, hi = surface.value(differences(a, b), *position)
            best = max(best, lo, -hi)
        lower.append(best * UNIT // S)
    check(min(lower) >= EXTRA_LO, "The proposed extra gauge loses precision")
    return dict(
        site_mm=plan["extra_mm"],
        levels_um=readings,
        spreads_um=lower,
        minimum_um=EXTRA_LO,
        maximum_um=EXTRA_HI,
        **surface.prove_ceiling(groups, EXTRA_HI),
    )


def verify():
    plan = read("placement-witness")
    check(plan["schema"] == "leviathan.free-placement/1", "Wrong proof")
    construction = read("five-gauges")
    check(
        all(digest(k) == v for k, v in construction["sources"].items()),
        "Different construction inputs",
    )
    surface = Surface()
    viable = options(scores(True), 0)
    initial = construction["layouts"]["initial"]["levels_um"]
    check(
        initial == [quantized(point(p)) for p in plan["initial_mm"]],
        "Inconsistent initial levels",
    )
    excluded = construction["surveys"]["excluded"]
    groups = excluded["optimistic"]["initial"]["blocked"]
    check(
        len(groups) == 7 and groups == excluded["conservative"]["initial"]["blocked"],
        "Residual conflicts changed",
    )
    for group in groups:
        for level in initial:
            check(
                max(level[w][1] for w in group) - min(level[w][0] for w in group) <= WIDTH,
                "A triple is not necessarily ambiguous",
            )
    return dict(
        witness=digest("placement-witness"),
        construction=digest("five-gauges"),
        lower=lower_bound(surface, plan),
        moves=moves(surface, plan, initial, viable),
        extra=additional(surface, plan, groups, viable),
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
