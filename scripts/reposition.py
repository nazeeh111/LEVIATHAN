"""Numerical search for two startup sites meeting six adverse outcome exclusions.

An unordered pair must contain at least one separator of the hardest
conflict. For each such site, intersect the bitsets of sites separating
every conflict which it misses. This searches all pairs without forming
an array of all pairs. Candidates still need interval verification.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from leviathan.evidence import CHECKS
from leviathan.launch import programs
from leviathan.planner import Table, World, groups, kernels
from leviathan.records import read
from leviathan.twins import grouped, sign_table

RESOLUTION = 100000


def locate(scores, threshold):
    """Return a pair for which every row clears the threshold in at least one column."""
    keep = scores > threshold
    order = np.argsort(keep.sum(axis=1), kind="stable")
    candidates = np.flatnonzero(keep[order[0]])
    if not len(candidates):
        return None
    sets = [
        int.from_bytes(row, "little") for row in np.packbits(keep, axis=1, bitorder="little")
    ]
    all_sites = (1 << scores.shape[1]) - 1
    for first in candidates:
        options = all_sites ^ (1 << int(first))
        for idx in order:
            if not keep[idx, first]:
                options &= sets[idx]
                if not options:
                    break
        if options:
            return int(first), (options & -options).bit_length() - 1
    return None


def first_safeguard():
    """Full-value and fixed-sign searches after the single veto in world 152."""
    menu = read(CHECKS / "menus.json")
    sea, _ = programs()
    x, y = np.meshgrid(np.arange(-576, 576, 3), np.arange(0, 579, 3))
    even, odd = sea.components(x.ravel(), y.ravel(), -75)
    columns = grouped(odd, sea)
    signs = sign_table(10)
    left = [i for i, v in enumerate(menu["loss"]["B"]) if i == 152 or v[1] >= 8000000]
    right = [i for i, v in enumerate(menu["loss"]["A"]) if v[1] >= 8000000]
    if set(left) & set(right):
        raise ArithmeticError("No acceptable shared menu")
    a = even[:, None] + columns @ signs[left].T
    b = even[:, None] + columns @ signs[right].T
    margin = np.full(len(x.ravel()), np.inf)
    for p0 in a.T:
        for p1 in b.T:
            np.minimum(margin, abs(p0 - p1) / 2, out=margin)
    gate = np.minimum(a.min(axis=1), -b.max(axis=1))

    def entry(z):
        j = int(z.argmax())
        return dict(point=[int(x.ravel()[j]), int(y.ravel()[j])], radius=float(z[j]))

    return dict(full=entry(margin), sign=entry(gate), positions=len(margin))


def geometry():
    menu = read(CHECKS / "menus.json")
    disallowed = {152: "B", 176: "B", 271: "B", 399: "AB", 778: "A"}
    rows = tuple(
        World(
            str(i),
            (),
            tuple(
                (8000000, 8000000) if k in disallowed.get(i, "") else tuple(menu["loss"][k][i])
                for k in ("A", "B", "untreated")
            ),
        )
        for i in range(1024)
    )
    table = Table((), ("A", "B", "untreated"), rows)
    conflicts = [ids for ids, _ in kernels(table, groups(table, 8 * 10**6, 1))]
    sea, _ = programs()
    x, y = np.meshgrid(np.arange(-576, 576, 3), np.arange(0, 579, 3))
    _, odd = sea.components(x.ravel(), y.ravel(), -75)
    columns = grouped(odd, sea)
    signs = sign_table(10)
    stack = np.empty((len(conflicts), len(columns)), dtype=np.int32)
    for i, ids in enumerate(conflicts):
        levels = columns @ signs[list(ids)].T
        stack[i] = np.floor(np.ptp(levels, axis=1) * RESOLUTION / 2)
    return np.column_stack([x.ravel(), y.ravel()]), stack


def search():
    points, scores = geometry()
    low = 55000
    high = int(scores.max(axis=1).min()) + 1
    pair = locate(scores, low)
    if pair is None:
        raise ArithmeticError("No qualifying pair")
    first = points[list(pair)].tolist()
    while low + 1 < high:
        trial = (low + high) // 2
        result = locate(scores, trial)
        if result is None:
            high = trial
        else:
            low = trial
            pair = result
    return dict(
        positions=len(points),
        constraints=len(scores),
        initial=first,
        strongest=points[list(pair)].tolist(),
        minimum_floor=high,
        scale=RESOLUTION,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument(
        "--first",
        action="store_true",
        help="Search a scalar probe after the single observed veto",
    )
    args = p.parse_args()
    with threadpool_limits(1):
        result = first_safeguard() if args.first else search()
    body = json.dumps(result, sort_keys=True)
    if args.out:
        with args.out.open("x", encoding="utf8") as f:
            f.write(body + "\n")
    print(body)
