"""Separate an information limit from a lack of control authority.

A branch is removed only by an enclosed harmonic lower bound, including
the values between discrete trial offsets. No optimizer is imported.
"""

from __future__ import annotations

import itertools
import json
from fractions import Fraction as F
from functools import cache

from certify import AMP, S, add, check, circular, divide, enc, fixed_text, mul, sub, total
from continuous_waves import curvature
from decision import ERR, HERE, SCALE, bit, spatial, traces
from repair import CAP, LIMIT, programs, surface
from retiming import harmonic_floor, waves

# Each comparison uses two instants at one position. A wider comparison
# additionally requires the indicated bracket of the complete wave.
EDGE = [
    (296, "A", 288, -246, "6.80167", "11.55008", 179, 257),
    (5, "B", -69, 75, "7.21863", "11.83598", 183, 258),
    (384, "A", 264, 72, "-3.09411", "1.78064", 98, 179),
    (384, "B", 240, 72, "-4.37362", "0.40053", 89, 168),
    (128, "A", 264, 72, "-3.06398", "1.76510", 99, 179),
]
INNER = [
    (8, "A", -12, "75.69", "-1.258", "-6.131"),
    (16, "A", -12, "74.96", "-10.673", "-6.05"),
    (40, "A", -12, "80.43", "-0.943", "-5.777"),
    (56, "A", -12, 84, "-1.033", "-5.761"),
]


def robust_crossing(modes, clock, spec):
    word, _, x, y, t, u, i, j = spec
    z = surface(clock, spatial(modes, x, y - 72))[word]
    bend = curvature(modes) * SCALE
    # Sum of absolute corrections is at most 0.52 seconds in every
    # subproblem. The perturbation to the first derivative uses one
    # additional factor of angular frequency.
    slack = mul(enc(2 * CAP), (0, max(mul(AMP, w)[1] for _, _, w, _ in modes)))[1]
    slope = mul(enc(2 * CAP), (0, max(mul(AMP, mul(w, w))[1] for _, _, w, _ in modes)))[1]
    indices = [r for r in range(i - 3, j + 4) if (abs(int(z[r])) - ERR) * SCALE > slack + bend]
    upward = []
    for a, b in zip(indices[:-1], indices[1:], strict=True):
        if (z[a] > 0) == (z[b] > 0):
            check(b == a + 1, "unresolved same-sign gap")
        else:
            sign = 1 if z[b] > 0 else -1
            for k in range(a, b):
                rise = (sign * (int(z[k + 1]) - int(z[k])) - 2 * ERR) * SCALE
                check(rise > 4 * bend + divide((0, slope), 8)[1], "unresolved crossing")
            if sign > 0:
                upward.append((a, b))
    check(
        len(upward) == 2 and F(upward[0][1] - 144, 8) < F(t) < F(u) < F(upward[1][0] - 144, 8),
        "not in the same complete wave",
    )
    return upward


def contrast(modes, delays, word, key, x, y, t, u):
    a = []
    for j, (kx, ky, w, phase) in enumerate(modes):
        origin = add(add(phase, mul(kx, enc(x))), mul(w, enc(delays[key][j])))
        factor = mul(AMP, circular(mul(ky, enc(F(y) - 72 + 144 * bit(word, j))))[0])
        p, q = circular(sub(origin, mul(w, enc(t))))
        r, s = circular(sub(origin, mul(w, enc(u))))
        a.append((mul(factor, sub(p, r)), mul(factor, sub(s, q))))
    return a


