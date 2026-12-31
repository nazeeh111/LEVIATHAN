"""A natural cubic spline can schedule measurements without certifying a wave.

The trial uses SciPy. This portable implementation uses the same natural
boundary conditions, with predicted values rounded to nanometres for ties.
The sampler never treats a prediction as a measurement.
"""

from __future__ import annotations

import math

from .sampling_trial import largest


def select(times, seen):
    """Solve a tridiagonal system and return the next original row index."""
    ids = sorted(seen)
    n = len(ids)
    if n == len(times):
        return None
    h = [float(times[j] - times[i]) / 1e9 for i, j in zip(ids[:-1], ids[1:], strict=True)]
    z = [float(seen[i].z) for i in ids]
    coeff = [0.0] * n
    diff = [0.0] * n
    for i in range(1, n - 1):
        a, b = h[i - 1], h[i]
        den = 2 * (a + b) - a * coeff[i - 1]
        coeff[i] = b / den
        diff[i] = (6 * ((z[i + 1] - z[i]) / b - (z[i] - z[i - 1]) / a) - a * diff[i - 1]) / den
    for i in range(n - 2, 0, -1):
        diff[i] -= coeff[i] * diff[i + 1]
    fitted = [0] * len(times)
    fallback = None
    for k, (i, j) in enumerate(zip(ids[:-1], ids[1:], strict=True)):
        fitted[i] = seen[i].z
        for p in range(i + 1, j):
            v = float(times[p] - times[i]) / float(times[j] - times[i])
            u = 1.0 - v
            bend = ((u * u * u - u) * diff[k] + (v * v * v - v) * diff[k + 1]) * h[k] * h[k] / 6
            fitted[p] = math.floor((u * z[k] + v * z[k + 1]) + bend + 0.5)
            score = math.floor(abs(bend) + 0.5)
            if fallback is None or score > fallback[0]:
                fallback = (score, p)
    fitted[-1] = seen[ids[-1]].z
    _, a, b = largest(fitted)
    choices = []
    if a < b:
        values = [0, *[fitted[i] for i in ids if a <= i < b]]
        p = max(range(a, b), key=fitted.__getitem__)
        q = min(range(a, b), key=fitted.__getitem__)
        if p not in seen:
            choices.append((fitted[p] - max(values), -p))
        if q not in seen:
            choices.append((min(values) - fitted[q], -q))
    return -max(choices)[1] if choices else fallback[1]
