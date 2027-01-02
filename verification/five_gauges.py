"""Check the five-gauge construction against the two published 628-site surveys.

No layout search is repeated here. All sensor coordinates are integer millimetres.
The maxima and minima below refer to scalar pilot intervals, not predictions.
"""

from __future__ import annotations

import hashlib
import itertools
import json
from fractions import Fraction

import numpy as np
from array_limit import quantized
from certify import check
from co_design import baseline
from menus import HERE, UNIT

LIMIT = 8 * UNIT
WIDTH = 1_100_000
ACTIONS = ("A1", "B1", "A2", "B2", "untreated")
FILES = (
    "placement-witness",
    "modes",
    "single-pair",
    "co-design",
    "guarded",
    "sites-receipt",
    "continuous-receipt",
    "menus",
)


def read(stem):
    return json.loads((HERE / (stem + ".json")).read_text())


def digest(stem):
    return hashlib.sha256((HERE / (stem + ".json")).read_bytes()).hexdigest()


def failures():
    records = read("guarded")
    changed = {(5, "B1"), (384, "A1"), (4, "B2"), (846, "B2")}
    result = set()
    for grid in ("coarse", "fine"):
        veto = {
            (item["word"], item["command"])
            for item in records[grid]
            if item["inner"] >= 8 or item["added"]
        }
        check({row for row in veto if row[1] != "untreated"} == changed, "Changed exclusions")
        result.update(veto)
    return result


def scores(exclude):
    """Build five loss columns, with 8 m as an explicit veto on new outer hits."""
    one, two = read("single-pair"), read("co-design")
    spans = {
        "untreated": read("menus")["loss"]["untreated"],
        **one["inner_um"],
        **two["inner_um"],
    }
    exposed = {"untreated": baseline(), **one["hits"], **two["hits"]}
    veto = failures() if exclude else set()
    losses = []
    for w in range(1024):
        existing = set(exposed["untreated"].get(str(w), []))
        row = []
        for key in ACTIONS:
            lo, hi = spans[key][w]
            check(type(lo) is type(hi) is int and lo <= hi, "Invalid loss interval")
            added = set(exposed[key].get(str(w), [])) - existing
            if added or (w, key) in veto:
                lo, hi = max(lo, LIMIT), max(hi, LIMIT)
            row.append([lo, hi])
        losses.append(row)
    return losses


def options(losses, side):
    actions = [
        frozenset(j for j, bounds in enumerate(row) if bounds[side] < LIMIT) for row in losses
    ]
    check(len(actions) == 1024 and all(actions), "Empty action set")
    return actions


def point(mm):
    check(
        isinstance(mm, list)
        and len(mm) == 2
        and all(type(x) is int and abs(x) <= 576000 for x in mm),
        "Expected two coordinates in integer millimetres",
    )
    return [Fraction(x, 1000) for x in mm]


def levels(locations):
    check(len(locations) == 5, "Expected five sites")
    z = np.array([quantized(point(site)) for site in locations], dtype=np.int64)
    check(z.shape == (5, 1024, 2), "Missing pilot intervals")
    check(np.all((0 <= z[:, :, 1] - z[:, :, 0]) & (z[:, :, 1] - z[:, :, 0] <= 1)), "Rounding")
    return z


def conflicts(actions):
    """Enumerate minimal empty intersections by deleting each member in turn."""
    buckets = {}
    for w, a in enumerate(actions):
        if len(a) < len(ACTIONS):
            buckets.setdefault(a, []).append(w)
    for size in range(2, len(ACTIONS) + 1):
        for group in itertools.combinations(sorted(buckets, key=sorted), size):
            if frozenset.intersection(*group):
                continue
            if any(
                not frozenset.intersection(*(group[:j] + group[j + 1 :])) for j in range(size)
            ):
                continue
            yield np.asarray(list(itertools.product(*(buckets[g] for g in group))), np.int64)


def separation(z, groups, optimistic):
    """Bound the range over each conflict. Favor the controller for impossibility."""
    lower, upper = (1, 0) if optimistic else (0, 1)
    gap = np.zeros(len(groups), dtype=np.int64)
    for site in z:
        delta = site[groups, lower].max(axis=1) - site[groups, upper].min(axis=1)
        np.maximum(gap, delta, out=gap)
    return gap


def audit(layouts, actions, optimistic):
    counts = [0] * 4
    results = {name: dict(minimum_um=None, blocked=[]) for name in layouts}
    for group in conflicts(actions):
        counts[group.shape[1] - 2] += len(group)
        for key, z in layouts.items():
            gap = separation(z, group, optimistic)
            i = int(gap.argmin())
            r = results[key]
            if r["minimum_um"] is None or gap[i] < r["minimum_um"]:
                r.update(minimum_um=int(gap[i]), nearest=sorted(group[i].tolist()))
            r["blocked"].extend(sorted(row) for row in group[gap <= WIDTH].tolist())
    for result in results.values():
        result["blocked"].sort()
    return dict(counts=counts, **results)


def verify():
    plan = read("placement-witness")
    layouts = {k: levels(plan[k + "_mm"]) for k in ("initial", "revised")}
    scores_by_menu = {}
    for label in ("linear", "excluded"):
        loss = scores(label == "excluded")
        tests = {}
        for side, title in [(1, "conservative"), (0, "optimistic")]:
            r = audit(layouts, options(loss, side), not side)
            check(r["revised"]["minimum_um"] > WIDTH, "Revised panel failed")
            check(not r["revised"]["blocked"], "Unresolved revised conflict")
            if label == "linear":
                check(r["initial"]["minimum_um"] > WIDTH, "No initial guarantee")
            else:
                bad = r["initial"]["blocked"]
                check(len(bad) == 7 and all(len(g) == 3 for g in bad), "Expected seven triples")
            tests[title] = r
        check(
            tests["optimistic"]["initial"]["blocked"]
            == tests["conservative"]["initial"]["blocked"],
            "Classification depends on interval rounding",
        )
        scores_by_menu[label] = tests
    return dict(
        sources={stem: digest(stem) for stem in FILES},
        columns=list(ACTIONS),
        error_um=WIDTH // 2,
        layouts={
            key: dict(sites_mm=plan[key + "_mm"], levels_um=z.tolist())
            for key, z in layouts.items()
        },
        surveys=scores_by_menu,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
