"""Follow a verified upper strategy and, optionally, force its worst case."""

from __future__ import annotations

from .planner import decimal, number


def walk(table, proof, answers=(), *, adversary=False):
    """Follow the proof with exact measured replies or its lower-bound adversary.

    A policy for a larger support is valid on a subset. Always check the
    actual support before offering any action. The lower strategy is used
    only on a fresh run, with no user-specified continuation.
    """
    if adversary and answers:
        raise ValueError("Choose either the demonstration or your own replies")
    if proof["status"] != "guaranteed":
        raise ValueError("A verified upper strategy is required")
    opt = proof["options"]
    error = number(opt["error"])
    limit = number(opt["limit"])
    data = proof["conservative"]
    possible = list(range(len(table.rows)))
    issued = set()
    left = opt["missing"]
    log = []

    def support(current, j, x):
        if x is None:
            return current
        return [
            i
            for i in current
            if table.rows[i].readings[j][0] - error <= x <= table.rows[i].readings[j][1] + error
        ]

    def admissible(current):
        return [
            a
            for j, a in enumerate(table.actions)
            if all(table.rows[i].losses[j][1] < limit for i in current)
        ]

    for name, value in opt["known"].items():
        j = next(i for i, s in enumerate(table.sensors) if s.name == name)
        issued.add(j)
        possible = support(possible, j, None if value is None else number(value, measured=True))
        left -= int(value is None)
    # Rows permitting every action were irrelevant to constructing the tree.
    planned = [i for i in possible if len(admissible([i])) != len(table.actions)]
    upper = lower = spent = 0
    while True:
        result = dict(compatible=len(possible), additional_cost=spent, history=log)
        if not possible:
            return dict(**result, status="outside", actions=[], next=None)
        actions = admissible(possible)
        if actions:
            if len(log) < len(answers):
                raise ValueError("The strategy already stopped before this reply")
            if adversary and spent != data["cost"]:
                raise ArithmeticError("The adversary did not attain the proved minimum")
            return dict(**result, status="decided", actions=actions, next=None)
        if upper is None:
            raise ArithmeticError("No continuation for a possible report")
        j, branches = data["upper"][upper]
        sensor = table.sensors[j]
        if j in issued or sensor.ready > opt["by"] or sensor.cost + spent > data["cost"]:
            raise ArithmeticError("Policy exceeds the request budget")
        if adversary:
            if spent + sensor.cost == data["cost"]:
                value = table.rows[possible[0]].readings[j][0]
            else:
                _, value, lower = next(item for item in data["lower"][lower] if item[0] == j)
        elif len(log) < len(answers):
            answer = answers[len(log)]
            value = None if answer is None else number(answer, measured=True)
        else:
            return dict(
                **result, status="request", next=sensor.name, actions=[], lost_left=left
            )
        if value is None:
            left -= 1
            if left < 0:
                raise ValueError("Too many lost replies")
        spent += sensor.cost
        issued.add(j)
        possible = support(possible, j, value)
        log.append(
            dict(
                sensor=sensor.name,
                value=None if value is None else decimal(value),
                compatible=len(possible),
            )
        )
        if not possible or admissible(possible):
            continue
        needed = set(support(planned, j, value))
        for v, child in branches:
            if (v is None) != (value is None):
                continue
            superset = support(planned, j, v)
            if needed.issubset(superset):
                upper = child
                planned = superset
                break
        else:
            raise ArithmeticError("Uncovered reply")