def necessary(modes, cmds, reference):
    menu = json.loads((HERE / "menus.json").read_text())["loss"]
    # Bound the change of a difference of two elevations.
    rate = max(mul(AMP, w)[1] for _, _, w, _ in modes)
    change = mul(enc(4 * CAP), (0, rate))[1]
    for w, a in [(296, "B"), (5, "A"), *((spec[0], "B") for spec in INNER)]:
        check(
            menu["untreated"][w][0] >= LIMIT
            and menu[a][w][0] * S > LIMIT * S + 1000000 * change,
            "action may change",
        )
    check(menu["untreated"][128][0] >= LIMIT, "common unchanged decision")
    check(
        all(
            -12 <= F(x) <= 12 and 60 <= F(y) <= 84 and max(abs(F(t)), abs(F(u))) <= 18
            for _, _, x, y, t, u in INNER
        ),
        "inner witnesses",
    )
    extra = json.loads((HERE / "sites-receipt.json").read_text())["extra"]["untreated"]
    old = reference["hits"]["untreated"]
    for w, _, x, y, *_ in EDGE:
        if x % 24 or y % 24:
            check(
                any(
                    row["site_m"] == [str(x), str(y)] and w not in row["exposed"]
                    for row in extra
                ),
                "missing comparison at additional site",
            )
        else:
            site = (y // 24 + 12) * 25 + x // 24 + 12
            check(site not in old.get(str(w), []), "pre-existing exposure")
    # Worlds 128 and 384 differ in the four modes of sign group eight.
    # This triangle bound holds for all times and positions simultaneously.
    check(128 ^ 384 == 1 << 8, "word difference")
    separation = total(
        mul(mul(AMP, enc(2)), (0, max(map(abs, circular(mul(ky, enc(72)))[1]))))
        for _, ky, _, _ in modes[8::10]
    )[1]
    check(separation < enc("1.10")[0], "measurements may be different")
    clocks = {k: traces(modes, cmds[k]) for k in ("A", "B")}
    brackets = [robust_crossing(modes, clocks[s[1]], s) for s in EDGE]
    return dict(
        difference_upper_m=fixed_text(separation, S, 10),
        brackets=brackets,
        range_change_upper_m=fixed_text(change, S, 10),
    )


def eliminate(modes, cmds, count, radius, precision=18, *, noisy=True):
    """Cover every support of this size. A zero edit is admissible in each box."""
    check(count * radius <= 2 * CAP, "sum budget")
    constraints = [contrast(modes, cmds, *s[:6]) for s in [*EDGE, *INNER]]
    baseline = [sum(a[0] for a, _ in c) for c in constraints]

    @cache
    def reductions(index, lo, hi):
        w = modes[index][2]
        left, right = mul(w, enc(lo)), mul(w, enc(hi))
        return [
            harmonic_floor(c[index][0], c[index][1], left, right) - c[index][0][0]
            for c in constraints
        ]

    def domain(j):
        return (
            max(-radius, *(-CAP - cmds[k][j] for k in ("A", "B"))),
            min(radius, *(CAP - cmds[k][j] for k in ("A", "B"))),
        )

    total_supports = 0
    discarded = [0, 0, 0]
    deepest = 0
    for support in itertools.combinations(range(48), count):
        total_supports += 1
        queue = [(list(map(domain, support)), 0)]
        while queue:
            box, depth = queue.pop()
            deepest = max(deepest, depth)
            cuts = [reductions(j, *span) for j, span in zip(support, box, strict=True)]
            excluded = [
                v + sum(group[i] for group in cuts) >= 8 * S for i, v in enumerate(baseline)
            ]
            if excluded[0] or excluded[1]:
                discarded[0] += 1
            elif any(excluded[len(EDGE) :]):
                discarded[1] += 1
            elif noisy and excluded[3] and (excluded[2] or excluded[4]):
                # B is forbidden in 384. A is forbidden in at least one
                # of 128,384. Unchanged is forbidden in 128.
                discarded[2] += 1
            else:
                check(depth < precision, f"unresolved support {support}, box {box}")
                i = max(range(count), key=lambda j: box[j][1] - box[j][0])
                lo, hi = box[i]
                mid = (lo + hi) / 2
                for interval in ((lo, mid), (mid, hi)):
                    child = box.copy()
                    child[i] = interval
                    queue.append((child, depth + 1))
    return dict(
        supports=total_supports,
        deepest=deepest,
        leaves=sum(discarded),
        outer=discarded[0],
        inner=discarded[1],
        indistinguishable=discarded[2],
    )


def verify(progress=None):
    modes = list(waves(json.loads((HERE / "modes.json").read_text())["modes"]))
    cmds = programs(json.loads((HERE / "decision.json").read_text())["commands"])
    ref = json.loads((HERE / "continuous-receipt.json").read_text())
    data = necessary(modes, cmds, ref)
    if progress:
        progress(data)
    one = eliminate(modes, cmds, 1, F("0.412320"))
    if progress:
        progress(one)
    two = eliminate(modes, cmds, 2, F("0.161375"))
    perfect = eliminate(modes, cmds, 2, F("0.132561"), noisy=False)
    check(perfect["indistinguishable"] == 0, "assumed a sensor limit with perfect information")
    return dict(
        status="passed",
        conditions=data,
        max_ms_excluded=["412.320", "161.375"],
        one=one,
        two=two,
        perfect_ms_excluded="132.561",
        perfect_pair=perfect,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
