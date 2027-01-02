"""Rebuild both post-failure branches and their matched comparisons.

Pass --fields to verify each of the 628 values per new field.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

if __package__:
    from . import obligations, transfer
else:
    import obligations
    import transfer

require = transfer.require
GRIDS = ((96, "coarse"), (144, "fine"))
PREVIOUS = ("guarded", "ambiguity", "forced")


def input_tables():
    branches = []
    columns = transfer.read("five-gauges.json")["layouts"]["revised"]["levels_um"]
    update = transfer.read("relocation.json")
    require(update["sites_mm"]["demonstration"][0] == [-289500, 441000], "Wrong relocation")
    columns[0] = update["first_levels_um"]["demonstration"]
    options = obligations.permitted()[1]
    options[114] = options[114] - {"A1"}
    for trigger, action in ((114, "untreated"), (312, "A2")):
        overlap = set(range(1024))
        for sensor in columns:
            low, high = sensor[trigger]
            overlap.intersection_update(
                i
                for i, (a, b) in enumerate(sensor)
                if b >= low - 1100000 and a <= high + 1100000
            )
        allowed = frozenset.intersection(*(options[i] for i in overlap))
        use = sorted(allowed, key=obligations.NAMES.index)
        require(action in allowed and not {114, 312} <= overlap, "Bad branch")
        branches.append(
            dict(trigger=trigger, command=action, options=use, worlds=sorted(overlap))
        )
    require([len(b["worlds"]) for b in branches] == [17, 11], "Membership changed")
    return branches


def verify(fields=None):
    result = transfer.read("after-move.json")
    require(result["source"] == transfer.sources(), "Changed physical implementation")
    require(
        result["implementation"] == transfer.digest(transfer.SOURCE / "after_move.py")
        and result["table"] == transfer.digest(transfer.SOURCE / "placement.py"),
        "Changed plan",
    )
    require(
        result["inputs"]
        == {
            k: transfer.digest(transfer.HERE / (k + ".json"))
            for k in (*PREVIOUS, "relocation", "five-gauges", "control-check")
        },
        "Different study inputs",
    )
    entries = input_tables()
    require(entries == result["branches"], "Unexpected trigger group")
    union = set().union(*(r["worlds"] for r in entries))
    jobs = [
        [w, command]
        for w in sorted(union)
        for command in ([transfer.HOLD, "A2"] if w in entries[1]["worlds"] else [transfer.HOLD])
    ]
    require(
        len(jobs) == 35 and result["jobs"] == [[n, *job] for n, _ in GRIDS for job in jobs],
        "Wrong selection",
    )
    previous = [transfer.read(k + ".json") for k in PREVIOUS]
    seen = []
    summaries = {}
    for n, tag in GRIDS:
        actual = result[tag]
        transfer.audit_rows(actual, jobs)
        if fields:
            require(
                transfer.replay(fields, result["source"], n, jobs) == actual, "Unmatched fields"
            )
        lookup = {(r["word"], r["command"]): r for r in actual}
        for w, k in jobs:
            overlaps = [
                r for h in previous for r in h[tag] if r["word"] == w and r["command"] == k
            ]
            if overlaps:
                seen.append([n, w, k])
                require(all(r == lookup[w, k] for r in overlaps), "Previous replay changed")
        groups = []
        for branch in entries:
            key = branch["command"]
            rows = [lookup[w, key] for w in branch["worlds"]]
            groups.append(
                dict(
                    trigger=branch["trigger"],
                    command=key,
                    count=len(rows),
                    failed=[r["word"] for r in rows if r["inner"] >= 8 or r["added"]],
                    added=sum(len(r["added"]) for r in rows),
                    existing=sum(len(r["high"]) - len(r["added"]) for r in rows),
                    previous=sum([n, r["word"], key] in seen for r in rows),
                    inner=max(r["inner"] for r in rows),
                    outer=max(r["wide_max"] for r in rows),
                )
            )
        summaries[tag] = groups
    require(result["prior"] == seen and len(seen) == 13, "Wrong overlap")
    return dict(
        sha256=transfer.digest(transfer.HERE / "after-move.json"),
        fields=2 * len(jobs),
        overlap=len(seen),
        distinct=len(union),
        **summaries,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fields", type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.fields), sort_keys=True, separators=(",", ":")))
