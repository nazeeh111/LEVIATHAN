"""Finite decision problems with interval readings, deadlines and missing sensors.

All comparisons use integer millionths. A witness contains at most one row per
action. See docs/planner.md for the necessity and sufficiency argument.
"""

from __future__ import annotations

import csv
import itertools
import re
from dataclasses import dataclass

UNIT = 1_000_000
MAX_TIME = 1_000_000
MAX_SIZE = 2_000_000
MAX_STEPS = 400_000
MAX_CONFLICTS = 1_000_000
MAX_PAIRS = 4096**2 // 4
SCHEMA = "leviathan.design/1"


def number(s, *, measured=False):
    """Read a decimal as written. Never round near a closed boundary."""
    s = str(s).strip()
    if not re.fullmatch(r"[+-]?(?:[0-9]{1,7}(?:\.[0-9]{1,6})?|\.[0-9]{1,6})", s):
        raise ValueError(f"Expected a decimal with at most six places, received {s[:30]!r}")
    whole, _, frac = s.lstrip("+-").partition(".")
    n = int(whole or 0) * UNIT + int(frac.ljust(6, "0"))
    maximum = 2 * UNIT if measured else UNIT
    if n > maximum * UNIT:
        raise ValueError(f"Absolute values must be at most {maximum}")
    return -n if s.startswith("-") else n


def decimal(n):
    """Render an integer number of millionths as a decimal without loss."""
    return ("-" if n < 0 else "") + f"{abs(n) // UNIT}.{abs(n) % UNIT:06d}".rstrip("0").rstrip(
        "."
    )


def interval(text, *, measured=False):
    fields = text.strip().split("..")
    if len(fields) not in (1, 2):
        raise ValueError("Expected a value or low..high")
    a, b = number(fields[0], measured=measured), number(fields[-1], measured=measured)
    if b < a:
        raise ValueError("An interval ends below its lower value")
    return a, b


def label(s):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. /-]{0,47}", s):
        raise ValueError("Use a name starting with a letter or digit, up to 48 characters")
    return s


def count(s, minimum=0):
    t = str(s).strip()
    if not re.fullmatch(r"[0-9]{1,7}", t) or not minimum <= int(t) <= MAX_TIME:
        raise ValueError(f"Expected an integer between {minimum} and {MAX_TIME}")
    return int(t)


@dataclass(frozen=True)
class Sensor:
    name: str
    cost: int
    ready: int


@dataclass(frozen=True)
class World:
    name: str
    readings: tuple
    losses: tuple


@dataclass(frozen=True)
class Table:
    sensors: tuple[Sensor, ...]
    actions: tuple[str, ...]
    rows: tuple[World, ...]


def parse(text: str, *, test=False) -> Table:
    """Small, deliberately explicit CSV dialect shared with the offline reader."""
    if len(text) > MAX_SIZE:
        raise ValueError("The decision table exceeds 2 million characters")
    lines = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    sensors, actions, rows, world_names = [], [], [], set()
    # Reject ambiguous quoting, formula names, duplicate IDs and multiline fields.
    header = None
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            if any('"' in s and not re.fullmatch(r'"[^"]*"', s) for s in line.split(",")):
                raise ValueError("Use plain fields or one quoted field per cell")
            cells = [v.strip() for v in next(csv.reader([line], strict=True))]
            if header is None:
                header = cells
                if cells[0].lower() != "world":
                    raise ValueError("Start with world,read:Gauge,loss:Action")
                for column in cells[1:]:
                    kind, *parts = [s.strip() for s in column.split(":")]
                    if kind.lower() == "read" and 1 <= len(parts) <= 3 and not actions:
                        cost = count(parts[1], 1) if len(parts) >= 2 else 1
                        ready = count(parts[2]) if len(parts) == 3 else 0
                        sensors.append(Sensor(label(parts[0]), cost, ready))
                    elif kind.lower() == "loss" and len(parts) == 1:
                        actions.append(label(parts[0]))
                    else:
                        raise ValueError("Put read:name[:cost[:time]] before loss:name columns")
                if len(sensors) > 12 or not 1 <= len(actions) <= 8:
                    raise ValueError("Use up to 12 sensors and 1 to 8 actions")
                names = [s.name.lower() for s in sensors] + [s.lower() for s in actions]
                if len(names) != len(set(names)):
                    raise ValueError("Use distinct names for sensors and actions")
                continue
            if len(cells) != len(header):
                raise ValueError(f"Expected {len(header)} columns, found {len(cells)}")
            name = label(cells[0])
            if name.lower() in world_names:
                raise ValueError(f"Duplicate world {name}")
            world_names.add(name.lower())
            values = tuple(
                interval(v, measured=test and j < len(sensors)) for j, v in enumerate(cells[1:])
            )
            n = len(sensors)
            rows.append(World(name, values[:n], values[n:]))
            if len(rows) > 4096:
                raise ValueError("At most 4096 worlds are supported")
        except (ValueError, csv.Error) as exc:
            raise ValueError(f"Row {i}. {exc}") from exc
    if not rows:
        raise ValueError("Include a header and at least one world")
    return Table(tuple(sensors), tuple(actions), tuple(rows))


