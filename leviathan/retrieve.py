"""Choose a reading from an archive, or replay requests against a complete file."""

from __future__ import annotations

import hashlib
import math
from fractions import Fraction

from . import acquisition as ac
from .evidence import CHECKS, RECEIPTS
from .records import read, serialize
from .sampling import HEADER, LIMIT, Sample, decimal, integer
from .sampling_trial import BLOCK, BUDGET, INITIAL, largest, spline

SCHEMA = "leviathan.retrieve/1"


def example():
    """Two dispersive packets sampled at 2.5 Hz. Not a field record."""
    rows = [HEADER]
    for i in range(BLOCK):
        t = i * 0.4
        z = sum(
            a * math.cos(2 * math.pi * (t - 24.7) / period + phase)
            for a, period, phase in ((0.52, 8, 0.3), (0.35, 6.7, 0), (0.2, 11.8, -0.1))
        )
        rows.append(f"{decimal(i * 400000000)},{z:.7f}")
    return "\n".join(rows) + "\n"


def parse(text, start=0):
    """Select a single block. Empty elevations mean that a read is still needed."""
    whole = start is None
    if whole:
        start = 0
    if len(text) > 5000000 or not isinstance(start, int) or start < 0:
        raise ValueError("Use a nonnegative start and at most five million characters")
    lines = text.removeprefix("\ufeff").split("\n")
    if ",".join(s.strip().lower() for s in lines[0].split(",")) != HEADER:
        raise ValueError(f"Use exactly {HEADER}")
    raw = [s for s in lines[1:] if s.strip()]
    if whole and not 3 <= len(raw) <= LIMIT:
        raise ValueError(f"Use 3 to {LIMIT} data rows")
    if not whole and not start + BLOCK <= len(raw) <= LIMIT:
        raise ValueError(f"Choose 101 consecutive rows in at most {LIMIT} data rows")
    times, values = [], []
    for i, line in enumerate(raw if whole else raw[start : start + BLOCK]):
        try:
            first, second = line.split(",")
            t = integer(first)
            x = integer(second) if second.strip().lower() not in ("", "nan") else None
            if not whole and x is None and i in INITIAL:
                raise ValueError("The starting readings at 0, 4, ..., 100 must be present")
            if i and t <= times[-1] or i >= 2 and t - times[-1] != times[1] - times[0]:
                raise ValueError("Use a strictly increasing, uniformly spaced clock")
        except ValueError as exc:
            raise ValueError(f"Data row {start + i + 1}. {exc}") from exc
        times.append(t)
        values.append(x)
    return times, values


def measured(visible):
    z = [visible[j] for j in sorted(visible)]
    h, a, b = largest(z)
    return h if a < b else None


def retrieve(text, *, start=0, policy="learned", center=False, budget=0, score=False):
    """A budget is an upper limit. Stop at the first request with no stored answer."""
    if (
        policy not in ("learned", "spline")
        or not isinstance(budget, int)
        or not 0 <= budget <= BUDGET
    ):
        raise ValueError("Choose learned or spline and a budget of 0 to 4 readings")
    times, values = parse(text, start)
    if score and None in values:
        raise ValueError("Scoring requires a complete block of 101 readings")
    frozen = read(CHECKS / RECEIPTS["selection"])
    kernel = ac.model(frozen["correlation"])
    # Fix the datum from the initial samples alone and keep it through all queries.
    offset = round(Fraction(sum(values[j] for j in INITIAL), len(INITIAL))) if center else 0
    visible = {i: values[i] - offset for i in INITIAL}
    first = measured(visible)
    dt = times[1] - times[0]
    out = dict(
        schema=SCHEMA,
        options=dict(start=start, policy=policy, center=center, budget=budget, score=score),
        selection_sha256=hashlib.sha256(serialize(frozen).encode()).hexdigest(),
        interval_s=decimal(dt),
        reference_m=decimal(offset),
        initial_m=None if first is None else decimal(first),
        requests=[],
        next=None,
    )
    if not first:
        out["status"] = "ineligible"
    else:
        for step in range(BUDGET):
            if policy == "learned":
                j = ac.choose(kernel, visible, frozen["chosen"])
            else:
                clock = [i * dt for i in range(BLOCK)]
                j = spline(clock, {i: Sample(clock[i], z) for i, z in visible.items()})
            if j in visible or not 0 <= j < BLOCK:
                raise ArithmeticError("Invalid acquisition")
            request = dict(index=start + j, time_s=decimal(times[j]))
            if step >= budget or values[j] is None:
                out.update(status="request", next=request)
                break
            visible[j] = values[j] - offset
            out["requests"].append(dict(**request, height_m=decimal(measured(visible))))
        else:
            out["status"] = "complete"
    h = measured(visible)
    out.update(used=len(visible), height_m=None if h is None else decimal(h))
    if score:
        # The reference is only accessible after the full decision history is fixed.
        truth = measured({i: x - offset for i, x in enumerate(values)})
        out["all_rows_m"] = None if truth is None else decimal(truth)
        out["absolute_error_m"] = (
            decimal(abs(h - truth)) if truth is not None and first else None
        )
    return out
