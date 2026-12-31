"""Find recurring instrument extrema and challenge paired archive comparisons.

A repeated value can be real. This is a sensitivity to entire observed blocks,
not an automatic cleaning rule or a detector of sensor faults.
"""

from __future__ import annotations

import math
from collections import defaultdict
from fractions import Fraction

from threadpoolctl import threadpool_limits

from . import acquisition as ac
from .evidence import CHECKS
from .records import read
from .retrieve import parse
from .sampling import HEADER, SCALE, decimal, integer
from .sampling_trial import BLOCK, INITIAL, largest

SCHEMA = "leviathan.diagnose/1"


def example():
    """A synthetic fixture with a recurring upper code and a missing interval."""
    rows = [HEADER]
    for j in range(1010):
        delay = 0.4 * j
        z = math.sin(delay) + 0.4 * math.cos(delay * 0.671)
        value = "" if 420 <= j < 431 else "9" if j % 160 == 159 else f"{z:.7f}"
        rows.append(f"{decimal(400000000 * j)},{value}")
    return "\n".join(rows) + "\n"


def recurrence(z, target, dt, error):
    """Use sample indices, preserving missing intervals. Report censoring."""
    indices = [i for i, v in enumerate(z) if v == target]
    ends = [i for i in indices if i + 1 == len(z) or z[i + 1] != target]
    complete = [i for i in ends if i + 1 < len(z) and z[i + 1] is not None]

    def period(seq):
        if len(seq) < 3:
            return None
        step = math.gcd(*(b - a for a, b in zip(seq[:-1], seq[1:], strict=True)))
        if step <= 1:
            return None
        return dict(samples=step, seconds=decimal(step * dt), phase=seq[0] % step)

    # Absolute acceleration must exceed this second-difference bound for at
    # least one instant in an observed triple, allowing ±error on every point.
    max_second = None
    for center in {k for i in indices for k in (i - 1, i, i + 1) if 0 < k < len(z) - 1}:
        u, v, w = z[center - 1 : center + 2]
        if u is None or v is None or w is None:
            continue
        bound = max(0, abs(u - 2 * v + w) - 4 * error)
        max_second = bound if max_second is None else max(max_second, bound)
    return dict(
        samples=len(indices),
        runs=len(ends),
        censored=len(ends) - len(complete),
        first_ends=ends[:16],
        spacing=period(ends),
        closed_spacing=period(complete),
        required_acceleration_m_s2=None
        if max_second is None
        else decimal(max_second * SCALE**2 // dt**2),
    )


def reversal(differences):
    """Minimum deletions to *strictly* reverse the sign of an unweighted sum."""
    total = sum(differences)
    if not total:
        return None
    sign = 1 if total > 0 else -1
    need = abs(total)
    for cost, x in enumerate(sorted((sign * v for v in differences), reverse=True), 1):
        if x <= 0:
            break
        need -= x
        if need < 0:
            return cost
    return None


def summarize(rows):
    """Each block contributes one error per method, in integer nanometres."""
    n = len(rows)
    if not n:
        return dict(blocks=0)
    differences = []
    by_group = defaultdict(int)
    learned = spline = 0
    for index, first, second in rows:
        learned += first
        spline += second
        differences.append(first - second)
        by_group[index // 25] += first - second
    return dict(
        blocks=n,
        groups=len(by_group),
        learned_m=decimal(round(Fraction(learned, n))),
        spline_m=decimal(round(Fraction(spline, n))),
        difference_m=decimal(round(Fraction(learned - spline, n))),
        winner="tie" if learned == spline else "learned" if learned < spline else "spline",
        reverse_blocks=reversal(differences),
        reverse_groups=reversal(list(by_group.values())),
    )


def audit(values, dt, *, threshold, error=0, compare=False):
    if dt <= 0 or threshold <= 0 or error < 0 or len(values) < 3:
        raise ValueError("Check the clock, threshold and error allowance")
    observed = [v for v in values if v is not None]
    if not observed or min(observed) == max(observed):
        raise ValueError("At least two different measurements are required")
    targets = dict(high=max(observed), low=min(observed))
    flags = {key: recurrence(values, v, dt, error) for key, v in targets.items()}
    # Count complete waves in uninterrupted records. A separate replay below
    # cuts the series into disjoint 101-row blocks and can lose edge waves.
    begin = None
    total = hits = 0
    touches = dict.fromkeys(targets, 0)
    for i in range(1, len(values)):
        x, y = values[i - 1 : i + 1]
        if x is None or y is None:
            begin = None
        elif x <= 0 < y:
            if begin is not None:
                wave = values[begin:i]
                total += 1
                if max(wave) - min(wave) >= threshold:
                    hits += 1
                    for key, target in targets.items():
                        touches[key] += int(target in wave)
            begin = i
    for key in targets:
        flags[key]["touching_hits"] = touches[key]
    out = dict(
        schema=SCHEMA,
        rows=len(values),
        missing=len(values) - len(observed),
        interval_s=decimal(dt),
        threshold_m=decimal(threshold),
        error_m=decimal(error),
        waves=total,
        hits=hits,
        **flags,
    )
    if compare:
        out["comparison"] = comparison(values, dt, targets)
    return out


def comparison(values, dt, targets):
    """Never remove individual readings, resynchronize the grid or train a new policy."""
    frozen = read(CHECKS / "selection.json")
    kernel = ac.model(frozen["correlation"])
    groups = {"all": [], "without_high": [], "without_low": []}
    skipped = {"missing": 0, "no_initial_wave": 0}
    with threadpool_limits(limits=1):
        for i in range(len(values) // BLOCK):
            z = tuple(values[BLOCK * i : BLOCK * (i + 1)])
            if None in z:
                skipped["missing"] += 1
                continue
            if largest([z[j] for j in INITIAL])[0] <= 0:
                skipped["no_initial_wave"] += 1
                continue
            item = ac.Segment(i, z, dt)
            target = largest(z)[0]
            row = (
                i,
                *(
                    abs(ac.recover(item, k, kernel)[0] - target)
                    for k in (frozen["chosen"], "spline")
                ),
            )
            groups["all"].append(row)
            for key, bound in targets.items():
                if bound not in z:
                    groups["without_" + key].append(row)
    return dict(
        skipped=skipped,
        tail=len(values) % BLOCK,
        **{k: summarize(v) for k, v in groups.items()},
    )


def diagnose(text, threshold, *, error="0", compare=False):
    times, z = parse(text, start=None)
    return audit(
        z,
        times[1] - times[0],
        threshold=integer(threshold),
        error=integer(error),
        compare=compare,
    )
