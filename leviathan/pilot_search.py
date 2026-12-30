"""Search for the most tolerant scalar probe for a decision, without phase inversion."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .catalogue import basis, ordered_runs
from .census import OBSERVED, OFFSETS, REPRESENTATIVES, identity, load
from .evidence import CHECKS
from .launch import programs
from .planner import UNIT, groups, kernels, parse
from .records import digest, read, serialize
from .scenarios import example
from .twins import grouped, sign_table


def conflicts(name):
    table = parse(example(name))
    patterns = groups(table, 8 * UNIT, 1)
    return [ids for ids, _ in kernels(table, patterns)]


def scan(values, bad, error):
    """Separate every minimal conflict, allowing any pilot value in the interval hull."""
    low = values.min(axis=0)
    high = values.max(axis=0)
    coordinates = [(int(y), int(t)) for t in OBSERVED for y in OFFSETS]
    spread = np.array([low[list(w)].max(axis=0) - high[list(w)].min(axis=0) for w in bad]) / 2
    point = spread.min(axis=0)
    best = int(point.argmax())
    complete = (1 << len(bad)) - 1
    # Ten micrometres of clearance in this numerical proposal search.
    useful = spread > error + 0.00001
    bits = [sum(1 << int(i) for i in np.flatnonzero(a)) for a in useful.T]
    prior = 0
    first_all, first_pair = None, None
    pairs = 0
    first_one = np.flatnonzero(useful.all(axis=0))
    for i, m in enumerate(bits):
        prior |= m
        if prior == complete and first_all is None:
            first_all = coordinates[i][1]
        for j in range(i):
            if (m | bits[j]) == complete and coordinates[i][0] != coordinates[j][0]:
                pairs += 1
                if first_pair is None:
                    first_pair = dict(
                        probes=[coordinates[j], coordinates[i]],
                        margin=np.maximum(spread[:, j], spread[:, i]).min(),
                    )
    pair_radius = -np.inf
    strongest = None
    resilient = -np.inf
    backup = None
    offsets = np.asarray([c[0] for c in coordinates])
    for i in range(1, len(coordinates)):
        choices = offsets[:i] != offsets[i]
        if not choices.any():
            continue
        margins = np.maximum(spread[:, :i], spread[:, i, None]).min(axis=0)
        margins[~choices] = -np.inf
        j = int(margins.argmax())
        if margins[j] > pair_radius:
            pair_radius = margins[j]
            strongest = [coordinates[j], coordinates[i]]
        # If either distinct station can disappear, both must work on their own.
        margins = np.where(choices, np.minimum(point[:i], point[i]), -np.inf)
        j = int(margins.argmax())
        if margins[j] > resilient:
            resilient = margins[j]
            backup = [coordinates[j], coordinates[i]]
    return dict(
        best_pair=dict(probes=strongest, radius=pair_radius),
        best_pair_one_loss=dict(probes=backup, radius=resilient),
        count=len(coordinates),
        singles=len(first_one),
        pairs=pairs,
        first_single=coordinates[first_one[0]] if len(first_one) else None,
        first_pair=first_pair,
        best=coordinates[best],
        best_radius=point[best],
        limiting=bad[int(spread[:, best].argmin())],
        full_radius=spread.max(axis=1).min(),
        earliest_full=first_all,
        by_time=point.reshape(len(OBSERVED), len(OFFSETS)).max(axis=1),
    )


def plane(sea, signs, bad, error):
    x, y = np.meshgrid(np.arange(-576, 576, 3), np.arange(0, 579, 3))
    even, odd = sea.components(x.ravel(), y.ravel(), -75)
    columns = grouped(odd, sea)
    # The common even part cancels from every range at a given position.
    score = np.full(len(columns), np.inf)
    for ids in bad:
        levels = columns @ signs[list(ids)].T
        np.minimum(score, np.ptp(levels, axis=1) / 2, out=score)
    signed = None
    if error == 0.39:
        # Pattern 1 admits only A, pattern 2 only B. Check this ordering.
        loss = read(CHECKS / "menus.json")["loss"]
        a, b = (sorted(set(z[j] for z in bad)) for j in (0, 1))
        if not (
            all(loss["B"][k][1] >= 8 * UNIT for k in a)
            and all(loss["A"][k][1] >= 8 * UNIT for k in b)
        ):
            raise ValueError("Unexpected conflict order")
        lo = even + (columns @ signs[a].T).min(axis=1)
        hi = even + (columns @ signs[b].T).max(axis=1)
        signed = dict(
            any_cut_55=int(np.sum(score > 0.55001)),
            positive_A_55=int(np.sum(np.minimum(lo, -hi) > 0.55001)),
        )
    best = int(np.argmax(score))
    return dict(
        signed=signed,
        count=len(score),
        acceptable=int(np.sum(score > error + 0.00001)),
        best=[int(x.ravel()[best]), int(y.ravel()[best])],
        radius=score[best],
    )


def report(cache):
    sea, _ = programs()
    signs = sign_table(10)
    data = [basis(sea, signs)]
    sources = {}
    for n, h in ((64, 0.25), (96, 0.125)):
        simulation = load(cache, range(REPRESENTATIVES), n, h)
        data.append(ordered_runs(simulation)["history"])
        sources[str(n)] = identity(n, h)
    levels = np.stack(data).transpose(0, 1, 3, 2).reshape(3, 1024, -1)
    studies = {}
    for name, epsilon in [("tank", 0.39), ("tank250", 0.05)]:
        bad = conflicts(name)
        studies[name] = dict(
            conflicts=len(bad),
            error=epsilon,
            linear=scan(levels[:1], bad, epsilon),
            hull=scan(levels, bad, epsilon),
            initial=plane(sea, signs, bad, epsilon),
        )
    localized = []
    for row in read(CHECKS / "secondary.json")["proposals"]:
        y, t = row["point"]
        index = int(np.flatnonzero(OBSERVED == t).item()) * len(OFFSETS) + int(
            np.flatnonzero(OFFSETS == y).item()
        )
        interval = np.array(row["levels"], dtype=np.int64)
        reading = levels[:, :, index] * UNIT
        if not np.all((interval[:, 0] <= reading[0]) & (reading[0] <= interval[:, 1])):
            raise ArithmeticError("Proposal and integer readings disagree")
        mixed = interval.copy()
        mixed[:, 0] = np.minimum(interval[:, 0], np.floor(reading.min(axis=0)) - 1)
        mixed[:, 1] = np.maximum(interval[:, 1], np.ceil(reading.max(axis=0)) + 1)
        localized.append((row["point"], interval, mixed))
    for key in ("tank", "tank250"):
        bad = conflicts(key)

        def bound(arrays, conflicts=bad):
            return int(
                min(
                    max(a[list(ids), 0].max() - a[list(ids), 1].min() for a in arrays)
                    for ids in conflicts
                )
            )

        studies[key]["recheck"] = [
            dict(point=pt, twice_linear_um=bound([lows]), twice_hull_um=bound([hull]))
            for pt, lows, hull in localized
        ]
        studies[key]["first_pair_check"] = dict(
            twice_linear_um=bound([q[1] for q in localized[-2:]]),
            twice_hull_um=bound([q[2] for q in localized[-2:]]),
        )
    # A coherent pair of entire histories, with no pointwise choice of laws.
    difference = abs(levels[2, 0] - levels[2, 1]) / 2
    index = int(difference.argmax())
    menu = read(CHECKS / "menus.json")
    blocked = [menu["loss"][key][word][0] for word, key in [(0, "B"), (1, "A")]]
    if min(blocked) < 8 * UNIT or difference[index] >= 0.39:
        raise ValueError("Pilot incompatibility no longer reproduced")
    return dict(
        studies=studies,
        sources=sources,
        fine_pair=dict(
            worlds=[0, 1],
            radius=difference[index],
            blocked_lower_um=blocked,
            probe=[OFFSETS[index % len(OFFSETS)], OBSERVED[index // len(OFFSETS)]],
        ),
        source={
            k: digest(Path(__file__).with_name(k + ".py"))
            for k in ("pilot_search", "planner", "scenarios", "launch", "catalogue", "twins")
        },
        menu=digest(CHECKS / "menus.json"),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--orbits", type=Path, default=Path("runs/local/orbits"))
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        p.error("Choose a new output file")
    with threadpool_limits(1):
        payload = report(args.orbits)
    with args.out.open("x", encoding="utf8") as f:
        f.write(serialize(payload) + "\n")
