"""Replay the spatial challenge and its separate 628-site A1 comparison.

Use --patch-fields to remeasure waves from every local elevation series.
Use --alternate-fields to check the original survey heights, including
the patch centres for the A1 and unchanged launches.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

if __package__:
    from . import after_check, indispensable, obligations, transfer
else:
    import after_check
    import indispensable
    import obligations
    import transfer

require = transfer.require
HOLD = transfer.HOLD
COMMANDS = (HOLD, "A1", "A2")
CASES = ((96, 8), (144, 8), (192, 8), (192, 16))
VIEWS = {"coarse": 0, "fine": 1, "refined": 2, "step": 3, "dense": 3}


def selection():
    """Find all states that can force A1 by independently deleting permissions."""
    revised = transfer.read("five-gauges.json")["layouts"]["revised"]["levels_um"]
    moved = [transfer.read("relocation.json")["first_levels_um"]["demonstration"], *revised[1:]]
    optimistic, strict = obligations.permitted()
    cases = {}
    critical = {}
    required = {}
    for name, layout in (("revised", revised), ("moved", moved)):
        if name == "moved":
            for policy in (optimistic, strict):
                policy[114] = policy[114] - {"A1"}
        boxes = [
            [(gauge[w][0] - 550000, gauge[w][1] + 550000) for gauge in layout]
            for w in range(1024)
        ]
        cells = indispensable.critical(boxes, strict, obligations.NAMES)
        cases[name] = [w for w, a in cells if a == "A1"]
        required[name] = set(cells)
        critical[name] = dict(
            total=len(cells),
            states=len({w for w, _ in cells}),
            counts={k: sum(a == k for _, a in cells) for k in obligations.NAMES},
        )
    critical["lost"] = len(required["revised"] - required["moved"])
    critical["gained"] = len(required["moved"] - required["revised"])
    critical["retained"] = len(required["revised"] & required["moved"])
    branch = after_check.input_tables()[1]
    require(branch["trigger"] == 312 and branch["options"] == ["A1", "A2"], "Changed branch")
    cases["alternative"] = branch["worlds"]

    # Contract the intervals first. This midpoint works even for the least
    # favourable true levels within each of the two outward enclosures.
    pair = [112, 312]
    report = []
    for gauge in moved:
        low = max(gauge[w][1] for w in pair) - 550000
        high = min(gauge[w][0] for w in pair) + 550000
        require(low <= high, "No guaranteed common report")
        report.append((low + high) // 2)
    worlds = [
        w
        for w, box in enumerate(boxes)
        if all(a <= value <= b for (a, b), value in zip(box, report, strict=True))
    ]
    require(worlds == pair, "Unexpected compatible states")
    pilot = dict(report_um=report, worlds=worlds)
    for key, policy in (("optimistic", optimistic), ("conservative", strict)):
        pilot[key] = sorted(frozenset.intersection(*(policy[w] for w in worlds)))
    return cases, pilot, critical


def local(path):
    require(path.is_file() and not path.is_symlink(), "Missing or linked local file")
    return json.loads(path.read_text())


def check_plan(data, plan, folder):
    require(all(data[k] == v for k, v in plan.items()), "Changed study selection or source")
    if folder is not None:
        require(local(folder / "plan.json") == plan, "Changed local plan")


def alternate(data, cases, folder):
    ids = sorted(set().union(*cases.values()))
    jobs = [[w, k] for w in ids for k in (HOLD, "A1")]
    plan = dict(
        cases=cases,
        source=transfer.sources(),
        prior=transfer.digest(transfer.HERE / "after-move.json"),
        jobs=[[n, *j] for n, _ in after_check.GRIDS for j in jobs],
    )
    check_plan(data, plan, folder)
    previous = [transfer.read(k + ".json") for k in (*after_check.PREVIOUS, "after-move")]
    seen = 0
    report = {}
    for n, tag in after_check.GRIDS:
        rows = data[tag]
        transfer.audit_rows(rows, jobs)
        if folder is not None:
            require(
                transfer.replay(folder, plan["source"], n, jobs) == rows, "Different fields"
            )
        lookup = {(r["word"], r["command"]): r for r in rows}
        matches = set()
        for prior in previous:
            for old in prior[tag]:
                key = old["word"], old["command"]
                if key in lookup:
                    require(lookup[key] == old, "Prior result changed")
                    matches.add(key)
        seen += len(matches)
        report[tag] = {}
        for name, words in cases.items():
            trials = [lookup[w, "A1"] for w in words]
            report[tag][name] = dict(
                count=len(words),
                failed=[r["word"] for r in trials if r["inner"] >= 8 or r["added"]],
                added=sum(len(r["added"]) for r in trials),
                inner=max(r["inner"] for r in trials),
                outer=max(r["wide_max"] for r in trials),
            )
    return dict(
        sha256=transfer.digest(transfer.HERE / "alternate.json"),
        fields=len(plan["jobs"]),
        overlap=seen,
        **report,
    )


def wave(z):
    """Ignore both incomplete edges. An exact zero is on the nonpositive side."""
    cuts = [i for i in range(1, len(z)) if z[i - 1] <= 0 < z[i]]
    intervals = (z[a:b] for a, b in zip(cuts, cuts[1:], strict=False))
    return max((max(row) - min(row) for row in intervals), default=0.0)


def measure(folder, plan, n, hz, key):
    packet = local(folder / f"{n}-{hz}-{key}.json")
    enc = json.dumps(packet["data"], sort_keys=True, separators=(",", ":"), allow_nan=False)
    require(hashlib.sha256(enc.encode()).hexdigest() == packet["sha256"], "Patch fingerprint")
    require(packet["data"]["plan"] == plan, "Wrong patch source")
    row = packet["data"]["field"]
    signals = row.pop("series")
    require(
        len(signals) == 625 and all(len(s) == 36 * hz + 1 for s in signals), "Incomplete patch"
    )
    row["height"] = [wave(s) for s in signals]
    if hz == 16:
        row["thinned"] = [wave(s[::2]) for s in signals]
    return row


def summarize(values, before):
    peak = values.index(max(values))
    added = [j for j, v in enumerate(values) if before[j] < 8 <= v]
    worst = max(added, key=values.__getitem__) if added else None
    return dict(
        center=values[312],
        maximum=values[peak],
        peak=peak,
        added=added,
        worst=[worst, before[worst], values[worst]] if added else None,
    )


def challenge(views):
    """Maximise the least treated height at one common, initially low point."""
    report = {}
    for name, values in views.items():
        report[name] = {k: summarize(values[k], values[HOLD]) for k in COMMANDS}
    persistent = {
        key: sorted(set.intersection(*(set(v[key]["added"]) for v in report.values())))
        for key in ("A1", "A2")
    }
    scores = {
        i: min(v[k][i] for v in views.values() for k in ("A1", "A2"))
        for i in range(625)
        if all(v[HOLD][i] < 8 for v in views.values())
    }
    require(scores, "No shared eligible sites")
    # Row-major enumeration visits the lowest north and then east index first.
    j = max(scores, key=scores.__getitem__)
    return dict(
        views=report,
        persistent=persistent,
        joint=dict(index=j, site=[156 + j % 25, -84 + j // 25], minimum=scores[j]),
    )


def patch(data, alt, folder, alternate_fields):
    earlier = transfer.read("after-move.json")
    worst = max(
        (r for r in earlier["fine"] if r["command"] == "A2"), key=lambda r: r["wide_max"]
    )
    require((worst["word"], worst["peak"]) == (112, 244), "Different nearest miss")
    plan = dict(
        word=112,
        center=[24 * (244 % 25 - 12), 24 * (244 // 25 - 12)],
        source=transfer.sources(),
        code=transfer.digest(transfer.SOURCE / "patch_trial.py"),
        previous=transfer.digest(transfer.HERE / "after-move.json"),
        jobs=[[n, hz, k] for n, hz in CASES for k in COMMANDS],
    )
    check_plan(data, plan, folder)
    records = {}
    for spec, row in zip(plan["jobs"], data["records"], strict=True):
        n, hz, k = spec
        require([row["grid"], row["hz"], row["command"]] == spec, "Wrong patch grid or launch")
        require(
            0 <= row["discrepancy"] <= 1e-10 and math.isfinite(row["drift"]),
            "Invalid patch diagnostics",
        )
        for field in ["height", "thinned"] if hz == 16 else ["height"]:
            heights = row[field]
            require(
                len(heights) == 625 and all(math.isfinite(z) and z >= 0 for z in heights),
                "Invalid patch heights",
            )
        if folder is not None:
            require(row == measure(folder, plan, n, hz, k), "Mismatched patch waves")
        records[n, hz, k] = row

    for n, tag in after_check.GRIDS:
        for key in COMMANDS:
            row = records[n, 8, key]
            prior = earlier if key == "A2" else alt
            old = next(r for r in prior[tag] if r["word"] == 112 and r["command"] == key)
            z = row["height"][312]
            require(abs(row["drift"] - old["drift"]) <= 1e-10, "Different wave evolution")
            require(
                z <= old["wide_max"] + 1e-10 and (z >= 8) == (244 in old["high"]),
                "Mismatched patch centre",
            )
            if old["peak"] == 244:
                require(abs(z - old["wide_max"]) <= 1e-10, "Mismatched survey peak")
            if alternate_fields is not None and key != "A2":
                old_field = local(alternate_fields / f"{n}-112-{key}.json")["value"]
                require(abs(z - old_field["height"][244]) <= 1e-10, "Changed survey centre")
    views = {
        name: {
            k: records[*CASES[i], k]["thinned" if name == "step" else "height"]
            for k in COMMANDS
        }
        for name, i in VIEWS.items()
    }
    return dict(sha256=transfer.digest(transfer.HERE / "patch.json"), **challenge(views))


def verify(patch_fields=None, alternate_fields=None):
    cases, pilot, critical = selection()
    data = transfer.read("alternate.json")
    alt = alternate(data, cases, alternate_fields)
    test = patch(transfer.read("patch.json"), data, patch_fields, alternate_fields)
    rejected = {k for k in ("A1", "A2") if any(v[k]["added"] for v in test["views"].values())}
    for tag in ("coarse", "fine"):
        if set(alt[tag]["alternative"]["failed"]) & set(pilot["worlds"]):
            rejected.add("A1")
    pilot["remaining"] = sorted(set(pilot["optimistic"]) - rejected)
    return dict(patch=test, alternate=alt, pilot=pilot, critical=critical)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--patch-fields", type=Path)
    p.add_argument("--alternate-fields", type=Path)
    args = p.parse_args()
    print(
        json.dumps(
            verify(args.patch_fields, args.alternate_fields),
            sort_keys=True,
            separators=(",", ":"),
        )
    )
