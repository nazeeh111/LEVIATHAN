"""Find the exact one-parameter changes that rescue an unworkable panel."""

from .planner import decimal, groups, kernels, number, plan


def alternatives(table, record):
    """Keep loss fixed. Prove each nearest feasible change and its adjacent failure.

    Extra error is quantized at input precision. A failed extreme certifies that
    no adjustment of that input alone can solve the conservative problem.
    """
    if record["status"] == "guaranteed":
        return []
    options = record["options"]
    limit = number(options["limit"])
    err = number(options["error"])
    missing = options["missing"]
    by = options["by"]
    times = [s.ready for s in table.sensors]
    tolerance = err
    deadline = by
    losses = missing
    for _, gaps in kernels(table, groups(table, limit, 1)):
        now = sorted((g for g, t in zip(gaps, times, strict=True) if t <= by), reverse=True)
        enough = sorted(t for g, t in zip(gaps, times, strict=True) if g > 2 * err)
        budget = sum(g > 2 * err for g in now) - 1
        # The contact point is closed. Count the last safe integral millionth.
        tolerance = min(tolerance, (now[missing] - 1) // 2 if len(now) > missing else -1)
        deadline = max(deadline, enough[missing] if len(enough) > missing else 1000001)
        losses = min(losses, budget)
        if tolerance < 0 and deadline > 1000000 and losses < 0:
            break

    proposals = []
    for key, value, blocked in [
        (
            "error",
            decimal(tolerance) if tolerance >= 0 else None,
            decimal(max(0, tolerance + 1)),
        ),
        ("by", deadline if deadline <= 1000000 else None, min(deadline - 1, 1000000)),
        ("missing", losses if losses >= 0 else None, max(losses + 1, 0)),
    ]:
        revised = plan(table, **{**options, key: value}) if value is not None else None
        denied = plan(table, **{**options, key: blocked})
        if denied["status"] == "guaranteed" or (revised and revised["status"] != "guaranteed"):
            raise ArithmeticError("The nearest feasible change could not be verified")
        proposals.append(dict(key=key, revised=revised, blocked=denied))
    return proposals
