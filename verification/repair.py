"""One shared pair adjustment for all 1,024 prepared seas.

This reader consumes the exact modes and two command vectors. It uses
integer interval arithmetic and a finite sign expansion. Selection by
floating search, simulation outcomes and sensor placement are separate.
"""

from __future__ import annotations

import hashlib
import itertools
import json
from fractions import Fraction as F

import numpy as np
from certify import AMP, S, add, check, circular, divide, enc, fixed_text, mul, sub, total
from decision import ERR, HERE, SCALE, SQUARE, WORLDS, N, bit, fields, spatial, traces
from menus import UNIT, outside
from retiming import harmonic_floor, waves

LIMIT = 8 * UNIT
PAIR = 35
CAP = F(260, 1000)
SHIFT = F(67, 1000)
# world, absolute x and y, active command, two samples in a complete wave
WITNESSES = ((5, -72, 72, "B", 200, 237), (296, 288, -240, "A", 198, 236))
NAMES = ("untreated", "A", "B", "A67", "B67")


def programs(raw):
    check(set(raw) == set("ABCD"), "bad command menu")
    out = {"untreated": [F(0)] * N, **{k: list(map(F, v)) for k, v in raw.items()}}
    for key in ("A", "B"):
        trial = out[key].copy()
        trial[PAIR] += SHIFT
        out[key + "67"] = trial
    check(all(len(v) == N and max(map(abs, v)) <= CAP for v in out.values()), "delay cap")
    return out


def patch(modes, commands):
    # Two evaluations at the same position, bounded separately on a spatial
    # and temporal cell. The interpolation argument is in docs/decisions.md.
    correction = total(
        divide(
            mul(AMP, add(mul(enc(4), add(mul(kx, kx), mul(ky, ky))), divide(mul(w, w), 64))), 4
        )
        for kx, ky, w, _ in modes
    )[1]
    ranges, _ = fields(modes, list(commands.values()))
    return {
        k: [
            outside((int(z) - 2 * ERR) * SCALE, (int(z) + 2 * ERR) * SCALE + correction)
            for z in a
        ]
        for k, a in zip(commands, ranges, strict=True)
    }


def height(row):
    """Enclose the sampled maximum for every compatible sign pattern.

    A zero belongs to the nonpositive side. A range over the entire trace
    can exclude the threshold but cannot establish an exceedance.
    """
    ambiguous = np.flatnonzero(abs(row) <= ERR)
    check(len(ambiguous) <= 10, "too many unresolved crossings")
    lower = None
    upper = 0
    positive = row > 0
    for signs in itertools.product((False, True), repeat=len(ambiguous)):
        positive[ambiguous] = signs
        cuts = np.flatnonzero(~positive[:-1] & positive[1:]) + 1
        value = max(
            (int(np.ptp(row[i:j])) for i, j in zip(cuts[:-1], cuts[1:], strict=True)), default=0
        )
        lower = value if lower is None else min(value, lower)
        upper = max(upper, value)
    return max(0, lower - 2 * ERR), upper + 2 * ERR, len(ambiguous)


def surface(clock, space):
    """Generate the sampled elevations for all sign choices at a single site."""
    both = (
        clock[:, :, 0, None] * space[None, :, :, 0]
        + clock[:, :, 1, None] * space[None, :, :, 1]
    )
    signal = np.zeros((1, 289), np.int64)
    for i in range(10):
        part = both[:, i::10, :].sum(axis=1)
        signal = np.concatenate((signal + part[:, 0], signal + part[:, 1]))
    check(signal.shape == (WORLDS, 289) and signal.dtype == np.int64, "signal shape")
    return signal


