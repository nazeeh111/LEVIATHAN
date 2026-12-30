"""One observation anywhere or two at chosen positions? Integer enclosure.

Requirements are the linear inner range plus an explicit veto on B in
world 152. A policy may choose A, B or no launch adjustment. See
docs/secondary-risk.md. The separate matched replay motivates the veto.
"""

import hashlib
import json
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from certify import AMP, S, add, check, enc, fixed_text, mul, rotate, total
from menus import UNIT, pilot, waves
from site_table import reduced

HERE = Path(__file__).parent
STEP = F(3, 2)
Q = 10**7
BUDGET = 550000
EXTRA = (441, 291)


def compact(box, limit):
    v = box[0] * Q // S
    check(box[1] * Q <= (v + 2) * S and abs(v) <= limit * Q + 2, "uncertain quantization")
    return v


def axis(n, start, base, frequency):
    step = reduced(mul(frequency, enc(STEP)))
    for i in range(n):
        if i % 24 == 0:
            z = reduced(add(base, mul(frequency, enc(start + i * STEP))))
        else:
            z = rotate(z, step)
        yield z[0]


def slab(modes):
    """The even part cancels. Each column gives the difference of one sign pair."""
    width = int(1152 / STEP) + 1
    height = int(576 / STEP) + 1
    check(STEP * (width - 1) == 1152 and STEP * (height - 1) == 576, "partial grid")
    check(48 * (Q + 2) * (2 * Q + 2) < 2**63, "overflow")
    difference = np.zeros((10, width, height), np.int64)
    for i, (kx, ky, w, phase) in enumerate(modes):
        base = add(phase, mul(w, enc(75)))
        east = np.array(
            [compact(mul(AMP, c), 1) for c in axis(width, -576, base, kx)], np.int64
        )
        north = np.array(
            [
                compact((p[0] - q[1], p[1] - q[0]), 2)
                for p, q in zip(
                    axis(height, -72, enc(0), ky), axis(height, 72, enc(0), ky), strict=True
                )
            ],
            np.int64,
        )
        difference[i % 10] += east[:, None] * north[None, :]
    return difference


def curvature(modes):
    # A factor has magnitude <=1 or <=2. The two-dimensional interpolation
    # remainder for a difference is bounded by h²/8 times the two pure derivatives.
    r = total(mul(mul(AMP, enc(2)), add(mul(x, x), mul(y, y))) for x, y, _, _ in modes)
    return mul(enc(STEP**2 / 8), r)[1]


def forbidden(row):
    return row[0] >= 8 * UNIT


def must_separate(loss):
    first = [
        i for i, r in enumerate(loss["B"]) if forbidden(r) and forbidden(loss["untreated"][i])
    ]
    other = [
        i for i, r in enumerate(loss["A"]) if forbidden(r) and forbidden(loss["untreated"][i])
    ]
    check(152 not in first + other and 1 in other, "assumed witness")
    # World 152 may permit no action as well as A. No common choice with the second group.
    return sorted([*first, 152]), other


def everywhere(modes, left, right):
    grid = slab(modes)
    corners = np.full((grid.shape[1] - 1, grid.shape[2] - 1), 2**62, np.int64)
    who = np.full_like(corners, -1)
    for i, a in enumerate(left):
        for j, b in enumerate(right):
            delta = np.zeros(grid.shape[1:], np.int64)
            for g in range(10):
                sign = ((b >> g) & 1) - ((a >> g) & 1)
                if sign == 1:
                    delta += grid[g]
                if sign == -1:
                    delta -= grid[g]
            np.abs(delta, out=delta)
            edge = np.maximum(delta[:, :-1], delta[:, 1:])
            worst = np.maximum(edge[:-1], edge[1:])
            better = worst < corners
            who[better] = i * len(right) + j
            np.minimum(corners, worst, out=corners)
    check(np.all(who >= 0), "missing cells")
    # For |x|<=1, |y|<=2, with errors <=2/Q each, the product
    # error is at most 6/Q+4/Q² <= 7/Q. There are 48 products.
    rounding = 48 * 7 * Q
    check(int(corners.max()) + rounding < 2**63, "rounded sum overflow")
    bound = (int(corners.max()) + rounding) * (S // Q**2) + curvature(modes)
    check(S % (Q**2) == 0 and bound * UNIT < 2 * BUDGET * S, "no continuous obstruction")
    return dict(
        cells=int(corners.size),
        shape=list(corners.shape),
        interpolation_m=fixed_text(curvature(modes), S, 9),
        rounding_m=fixed_text(rounding, Q**2, 9),
        gap_upper_m=fixed_text(bound, S, 9),
        active_pairs=len(np.unique(who)),
    )


def verify():
    menu_path = HERE / "menus.json"
    sign_path = HERE / "sign-receipt.json"
    menu = json.loads(menu_path.read_text())
    sign = json.loads(sign_path.read_text())
    modes_path = HERE / "modes.json"
    check(
        sign["menu_sha256"] == hashlib.sha256(menu_path.read_bytes()).hexdigest()
        and menu["modes"] == hashlib.sha256(modes_path.read_bytes()).hexdigest(),
        "changed interval inputs",
    )
    modes = list(waves(json.loads(modes_path.read_text())["modes"]))
    check(
        len(modes) == 48 and menu["unit"] == UNIT and sign["sensor"] == [336, 408, -75],
        "wrong experiment",
    )
    left, right = must_separate(menu["loss"])
    full = everywhere(modes, left, right)
    primary = sign["levels_um"]
    extra = pilot(modes, EXTRA[1], -75, EXTRA[0])
    shared = -336751
    for i in (1, 152):
        check(max(abs(shared - v) for v in primary[i]) <= 247000, "common report")
    # At 152, A must be used for this stricter two-command construction.
    need_a = [i for i, r in enumerate(menu["loss"]["B"]) if r[1] >= 8 * UNIT or i == 152]
    need_b = [i for i, r in enumerate(menu["loss"]["A"]) if r[1] >= 8 * UNIT]
    check(not set(need_a).intersection(need_b), "uncontrollable world")
    best = None
    conflicts = []
    for a in need_a:
        for b in need_b:
            gaps = [max(v[a][0] - v[b][1], v[b][0] - v[a][1]) for v in (primary, extra)]
            if gaps[0] <= 2 * BUDGET:
                conflicts.append([a, b])
            best = min(best or (10**30, 0, 0), (max(gaps), a, b))
    check(best[0] > 2 * BUDGET, "pair insufficient")
    return dict(
        status="passed",
        modes=menu["modes"],
        sign=hashlib.sha256(sign_path.read_bytes()).hexdigest(),
        lower_groups=[left, right],
        veto=[152, "B"],
        single=full,
        original_conflicts=conflicts,
        shared_um=shared,
        secondary=[*EXTRA, -75],
        levels_um=extra,
        twice_pair_radius_um=best[0],
        limiting=list(best[1:]),
        comparisons=len(need_a) * len(need_b),
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
