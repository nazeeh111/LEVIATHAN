"""Freeze a successful panel, then challenge it on separate measured reports."""

from __future__ import annotations

from .planner import decide, decimal, number


def challenge(table, record, test):
    if table.sensors != test.sensors or table.actions != test.actions:
        raise ValueError("Test headers, costs and clocks must match the design")
    if {w.name.lower() for w in table.rows} & {w.name.lower() for w in test.rows}:
        raise ValueError("Use disjoint names for test worlds")
    if record["status"] != "guaranteed":
        raise ValueError("A test needs a feasible design")
    opt = record["options"]
    selected = record["conservative"]["frontier"][0]["sensors"]
    use = [(j, s.name) for j, s in enumerate(table.sensors) if s.name in selected]
    threshold = number(opt["limit"])
    totals = dict(passed=0, failed=0, unresolved=0, outside=0, refused=0)
    frequency = dict.fromkeys(table.actions, 0)
    worst = None
    escaped = 0
    for trial in test.rows:
        if any(a != b for a, b in trial.readings):
            raise ValueError("Test readings must be measured values, not intervals")
        report = {name: decimal(trial.readings[j][0]) for j, name in use}
        outcome = decide(table, report, opt["limit"], opt["error"], opt["by"])
        if not outcome["actions"]:
            totals["outside" if outcome["status"] == "outside" else "refused"] += 1
            continue
        action = outcome["actions"][0]
        frequency[action] += 1
        lo, hi = trial.losses[table.actions.index(action)]
        key = "failed" if lo >= threshold else "passed" if hi < threshold else "unresolved"
        totals[key] += 1
        escaped += int(lo > number(outcome["scores"][0]["upper"]))
        if worst is None or hi > number(worst["upper"]):
            worst = dict(
                world=trial.name,
                action=action,
                lower=decimal(lo),
                upper=decimal(hi),
                predicted_upper=outcome["scores"][0]["upper"],
                readings=report,
                status=key,
            )
    return dict(
        rows=len(test.rows),
        sensors=selected,
        totals=totals,
        actions=frequency,
        worst=worst,
        escaped=escaped,
    )
