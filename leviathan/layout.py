"""Exact separation budgets and information arrival for finite sensor libraries."""

from __future__ import annotations

from functools import lru_cache
from itertools import combinations

import numpy as np

from .observability import RADII, distances


def hitting_set(options):
    """Minimum set of bits intersecting every mask. None means infeasible.

    Branch on an uncovered pair with few alternatives. Every solution chooses
    at least one of these alternatives. Residual constraints are memoized.
    """
    masks = tuple(sorted(set(map(int, options)), key=lambda x: (x.bit_count(), x)))
    if not masks:
        return []
    if masks[0] == 0:
        return None
    if min(masks) < 0:
        raise ValueError("Negative set mask")

    @lru_cache(maxsize=8192)
    def visit(required):
        if not required:
            return ()
        common = required[0]
        for x in required[1:]:
            common &= x
            if not common:
                break
        if common:
            return ((common & -common).bit_length() - 1,)
        best = None
        candidates = required[0]
        while candidates:
            bit = candidates & -candidates
            candidates -= bit
            remain = tuple(m for m in required if not m & bit)
            choice = (bit.bit_length() - 1, *visit(remain))
            if best is None or len(choice) < len(best):
                best = choice
            # No bit covers every pair, so two is optimal when attained.
            if len(best) == 2:
                break
        return best

    result = sorted(visit(masks))
    visit.cache_clear()
    return result


def margins(dist):
    """Optimal open radii over one sensor, two sensors, and the whole menu."""
    if dist.ndim != 3 or not 2 <= len(dist) <= 32:
        raise ValueError("Need 2 to 32 sensors and pair distances")
    one = [int(np.argmax(dist.min(axis=(1, 2))))]
    pair = max(
        combinations(range(len(dist)), 2),
        key=lambda ij: np.maximum(dist[ij[0]], dist[ij[1]]).min(),
    )
    return dict(single=one, pair=list(pair), all=list(range(len(dist))))


def score_layout(d, selected, positive, negative, offsets):
    opposed = np.max(d[selected], axis=0)
    k, j = np.unravel_index(np.argmin(opposed), opposed.shape)
    return dict(
        sensors=offsets[selected],
        radius=opposed[k, j] / 2,
        witness=[positive[k], negative[j]],
    )


def minimum_design(dist, selected, offsets, radius):
    """Classify every world under closed boxes of radius r, or prove a conflict."""
    for key in ("single", "pair"):
        best = selected[key]
        if best["radius"] > radius:
            return best["sensors"]
    if selected["all"]["radius"] <= radius:
        return None
    possible = np.zeros(dist.shape[1:], dtype=np.uint32)
    for k, d in enumerate(dist):
        possible |= np.where(d > 2 * radius, np.uint32(1 << k), np.uint32(0))
    bits = hitting_set(np.unique(possible))
    if bits is None or np.min(np.max(dist[bits], axis=0)) <= 2 * radius:
        raise ArithmeticError("Incomplete sensor cover")
    return offsets[bits]


def arrival(data, p, n, idx, times, radii):
    """One prefix margin for each measurement time, with all selected channels.

    Compute the max over stations first, then the running max over time. The
    minimum over opposing worlds is taken last. Chunk positives for memory.
    """
    curve = np.full(len(times), np.inf)
    for start in range(0, len(p), 12):
        ids = p[start : start + 12]
        separation = np.zeros((len(ids), len(n), len(times)))
        temp = np.empty_like(separation)
        for i in idx:
            np.subtract(data[ids, None, i, :], data[n, i, :][None, :, :], out=temp)
            np.abs(temp, out=temp)
            np.maximum(temp, separation, out=separation)
        np.maximum.accumulate(separation, axis=2, out=separation)
        np.minimum(curve, separation.min(axis=(0, 1)) / 2, out=curve)
    first = []
    for radius in radii:
        usable = np.flatnonzero(curve > radius)
        first.append(times[usable[0]] if len(usable) else None)
    return dict(curve=curve, first=first)


def analyze(data, labels, offsets, times, probe, radii=RADII):
    """Analyze a finite library of shape (world, instrument, time)."""
    data = np.asarray(data, dtype=float)
    offsets = np.asarray(offsets)
    times = np.asarray(times)
    y = np.asarray(labels)
    radii = np.asarray(radii, dtype=float)
    if (
        data.ndim != 3
        or y.shape != (len(data),)
        or not np.isin(y, [0, 1]).all()
        or not 0 < y.sum() < len(y)
        or not np.isfinite(data).all()
        or offsets.shape != (data.shape[1],)
        or len(np.unique(offsets)) != len(offsets)
        or probe not in offsets
        or times.shape != (data.shape[2],)
        or not len(times)
        or not np.isfinite(times).all()
        or not np.all(np.diff(times) > 0)
        or radii.ndim != 1
        or not np.isfinite(radii).all()
        or np.any(radii < 0)
    ):
        raise ValueError("Require two outcomes and aligned finite sensor histories")
    pos = np.flatnonzero(y)
    neg = np.flatnonzero(y == 0)
    d = np.stack([distances(v, y) for v in data.transpose(1, 0, 2)])
    idx = margins(d)
    idx["probe"] = [int(np.flatnonzero(offsets == probe)[0])]
    summary = {}
    for k, chosen in idx.items():
        item = score_layout(d, chosen, pos, neg, offsets)
        item.update(arrival(data, pos, neg, chosen, times, radii))
        if item["curve"][-1] != item["radius"]:
            raise ArithmeticError("Terminal margin disagrees with distance matrix")
        summary[k] = item
    choices = [minimum_design(d, summary, offsets, r) for r in radii]
    return dict(times=times, radii=radii, layouts=summary, minimum=choices)
