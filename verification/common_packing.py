"""A common fixed-sensor lower bound across three timing designs.

The proposed integer weights are inputs, not trusted optimization results.
Only the groups differing between two states enter the interpolation error.
"""

from __future__ import annotations

import hashlib
import json

import numpy as np
from array_limit import corners
from certify import S, check
from co_design import baseline
from cover import BUDGET, Q, curvature, slab
from menus import HERE, UNIT, waves
from repair import allowed


def read(name):
    return json.loads((HERE / name).read_text())


def verify():
    entries = read("common-weights.json")
    check(
        set(entries) == {"continuous-receipt", "single-pair", "co-design"}, "Unexpected designs"
    )
    loss = read("menus.json")["loss"]
    profiles = []
    sources = {}
    for name, suffix in [
        ("continuous-receipt", "68"),
        ("single-pair", "1"),
        ("co-design", "2"),
    ]:
        path = HERE / (name + ".json")
        sources[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        data = read(path.name)
        hits = data["hits"] if suffix == "68" else dict(untreated=baseline(), **data["hits"])
        commands = ["A" + suffix, "B" + suffix, "untreated"]
        choices = allowed({**loss, **data["inner_um"]}, hits, commands, 0)
        check(len(choices) == 1024 and all(choices), "Empty choice")
        directions = []
        for a, b, c in entries[name]:
            check(
                all(type(i) is int for i in (a, b, c))
                and 0 <= a < 1024
                and 0 <= b < 1024
                and a != b
                and c > 0
                and not set(choices[a]) & set(choices[b]),
                "Pair does not require separation",
            )
            directions.append((tuple(((b >> j) & 1) - ((a >> j) & 1) for j in range(10)), c))
        profiles.append(sorted(directions))
    check(profiles[0] == profiles[1] == profiles[2], "Different sign requirements")
    modes = list(waves(read("modes.json")["modes"]))
    grid = slab(modes)
    bounds = [curvature(modes[j::10]) for j in range(10)]
    scores = np.zeros((grid.shape[1] - 1, grid.shape[2] - 1), np.int64)
    total = sum(weight for _, weight in profiles[0])
    check(0 < total < 2**62, "Overflow in sum of weights")
    for delta, weight in profiles[0]:
        groups = [j for j, v in enumerate(delta) if v]
        # Bilinear interpolation is a convex combination of four corners.
        # The exact corner sum differs from the stored compact sum by at
        # most 7/Q per active incident pair, as in the earlier cover proof.
        bend = sum(bounds[i] for i in groups)
        count = sum(len(modes[i::10]) for i in groups)
        check(S % (Q * Q) == 0 and S % UNIT == 0, "Scale mismatch")
        cutoff = (2 * BUDGET * S // UNIT - bend) // (S // (Q * Q)) - count * 7 * Q
        check(cutoff > 0, "Invalid clearance")
        patch = sum(delta[j] * grid[j] for j in groups)
        scores[corners(patch) > cutoff] += weight
    capacity = int(scores.max())
    check(
        capacity > 0 and total > 3 * capacity, "The dual bound did not exclude three positions"
    )
    return dict(
        sources=sources,
        weights=hashlib.sha256((HERE / "common-weights.json").read_bytes()).hexdigest(),
        pairs=len(profiles[0]),
        mass=total,
        capacity=capacity,
        cells=scores.size,
        minimum_count_bound=-(-total // capacity),
        error_um=BUDGET,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
