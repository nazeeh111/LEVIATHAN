"""Provable sensor counts when the five observed wider failure modes are vetoed.

The mathematical inputs are the ideal inner range intervals and six explicit
prohibitions. The numerical study justifying them is checked separately.
No simulator, numerical optimizer or design solver is used as an oracle.
"""

from __future__ import annotations

import hashlib
import itertools
import json

import numpy as np
from certify import S, check, fixed_text
from cover import BUDGET, HERE, UNIT, Q, curvature, slab
from menus import waves
from site_table import generate

ACTIONS = ("A", "B", "untreated")
VETO = {152: "B", 176: "B", 271: "B", 399: "AB", 778: "A"}
SITES = [(336, 408), (441, 291), (-54, 411), (333, 378), (-60, 435), (-45, 408), (270, 420)]


def bounds(value):
    from fractions import Fraction

    a, b = value.split("..")
    scaled = [Fraction(x) * UNIT for x in [a, b]]
    check(all(x.denominator == 1 for x in scaled), "off scale")
    return list(map(int, scaled))


def incompatibilities(menu, side):
    """Exhaust all distinct minimal combinations of up to three action sets."""
    masks = {}
    for w in range(1024):
        allowed = frozenset(
            k
            for k in ACTIONS
            if k not in VETO.get(w, "") and menu["loss"][k][w][side] < 8 * UNIT
        )
        check(bool(allowed), "no viable action")
        masks.setdefault(allowed, []).append(w)
    for size in (2, 3):
        for group in itertools.combinations(masks, size):
            if set.intersection(*(set(g) for g in group)):
                continue
            if size == 3 and any(not (a & b) for a, b in itertools.combinations(group, 2)):
                continue
            yield from itertools.product(*(masks[k] for k in group))


def min_span(sites, worlds):
    best = None
    for ids in worlds:
        span = max(
            max(field[i][0] for i in ids) - min(field[i][1] for i in ids) for field in sites
        )
        best = min(best or (10**20, ()), (span, ids))
    return dict(twice_radius_um=best[0], witness=list(best[1]))


def fixed_site(modes, station, conflicts):
    """Find a shared report for each position of a possible second sensor."""
    active = []
    for ids in conflicts:
        # The true spread is at most the largest high minus the smallest low.
        span = max(station[i][1] for i in ids) - min(station[i][0] for i in ids)
        if span <= 2 * BUDGET:
            active.append(ids)
    grid = slab(modes)
    best = np.full((grid.shape[1] - 1, grid.shape[2] - 1), 2**62, dtype=np.int64)
    for ids in active:
        atom = np.zeros_like(best)
        for a, b in itertools.combinations(ids, 2):
            z = np.zeros(grid.shape[1:], dtype=np.int64)
            for j in range(10):
                d = ((a >> j) & 1) - ((b >> j) & 1)
                if d == 1:
                    z += grid[j]
                elif d == -1:
                    z -= grid[j]
            np.abs(z, out=z)
            vmax = np.maximum(z[:, :-1], z[:, 1:])
            np.maximum(atom, np.maximum(vmax[:-1], vmax[1:]), out=atom)
        np.minimum(best, atom, out=best)
    high = (int(best.max()) + 48 * 7 * Q) * (S // Q**2) + curvature(modes)
    check(high * UNIT < 2 * BUDGET * S, "a single additional instrument might suffice")
    return dict(
        conflicts=len(active), cells=best.size, additional_gap_upper_m=fixed_text(high, S, 9)
    )


def simple_gate(menu, levels):
    """A if the first value is positive or the second sufficiently negative."""
    checks = []
    choices = []
    for i, (p, s) in enumerate(zip(*levels[:2], strict=True)):
        can_a = p[1] + BUDGET >= 0 or s[0] - BUDGET <= -1200000
        can_b = p[0] - BUDGET <= 0 and s[1] + BUDGET >= -1200000
        check(can_a or can_b, "incomplete rule")
        choices.append([k for k, ok in [("A", can_a), ("B", can_b)] if ok])
        for action in choices[-1]:
            high = menu["loss"][action][i][1]
            check(high < 8 * UNIT and (i, action) != (152, "B"), "rule not safe")
            checks.append(high)
    return dict(
        checks=len(checks), upper_um=max(checks), allowed={str(w): choices[w] for w in VETO}
    )


def verify():
    modes = list(waves(json.loads((HERE / "modes.json").read_text())["modes"]))
    path = HERE / "menus.json"
    menu = json.loads(path.read_text())
    sign = json.loads((HERE / "sign-receipt.json").read_text())
    point = json.loads((HERE / "cover-receipt.json").read_text())
    check(sign["menu_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest(), "wrong menu")
    check(
        sign["sensor"] == [*SITES[0], -75] and point["secondary"] == [*SITES[1], -75],
        "coordinates",
    )
    levels = [sign["levels_um"], point["levels_um"]]
    for x, y in SITES[2:]:
        csv = generate(x, y)
        levels.append([bounds(line.split(",")[1]) for line in csv.splitlines()[1:]])
    sure = list(incompatibilities(menu, 0))
    outer = list(incompatibilities(menu, 1))
    primary = fixed_site(modes, levels[0], sure)
    triple = min_span(levels[:3], outer)
    initial_pair = min_span(levels[3:5], outer)
    pair = min_span(levels[5:], outer)
    check(
        min(triple["twice_radius_um"], pair["twice_radius_um"]) > 2 * BUDGET,
        "uncertified geometry",
    )
    return dict(
        status="passed",
        sites=SITES,
        levels_um=levels[2:],
        cover_sha256=hashlib.sha256((HERE / "cover-receipt.json").read_bytes()).hexdigest(),
        menu=sign["menu_sha256"],
        veto={str(k): v for k, v in VETO.items()},
        lower_count=len(sure),
        upper_count=len(outer),
        triples=sum(len(g) == 3 for g in outer),
        primary=primary,
        retained=triple,
        relocated=pair,
        initial_pair=initial_pair,
        gate=simple_gate(menu, levels),
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
