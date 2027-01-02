"""Find the precision a single proposed measurement must deliver.

Every unnamed on-time column is already installed. An outage may take out the
new measurement too. Thresholds are open because the sensor bounds are closed.
"""

from __future__ import annotations

from .planner import MAX_TIME, Table, count, decimal, groups, kernels, number

SCHEMA = "leviathan.augment/1"


def _scan(table, current, candidates, settings, side):
    threshold, old, new, by, missing = settings
    gaps = {j: None for j in candidates}
    totals = [0] * len(table.actions)
    residual = [0] * len(table.actions)
    short = None
    for ids, separation in kernels(table, groups(table, threshold, side)):
        totals[len(ids) - 1] += 1
        hits = sum(separation[j] > 2 * old for j in current)
        if hits > missing:
            continue
        residual[len(ids) - 1] += 1
        key = (len(ids), tuple(sorted(ids)))
        if hits < missing:
            if short is None or key < short:
                short = key
            continue
        for j in candidates:
            candidate = (separation[j], *key)
            if gaps[j] is None or candidate < gaps[j]:
                gaps[j] = candidate

    complete = not any(residual)
    possible = []
    entries = []
    for j in candidates:
        sensor = table.sensors[j]
        gap, names = None, []
        if sensor.ready > by:
            status = "late"
        elif complete:
            status = "unneeded"
        elif short is not None:
            status, names = "outage", short[1]
        else:
            distance, _, names = gaps[j]
            if distance <= 0:
                status = "overlap"
            else:
                gap = decimal(distance)
                status = "works" if distance > 2 * new else "too_noisy"
        if status == "works":
            possible.append((sensor.cost, sensor.ready, j))
        entries.append(
            dict(
                sensor=sensor.name,
                cost=sensor.cost,
                ready=sensor.ready,
                status=status,
                twice_open_radius=gap,
                worlds=[table.rows[i].name for i in names],
            )
        )
    return dict(
        sufficient_now=complete,
        conflicts_by_size=totals,
        residual_by_size=residual,
        candidates=entries,
        recommended=table.sensors[min(possible)[2]].name if possible else None,
    )


def analyze(
    table: Table, candidates, limit, error="0", extra_error=None, by=MAX_TIME, missing=0
):
    """Rank one-at-a-time additions. Break cost ties by readiness, then header order."""
    old = number(error)
    new = old if extra_error is None else number(extra_error)
    threshold, by, missing = number(limit), count(by), count(missing)
    if min(old, new) < 0 or missing > 12:
        raise ValueError("Use nonnegative errors and 0 to 12 lost instruments")
    if (
        not isinstance(candidates, (list, tuple))
        or not candidates
        or not all(isinstance(k, str) for k in candidates)
    ):
        raise ValueError("Name at least one candidate sensor")
    names = set(candidates)
    spare = [j for j, s in enumerate(table.sensors) if s.name in names]
    if len(spare) != len(candidates):
        raise ValueError("Use each candidate once and match its sensor name exactly")
    current = [j for j, s in enumerate(table.sensors) if j not in spare and s.ready <= by]
    settings = threshold, old, new, by, missing
    result = _scan(table, current, spare, settings, 1)
    optimistic = None
    state = "guaranteed"
    if not result["sufficient_now"] and result["recommended"] is None:
        optimistic = _scan(table, current, spare, settings, 0)
        possible = optimistic["sufficient_now"] or optimistic["recommended"] is not None
        state = "unresolved" if possible else "impossible"
    return dict(
        schema=SCHEMA,
        worlds=len(table.rows),
        options=dict(
            candidates=[table.sensors[j].name for j in spare],
            limit=decimal(threshold),
            error=decimal(old),
            extra_error=decimal(new),
            by=by,
            missing=missing,
        ),
        installed=[table.sensors[j].name for j in current],
        status=state,
        conservative=result,
        optimistic=optimistic,
    )
