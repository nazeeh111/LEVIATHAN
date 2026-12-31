"""Check a proposed action for all possible reports from one or more trigger worlds."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

if __package__:
    from .panel import check, exact_decimals, numeric, parse
else:
    from panel import check, exact_decimals, numeric, parse


@exact_decimals
def verify(text, record):
    sensors, actions, rows = parse(text)
    check(record["schema"] == "leviathan.neighborhood/1", "Wrong report type")
    opt = record["options"]
    by = opt["by"]
    missing = opt["missing"]
    error, limit = numeric(opt["error"]), numeric(opt["limit"])
    check(
        type(by) is int
        and 0 <= by <= 1000000
        and type(missing) is int
        and 0 <= missing <= 12
        and error >= 0,
        "Invalid deadline or error allowance",
    )
    triggers = opt["cases"]
    table = {r[0]: r for r in rows}
    check(
        isinstance(triggers, list)
        and triggers
        and all(t in table for t in triggers)
        and len(set(triggers)) == len(triggers),
        "Unknown or duplicate trigger",
    )
    active = [j for j, s in enumerate(sensors) if s[2] <= by]
    check(len(triggers) * len(rows) * max(1, len(active)) <= 20000000, "Too many comparisons")
    neighbors = {}
    members = set()
    for start in triggers:
        desired = table[start][1]
        neighbors[start] = []
        for name, readings, _ in rows:
            # Construct the lower endpoint of every intersection. If it
            # exceeds either upper bound this channel must have been lost.
            lost = 0
            for j in active:
                a, b = desired[j]
                c, d = readings[j]
                x = max(a - error, c - error)
                if x > b + error or x > d + error:
                    lost += 1
            if lost <= missing:
                neighbors[start].append(name)
                members.add(name)
    check(record["neighborhoods"] == neighbors, "Incorrect compatible worlds")
    states = [w for w in table if w in members]
    check(record["worlds"] == states, "Incomplete union")
    scores = []
    for j, action in enumerate(actions):
        intervals = [table[w][2][j] for w in states]
        low = max(q[0] for q in intervals)
        high = max(q[1] for q in intervals)
        worst = next(
            w for w, interval in zip(states, intervals, strict=True) if interval[1] == high
        )
        scores.append(dict(action=action, upper=high, lower=low, worst=worst))
    scores.sort(key=lambda v: v["upper"])
    proposed = [
        {**s, "lower": numeric(s["lower"]), "upper": numeric(s["upper"])}
        for s in record["scores"]
    ]
    check(scores == proposed, "Bad bounds or witness")
    allowed = [item["action"] for item in scores if item["upper"] < limit]
    status = (
        "guaranteed"
        if allowed
        else (
            "unresolved" if min(item["lower"] for item in scores) < limit else "no_fixed_action"
        )
    )
    check(record["actions"] == allowed and record["status"] == status, "Wrong action set")
    return dict(status="verified", worlds=len(members), actions=allowed)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("report", type=Path)
    a = p.parse_args()
    print(
        json.dumps(
            verify(
                a.csv.read_text(encoding="utf-8-sig"),
                json.loads(a.report.read_text(encoding="utf8")),
            )
        )
    )
