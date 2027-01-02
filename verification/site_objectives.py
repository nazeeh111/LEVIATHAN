"""Recompute all 73,728 design scores from mode numbers, then certify selected spreads.

The prior and variance of measurement errors apply only to the two linear
estimation criteria. Ranking uses floating point. Separate integer enclosures
verify how many conflicts the selected sites actually resolve.
"""

from __future__ import annotations

import json

import numpy as np
from array_limit import quantized
from certify import check
from five_gauges import digest, point, read
from transfer import SOURCE


def geometry():
    modes = np.asarray(read("modes")["modes"], dtype=float)
    kx, ky = np.pi * modes[:, :2].T / 576
    angle = 75 * np.sqrt(9.81 * np.hypot(kx, ky)) + modes[:, 2]
    group = np.eye(10)[np.arange(len(modes)) % 10]

    def coefficients(x, y):
        north = np.cos((y[:, None] - 72) * ky) - np.cos((y[:, None] + 72) * ky)
        east = np.cos(x[:, None] * kx + angle) / np.sqrt(48)
        return (east * north) @ group

    return coefficients


def verify():
    from transfer import digest as file_hash

    observed = read("site-comparison")
    proof = read("five-gauges")
    check(
        observed["source"] == file_hash(SOURCE / "site_comparison.py")
        and observed["pilot"] == file_hash(SOURCE / "twins.py")
        and observed["five"] == digest("five-gauges"),
        "Changed sampling inputs",
    )
    formula = geometry()
    locations = np.asarray(proof["layouts"]["initial"]["sites_mm"]) * 0.001
    basis = formula(*locations.T)
    covariance = np.eye(10) - basis.T @ np.linalg.solve(
        basis @ basis.T + (0.55**2 / 3) * np.eye(5), basis
    )
    count = 384 * 192
    index = np.arange(count)
    x = 3 * (index % 384) - 574.5
    y = 3 * (index // 384) + 1.5
    v = np.vstack([formula(x[i : i + 4096], y[i : i + 4096]) for i in range(0, count, 4096)])
    core = proof["surveys"]["excluded"]["optimistic"]["initial"]["blocked"]
    signs = 1.0 - 2.0 * ((np.asarray(core)[:, :, None] >> np.arange(10)) & 1)
    spreads = np.array([np.ptp(v @ s.T, axis=1) for s in signs])
    radius = spreads.min(axis=0) / 2
    check(len(observed["trials"]) == 2 and observed["points"] == count, "Different comparison")
    details = []
    for row, error in zip(observed["trials"], (0.55, 1.46), strict=True):
        variance = error**2 / 3
        scale = np.einsum("ij,jk,ik->i", v, covariance, v)
        squares = np.einsum("ij,jk,ik->i", v, covariance @ covariance, v)
        metrics = dict(
            variance=np.linalg.norm(v, axis=1) ** 2,
            logdet=np.log((scale + variance) / variance),
            trace=squares / (scale + variance),
            separation=radius,
        )
        nearest = np.min(abs(radius - error))
        check(
            row["error_m"] == error
            and row["accepted"] == int((radius > error).sum())
            and nearest > 1e-6
            and abs(row["nearest_boundary_m"] - nearest) < 1e-9,
            "Different accepted set",
        )
        check(set(row["choices"]) == set(metrics), "Missing score")
        for name, vector in metrics.items():
            selected = row["choices"][name]
            top = vector.max()
            tied = np.flatnonzero(vector >= top - abs(top) * 1e-12)
            i = int(tied[0])
            check(
                selected["index"] == i
                and selected["ties"] == len(tied) == 1
                and selected["site_m"] == [float(x[i]), float(y[i])],
                "Incorrect grid optimum",
            )
            check(
                set(selected["scores"]) == set(metrics)
                and all(
                    abs(score[i] - selected["scores"][k]) < 5.1e-9
                    for k, score in metrics.items()
                ),
                "Different cross-score",
            )
            levels = quantized(point([round(x[i] * 1000), round(y[i] * 1000)]))
            blocked = 0
            for g in core:
                small = max(levels[j][0] for j in g) - min(levels[j][1] for j in g)
                large = max(levels[j][1] for j in g) - min(levels[j][0] for j in g)
                threshold = round(2e6 * error)
                check(small > threshold or large <= threshold, "Uncertain classification")
                blocked += large <= threshold
            check(
                selected["remaining"] == blocked and selected["tied_remaining"] == [blocked],
                "Incorrect failure count",
            )
            details.append([name, i, blocked])
    return dict(sha256=digest("site-comparison"), points=count, selected=details)


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
