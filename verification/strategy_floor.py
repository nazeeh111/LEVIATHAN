"""Lower witnesses using the more favorable losses and a narrower reply set."""

from __future__ import annotations

import hashlib
import json
from decimal import Decimal

if __package__:
    from . import ambiguity, panel, transfer
else:
    import ambiguity
    import panel
    import transfer


@panel.exact_decimals
def verify_case(text, certificate):
    sensors, actions, rows = panel.parse(text)
    check = panel.check
    check(certificate["table"] == hashlib.sha256(text.encode()).hexdigest(), "Wrong table")
    check(
        len(sensors) == 6
        and len(rows) == 1024
        and all((v[1], v[2]) == (1, 0) for v in sensors),
        "Unexpected inventory",
    )
    error = Decimal("0.55")
    width = Decimal("0.000001")
    check(
        all(b - a <= width for w, s, losses in rows for a, b in s), "Check rounding allowance"
    )
    best = [{j for j, (lo, hi) in enumerate(losses) if lo < 8} for _, _, losses in rows]
    check(all(best), "A world already blocks every command")
    check(set(certificate["fixed"]) == {s[0] for s in sensors}, "Incomplete panel exclusions")
    for column, sensor in enumerate(sensors):
        i, j = certificate["fixed"][sensor[0]]
        check(
            type(i) is int
            and type(j) is int
            and 0 <= i < j < len(rows)
            and not best[i] & best[j],
            "Not an action conflict",
        )
        for k, ((a, b), (c, d)) in enumerate(zip(rows[i][1], rows[j][1], strict=True)):
            check(
                k == column or max(b, d) - min(a, c) <= 2 * error,
                "A retained sensor could distinguish this pair",
            )
    lower = certificate["lower"]
    seen = {}

    # Each true pilot level lies inside its rounding interval [a,b].
    # Replies in [a-e+w,b+e-w] are possible for every true level there
    # when w is at least b-a. Even these replies can defeat four queries.
    def visit(node, possible, available, budget):
        check(type(node) is int and 0 <= node < len(lower), "Invalid adversary child")
        key = (possible, available, budget)
        if node in seen:
            check(seen[node] == key, "Wrong adversary reuse")
            return
        seen[node] = key
        check(
            possible and not set.intersection(*(best[i] for i in possible)),
            "A favorable common action remains",
        )
        responses = lower[node]
        columns = set()
        for j, value, child in responses:
            check(
                type(j) is int
                and j in available
                and j not in columns
                and type(value) is int
                and abs(value) <= 2 * 10**12,
                "Invalid lower move",
            )
            columns.add(j)
            x = Decimal(value) / 1000000
            keep = frozenset(
                i
                for i in possible
                if rows[i][1][j][0] - error + width <= x <= rows[i][1][j][1] + error - width
            )
            visit(child, keep, available - {j}, budget - 1)
        check(columns == (available if budget else set()), "Incomplete adversary")

    initial = frozenset(i for i, options in enumerate(best) if len(options) < len(actions))
    visit(0, initial, frozenset(range(len(sensors))), 4)
    check(len(seen) == len(lower), "Orphan adversary nodes")
    return dict(
        adversary_nodes=len(seen), fixed_exclusions=len(sensors), optimistic_lower_cost=5
    )


def verify():
    base = transfer.read("guarded.json")
    witness = transfer.read("lower-strategies.json")
    result = {}
    for key in ("single", "dual", "veto2"):
        number = "1" if key == "single" else "2"
        data = ambiguity.table(base, number, "both" if key == "veto2" else "none")
        result[key] = verify_case(data, witness[key])
    return dict(
        results=result, witness=transfer.digest(transfer.HERE / "lower-strategies.json")
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
