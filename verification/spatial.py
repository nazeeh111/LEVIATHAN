"""Separate a change of grid from a change of physical law in state 112.

This post hoc diagnostic compares sampled heights. No raw field data are
required. The linear calculation sums the 96 individual plane waves.
"""

from __future__ import annotations

import json
import math
from decimal import Decimal

import numpy as np

if __package__:
    from . import transfer
else:
    import transfer

require = transfer.require


def linear(key):
    offsets = [Decimal(0)] * 48
    if key != "untreated":
        offsets = list(map(Decimal, transfer.read("decision.json")["commands"]["A"]))
        source = "single-pair" if key == "A1" else "co-design"
        correction = transfer.read(source + ".json")["corrections_ms"]
        for i, ms in correction.items():
            offsets[int(i)] += Decimal(ms) / 1000
    x, y = np.meshgrid(np.arange(156, 181), np.arange(-84, -59))
    t = np.arange(-144, 145) / 8
    space, time = [], []
    for i, (nx, ny, phi, _) in enumerate(transfer.read("modes.json")["modes"]):
        kx, ky = math.pi * nx / 576, math.pi * ny / 576
        w = math.sqrt(9.81 * math.hypot(kx, ky))
        axis = -72 if (112 >> (i % 10)) & 1 else 72
        for direction in (-1, 1):
            space.append(
                kx * x.ravel()
                + direction * ky * (y.ravel() - axis)
                + float(phi)
                + w * float(offsets[i])
            )
            time.append(w * t)
    eta = (np.cos(space).T @ np.cos(time) + np.sin(space).T @ np.sin(time)) / math.sqrt(48)
    heights = []
    for row in eta:
        cuts = np.flatnonzero((row[:-1] <= 0) & (row[1:] > 0)) + 1
        require(len(cuts) >= 2, "No complete wave")
        heights.append(
            max(
                float(np.ptp(row[start:end]))
                for start, end in zip(cuts, cuts[1:], strict=False)
            )
        )
    return np.asarray(heights)


def verify():
    patch = transfer.read("patch.json")
    result = {}
    for j, key in enumerate(("untreated", "A1", "A2")):
        r = patch["records"][6 + j]
        require((r["grid"], r["hz"], r["command"]) == (192, 8, key), "Changed comparison")
        a = linear(key)
        b = np.array(r["height"])
        # Compare only the sampled endpoint. Never round before classifying.
        i = int(b.argmax())
        require(a.max() < 8 and b[312] < 8, "Different centre or linear maximum")
        result[key] = dict(
            center=round(float(a[312]), 8),
            maximum=round(float(a.max()), 8),
            maximum_site=int(a.argmax()),
            cubic_site=i,
            at_cubic_peak=round(float(a[i]), 8),
            spatial_change=round(float(a[i] - a[312]), 8),
            center_shift=round(float(b[312] - a[312]), 8),
            interaction=round(float((b[i] - a[i]) - (b[312] - a[312])), 8),
            exceedances=int((b >= 8).sum()),
        )
    return dict(sha256=transfer.digest(transfer.HERE / "patch.json"), comparisons=result)


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
