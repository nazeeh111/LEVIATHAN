"""Counterexample-guided subdivision for decision tables.

A model supplies a conservative interval evaluator. The designer chooses
which physical cells to split and checks every replacement for containment
in the parent. No interpolation of observations or fitted surrogate.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from fractions import Fraction
from itertools import chain

from .planner import Sensor, Table, World, count, design, number

Cell = tuple[tuple[Fraction, Fraction], ...]


def halves(cell: Cell, axis: int) -> tuple[Cell, Cell]:
    a, b = cell[axis]
    mid = (a + b) / 2
    return (
        cell[:axis] + ((a, mid),) + cell[axis + 1 :],
        cell[:axis] + ((mid, b),) + cell[axis + 1 :],
    )


def validate(row, name, sensors, actions, parent=None):
    if (
        not isinstance(row, World)
        or row.name != name
        or len(row.readings) != len(sensors)
        or len(row.losses) != len(actions)
    ):
        raise ValueError("The enclosure changed the table schema")
    for i, (low, high) in enumerate(row.readings + row.losses):
        if (
            type(low) is not int
            or type(high) is not int
            or not -(10**12) <= low <= high <= 10**12
        ):
            raise ValueError("Use ordered millionth-unit integer endpoints")
        if parent is not None:
            a, b = (parent.readings + parent.losses)[i]
            if not a <= low <= high <= b:
                raise ValueError("Child bounds must nest in their parent's enclosure")


def deficit(rows, sensors, limit, error, missing):
    """How much must a new separator improve to remove this local witness?"""
    if any(all(r.losses[j][1] < limit for r in rows) for j in range(len(rows[0].losses))):
        return -1
    margins = sorted(
        (
            max(r.readings[j][0] for r in rows) - min(r.readings[j][1] for r in rows)
            for j in range(len(sensors))
        ),
        reverse=True,
    )
    if missing >= len(margins):
        return 2 * 10**12
    return max(-1, 2 * error - margins[missing])


def refine(
    cells: Mapping[str, Cell],
    enclosure: Callable[[str, Cell], World],
    sensors: tuple[Sensor, ...],
    actions: tuple[str, ...],
    limit,
    error="0",
    missing=0,
    max_splits=64,
):
    """Return the final table and a transcript of checked binary subdivisions.

    The sensor menu here is the candidate panel. A conflict in that panel
    need not represent jointly attainable measurements. The callback must
    enclose every physical state of its cell. Containment is necessary but
    cannot establish that assumption. Exhaustion never proves impossibility.
    """
    threshold, noise = number(limit), number(error)
    missing = count(missing)
    cap = count(max_splits)
    if (
        not cells
        or len(cells) > 4096
        or not 1 <= len(actions) <= 8
        or len(sensors) > 12
        or noise < 0
        or missing > 12
    ):
        raise ValueError("Check cells, sensors, actions and uncertainty")
    domain = dict(cells)
    if any(
        not cell
        or any(
            not isinstance(x, Fraction) or not isinstance(y, Fraction) or x > y for x, y in cell
        )
        for cell in domain.values()
    ):
        raise ValueError("Specify nonempty rational cells with ordered endpoints")
    rows = {}
    for key, cell in domain.items():
        row = enclosure(key, cell)
        validate(row, key, sensors, actions)
        rows[key] = row
    transcript = []
    while True:
        table = Table(sensors, actions, tuple(rows.values()))
        answer = design(table, threshold, noise, 1000000, missing, 1)
        if answer["possible"]:
            return table, dict(status="guaranteed", splits=transcript, plan=answer)
        witness = answer["witness"]
        if len(transcript) >= cap or len(rows) >= 4096:
            break
        proposals = []
        for name in witness["worlds"]:
            parent = rows[name]
            others = [rows[w] for w in witness["worlds"] if w != name]
            for j, (a, b) in enumerate(domain[name]):
                if a == b:
                    continue
                parts = halves(domain[name], j)
                children = []
                for suffix, cell in zip(("L", "R"), parts, strict=True):
                    key = name + suffix
                    if key in domain or len(key) > 48:
                        raise ValueError("Choose shorter disjoint cell identifiers")
                    candidate = enclosure(key, cell)
                    validate(candidate, key, sensors, actions, parent)
                    children.append(candidate)
                remaining = [
                    deficit([*others, r], sensors, threshold, noise, missing) for r in children
                ]
                width = sum(hi - lo for r in children for lo, hi in chain(r.readings, r.losses))
                old = sum(hi - lo for lo, hi in chain(parent.readings, parent.losses))
                # Prefer eliminating both descendants, then the hardest residual.
                rank = (
                    sum(v >= 0 for v in remaining),
                    max(remaining),
                    sum(remaining),
                    width - 2 * old,
                    name,
                    j,
                )
                proposals.append((rank, name, j, parts, children))
        if not proposals:
            break
        _, name, j, parts, children = min(proposals, key=lambda x: x[0])
        if all(
            c.readings == rows[name].readings and c.losses == rows[name].losses
            for c in children
        ):
            break
        del domain[name], rows[name]
        for child, part in zip(children, parts, strict=True):
            domain[child.name] = part
            rows[child.name] = child
        transcript.append(dict(parent=name, axis=j, witness=witness))
    return table, dict(status="unresolved", splits=transcript, witness=witness)
