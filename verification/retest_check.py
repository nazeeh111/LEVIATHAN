"""Rebuild every post-patch compulsory A1 comparison, including earlier trials.

With --fields, also compare the 52 retest rows with their 628-site fields.
Check the earlier fields separately with followup_check.py.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

if __package__:
    from . import after_check, followup_check, indispensable, obligations, transfer
else:
    import after_check
    import followup_check
    import indispensable
    import obligations
    import transfer

require = transfer.require
INSTALLATIONS = (
    ("balanced-five", "balanced", 100, 5000, 540000),
    ("precise-five", "precise", 200, 10000, 530000),
    ("extended-seven", "extended", 50, 5000, 550000),
)


def selection():
    setup = transfer.read("setup-error.json")
    require(
        setup["sources"]
        == {
            key: transfer.digest(transfer.HERE / (key + ".json"))
            for key in ("relocation", "five-gauges", "after-move")
        },
        "Changed installation inputs",
    )
    move = transfer.read("relocation.json")
    old = transfer.read("five-gauges.json")["layouts"]["revised"]["levels_um"]
    nominal = [move["first_levels_um"]["demonstration"], *old[1:]]
    panels = {"patch-five": (nominal, 550000)}
    for name, layout, mm, us, error in INSTALLATIONS:
        record = setup["layouts"][layout]
        sites = list(move["sites_mm"]["demonstration"])
        if name == "extended-seven":
            sites.extend([[-126000, 468000], [468000, 66000]])
        require(
            record["sites_mm"] == sites
            and len(record["levels_um"]) == len(sites)
            and (record["mm"], record["us"], record["error_um"]) == (mm, us, error),
            "Changed panel or error",
        )
        panels[name] = (record["levels_um"], error)

    allowed = obligations.permitted()[1]
    allowed[114] = allowed[114] - {"A1"}
    allowed[112] = allowed[112] - {"A2"}
    cases = {}
    for name, (levels, radius) in panels.items():
        boxes = [
            [(lo - radius, hi + radius) for lo, hi in row] for row in zip(*levels, strict=True)
        ]
        require(len(boxes) == 1024, "Changed pilot table")
        forced = indispensable.critical(boxes, allowed, obligations.NAMES)
        cases[name] = [w for w, k in forced if k == "A1"]
    require([len(states) for states in cases.values()] == [16, 22, 21, 13], "Changed A1 totals")
    return cases


def design(cases, previous):
    merged = set().union(*cases.values())
    fresh = sorted(merged - set().union(*previous.values()))
    require(len(merged) == 23 and len(fresh) == 13, "Different retest population")
    return dict(
        source=transfer.sources(),
        inputs={
            key: transfer.digest(transfer.HERE / (key + ".json"))
            for key in ("setup-error", "patch", "after-move")
        },
        cases=cases,
        jobs=[
            [n, w, k]
            for n, _ in after_check.GRIDS
            for w in fresh
            for k in (transfer.HOLD, "A1")
        ],
    )


def summarize(rows, earlier, cases):
    by_word = {}
    for row in [*rows, *earlier]:
        if row["command"] == "A1":
            require(row["word"] not in by_word, "Duplicate A1 result")
            by_word[row["word"]] = row
    scores = {}
    for name, states in cases.items():
        selected = [by_word[w] for w in states]
        scores[name] = dict(
            count=len(selected),
            failed=[r["word"] for r in selected if r["inner"] >= 8 or r["added"]],
            added=sum(len(r["added"]) for r in selected),
            inner=max(r["inner"] for r in selected),
            outer=max(r["wide_max"] for r in selected),
        )
    return scores


def verify(fields=None):
    prior = transfer.read("alternate.json")
    previous = followup_check.selection()[0]
    audit = followup_check.alternate(prior, previous, None)
    patch = followup_check.patch(transfer.read("patch.json"), prior, None, None)
    require(patch["persistent"]["A2"], "Expected a persistent A2 violation in state 112")
    require(
        all(114 in audit[tag]["revised"]["failed"] for _, tag in after_check.GRIDS),
        "Expected an A1 failure in state 114",
    )
    plan = design(selection(), previous)
    result = transfer.read("retest.json")
    followup_check.check_plan(result, plan, fields)
    older = [transfer.read(k + ".json") for k in (*after_check.PREVIOUS, "after-move")]
    seen = set()
    report = {}
    for n, tag in after_check.GRIDS:
        jobs = [[w, k] for grid, w, k in plan["jobs"] if grid == n]
        rows = result[tag]
        transfer.audit_rows(rows, jobs)
        if fields is not None:
            require(
                transfer.replay(fields, plan["source"], n, jobs) == rows,
                "Different retest fields",
            )
        lookup = {(r["word"], r["command"]): r for r in rows}
        for data in older:
            for old in data[tag]:
                key = old["word"], old["command"]
                if key in lookup:
                    require(old == lookup[key], "Different earlier field")
                    seen.add((n, *key))
        report[tag] = summarize(rows, prior[tag], plan["cases"])
    return dict(
        sha256=transfer.digest(transfer.HERE / "retest.json"),
        alternate=audit["sha256"],
        fields=len(plan["jobs"]),
        overlap=len(seen),
        **report,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fields", type=Path)
    print(json.dumps(verify(p.parse_args().fields), sort_keys=True, separators=(",", ":")))
