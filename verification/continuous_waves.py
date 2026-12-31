"""Enclose complete waves in continuous time at a finite array of sites.

The initial time lattice only supplies bounds. A secant test proves that a
crossing interval contains exactly one zero. Curvature bounds and local
subdivision resolve the extrema, including those between samples.
"""

from __future__ import annotations

import hashlib
import json
from fractions import Fraction as F

import numpy as np
from certify import AMP, add, check, circular, divide, enc, mul, neg, total
from decision import ERR, HERE, SCALE, SQUARE, bit, spatial, traces
from menus import outside
from repair import LIMIT, NAMES, PAIR, WITNESSES, allowed, patch, programs, single_edit, surface
from retiming import UNIT, oscillators, waves

BASE = 8 * SQUARE
FIRST = -144 * UNIT
TARGET = SQUARE // 10**8
ALL = (*NAMES, "A68", "B68")


def curvature(modes):
    # At the original spacing h=1/8, h^2 M/8 = M/512.
    accel = total(mul(AMP, mul(w, w)) for _, _, w, _ in modes)[1]
    return -(-accel // (512 * SCALE))


def bend(bound, left, right):
    return -(-bound * (right - left) ** 2 // (UNIT * UNIT))


def factors(modes, x, y):
    rows = []
    for kx, ky, _, _ in modes:
        c, s = circular(mul(kx, enc(x)))
        pair = []
        for d in (y - 72, y + 72):
            f = mul(AMP, circular(mul(ky, enc(d)))[0])
            pair.append((mul(f, c), mul(f, neg(s))))
        rows.append(pair)
    return rows


def exact(space, clock, word, tick):
    values = []
    for j, (pair, (c, s)) in enumerate(zip(space, clock(tick), strict=True)):
        a, b = pair[bit(word, j)]
        values.append(add(mul(a, c), mul(b, s)))
    lo, hi = total(values)
    return tick, lo // SCALE, -(-hi // SCALE)


def midpoint(a, b):
    check(a + 1 < b, "refinement limit reached")
    return (a + b) // 2


def partition(row, at, bound):
    """Enclose each zero in a strictly monotone interval. No undecided cells."""
    z = []
    for i, n in enumerate(row):
        t = FIRST + i * UNIT
        p = (t, int(n) - ERR, int(n) + ERR)
        z.append(at(t) if p[1] <= 0 <= p[2] else p)
    nodes = z[:1]
    stack = z[:0:-1]
    while stack:
        a, lo, hi = nodes[-1]
        b, u, v = stack.pop()
        margin = bend(bound, a, b)
        if min(lo, u) > margin or max(hi, v) < -margin or max(u - hi, lo - v) > 4 * margin:
            nodes.append((b, u, v))
        else:
            stack.append((b, u, v))
            stack.append(at(midpoint(a, b)))
    check(all(lo > 0 or hi < 0 for _, lo, hi in nodes), "unresolved sign")
    cuts = [i for i in range(1, len(nodes)) if nodes[i - 1][2] < 0 < nodes[i][1]]
    return [nodes[i:j] for i, j in zip(cuts[:-1], cuts[1:], strict=True)]


def peak(nodes, sign, at, bound):
    """Bound max(sign * elevation) between two already isolated upcrossings."""

    def box(p):
        t, lo, hi = p
        return (t, lo, hi) if sign > 0 else (t, -hi, -lo)

    points = list(map(box, nodes))
    low = max(0, max(p[1] for p in points))
    high = low
    # Both crossing fragments are monotone with 0 at the other end.
    todo = list(zip(points[:-1], points[1:], strict=True))
    while todo:
        a, b = todo.pop()
        gap = bend(bound, a[0], b[0])
        upper = max(a[2], b[2]) + gap
        if upper > low + TARGET:
            a, b = box(at(a[0])), box(at(b[0]))
            low = max(low, a[1], b[1])
            upper = max(a[2], b[2]) + gap
        if upper <= low + TARGET:
            high = max(high, upper)
        else:
            c = box(at(midpoint(a[0], b[0])))
            low = max(low, c[1])
            todo.extend(((a, c), (c, b)))
    check(low <= high <= low + TARGET, "extremum enclosure")
    return low, high


def complete(row, at, bound, refine=False):
    intervals = partition(row, at, bound)
    bounds = []
    for seq in intervals:
        check(seq[0][1] > 0 and seq[-1][2] < 0, "missing sign inside a wave")
        low = max(z[1] for z in seq) - min(z[2] for z in seq)
        high = max(z[2] for z in seq) - min(z[1] for z in seq) + 2 * bound
        bounds.append((low, high))
    if not bounds:
        return 0, 0
    low = max(p[0] for p in bounds)
    high = max(p[1] for p in bounds)
    if refine or low < BASE <= high:
        found = []
        for seq, (_, hi) in zip(intervals, bounds, strict=True):
            if hi >= low:
                a, b = peak(seq, 1, at, bound)
                c, d = peak(seq, -1, at, bound)
                found.append((a + c, b + d))
        low = max(p[0] for p in found)
        high = max(p[1] for p in found)
    check(0 <= low <= high and (low >= BASE or high < BASE), "uncertain continuous height")
    return low, high


def phases(modes, command):
    origins = [add(p, mul(w, enc(d))) for (_, _, w, p), d in zip(modes, command, strict=True)]
    return oscillators(origins, [neg(divide(w, 8)) for _, _, w, _ in modes])


def analyze(row, space, clock, word, bound, focus=False):
    memory = {}

    def at(tick):
        if tick not in memory:
            memory[tick] = exact(space, clock, word, tick)
        return memory[tick]

    a, b = complete(row, at, bound, focus)
    return a, b, len(memory)


def survey(modes, sites, command):
    bound = curvature(modes)
    coarse = traces(modes, command)
    clock = phases(modes, command)
    hits = {}
    focus = {}
    refined = 0
    checked = 0
    for x, y, geom, fine in sites:
        signal = surface(coarse, geom)
        special = {
            w if yy >= 0 else w ^ 1023: w
            for w, xx, yy, _, _, _ in WITNESSES
            if xx == x and abs(yy) == y
        }
        # Every water level stays within bound of the chord. Two such
        # errors bound the continuous range of the entire trace.
        todo = set(map(int, np.flatnonzero(np.ptp(signal, axis=1) + 2 * (ERR + bound) >= BASE)))
        for word in sorted(todo.union(special)):
            checked += 1
            a, b, m = analyze(signal[word], fine, clock, word, bound, word in special)
            refined += m
            if word in special:
                focus[str(special[word])] = outside(a * SCALE, b * SCALE)
            if a >= BASE:
                for w, north in [(word, y)] + ([(word ^ 1023, -y)] if y else []):
                    hits.setdefault(str(w), []).append((north // 24 + 12) * 25 + x // 24 + 12)
    for row in hits.values():
        row.sort()
        check(len(row) == len(set(row)), "duplicate site")
    check(len(focus) == len(WITNESSES), "missing comparison")
    return hits, focus, dict(detailed=checked, exact_evaluations=refined)


def verify(progress=None):
    modes = list(waves(json.loads((HERE / "modes.json").read_text())["modes"]))
    cmds = programs(json.loads((HERE / "decision.json").read_text())["commands"])
    source = HERE / "repair-receipt.json"
    first = json.loads(source.read_text())

    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    for key, name in (
        ("modes", "modes.json"),
        ("schedules", "decision.json"),
        ("menu", "menus.json"),
    ):
        check(digest(HERE / name) == first[key], "changed inputs")
    for k in ("A", "B"):
        row = cmds[k].copy()
        row[PAIR] += F(68, 1000)
        check(max(map(abs, row)) <= F(26, 100), "delay cap")
        cmds[k + "68"] = row
    extra = patch(modes, {k: cmds[k] for k in ("A68", "B68")})
    original = json.loads((HERE / "menus.json").read_text())["loss"]
    inner = {**original, **first["inner_um"], **extra}
    lower = single_edit(modes, cmds, inner, continuous=True)
    sites = [
        (x, y, spatial(modes, x, y - 72), factors(modes, x, y))
        for x in range(-288, 289, 24)
        for y in range(0, 289, 24)
    ]
    hits, focus, cost = {}, {}, {}
    for k in ALL:
        hits[k], focus[k], cost[k] = survey(modes, sites, cmds[k])
        if progress:
            progress(k, focus[k], cost[k])
    blocked = {}
    for tag in ("", "67", "68"):
        keys = ("untreated", "A" + tag, "B" + tag)
        rows = []
        for side in (0, 1):
            valid = allowed(inner, hits, keys, side)
            rows.append([i for i, actions in enumerate(valid) if not actions])
        check(rows[0] == rows[1], "undecided action availability")
        blocked[tag or "original"] = rows[0]
    check(296 in blocked["67"] and not blocked["68"], "recheck the proposed repair")
    check(
        focus["untreated"]["296"][1] < LIMIT <= focus["A67"]["296"][0],
        "lost sub-sample witness",
    )
    return dict(
        status="passed",
        previous=digest(source),
        adjustment=lower,
        inner_um=extra,
        focus_um=focus,
        hits=hits,
        blocked=blocked,
        work=cost,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