def positions(mask, n):
    return [j for j in range(n) if mask & (1 << j)]


def groups(table, limit, side):
    """Enumerate minimal collections of distinct loss patterns with empty intersection.

    No two rows of the same pattern are needed in a minimal collection.
    Every member must be the only blocker of at least one action. Once that
    becomes false it stays false under all extensions of the collection.
    """
    all_actions = (1 << len(table.actions)) - 1
    buckets = {}
    for i, row in enumerate(table.rows):
        safe = sum(1 << j for j, loss in enumerate(row.losses) if loss[side] < limit)
        if safe != all_actions:
            buckets.setdefault(safe, []).append(i)
    patterns = sorted(buckets)
    suffix = [all_actions] * (len(patterns) + 1)
    for i in reversed(range(len(patterns))):
        suffix[i] = patterns[i] & suffix[i + 1]
    steps = 0
    result = []

    def visit(start, remaining, active, unique):
        nonlocal steps
        if not remaining:
            result.append(tuple(buckets[a] for a in active))
            return
        if remaining & suffix[start]:
            return
        for k in range(start, len(patterns)):
            steps += 1
            if steps > MAX_STEPS:
                raise ValueError("Search limit reached. Reduce the action menu. No conclusion.")
            new = patterns[k]
            if not remaining & ~new or any(not (u & new) for u in unique):
                continue
            visit(
                k + 1,
                remaining & new,
                [*active, new],
                [*(u & new for u in unique), remaining & ~new],
            )

    visit(0, all_actions, [], [])
    return sorted(result, key=len)


def kernels(table, patterns):
    n = len(table.sensors)
    # With two actions, nontrivial conflicts are a single complete
    # bipartite graph. Cover its full 4096-row worst case without sampling.
    maximum = MAX_PAIRS if len(table.actions) <= 2 else MAX_CONFLICTS
    seen = 0
    for members in patterns:
        for ids in itertools.product(*members):
            seen += 1
            if seen > maximum:
                raise ValueError(
                    f"More than {maximum} conflicts. Search incomplete. No conclusion."
                )
            if len(ids) == 2:
                a, b = (table.rows[i].readings for i in ids)
                yield (
                    ids,
                    [
                        max(lo, left) - min(hi, right)
                        for (lo, hi), (left, right) in zip(a, b, strict=True)
                    ],
                )
                continue
            rows = [table.rows[i].readings for i in ids]
            # A shared reading exists exactly at gaps <= twice the common error.
            gaps = [
                max(row[j][0] for row in rows) - min(row[j][1] for row in rows)
                for j in range(n)
            ]
            yield ids, gaps


