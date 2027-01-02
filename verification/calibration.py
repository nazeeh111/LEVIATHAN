"""Certify the single calibration that removes the state 920 obstruction.

Offset is a symmetric bound on both coordinates of G2. Clock bounds
and reading error stay fixed. The failing example at the next integer
millimetre uses a different admissible setup in each possible world.
"""

import json
from fractions import Fraction as F

import indispensable
import numpy as np
from certify import AMP, S, check, enc, mul, total
from five_gauges import conflicts, digest, options, read, scores, separation
from menus import UNIT, bit, outside
from placement import incompatible
from setup_error import components, modes, reading

PAIR = [144, 920]


def monotone(site, mm, us):
    space, clock = F(mm, 1000), F(us, UNIT)
    bounds = [0, 0, 0]
    for kx, ky, w, _ in modes():
        # |sin(u+h)-sin(u)| <= |h| individually for the two directions.
        span = total((mul(kx, enc(space)), mul(ky, enc(space)), mul(w, enc(clock))))
        for j, k in enumerate((kx, ky, w)):
            bounds[j] += mul(AMP, mul(k, span))[1]
    for world in PAIR:
        derivatives = [v[bit(world, i)] for i, v in enumerate(components(*site))]
        for j, sign in enumerate((1, -1, -1)):
            interval = total(row[j + 1] for row in derivatives)
            check(
                min(sign * v for v in interval) > bounds[j], "Pilot derivative may change sign"
            )


def extremes(site, mm, us):
    x, y = site
    return [
        (reading((x - mm, y + mm), world, us), reading((x + mm, y - mm), world, -us))
        for world in PAIR
    ]


def tighten(original, groups):
    data = np.asarray(original["levels_um"], dtype=np.int64)
    mm, us, radius = (original[k] for k in ("mm", "us", "error_um"))
    sites = original["sites_mm"]
    g2 = sites[1]
    monotone(g2, mm, us)
    passing = 0
    failing = mm
    while failing - passing > 1:
        trial = (passing + failing) // 2
        lo, hi = extremes(g2, trial, us)
        if hi[0][0] - lo[1][1] > 2 * radius * (S // UNIT):
            passing = trial
        else:
            failing = trial
    # Tighten just the two critical state entries. All other entries
    # still use the old, larger position allowance in the Taylor bound.
    special = []
    for word, (a, b) in zip(PAIR, extremes(g2, passing, us), strict=True):
        interval = outside(a[0], b[1])
        check(
            data[1, word, 0] <= interval[0] <= interval[1] <= data[1, word, 1], "Outer interval"
        )
        data[1, word] = interval
        special.append(interval)
    minimum = min(int(separation(data, g, False).min()) for g in groups)
    check(minimum > 2 * radius, "Found another obstruction")
    report = []
    for j, site in enumerate(sites):
        # Show failure even with all other gauges exact in time and space.
        if j == 1:
            a, b = extremes(g2, failing, us)
            values = [a[1], b[0]]
        else:
            values = [reading(site, w) for w in PAIR]
        start = max(v[1] for v in values) - radius * (S // UNIT)
        stop = min(v[0] for v in values) + radius * (S // UNIT)
        mid = (start + stop) // (2 * (S // UNIT))
        check(start <= mid * (S // UNIT) <= stop, "Missing attainable failure")
        report.append(mid)
    return dict(
        pass_mm=passing,
        fail_mm=failing,
        minimum_um=minimum,
        levels_um=special,
        report_um=report,
    )


def verify():
    source = read("setup-error")
    loss = scores(True)
    loss[114][0] = [8000000] * 2
    loss[112][2] = [8000000] * 2
    liberal = options(loss, 0)
    check(liberal[144] & liberal[920] == {0}, "A1 not forced")
    loss[920][0] = [8000000] * 2
    incompatible(PAIR, options(loss, 0))
    groups = list(conflicts(options(loss, 1)))
    designs = source["layouts"]
    two = {k: tighten(designs[k], groups) for k in ("balanced", "precise")}
    seven = np.array(designs["extended"]["levels_um"], dtype=np.int64)
    minimum = min(int(separation(seven, g, False).min()) for g in groups)
    check(minimum > 1100000, "Extended design failed")
    allowed = options(loss, 1)
    by_name = {}
    for key, layout in designs.items():
        rows = layout["levels_um"]
        error = layout["error_um"]
        if key in two:
            for w, interval in zip(PAIR, two[key]["levels_um"], strict=True):
                rows[1][w] = interval
        boxes = [
            [(lo - error, hi + error) for lo, hi in sample]
            for sample in zip(*rows, strict=True)
        ]
        by_name[key] = [
            w for w, j in indispensable.critical(boxes, allowed, range(5)) if j == 0
        ]
    return dict(
        source=digest("setup-error"),
        pair=PAIR,
        layouts=two,
        extended_um=minimum,
        remaining=by_name,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
