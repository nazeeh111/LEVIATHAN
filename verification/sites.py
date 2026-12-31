"""Three more positions selected after testing the 625-location policy.

The continuous-time reader applies to a finite set of points. This
calculation demonstrates the cost of making three additional comparisons.
"""

from __future__ import annotations

import hashlib
import json
from fractions import Fraction as F

import numpy as np
from certify import AMP, S, add, check, circular, enc, fixed_text, mul, sub, total
from continuous_waves import BASE, analyze, curvature, factors, phases, survey
from decision import ERR, HERE, SCALE, bit, spatial, traces
from menus import outside
from refined_menu import refine
from repair import CAP, LIMIT, PAIR, allowed, patch, programs, surface
from retiming import harmonic_floor, waves

EXTRA = ((288, F("-240.02"), 296), (288, -246, 296), (-69, 75, 5))
RADIUS = F(257, 1000)


def obstruction(modes, commands):
    """Two instants remain inside the same complete wave under any small edit."""
    x, y, word = EXTRA[1]
    delays = commands["A"]
    z = surface(traces(modes, delays), spatial(modes, x, y - 72))[word]
    slack = mul(enc(RADIUS), (0, max(mul(AMP, w)[1] for _, _, w, _ in modes)))[1]
    bend = curvature(modes) * SCALE
    # The signs at 179 and 257 need not be stable. Bracket each
    # crossing with two cells of uniform derivative sign instead.
    for i in range(178, 259):
        if i in (179, 257):
            continue
        sign = 1 if 180 <= i <= 217 or i == 258 else -1
        check((sign * int(z[i]) - ERR) * SCALE > slack + bend, "witness sign")
    for i in (178, 179, 217, 256, 257):
        rise = (int(z[i + 1]) - int(z[i])) * (-1 if i == 217 else 1)
        check((rise - 2 * ERR) * SCALE > 2 * slack + 4 * bend, "witness monotonicity")
    t, u = enc("6.80473"), enc("11.55502")
    check(enc("4.5")[1] < t[0] < u[0] < enc(14)[0], "outside wave")
    a = []
    scores = []
    for i, (kx, ky, w, phase) in enumerate(modes):
        factor = mul(AMP, circular(mul(ky, enc(y - 72 + 144 * bit(word, i))))[0])
        origin = add(phase, add(mul(kx, enc(x)), mul(w, enc(delays[i]))))
        p, q = circular(sub(origin, mul(w, t)))
        r, s = circular(sub(origin, mul(w, u)))
        c = mul(factor, sub(p, r))
        d = mul(factor, sub(s, q))
        start = max(-RADIUS, *(-CAP - commands[k][i] for k in ("A", "B")))
        end = min(RADIUS, *(CAP - commands[k][i] for k in ("A", "B")))
        a.append(c)
        scores.append(harmonic_floor(c, d, mul(w, enc(start)), mul(w, enc(end))) - c[0])
    lower = total(a)[0] + min(scores)
    check(lower > 8 * S, "insufficient obstruction")
    return fixed_text(lower, S, 10, False)


def extra_sites(modes, command):
    coarse = traces(modes, command)
    clock = phases(modes, command)
    bound = curvature(modes)
    entries = []
    for x, y, focus in EXTRA:
        sig = surface(coarse, spatial(modes, x, y - 72))
        fine = factors(modes, x, y)
        possible = set(
            map(int, np.flatnonzero(np.ptp(sig, axis=1) + 2 * (ERR + bound) >= BASE))
        )
        high = []
        height = None
        for w in sorted(possible | {focus}):
            a, b, _ = analyze(sig[w], fine, clock, w, bound, w == focus)
            if w == focus:
                height = outside(a * SCALE, b * SCALE)
            if a >= BASE:
                high.append(w)
        entries.append(
            dict(world=focus, site_m=[str(x), str(y)], height_um=height, exposed=high)
        )
    return entries


def verify(progress=None):
    modes = list(waves(json.loads((HERE / "modes.json").read_text())["modes"]))
    cmds = programs(json.loads((HERE / "decision.json").read_text())["commands"])
    src = HERE / "continuous-receipt.json"
    c = json.loads(src.read_text())
    original = json.loads((HERE / "menus.json").read_text())["loss"]
    # Use the same one-pair bound as the first study to exclude B.
    maximum = mul(enc(4 * CAP), (0, max(mul(AMP, w)[1] for _, _, w, _ in modes)))[1]
    check(
        original["B"][296][0] * S > (8 * S + maximum) * 1000000
        and original["untreated"][296][0] > LIMIT,
        "unavailable action",
    )
    floor = obstruction(modes, cmds)
    if progress:
        progress("floor", floor)
    for ms in (68, 200, 258):
        for key in ("A", "B"):
            row = cmds[key].copy()
            row[PAIR] += F(ms, 1000)
            check(max(map(abs, row)) <= CAP, "delay cap")
            cmds[key + str(ms)] = row
    extra = {
        k: extra_sites(modes, cmds[k])
        for k in ("untreated", "A68", "B68", "A200", "B200", "A258", "B258")
    }
    check(all(row["height_um"][1] < LIMIT for row in extra["untreated"]), "already exposed")
    check(
        extra["A68"][0]["height_um"][0] > LIMIT
        and extra["A200"][1]["height_um"][0] > LIMIT
        and extra["B68"][2]["height_um"][0] > LIMIT,
        "missing spatial contrast",
    )
    if progress:
        progress("new points", {k: [q["height_um"] for q in v] for k, v in extra.items()})
    chosen = {k: cmds[k] for k in ("A258", "B258")}
    loss = patch(modes, chosen)
    update = refine(modes, chosen["A258"], (8, 16))
    for w, bounds in update.items():
        check(bounds[1] < LIMIT, "inner bound")
        loss["A258"][w] = bounds
    hits = {"untreated": c["hits"]["untreated"]}
    sites = [
        (x, y, spatial(modes, x, y - 72), factors(modes, x, y))
        for x in range(-288, 289, 24)
        for y in range(0, 289, 24)
    ]
    for k, row in chosen.items():
        hits[k] = survey(modes, sites, row)[0]
        if progress:
            progress(k, len(hits[k]))
    for k, fields in hits.items():
        for j, d in enumerate(extra[k]):
            for w in d["exposed"]:
                fields.setdefault(str(w), []).append(625 + j)
    selected = {**loss, "untreated": original["untreated"]}
    failures = {}
    for side, label in enumerate(("lower", "upper")):
        options = allowed(selected, hits, ("A258", "B258", "untreated"), side)
        failures[label] = [j for j, v in enumerate(options) if not v]
    return dict(
        status="passed",
        continuous=hashlib.sha256(src.read_bytes()).hexdigest(),
        floor_at_257ms_m=floor,
        extra=extra,
        blocked=failures,
        inner_um=loss,
        hits={k: hits[k] for k in chosen},
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
