"""Check every indispensable cell by deleting permissions one at a time.

Run with TABLE.csv RESULT.json. Decimal arithmetic and standard library only.
The search branches on actions that still need to be ruled out. It does not
enumerate maximal groups of compatible reports.
"""

from __future__ import annotations

import argparse
import json
from bisect import bisect_left, bisect_right
from pathlib import Path

if __package__:
    from . import panel
else:
    import panel

check = panel.check
MAX_STEPS = 2_000_000


def neighbors(boxes):
    """Find disjoint boxes by two binary searches per world and coordinate."""

    def prefix(column, side):
        values = []
        masks = [0]
        for value, index in sorted((interval[side], i) for i, interval in enumerate(column)):
            values.append(value)
            masks.append(masks[-1] | (1 << index))
        return values, masks

    full = (1 << len(boxes)) - 1
    overlap = [full] * len(boxes)
    for column in zip(*boxes, strict=True):
        lows, starts = prefix(column, 0)
        highs, stops = prefix(column, 1)
        for i, (lo, hi) in enumerate(column):
            before = stops[bisect_left(highs, lo)]
            after = full ^ starts[bisect_right(lows, hi)]
            overlap[i] &= ~(before | after)
    return overlap


def critical(boxes, allowed, actions):
    adjacent = neighbors(boxes)
    blockers = {a: sum(1 << i for i, ok in enumerate(allowed) if a not in ok) for a in actions}
    remaining = MAX_STEPS

    def defeat(pool, todo):
        # Every retained box intersects each chosen box. Closed intervals
        # intersect globally if they intersect pairwise, axis by axis.
        nonlocal remaining
        remaining -= 1
        check(remaining >= 0, "Blocker search limit exceeded. No conclusion.")
        if not todo:
            return True
        choices = min((pool & blockers[a] for a in sorted(todo)), key=int.bit_count)
        while choices:
            bit = choices & -choices
            i = bit.bit_length() - 1
            pool ^= bit
            choices ^= bit
            # The branch covers all solutions using i, so later branches may omit i.
            if defeat(pool & adjacent[i], todo & allowed[i]):
                return True
        return False

    for i, ok in enumerate(allowed):
        check(not defeat(adjacent[i], ok), "The panel already fails")
    return [
        (i, a)
        for a in actions
        for i, ok in enumerate(allowed)
        if a in ok and defeat(adjacent[i], ok - {a})
    ]


def fields(data, *keys):
    check(type(data) is dict and data.keys() == set(keys), "Unexpected record fields")


@panel.exact_decimals
def verify(text, result):
    check(len(text) <= 2_000_000, "Table too long")
    sensors, actions, rows = panel.parse(text)
    fields(
        result, "schema", "options", "worlds", "sensors", "status", "counts", "cells", "witness"
    )
    check(result["schema"] == "leviathan.indispensable/1", "Wrong schema")
    check(type(result["worlds"]) is int and result["worlds"] == len(rows), "Wrong row count")
    opts = result["options"]
    fields(opts, "by", "error", "limit")
    by = opts["by"]
    error, limit = panel.numeric(opts["error"]), panel.numeric(opts["limit"])
    check(type(by) is int and 0 <= by <= 1_000_000 and error >= 0, "Invalid settings")
    active = [j for j, (_, _, ready) in enumerate(sensors) if ready <= by]
    names = [sensors[j][0] for j in active]
    check(result["sensors"] == names, "Changed on-time panel")
    boxes = [[(r[j][0] - error, r[j][1] + error) for j in active] for _, r, _ in rows]
    allowed = [
        {a for a, (_, high) in zip(actions, losses, strict=True) if high < limit}
        for _, _, losses in rows
    ]
    ids = {w: i for i, (w, _, _) in enumerate(rows)}

    def witness(item, target, extra):
        report = item["report"]
        fields(report, *names)
        point = [panel.numeric(report[k], measured=True) for k in names]
        core = item["core"]
        check(
            type(core) is list
            and len(core) <= len(target)
            and all(type(w) is str and w in ids for w in core),
            "Unknown or oversized core",
        )
        members = [ids[w] for w in core]
        check(members == sorted(set(members)), "Repeated or reordered core")
        for i in members + extra:
            check(
                all(lo <= v <= hi for (lo, hi), v in zip(boxes[i], point, strict=True)),
                "Report does not fit all named worlds",
            )
        # Removing a core member must restore at least one of the blocked actions.
        check(not target.intersection(*(allowed[i] for i in members)), "Incomplete core")
        for omit in members:
            check(
                target.intersection(*(allowed[i] for i in members if i != omit)),
                "Redundant core member",
            )

    cells = result["cells"]
    counts = result["counts"]
    if result["status"] == "insufficient":
        check(cells == [] and counts is None, "Cannot claim cells for a failing panel")
        fields(result["witness"], "report", "core")
        witness(result["witness"], set(actions), [])
    else:
        check(result["status"] == "sufficient" and result["witness"] is None, "Wrong status")
        check(type(cells) is list, "Missing cells")
        fields(counts, *actions)
        expected = critical(boxes, allowed, actions)
        check(len(cells) == len(expected), "Missing or extra permission")
        totals = dict.fromkeys(actions, 0)
        for cell, (i, a) in zip(cells, expected, strict=True):
            fields(cell, "world", "action", "report", "core")
            check((cell["world"], cell["action"]) == (rows[i][0], a), "Wrong critical cell")
            # Sufficiency has already been proved for every report. Once this
            # core eliminates all alternatives, every compatible row permits a.
            witness(cell, set(actions) - {a}, [i])
            totals[a] += 1
        check(all(type(v) is int for v in counts.values()) and counts == totals, "Wrong counts")
    return dict(
        status="verified", conclusion=result["status"], worlds=len(rows), cells=len(cells)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    try:
        checked = verify(
            args.csv.read_text(encoding="utf8"),
            json.loads(args.result.read_text(encoding="utf8")),
        )
    except (ArithmeticError, ValueError) as exc:
        parser.error(f"Verification failed. {exc}")
    print(json.dumps(checked))
