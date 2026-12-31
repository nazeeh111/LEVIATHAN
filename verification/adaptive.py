"""Verify a strategy and an adversarial lower bound. Uses only standard Python.

For the upper bound the verifier constructs every residual set at the
right endpoint of every currently plausible interval. A covering superset
is sufficient. For the lower bound it checks an actual possible reply for
every affordable next request. It never optimizes the sensor order.
"""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path

if __package__:
    from .panel import check, exact_decimals, numeric, parse
else:
    from panel import check, exact_decimals, numeric, parse


@exact_decimals
def verify(text, report):
    sensors, actions, rows = parse(text)
    check(report["schema"] == "leviathan.adaptive/1", "Wrong verification format")
    settings = report["options"]
    limit, error = numeric(settings["limit"]), numeric(settings["error"])
    missing, by = settings["missing"], settings["by"]
    check(
        error >= 0
        and type(missing) is int
        and 0 <= missing <= 12
        and type(by) is int
        and 0 <= by <= 1000000,
        "Invalid assumptions",
    )
    ready = {s[0]: j for j, s in enumerate(sensors) if s[2] <= by}
    worlds = set(range(len(rows)))
    intervals = [[(a - error, b + error) for a, b in r[1]] for r in rows]
    prior = 0
    for name, value in settings["known"].items():
        check(name in ready, "Ineligible sensor")
        j = ready.pop(name)
        prior += sensors[j][1]
        if value is None:
            missing -= 1
            check(missing >= 0, "Lost reply not allowed")
        else:
            x = numeric(value, measured=True)
            worlds = {i for i in worlds if intervals[i][j][0] <= x <= intervals[i][j][1]}
    permitted = frozenset(ready.values())
    check(
        prior == report["spent"] and len(worlds) == report["compatible"],
        "Invalid prior reports",
    )
    check(
        report["status"] in ("guaranteed", "outside", "impossible", "unresolved"),
        "Invalid claim",
    )
    if not worlds:
        check(
            report["status"] == "outside"
            and not report["actions"]
            and report["next"] is None
            and report["conservative"] is None
            and report["optimistic"] is None,
            "Do not extrapolate",
        )
        return {"status": "verified", "conclusion": "outside"}

    def examine(record, side):
        blocked = [
            frozenset(i for i in worlds if rows[i][2][a][side] >= limit)
            for a in range(len(actions))
        ]
        initial = frozenset().union(*blocked)
        cost = record["cost"]
        total = sum(sensors[j][1] for j in permitted)
        check(cost is None or type(cost) is int and 0 <= cost <= total, "Invalid bound")

        def success(states):
            return any(states.isdisjoint(b) for b in blocked)

        def run(nodes, upper, budget):
            check(isinstance(nodes, list) and len(nodes) <= 160000, "Invalid proof length")
            work = {}

            def visit(node, states, available, remaining, left):
                if success(states):
                    check(upper and node is None, "A common action contradicts a lower bound")
                    return
                check(type(node) is int and 0 <= node < len(nodes), "Missing proof node")
                signature = (states, available, remaining, left)
                if node in work:
                    check(work[node] == signature, "Conflicting reuse of a proof node")
                    return
                work[node] = signature
                allowed = {j for j in available if sensors[j][1] <= remaining}

                def child(j, value, ref):
                    check(type(j) is int and j in allowed, "Unavailable or repeated request")
                    if value is None:
                        check(left > 0, "Unexpected loss")
                        keep = states
                    else:
                        check(
                            type(value) is int and abs(value) <= 2 * 10**12, "Invalid endpoint"
                        )
                        x = Decimal(value) / 1000000
                        keep = frozenset(
                            i for i in states if intervals[i][j][0] <= x <= intervals[i][j][1]
                        )
                        check(keep, "Impossible adversarial response")
                    visit(
                        ref,
                        keep,
                        available - {j},
                        remaining - sensors[j][1],
                        left - int(value is None),
                    )
                    return keep

                if upper:
                    j, branches = nodes[node]
                    check(type(j) is int and j in allowed, "Unaffordable upper strategy")
                    covered = []
                    lost = 0
                    for value, ref in branches:
                        subset = child(j, value, ref)
                        if value is None:
                            lost += 1
                        else:
                            covered.append(subset)
                    check(lost == int(left > 0), "An outage branch is missing or duplicated")
                    # Every realizable nonempty support has a superset at the
                    # smallest right endpoint among its members, even for ties.
                    for x in {intervals[i][j][1] for i in states}:
                        subset = frozenset(
                            i for i in states if intervals[i][j][0] <= x <= intervals[i][j][1]
                        )
                        check(
                            success(subset) or any(subset <= s for s in covered),
                            "Uncovered response",
                        )
                else:
                    choices = set()
                    for j, value, ref in nodes[node]:
                        check(type(j) is int and j not in choices, "Extra challenge")
                        choices.add(j)
                        child(j, value, ref)
                    check(choices == allowed, "Unchallenged first request")

            visit(0 if nodes else None, initial, permitted, budget, missing)
            check(len(work) == len(nodes), "Unreachable proof nodes")

        if cost is None:
            check(record["upper"] is None, "Unexpected policy")
        else:
            run(record["upper"], True, cost)
        if cost == 0:
            check(record["lower"] == [], "Zero is already minimal")
        else:
            run(record["lower"], False, total if cost is None else cost - 1)
        return cost, [a for a, s in zip(actions, blocked, strict=True) if not s]

    cost, choices = examine(report["conservative"], 1)
    if cost is not None:
        conclusion = "guaranteed"
        check(report["optimistic"] is None, "Unexpected optimistic calculation")
        first = None if cost == 0 else sensors[report["conservative"]["upper"][0][0]][0]
    else:
        easier, _ = examine(report["optimistic"], 0)
        conclusion = "impossible" if easier is None else "unresolved"
        first = None
    check(
        conclusion == report["status"]
        and report["next"] == first
        and report["actions"] == choices,
        "Wrong policy result",
    )
    return dict(
        status="verified",
        conclusion=conclusion,
        additional_cost=cost,
        previous_cost=prior,
        compatible=len(worlds),
        next=first,
    )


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
