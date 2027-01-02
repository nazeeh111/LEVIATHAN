"""Compare four one-step design objectives on the same 73,728 pilot positions."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .evidence import CHECKS
from .records import digest, read, save
from .twins import packet, sign_table


def choose(values):
    largest = float(np.max(values))
    return np.flatnonzero(values >= largest - abs(largest) * 1e-12)


def compare():
    sea = packet()
    five = read(CHECKS / "five-gauges.json")
    groups = five["surveys"]["excluded"]["conservative"]["initial"]["blocked"]
    old = np.array(five["layouts"]["initial"]["sites_mm"]) / 1000
    sign = sign_table(sea.groups)
    codes = np.unique(groups)
    nx, ny = np.meshgrid(np.arange(-574.5, 576, 3), np.arange(1.5, 576, 3))
    xy = np.column_stack([nx.ravel(), ny.ravel()])
    basis = np.eye(sea.groups)[sea.group]

    def coefficients(sites):
        return sea.components(sites[:, 0], sites[:, 1], -75)[1] @ basis

    h = coefficients(old)
    covariance = np.linalg.inv(np.eye(sea.groups) + 3 * (h.T @ h) / (0.55**2))
    v = np.vstack([coefficients(batch) for batch in np.array_split(xy, 24)])
    potential = v @ covariance
    offsets = v @ sign[codes].T
    widths = np.array(
        [np.ptp(offsets[:, np.searchsorted(codes, row)], axis=1) for row in groups]
    )
    radius = widths.min(axis=0) * 0.5
    if radius.size != 73728 or not np.all(np.isfinite(radius)):
        raise ValueError("Unexpected pilot field")
    s = (v * potential).sum(1)
    experiments = []
    for error in [0.55, 1.46]:
        noise = error**2 / 3
        scores = dict(
            variance=(v * v).sum(1),
            logdet=np.log1p(s / noise),
            trace=(potential * potential).sum(1) / (s + noise),
            separation=radius,
        )
        rows = {}
        for title, target in scores.items():
            tied = choose(target)
            i = int(tied[0])
            remaining = np.sum(widths[:, tied] <= 2 * error, axis=0)
            rows[title] = dict(
                site_m=xy[i].tolist(),
                index=i,
                ties=len(tied),
                remaining=int(remaining[0]),
                tied_remaining=sorted(set(remaining.tolist())),
                scores={key: round(float(value[i]), 8) for key, value in scores.items()},
            )
        experiments.append(
            dict(
                error_m=error,
                accepted=int((radius > error).sum()),
                nearest_boundary_m=round(float(np.min(np.abs(radius - error))), 10),
                choices=rows,
            )
        )
    return dict(
        points=len(xy),
        trials=experiments,
        source=digest(Path(__file__)),
        five=digest(CHECKS / "five-gauges.json"),
        pilot=digest(Path(__file__).with_name("twins.py")),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() or args.out.is_symlink():
        parser.error("Use a new output file")
    with threadpool_limits(1):
        result = compare()
    save(args.out, result)
    print(args.out)
