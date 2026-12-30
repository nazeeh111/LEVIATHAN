"""Recover a response from launch-pair contrasts under deterministic errors.

An edge (i,j) reads H[j] - H[i]. One trusted reference measures H[0].
The design problem never needs the true function H or simulated images.
"""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
from itertools import combinations
from math import inf, isfinite, lcm, nextafter

import numpy as np


def families(size, steps):
    """Observe every pair of power levels separated by a chosen index difference."""
    steps = tuple(sorted(steps))
    if size < 2 or len(steps) != len(set(steps)) or any(not 0 < s < size for s in steps):
        raise ValueError("Invalid power grid or repeated steps")
    return [(i, i + s) for s in steps for i in range(size - s)]


def worst_distance(size, edges, failures=1):
    """Exact maximum anchor distance after deleting up to twice the fault count.

    Return None when the errors are unbounded. The equality requires every
    non-faulty contrast to have the same error allowance.
    """
    if size < 2 or failures not in (0, 1):
        raise ValueError("Require at least two levels and zero or one faulty pair")
    neighbors = [0] * size
    for i, j in edges:
        if not 0 <= i < j < size or neighbors[i] >> j & 1:
            raise ValueError("Require distinct, increasing pairs of level indices")
        neighbors[i] |= 1 << j
        neighbors[j] |= 1 << i
    if min(n.bit_count() for n in neighbors) <= 2 * failures:
        return None
    all_nodes = (1 << size) - 1
    largest = 0
    for omit in combinations(edges, 2 * failures):
        adj = neighbors.copy()
        for i, j in omit:
            adj[i] ^= 1 << j
            adj[j] ^= 1 << i
        frontier = seen = 1
        distance = 0
        while seen != all_nodes:
            reach = 0
            while frontier:
                v = (frontier & -frontier).bit_length() - 1
                frontier &= frontier - 1
                reach |= adj[v]
            frontier = reach & ~seen
            if not frontier:
                return None
            seen |= frontier
            distance += 1
        largest = max(largest, distance)
    return largest


def designs(size=21, menu=range(1, 11), budget=48, limit=3, failures=1):
    """Compare all complete families up to a measurement budget without labels."""
    rows = []
    for count in range(1, limit + 1):
        for steps in combinations(menu, count):
            edges = families(size, steps)
            if len(edges) > budget:
                continue
            radius = worst_distance(size, edges, failures=failures)
            rows.append(dict(steps=steps, pairs=len(edges), distance=radius))
    return sorted(
        rows,
        key=lambda row: (row["distance"] or np.inf, row["pairs"], row["steps"]),
    )


def _decimal(x):
    if isinstance(x, (bool, str)) or not isfinite(x):
        raise ValueError("Expected a finite measurement")
    return Fraction(Decimal(str(x)))


def _upper(value):
    """Round towards positive infinity in binary and printed decimal."""
    try:
        end = float(value)
    except OverflowError as exc:
        raise ValueError("Rescale measurements before recovering the law") from exc
    while Fraction(end) < value or Fraction(str(end)) < value:
        end = nextafter(end, inf)
        if not isfinite(end):
            raise ValueError("Rescale measurements before recovering the law")
    return end


