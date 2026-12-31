"""Find one action that works throughout specified sets of possible reports."""

from __future__ import annotations

from .planner import MAX_TIME, count, decimal, number


def cover(table, cases, limit, error="0", by=MAX_TIME, missing=0):
    """Union of direct closed-box neighbors. There is no transitive closure.

    At most 'missing' delivered sensors can be absent. An action must be
    valid for all worlds that can issue a report compatible with any trigger.
    """
    error, limit, by, missing = number(error), number(limit), count(by), count(missing)
    if error < 0 or missing > 12:
        raise ValueError("Use nonnegative extra error and at most 12 missing sensors")
    anchors = list(dict.fromkeys(cases))
    index = {r.name: r for r in table.rows}
    if not anchors or not set(anchors) <= index.keys():
        raise ValueError("Choose at least one existing world name")
    sensors = [i for i, s in enumerate(table.sensors) if s.ready <= by]
    if len(anchors) * len(table.rows) * max(1, len(sensors)) > 20000000:
        raise ValueError("Reduce the number of trigger worlds or readings")
    neighborhoods = {}
    members = set()
    for name in anchors:
        start = index[name]
        nearby = []
        for row in table.rows:
            gaps = 0
            for j in sensors:
                lo, hi = start.readings[j]
                a, b = row.readings[j]
                if max(lo, a) - min(hi, b) > 2 * error:
                    gaps += 1
                    if gaps > missing:
                        break
            if gaps <= missing:
                nearby.append(row.name)
                members.add(row.name)
        neighborhoods[name] = nearby
    possible = [r for r in table.rows if r.name in members]
    scores = []
    for j, action in enumerate(table.actions):
        witness = max(possible, key=lambda r: r.losses[j][1])
        scores.append(
            dict(
                action=action,
                upper=decimal(witness.losses[j][1]),
                worst=witness.name,
                lower=decimal(max(r.losses[j][0] for r in possible)),
            )
        )
    scores.sort(key=lambda x: number(x["upper"]))
    actions = [q["action"] for q in scores if number(q["upper"]) < limit]
    status = (
        "guaranteed"
        if actions
        else (
            "unresolved"
            if any(number(q["lower"]) < limit for q in scores)
            else "no_fixed_action"
        )
    )
    return dict(
        schema="leviathan.neighborhood/1",
        options=dict(
            cases=anchors, limit=decimal(limit), error=decimal(error), by=by, missing=missing
        ),
        neighborhoods=neighborhoods,
        worlds=[w.name for w in possible],
        actions=actions,
        status=status,
        scores=scores,
    )
