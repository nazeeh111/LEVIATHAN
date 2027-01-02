"""A fresh design after the compulsory A1 counterexample.

Close the whole Euclidean disk about G1 by curving bounds on the
point-elevation differences. The candidate coordinates need not be optimal.
"""

from __future__ import annotations

import itertools
import json
from fractions import Fraction

from certify import S, check
from cover import STEP
from five_gauges import WIDTH, audit, digest, levels, options, read, scores
from menus import UNIT
from placement import Surface, differences, incompatible


def disk(surface, origin, distance_mm, groups):
    """Exclude every location at most distance_mm from the specified start.

    A rectangle can be discarded by exact distance or by one failed group.
    Use a fixed priority order only as an acceleration.
    """
    center = tuple(Fraction(v, 1000) for v in origin)
    radius = Fraction(distance_mm, 1000)
    check(
        0 < radius < 6 and all(-570 < q < 570 for q in center), "Disk meets periodic boundary"
    )

    # The disk fits in a 12 m square. Each root has the same side as the
    # interpolation estimate. No snap to the 1.5 m coarse grid is needed.
    def near(x, y, size):
        dx = max(0, x - center[0], center[0] - x - size)
        dy = max(0, y - center[1], center[1] - y - size)
        return dx * dx + dy * dy <= radius * radius

    axes = [[differences(a, b) for a, b in itertools.combinations(g, 2)] for g in groups]
    check(4 * STEP == 6, "Changed cell size")
    stack = [
        (center[0] + i * STEP, center[1] + j * STEP, 0)
        for i, j in itertools.product(range(-4, 4), repeat=2)
    ]
    visits = outside = blocked = depth = 0
    while stack:
        x, y, k = stack.pop()
        visits += 1
        depth = max(depth, k)
        h = STEP / 2**k
        if not near(x, y, h):
            outside += 1
            continue
        corners = list(itertools.product((x, x + h), (y, y + h)))

        def possible(delta, box=corners, level=k):
            bound = sum(b for j, b in enumerate(surface.bend) if delta[j])
            bend = -(-bound // (4**level))
            return any(
                (max(map(abs, surface.value(delta, u, v))) + bend) * UNIT > WIDTH * S
                for u, v in box
            )

        if any(not any(possible(d) for d in group) for group in reversed(axes)):
            blocked += 1
            continue
        check(k < 20 and visits < 200000, "Could not exclude the disk")
        stack.extend(
            (u, v, k + 1) for u, v in itertools.product((x, x + h / 2), (y, y + h / 2))
        )
    check(4 * (outside + blocked) == 64 + 3 * visits, "Unfinished subdivision")
    return dict(cells=visits, outside=outside, blocked=blocked, depth=depth)


def deny(plan):
    reports = read("forced")
    rejected = []
    for grid in ("coarse", "fine"):
        by_id = {(r["word"], r["command"]): r for r in reports[grid]}
        misses = []
        for report in reports["cases"]:
            for w in report["worlds"]:
                r = by_id[w, report["command"]]
                if r["inner"] >= 8 or r["added"]:
                    misses.append([w, r["command"]])
                    rejected.append(r["added"])
        check(misses == [plan["fault"]] == [[114, "A1"]], "Different compulsory failure")
    check(rejected == [[244, 245, 246]] * 2, "Different locations")
    costs = scores(True)
    costs[114][0] = [8000000, 8000000]
    return costs


def verify():
    plan = read("move-witness")
    costs = deny(plan)
    origin = read("placement-witness")["revised_mm"]
    check(plan["move"] == 0 and plan["partner"] == 312, "Different sensor or partner")
    base = levels(origin)
    sites = {k: [plan[k + "_mm"], *origin[1:]] for k in ("near", "demonstration")}
    changes = {k: levels(layout) for k, layout in sites.items()}
    base_cases = options(costs, 0)
    evaluations = {}
    for side, name in [(0, "optimistic"), (1, "conservative")]:
        results = audit(dict(original=base, **changes), options(costs, side), not side)
        check(results["original"]["blocked"] == [[114, 312]], "Wrong ambiguous pair")
        for k in changes:
            check(
                results[k]["minimum_um"] > WIDTH and not results[k]["blocked"],
                "Unresolved case",
            )
        evaluations[name] = results
    surface = Surface()
    exclusions = []
    for j, groups in enumerate(plan["requirements"]):
        for group in groups:
            incompatible(group, base_cases)
            for k, row in enumerate(base):
                if k == j:
                    continue
                upper = int(row[group, 1].max() - row[group, 0].min())
                check(upper <= WIDTH, "Retained gauge may separate")
        if j == 0:
            low = plan["distance_lower_mm"]
            check(type(low) is int and low == 5682, "Lower limit changed")
            exclusions.append(disk(surface, origin[0], low, groups))
        else:
            exclusions.append(surface.prove_ceiling(groups, WIDTH))
    check(len(exclusions) == 5, "Incomplete search over sites")
    lengths = {
        k: sum((v - u) ** 2 for u, v in zip(origin[0], site[0], strict=True))
        for k, site in sites.items()
    }
    check(
        5682**2 < lengths["near"] < 5684**2 and 6181**2 < lengths["demonstration"] < 6182**2,
        "Incorrect move",
    )
    return dict(
        sources={
            key: digest(key)
            for key in ("move-witness", "forced", "obligations", "five-gauges", "placement")
        },
        evaluations=evaluations,
        excluded=exclusions,
        lower_mm=low,
        distance_squared_mm=lengths,
        sites_mm=sites,
        first_levels_um={k: z[0].tolist() for k, z in changes.items()},
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
