"""Find every permission whose loss alone defeats a fixed sensor panel.

Use strict upper losses, all readings available by the deadline and no outages.
Each returned report forces its action and can arise in the named world.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import planner

SCHEMA = "leviathan.indispensable/1"
MAX_NODES = 400_000


def _indices(bits):
    while bits:
        bit = bits & -bits
        yield bit.bit_length() - 1
        bits ^= bit


def _neighbors(rows, sensors, allowance):
    """Intersection graph of all closed report boxes, as integer bit sets."""
    n = len(rows)
    neighbors = [(1 << n) - 1] * n
    for sensor in sensors:
        starts = sorted((w.readings[sensor][0] - allowance, i) for i, w in enumerate(rows))
        ends = sorted((w.readings[sensor][1] + allowance, i) for i, w in enumerate(rows))
        # A neighbor must start by my end and may not end before my start.
        seen = pos = 0
        for end, i in ends:
            while pos < n and starts[pos][0] <= end:
                seen |= 1 << starts[pos][1]
                pos += 1
            neighbors[i] &= seen
        seen = pos = 0
        for start, i in starts:
            while pos < n and ends[pos][0] < start:
                seen |= 1 << ends[pos][1]
                pos += 1
            neighbors[i] &= ~seen
    return neighbors


def analyze(table: planner.Table, limit, error="0", by=planner.MAX_TIME):
    """Select indispensable world/action cells or exhibit an existing conflict."""
    threshold, allowance, by = planner.number(limit), planner.number(error), planner.count(by)
    if allowance < 0:
        raise ValueError("Use non-negative extra error")
    sensors = [j for j, s in enumerate(table.sensors) if s.ready <= by]
    rows, actions = table.rows, table.actions
    graph = _neighbors(rows, sensors, allowance)
    full = (1 << len(actions)) - 1
    masks = [
        sum(1 << j for j, (_, upper) in enumerate(row.losses) if upper < threshold)
        for row in rows
    ]
    denied = [
        sum(1 << i for i, m in enumerate(masks) if not (m >> j) & 1)
        for j in range(len(actions))
    ]
    found = [0] * len(actions)
    cells = {}
    nodes = 0

    def witness(ids, common, world=None):
        # Delete redundant blockers. The extra world need only admit the report.
        core = sorted(ids)
        for i in sorted(ids, reverse=True):
            possible = full
            for v in core:
                if i != v:
                    possible &= masks[v]
            if possible == common:
                core.remove(i)
        members = core if world is None else [*core, world]
        report = {}
        for j in sensors:
            lo = max(rows[i].readings[j][0] for i in members) - allowance
            hi = min(rows[i].readings[j][1] for i in members) + allowance
            if lo > hi:
                raise ArithmeticError("No common report")
            report[table.sensors[j].name] = planner.decimal((lo + hi) // 2)
        return dict(report=report, core=[rows[i].name for i in core])

    def visit(chosen, candidates, common):
        nonlocal nodes
        nodes += 1
        if nodes > MAX_NODES:
            raise ValueError("Test selection exceeded its search limit. No conclusion.")
        if not common:
            return witness(chosen, 0)
        if common.bit_count() == 1:
            action = common.bit_length() - 1
            bad = candidates & denied[action]
            if bad:
                return witness([*chosen, next(_indices(bad))], 0)
            # Every remaining world can join the chosen clique individually.
            # No extension can remove the sole surviving permission.
            extra = (candidates | sum(1 << i for i in chosen)) & ~found[action]
            for i in _indices(extra):
                cells[action, i] = dict(
                    world=rows[i].name, action=actions[action], **witness(chosen, common, i)
                )
            found[action] |= extra
            return None

        # To leave one action or none, some world must block at least one
        # of any two remaining actions. Start with the two rarest denials.
        a, b, *_ = sorted((candidates & denied[j] for j in _indices(common)), key=int.bit_count)
        for i in _indices(a | b):
            candidates ^= 1 << i
            conflict = visit([*chosen, i], candidates & graph[i], common & masks[i])
            if conflict is not None:
                return conflict
        return None

    conflict = visit([], (1 << len(rows)) - 1, full)
    return dict(
        schema=SCHEMA,
        options=dict(limit=planner.decimal(threshold), error=planner.decimal(allowance), by=by),
        worlds=len(rows),
        sensors=[table.sensors[j].name for j in sensors],
        status="insufficient" if conflict is not None else "sufficient",
        counts=None
        if conflict is not None
        else {k: found[j].bit_count() for j, k in enumerate(actions)},
        cells=[] if conflict is not None else [cells[k] for k in sorted(cells)],
        witness=conflict,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--limit", required=True)
    parser.add_argument("--error", default="0")
    parser.add_argument("--by", default=planner.MAX_TIME)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        table = planner.parse(args.csv.read_text(encoding="utf-8"))
        result = analyze(table, args.limit, args.error, args.by)
        text = json.dumps(result, indent=2)
        if args.out is None:
            print(text)
        else:
            with args.out.open("x", encoding="utf-8") as handle:
                handle.write(text + "\n")
            print(args.out)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
