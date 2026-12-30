"""Find dual witnesses. Only probe.py is trusted to check the conclusion."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog


def make(progress=lambda n: None):
    inputs = json.loads(Path(__file__).with_name("modes.json").read_text())
    modes = np.asarray(inputs["modes"], dtype=float)
    wavenumber = 2 * np.pi / 1152
    kx, ky = modes[:, 0] * wavenumber, modes[:, 1] * wavenumber
    omega = np.sqrt(9.81 * np.hypot(kx, ky))
    times = np.arange(-75, -29)
    matrix = (
        4
        / np.sqrt(48)
        * np.sin(72 * ky)
        * np.sin(138 * ky)
        * np.cos(-96 * kx - omega * times[:, None] + modes[:, 2])
    )
    # Minimize the largest possible component of a residual with one compulsory flip.
    active = np.flatnonzero(modes[:, 1] != 8).tolist()
    result = []
    while active:
        old = active[:]
        for j in old:
            progress(j)
            keep = [k for k in active if k != j]
            rows = len(times)
            coeff = np.vstack([matrix[:, keep], -matrix[:, keep]])
            b = np.r_[-matrix[:, j], matrix[:, j]]
            lp = linprog(
                np.r_[np.zeros(len(keep)), 1.0],
                A_ub=np.column_stack((coeff, -np.ones(2 * rows))),
                b_ub=b,
                bounds=[(0.0, 1.0)] * len(keep) + [(0, None)],
                method="highs-ipm",
                options={"time_limit": 12.0, "maxiter": 200},
            )
            if not lp.success:
                continue
            dual = lp.ineqlin.marginals
            v = np.rint(1.0e9 * (dual[rows:] - dual[:rows])).astype(int)
            if not np.any(v):
                continue
            score = v @ matrix
            margin = (score[j] + np.minimum(0, score[keep]).sum()) / np.sum(abs(v))
            if margin > 0.0300005:
                active.remove(j)
                result.append(dict(column=j, weights=v.tolist()))
        print(len(active), "still active", flush=True)
        if old == active:
            break
    return dict(witnesses=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="New path for the proposed witness")
    destination = parser.parse_args().out
    if destination.exists():
        parser.error("Choose a new path. Existing witnesses are never overwritten.")
    candidate = json.dumps(make(), separators=(",", ":"))
    with destination.open("x", encoding="utf8") as file:
        file.write(candidate + "\n")
