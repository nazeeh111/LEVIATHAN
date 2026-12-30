"""Exact binary robust risk for finite observed or simulated histories.

Class membership is on the *given* worlds, without a learned interpolation.
The graph result holds for any two outcomes and any closed observation boxes.
"""

from __future__ import annotations

from collections import deque

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching
from scipy.spatial.distance import cdist

RADII = np.array(
    [0.0, 0.005, 0.01, 0.015, 0.03, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.75, 1.0]
)


def confusion(labels, calls):
    y, p = np.asarray(labels, bool), np.asarray(calls, bool)
    if y.shape != p.shape or not len(y):
        raise ValueError("Expected paired outcomes and calls")
    hits = int(np.sum(y & p))
    return dict(
        positive=int(y.sum()),
        negative=int((~y).sum()),
        hits=hits,
        misses=int(np.sum(y & ~p)),
        false=int(np.sum(~y & p)),
        correct=int(np.sum(y == p)),
    )


def distances(history, labels, unknown_bias=False):
    """Distances after optionally factoring out an arbitrary per-history datum offset."""
    a = np.asarray(history, dtype=float)
    labels = np.asarray(labels, dtype=bool)
    if a.ndim != 2 or len(labels) != len(a) or not a.shape[1] or not np.isfinite(a).all():
        raise ValueError("Finite observations required")
    if np.all(labels) or not np.any(labels):
        raise ValueError("Need two classes of worlds")
    if not unknown_bias:
        return cdist(a[labels], a[~labels], metric="chebyshev")
    # min_z ||d-z||_infinity = (max(d)-min(d))/2
    return np.stack([np.ptp(v - a[~labels], axis=1) / 2 for v in a[labels]])


def certificate(edges):
    """Produce dual witnesses: disjoint conflicts and an equally small vertex cover."""
    graph = np.asarray(edges, dtype=bool)
    if graph.ndim != 2:
        raise ValueError("Expected opposite-class conflict matrix")
    left, right = graph.shape
    match = maximum_bipartite_matching(csr_matrix(graph), perm_type="column")
    mate = np.full(right, -1, dtype=int)
    paired = np.flatnonzero(match >= 0)
    mate[match[paired]] = paired
    # Reachable by alternating paths starting at unmatched positive worlds.
    seen_left = match < 0
    seen_right = np.zeros(right, dtype=bool)
    queue = deque(np.flatnonzero(seen_left))
    while queue:
        i = queue.popleft()
        for j in np.flatnonzero(graph[i] & ~seen_right):
            if match[i] == j:
                continue
            seen_right[j] = True
            k = mate[j]
            if k >= 0 and not seen_left[k]:
                seen_left[k] = True
                queue.append(k)
    drop_left = ~seen_left
    drop_right = seen_right
    if (
        not graph[paired, match[paired]].all()
        or len(np.unique(match[paired])) != len(paired)
        or np.any(graph[~drop_left][:, ~drop_right])
        or drop_left.sum() + drop_right.sum() != len(paired)
    ):
        raise ArithmeticError("Matching and cover witnesses do not agree")
    return dict(
        matching=np.column_stack([paired, match[paired]]),
        sacrifice_positive=np.flatnonzero(drop_left),
        sacrifice_negative=np.flatnonzero(drop_right),
    )


def frontier(distance, radii=RADII):
    """No missed-world penalty trade-off is hidden behind a single accuracy statistic."""
    if np.any(~np.isfinite(distance)) or np.min(distance) < 0 or np.min(radii) < 0:
        raise ValueError("Need nonnegative distances and radii")
    out = []
    for d in radii:
        edges = distance <= 2 * d
        groups = certificate(edges)
        count = edges.sum(axis=1)
        safe = int((count == 0).sum())
        # A single sacrificed negative can release all positive vertices whose
        # sole neighbor is precisely that negative. No higher-degree vertex fits.
        bonus = int(edges[count == 1].sum(axis=0).max(initial=0))
        out.append(
            dict(
                radius=d,
                min_errors=len(groups["matching"]),
                zero_false=safe,
                one_false=safe + bonus,
                conflicts=int(edges.sum()),
            )
        )
    return dict(
        radius=float(distance.min() / 2),
        positive=distance.shape[0],
        negative=distance.shape[1],
        curve=out,
    )


def robust_readings(positive, negative, readings, noise):
    """Classify by feasibility; return -1 where both classes or neither class fit."""
    if noise < 0:
        raise ValueError("Noise must be nonnegative")
    pos = cdist(readings, positive, metric="chebyshev").min(1) <= noise
    neg = cdist(readings, negative, metric="chebyshev").min(1) <= noise
    return np.where(pos == neg, -1, pos.astype(int))