def wide(modes, commands):
    """Return only proven high sites and the two designated histories' heights."""
    clocks = {k: traces(modes, commands[k]) for k in NAMES}
    hits = {k: {} for k in clocks}
    focus = {str(w): dict(x=x, y=y, command=k, height_um={}) for w, x, y, k, _, _ in WITNESSES}
    ambiguous = 0
    tight = 8 * SQUARE
    for y in range(0, 289, 24):
        for x in range(-288, 289, 24):
            # spatial takes northing relative to the target at y=72.
            geom = spatial(modes, x, y - 72)
            for k, clock in clocks.items():
                signal = surface(clock, geom)
                # Reflection across y=0 complements all ten signs. Each
                # reflected trace has the same samples in the same order.
                for word, xx, yy, _, _, _ in WITNESSES:
                    if xx == x and abs(yy) == y:
                        r = signal[word if yy >= 0 else word ^ 1023]
                        lo, hi, _ = height(r)
                        focus[str(word)]["height_um"][k] = outside(lo * SCALE, hi * SCALE)
                upper = np.ptp(signal, axis=1) + 2 * ERR
                small = upper[upper < 8 * SQUARE]
                if small.size:
                    tight = min(tight, 8 * SQUARE - int(small.max()))
                for i in np.flatnonzero(upper >= 8 * SQUARE):
                    lo, hi, count = height(signal[i])
                    ambiguous += count
                    check(hi < 8 * SQUARE or lo >= 8 * SQUARE, "height straddles threshold")
                    tight = min(tight, max(8 * SQUARE - hi, lo - 8 * SQUARE))
                    if lo >= 8 * SQUARE:
                        for j, north in [(int(i), y)] + ([(int(i) ^ 1023, -y)] if y else []):
                            site = (north // 24 + 12) * 25 + x // 24 + 12
                            hits[k].setdefault(str(j), []).append(site)
    for sites in hits.values():
        for point in sites.values():
            point.sort()
            check(len(point) == len(set(point)), "duplicate site")
    for case in focus.values():
        check(tuple(case["height_um"]) == NAMES, "missing witness measurement")
    return dict(
        hits=hits,
        focus=focus,
        uncertain_signs_enumerated=ambiguous,
        classification_margin_m=fixed_text(tight, SQUARE, 10, False),
    )


def allowed(inner, hits, keys, side):
    result = []
    for word in range(WORLDS):
        old = set(hits["untreated"].get(str(word), []))
        result.append(
            [
                k
                for k in keys
                if inner[k][word][side] < LIMIT and set(hits[k].get(str(word), [])) <= old
            ]
        )
    return result


def single_edit(modes, commands, inner, continuous=False):
    """All directions, delays and signs of the common one-pair change.

    World 296 cannot use the unchanged field or B. At one surveyed site
    two samples of A remain in one complete wave throughout the interval
    of possible small edits. Bound their signed difference directly.
    """
    word, x, y, _, p, q = WITNESSES[1]
    max_rate = max(mul(AMP, w)[1] for _, _, w, _ in modes)
    # A pair can change by no more than twice the cap relative to its stored value.
    delta = mul(enc(4 * CAP), (0, max_rate))[1]
    check(
        inner["B"][word][0] * S > (8 * S + delta) * UNIT
        and inner["untreated"][word][0] > LIMIT,
        "an alternative action might survive",
    )
    command = commands["A"]
    tested = surface(traces(modes, command), spatial(modes, x, y - 72))[word]
    # Index 217 may change sign. Its two neighbors bracket a downward
    # crossing. Neither possible sign creates an intervening upward one.
    maximum = F(68, 1000) if continuous else SHIFT
    slack = mul(enc(maximum), (0, max_rate))[1]
    acceleration = total(mul(AMP, mul(w, w)) for _, _, w, _ in modes)[1]
    bend = divide((0, acceleration), 512)[1] if continuous else 0
    check(179 <= p < 217 < q <= 256, "sample order")
    for i in range(178, 258):
        if i == 217:
            continue
        positive = 179 <= i <= 216 or i == 257
        signed = int(tested[i]) * (1 if positive else -1)
        check((signed - ERR) * SCALE > slack + bend, "uncertain wave membership")
    if continuous:
        # A secant over an eighth of a second bounds the derivative
        # deviation by M h/2. Multiply by h to compare to the rise.
        for i, sign in [(178, 1), (216, -1), (217, -1), (256, 1)]:
            rise = sign * (int(tested[i + 1]) - int(tested[i]))
            check((rise - 2 * ERR) * SCALE > 2 * slack + 4 * bend, "unresolved crossing")
        times = [enc("6.76094"), enc("11.50377")]
        check(
            enc("4.375")[1] < times[0][0] < times[1][1] < enc(14)[0], "times outside the wave"
        )
    else:
        times = [enc(F(i - 144, 8)) for i in (p, q)]
    coef = []
    for j, (kx, ky, w, phase) in enumerate(modes):
        north = enc(y - 72 + 144 * bit(word, j))
        amp = mul(AMP, circular(mul(ky, north))[0])
        origin = add(add(mul(kx, enc(x)), phase), mul(w, enc(command[j])))
        c0, s0 = circular(sub(origin, mul(w, times[0])))
        c1, s1 = circular(sub(origin, mul(w, times[1])))
        coef.append((mul(amp, sub(c0, c1)), mul(amp, sub(s1, s0)), w))
    h = total(a for a, _, _ in coef)[0]

    def floor(index, budget):
        a, b, w = coef[index]
        lo = max(-budget, *(-CAP - commands[k][index] for k in ("A", "B")))
        hi = min(budget, *(CAP - commands[k][index] for k in ("A", "B")))
        return h - a[0] + harmonic_floor(a, b, mul(w, enc(lo)), mul(w, enc(hi)))

    label = "67.14" if continuous else "66.81"
    radius = F(label) / 1000
    lower = min(floor(i, radius) for i in range(N))
    other = min(floor(i, maximum) for i in range(N) if i != PAIR)
    check(
        min(lower, other) > 8 * S and command[PAIR] == -CAP, "could not exclude smaller edits"
    )
    return dict(
        word=word,
        site=[x, y],
        **({"times_s": ["6.76094", "11.50377"]} if continuous else {"signed_samples": [p, q]}),
        pair=PAIR,
        min_whole_ms=int(maximum * 1000),
        real_lower_ms=label,
        floor_at_lower_m=fixed_text(lower, S, 10, False),
        **{f"floor_other_pairs_at_{int(maximum * 1000)}ms_m": fixed_text(other, S, 10, False)},
        max_range_change_m=fixed_text(delta, S, 10),
    )


def verify():
    source = HERE / "modes.json"
    schedule = HERE / "decision.json"
    modes = list(waves(json.loads(source.read_text())["modes"]))
    check(len(modes) == N, "mode count")
    cmds = programs(json.loads(schedule.read_text())["commands"])
    inner = patch(modes, cmds)
    menu = json.loads((HERE / "menus.json").read_text())
    check(
        all(v == inner[k] for k, v in menu["loss"].items())
        and set(menu["loss"]) == {"untreated", "A", "B", "C", "D"},
        "published inner bounds",
    )
    proof = single_edit(modes, cmds, inner)
    survey = wide(modes, cmds)
    hits = survey["hits"]

    def unusable(keys, side):
        return [i for i, a in enumerate(allowed(inner, hits, keys, side)) if not a]

    for side in (0, 1):
        check(unusable(("untreated", "A", "B"), side) == [5, 296], "old menu changed")
        check(not unusable(("untreated", "A67", "B67"), side), "no usable program")
    check(
        all(inner[k][5][0] >= LIMIT for k in ("untreated", "A", "C", "D")),
        "the larger stored menu might help",
    )
    for w, _, _, k, _, _ in WITNESSES:
        f = survey["focus"][str(w)]["height_um"]
        check(
            f["untreated"][1] < LIMIT <= f[k][0] and f[k + "67"][1] < LIMIT, "local threshold"
        )

    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    return dict(
        status="passed",
        modes=sha(source),
        schedules=sha(schedule),
        menu=sha(HERE / "menus.json"),
        inner_um={k: inner[k] for k in ("A67", "B67")},
        blocked=[5, 296],
        adjustment=proof,
        **survey,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