def counterexample(table, ids, sensors, error, missing, side):
    worlds = [table.rows[i] for i in ids]
    shared, lost = {}, []
    for j in sensors:
        key = table.sensors[j].name
        low = max(row.readings[j][0] for row in worlds) - error
        high = min(row.readings[j][1] for row in worlds) + error
        if low > high:
            lost.append(key)
        else:
            shared[key] = decimal(low + (high - low) // 2)
    if len(lost) > missing:
        raise ArithmeticError("Invalid loss witness")
    blocked = {}
    for j, name in enumerate(table.actions):
        worst = max(worlds, key=lambda w: w.losses[j][side])
        blocked[name] = dict(world=worst.name, loss=decimal(worst.losses[j][side]))
    return dict(worlds=[w.name for w in worlds], lost=lost, shared=shared, blocked=blocked)


def design(table, limit, error, by, missing, side):
    n = len(table.sensors)
    on_time = [j for j, item in enumerate(table.sensors) if item.ready <= by]
    available = sum(1 << j for j in on_time)
    patterns = groups(table, limit, side)
    counts = [0] * len(table.actions)
    cuts = {}
    for ids, gaps in kernels(table, patterns):
        counts[len(ids) - 1] += 1
        block = sum(1 << j for j in on_time if gaps[j] > 2 * error)
        if block.bit_count() <= missing:
            return dict(
                possible=False,
                witness=counterexample(table, ids, on_time, error, missing, side),
            )
        cuts.setdefault(block, ids)
    # A stronger cut implies every superset cut. Retain a concrete separating witness.
    kept = []
    for block in sorted(cuts, key=lambda b: (b.bit_count(), b)):
        if not any((b & block) == b for b in kept):
            kept.append(block)
    panels = []
    for mask in range(1 << n):
        if mask & ~available or any((c & mask).bit_count() <= missing for c in kept):
            continue
        ids = positions(mask, n)
        cost = sum(table.sensors[j].cost for j in ids)
        ready = max((table.sensors[j].ready for j in ids), default=0)
        panels.append((cost, ready, len(ids), mask))
    panels.sort()
    frontier = []
    last_time = None
    for cost, ready, _, mask in panels:
        if last_time is None or ready < last_time:
            last_time = ready
            names = [table.sensors[j].name for j in positions(mask, n)]
            frontier.append(dict(sensors=names, cost=cost, ready=ready))
    chosen = positions(panels[0][-1], n)
    radius = None
    limiting = None
    for ids, gaps in kernels(table, patterns):
        gap = sorted((gaps[j] for j in chosen), reverse=True)[missing]
        if radius is None or gap < radius:
            radius = gap
            limiting = ids
    tight = None
    if radius is not None:
        if radius <= 2 * error:
            raise ArithmeticError("Invalid separation")
        # At exact contact, closed boxes overlap, even at a half-micro-unit tie.
        tight = dict(
            twice_open_radius=decimal(radius),
            worlds=[table.rows[i].name for i in limiting],
        )
    return dict(
        possible=True,
        frontier=frontier,
        conflicts_by_size=counts,
        limiting=tight,
        cuts=[dict(separators=positions(b, n), rows=list(cuts[b])) for b in kept],
    )


def plan(table: Table, limit, error="0", by=MAX_TIME, missing=0):
    """Cheapest guaranteed panel, or a constructive explanation of failure."""
    threshold, allowance = number(limit), number(error)
    by, missing = count(by), count(missing)
    if allowance < 0 or missing > 12:
        raise ValueError("Use non-negative extra error and 0 to 12 missing sensors")
    result = design(table, threshold, allowance, by, missing, 1)
    optimistic = None
    status = "guaranteed"
    if not result["possible"]:
        optimistic = design(table, threshold, allowance, by, missing, 0)
        status = "unresolved" if optimistic["possible"] else "impossible"
    return dict(
        schema=SCHEMA,
        status=status,
        options=dict(
            limit=decimal(threshold), error=decimal(allowance), by=by, missing=missing
        ),
        worlds=len(table.rows),
        conservative=result,
        optimistic=optimistic,
    )


def decide(table, observations, limit, error="0", by=MAX_TIME):
    """Evaluate any partial report, including readings outside the modeled boxes."""
    threshold, allowance, by = number(limit), number(error), count(by)
    if allowance < 0:
        raise ValueError("Use non-negative extra error")
    ids = {item.name: j for j, item in enumerate(table.sensors) if item.ready <= by}
    report = {}
    for key, value in observations.items():
        if key not in ids:
            raise ValueError(f"Unknown or unavailable sensor {key}")
        report[ids[key]] = number(value, measured=True)
    compatible = []
    nearest = None
    for row in table.rows:
        miss = max(
            (
                max(row.readings[j][0] - v, v - row.readings[j][1]) - allowance
                for j, v in report.items()
            ),
            default=0,
        )
        if miss <= 0:
            compatible.append(row)
        elif nearest is None or miss < nearest[0]:
            nearest = miss, row.name
    if not compatible:
        return dict(
            status="outside",
            actions=[],
            compatible=[],
            nearest=nearest[1],
            excess=decimal(nearest[0]),
        )
    scores = []
    for j, action in enumerate(table.actions):
        worst = max(compatible, key=lambda w: w.losses[j][1])
        upper = worst.losses[j][1]
        lower = max(row.losses[j][0] for row in compatible)
        scores.append(
            dict(action=action, upper=decimal(upper), lower=decimal(lower), worst=worst.name)
        )
    scores.sort(key=lambda item: number(item["upper"]))
    actions = [item["action"] for item in scores if number(item["upper"]) < threshold]
    could = any(number(item["lower"]) < threshold for item in scores)
    return dict(
        status="guaranteed" if actions else ("unresolved" if could else "impossible"),
        compatible=[row.name for row in compatible],
        actions=actions,
        scores=scores,
    )
