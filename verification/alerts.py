"""Recount warning decisions from archived probabilities using only Python and NumPy.

This checker has no dependency on the forecasting package or fitted estimators.
It scores every distinct calibration cutoff. No early stopping is used.
"""

from __future__ import annotations

import argparse
import json
import math
from bisect import bisect_left
from pathlib import Path

import numpy as np


def demand(ok, message):
    if not ok:
        raise ValueError(message)


def all_cutoffs(slots, offsets, p):
    """Maintain the greedy schedule as each tie group becomes affordable.

    A new candidate can replace the next accepted warning, possibly moving a
    run of subsequent warnings earlier. Once one previously accepted warning
    is reached unchanged, the suffix is unchanged too.
    """
    costs = {int(t): int(d < 2) for t, d in zip(slots, offsets, strict=True)}
    assert len(costs) == len(slots)
    order = np.argsort(-p, kind="stable")
    active, chosen = [], []
    errors = 0
    best = (0, 0, float(p[order[0]]))
    cut_count = 1
    for i, idx in enumerate(order):
        stamp = int(slots[idx])
        active.insert(bisect_left(active, stamp), stamp)
        k = bisect_left(chosen, stamp)
        if not k or chosen[k - 1] + 12 <= stamp:
            while k == len(chosen) or chosen[k] != stamp:
                if k < len(chosen) and chosen[k] < stamp + 12:
                    errors -= costs[chosen.pop(k)]
                chosen.insert(k, stamp)
                errors += costs[stamp]
                k += 1
                j = bisect_left(active, stamp + 12)
                if j >= len(active):
                    break
                stamp = active[j]
        if i + 1 < len(order):
            cutoff = p[order[i + 1]]
            if cutoff == p[idx]:
                continue
        else:
            cutoff = np.nextafter(p[idx], -np.inf)
        cut_count += 1
        if 336 * errors <= len(slots):
            best = max(best, (len(chosen) - errors, -errors, float(cutoff)))
    return best[0], -best[1], best[2], cut_count


def schedule(slots, delta, score, q):
    rows = []
    last = -float("inf")
    for t, lead, p in zip(slots, delta, score, strict=True):
        if p > q and t - last >= 12:
            rows.append(int(lead))
            last = t
    hit = [rows.count(k) for k in range(2, 7)]
    return dict(
        hits=sum(hit),
        alerts=len(rows),
        false=len(rows) - sum(hit),
        unscored=rows.count(-1),
        too_late=rows.count(1),
        offsets=hit,
    )


def check_onsets(folder):
    report = json.loads((folder / "onsets.json").read_text())
    checks = {}
    with np.load(folder / "onsets.npz", allow_pickle=False) as data:
        clocks = data["index"]
        deltas = data["offset"]
        fold = data["group"]
        complete = data["complete"]
        demand(np.all(np.diff(clocks) > 0), "Duplicate or unordered observations")
        cal = fold == 2
        for method, rule in report["rules"].items():
            p = data[method]
            h, f, q, steps = all_cutoffs(clocks[cal], deltas[cal], p[cal])
            demand((h, f, q) == (rule["hits"], rule["false"], rule["threshold"]), method)
            checks[method] = dict(cutoffs=steps, hits=h, false=f, threshold=q)
            for i, name in enumerate(("early", "later", "transfer", "ireland"), 3):
                use = fold == i
                board = report["results"][name]
                record = board["methods"][method]
                tally = schedule(clocks[use], deltas[use], p[use], q)
                demand(all(v == record[k] for k, v in tally.items()), f"{name} {method}")
                demand(record["threshold"] == q, "Threshold was changed")
                demand(use.sum() == board["opportunities"], "Population changed")
                ix = use & complete
                demand(ix.sum() == board["complete"], "Missing follow-up")
                loss = -np.log(np.where(deltas[ix] >= 2, p[ix], 1 - p[ix])).mean()
                demand(math.isclose(loss, record["loss"], rel_tol=1e-12), "Loss mismatch")
    return checks


def first_slots(folder):
    report = json.loads((folder / "absolute/report.json").read_text())
    q = report["tests"]["transfer"]["methods"]["boosted"]["alerts"]["7"]["threshold"]
    counts = [0, 0, 0]
    with np.load(folder / "absolute/predictions.npz", allow_pickle=False) as data:
        use = (data["fold"] == 4) & (data["future"][:, 1] >= 4)
        rows = sorted(
            zip(data["station"][use], data["slot"][use], data["boosted"][use], strict=True)
        )
        prev = first = None
        starts = exact = 0
        for site, issue, p in rows:
            if prev is None or prev[0] != site or issue - prev[1] > 12:
                starts += 1
                first = issue + report["offset"]
                exact += int(p > q)
            if p > q:
                counts[0 if issue < first else 1 if issue == first else 2] += 1
            prev = site, issue
    demand(
        sum(counts) == report["tests"]["transfer"]["methods"]["boosted"]["alerts"]["7"]["hits"],
        "Missing hits",
    )
    return dict(
        clusters=starts, exact=exact, before=counts[0], concurrent=counts[1], later=counts[2]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("field", type=Path, help="Local run's field subdirectory")
    parser.add_argument("--onsets", type=Path, help="Alternative onset folder")
    args = parser.parse_args()
    print(
        json.dumps(
            dict(
                first=first_slots(args.field),
                calibration=check_onsets(args.onsets or args.field),
            ),
            indent=2,
        )
    )
