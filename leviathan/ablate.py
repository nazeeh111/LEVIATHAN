"""Exploratory ablation after the Irish forecast. No re-selection on test outcomes."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from . import amets
from .metrics import blocked_interval
from .records import digest, read, serialize


def compare_site(tables, site, config, packet):
    inputs = amets.inputs(tables, site)
    time = inputs["t"]
    current = inputs["h"][:, -1, 0]
    initial = amets.joined(inputs, 0)
    later = amets.joined(inputs, 5)
    test = inputs["part"] == 2
    origin = time[test]
    target = amets.outcomes(tables[site], origin, 60)
    y = inputs["target"][:, 1]
    fit = (inputs["part"] == 0) & np.isfinite(y) & initial["ok"]
    valid = np.isfinite(target)
    slots = origin[valid] // 30
    expected_time = origin + 60
    shifted = int(np.count_nonzero(valid & ~np.isin(expected_time, tables[site][0])))
    if not np.array_equal(origin, packet["time"]):
        raise ArithmeticError("Unmatched clocks")
    base = packet[config["local"]]
    fixed = {}
    for cut, raw in [(0, initial), (5, later)]:
        if not np.array_equal(raw["last"][test], packet[f"time_{cut}"]):
            raise ArithmeticError("Wrong remote history")
        available = raw["ok"] & test
        matrix = raw["physical"]
        # The last 16 columns are the reduced remote representation.
        extra = matrix[:, -16:]
        h, z, p = extra[:, :3].T
        if not np.allclose(extra[:, 8], extra[:, 7] - current):
            raise ValueError("Reduced predictors changed")
        clipped = time + 60 - extra[:, 5] >= raw["last"]
        simpler = np.column_stack(
            (inputs["local"], h, z, p, h - current, np.log(h / current), extra[:, [10, 11, 15]])
        )
        fixed[cut] = dict(
            inputs=dict(
                selected=matrix,
                direct=matrix,
                without_direction=simpler,
                latest=np.column_stack((inputs["local"], h)),
            ),
            clipped=int(np.sum(clipped & available)),
            available=int(available.sum()),
            ok=raw["ok"][test],
        )
    runs = {}
    for name, features in fixed[0]["inputs"].items():
        correction = np.zeros_like(current) if name == "direct" else current
        model = make_pipeline(StandardScaler(), Ridge(alpha=amets.ALPHA))
        model.fit(features[fit], (y - correction)[fit])
        error = {}
        for cut, state in fixed.items():
            x = state["inputs"][name][test]
            values = np.maximum(0.05, model.predict(x) + correction[test])
            values = np.where(state["ok"], values, base)
            if name == "selected" and not np.allclose(
                values, packet[f"physical_ridge_{cut}"], rtol=0, atol=1e-10
            ):
                raise ArithmeticError("Directional forecast mismatch")
            error[cut] = (values[valid] - target[valid]) ** 2
        gain = error[0] - error[5]
        reference = (packet["physical_ridge_5"][valid] - target[valid]) ** 2
        runs[name] = dict(
            immediate=np.sqrt(error[0].mean()),
            after=np.sqrt(error[5].mean()),
            waiting=[blocked_interval(gain, slots, days=n) for n in (7, 28)],
            vs_selected=[
                blocked_interval(error[5] - reference, slots, days=n) for n in (7, 28)
            ],
        )
    # Keep only counts. The exploratory replay does not export any row predictions.
    return dict(
        shifted=shifted,
        used=[state["available"] for state in fixed.values()],
        latest=[state["clipped"] for state in fixed.values()],
        comparisons=runs,
    )


def check(folder, raw):
    data = read(folder / "amets.json")
    tables = amets.load(raw)
    reports = {}
    with threadpool_limits(1):
        for site in amets.SITES:
            file = folder / (site + ".npz")
            if digest(file) != data["files"][site]:
                raise ValueError("Changed predictions")
            with np.load(file, allow_pickle=False) as p:
                reports[site] = compare_site(
                    tables, site, data["models"][site]["config"], dict(p)
                )
    return dict(source=digest(Path(__file__)), sites=reports)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("raw", type=Path)
    args = p.parse_args()
    print(serialize(check(args.folder, args.raw)))