def _solve(size, edges, values, tolerance, failures):
    """Coordinate bounds from integer shortest paths, in a common scale.

    A shortest path i→j bounds H[j]-H[i] from above. The reverse path
    bounds it from below. Test every allowed omission. Inconsistent data
    produce an explicit refusal instead of an extrapolated response.
    """
    if (
        not isinstance(size, int)
        or not 2 <= size <= 64
        or failures not in (0, 1)
        or not 0 < len(edges) <= 512
        or not isfinite(tolerance)
        or tolerance < 0
    ):
        raise ValueError("Check levels, number of pairs, tolerance and fault allowance")
    pairs = np.asarray(edges)
    z = np.asarray(values, float)
    if (
        pairs.shape != (len(edges), 2)
        or pairs.dtype.kind not in "iu"
        or np.any(pairs < 0)
        or np.any(pairs >= size)
        or np.any(pairs[:, 0] >= pairs[:, 1])
        or len(np.unique(pairs, axis=0)) != len(pairs)
        or z.shape != (len(edges),)
        or not np.isfinite(z).all()
    ):
        raise ValueError("Use distinct increasing index pairs and finite contrasts")
    # Omitting exactly the allowance also covers fewer bad values. Each
    # estimate good with fewer omissions remains good after dropping more.
    count = len(edges) if failures else 1
    # Work on the canonical decimal representations of the supplied floats.
    # A very large outlier must not relax the cycle test on unrelated edges.
    fractions = [_decimal(x).as_integer_ratio() for x in [*values, tolerance]]
    scale = lcm(*(d for _, d in fractions))
    *ticks, allowance = [p * (scale // d) for p, d in fractions]
    length = sum(map(abs, ticks)) + len(edges) * allowance + 1
    # In a feasible graph, a shortest path is simple. Any walk with a
    # synthetic edge, after removing cycles, costs more than 'length'.
    missing = 3 * length
    bound = np.full((count, size, size), missing, dtype=object)
    diagonal = np.arange(size)
    bound[:, diagonal, diagonal] = 0
    u, v = pairs.T
    bound[:, u, v] = [x + allowance for x in ticks]
    bound[:, v, u] = [allowance - x for x in ticks]
    if failures:
        bound[np.arange(count), u, v] = missing
        bound[np.arange(count), v, u] = missing
    for k in range(size):
        via = bound[:, :, k, None] + bound[:, None, k, :]
        np.minimum(bound, via, out=bound)
    feasible = np.min(bound[:, diagonal, diagonal], axis=1) >= 0
    if not np.any(feasible):
        return None
    maxima = bound[feasible].max(axis=0)
    return maxima, length, scale, np.flatnonzero(feasible) if failures else []


def infer(size, edges, values, tolerance, failures=1):
    """Bound each pairwise change without assuming a response at the reference."""
    result = _solve(size, edges, values, tolerance, failures)
    if result is None:
        return None
    maxima, length, scale, possible = result
    high = np.array(
        [[_upper(Fraction(v, scale)) if v < length else inf for v in row] for row in maxima]
    )
    return dict(lower=-high.T, upper=high, possible=possible)


def reconstruct(observations):
    """Public JSON interface. No assumed polynomial, smoothness or extrapolation."""
    if not isinstance(observations, dict):
        raise ValueError("Expected a JSON object")
    levels = np.asarray(observations["intensities"], float)
    if (
        levels.ndim != 1
        or not np.all(np.isfinite(levels))
        or np.any(levels <= 0)
        or np.any(np.diff(levels) <= 0)
    ):
        raise ValueError("Intensities must be positive and strictly increasing")
    reference = _decimal(observations["anchor"])
    error = _decimal(observations["anchor_tolerance"])
    if error < 0:
        raise ValueError("Require a finite anchor and non-negative tolerance")
    pairs = observations["edges"]
    fit = _solve(
        len(levels),
        pairs,
        observations["changes"],
        observations["tolerance"],
        observations["failures"],
    )
    if fit is None:
        return {"status": "inconsistent", "reason": "No feasible response at these tolerances"}
    maxima, length, scale, possible = fit
    records = []
    status = "bounded"
    for i, x in enumerate(levels):
        forward, reverse = maxima[0, i], maxima[i, 0]
        if forward >= length or reverse >= length:
            records.append(dict(intensity=x, low=None, high=None, estimate=None))
            status = "partial"
            continue
        # Preserve the small residual when the reference and path cancel.
        low = reference - error - Fraction(reverse, scale)
        high = reference + error + Fraction(forward, scale)
        records.append(
            dict(
                intensity=x,
                low=-_upper(-low),
                high=_upper(high),
                estimate=float((low + high) / 2),
            )
        )
    return dict(
        status=status, intervals=records, feasible_omissions=[pairs[i] for i in possible]
    )
