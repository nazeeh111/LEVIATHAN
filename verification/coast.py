"""Reconstruct paired issues and check every model score without LEVIATHAN imports."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[1]
MANIFEST = BASE / "coast-sources.json"
if not MANIFEST.is_file():
    MANIFEST = BASE / "leviathan/coast-sources.json"


def need(value):
    if not value:
        raise ArithmeticError("Coastal evidence failed an independent check")


def matches(value, other):
    need(math.isclose(float(value), float(other), abs_tol=1e-11, rel_tol=1e-10))


def digest(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def index(raw, manifest):
    records = {}
    for name, spec in manifest.items():
        file = raw / name
        need(digest(file) == spec["sha256"])
        rows = records.setdefault(spec["station"], {})
        with file.open(encoding="utf-8-sig", newline="") as source:
            for record in csv.DictReader(source):
                when = dt.datetime.fromisoformat(record["Date/Time"])
                if when.year not in (2015, 2016) or when.minute % 30 != 0 or when.second != 0:
                    continue
                raw_time = (when - dt.datetime(1970, 1, 1)).total_seconds() / 1800
                need(raw_time.is_integer() and raw_time not in rows)
                values = [float(record[x] or "nan") for x in ("Hs", "Hmax", "Tz", "Tp")]
                if 0 < values[0] <= values[1] < np.inf:
                    rows[int(raw_time)] = (when.year, *values)
    return records


def opportunities(local, remote):
    def ok(data):
        return {t for t, (_, _, _, z, p) in data.items() if 1 <= z <= 30 and 1 <= p <= 40}

    inside, other = ok(local), ok(remote)
    for t, (year, h, *_) in sorted(local.items()):
        if h < 0.5 or (t - 23 not in other) or remote[t - 23][0] != year:
            continue
        if all(k in inside for k in range(t - 11, t + 1)) and all(
            k in other for k in range(t - 23, t + 1)
        ):
            yield t


def verify(folder, raw):
    report = json.loads((folder / "coast.json").read_text())
    files = json.loads(MANIFEST.read_text())
    need(files == report["sources"])
    need(digest(folder / "sealed.json") == report["sha256"])
    sealed = json.loads((folder / "sealed.json").read_text())["records"]
    stations = index(raw, files)
    result = {}
    need(len(report["models"]) == len(sealed) == 8)
    for site in stations:
        local = stations[site]
        remote = stations[next(other for other in stations if other != site)]
        eligible = np.array(list(opportunities(local, remote)))
        for step in (1, 2, 4, 6):
            name = site + "-" + str(step)
            path = folder / f"{name}.npz"
            row = report["models"][name]
            need(digest(path) == row["sha256"] == sealed[name]["sha256"])
            need(sealed[name]["config"] == row["config"])
            with np.load(path, allow_pickle=False) as f:
                pred = {key: f[key] for key in f.files}
            endpoints = np.array(
                [(dt.date(yr + 1, 1, 1) - dt.date(1970, 1, 1)).days * 48 for yr in [2015, 2016]]
            )
            ends = np.array([endpoints[local[t][0] - 2015] for t in eligible])
            slots = eligible[eligible + step < ends]
            need(np.array_equal(slots, pred["slot"]))
            valid = np.array([t + step in local for t in slots])
            need(row["eligible"] == len(slots) and row["scored"] == valid.sum())
            hs, mx = np.array([local[t + step][1:3] for t in slots[valid]]).T
            truth = mx >= 4.0
            need(row["events"] == int(truth.sum()))
            for method, est in row["methods"].items():
                residual = hs - pred[method][valid]
                matches(np.mean(abs(residual)), est["mae"])
                matches(np.linalg.norm(residual) / np.sqrt(len(hs)), est["rmse"])
                gain = row["gains_m2"].get(method)
                if gain is not None:
                    improvement = np.mean(residual**2 - (hs - pred["transport"][valid]) ** 2)
                    for record in gain:
                        matches(improvement, record["point"])
            for name2, method in row["hazard"].items():
                q = row["config"]["cutoffs"][name2]
                p = pred["p_" + name2]
                alert = p > q
                correct = valid.copy()
                correct[valid] = truth
                positive = method["decision"]
                need(int((alert & correct).sum()) == positive["hits"])
                need(int((alert & ~correct & valid).sum()) == positive["false"])
                need(int((alert & ~valid).sum()) == method["unresolved"])
                matches(
                    336 * np.sum(alert & ~correct) / len(alert),
                    method["false_per_week_with_unresolved"],
                )
                matches(-np.log(np.where(truth, p[valid], 1 - p[valid])).mean(), method["loss"])
                matches(((truth - p[valid]) ** 2).mean(), method["brier"])
            result[name] = [len(slots), len(hs), int(truth.sum())]
    return dict(status="passed", jobs=result, tested_outputs=sum(a[1] for a in result.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("raw", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.folder, args.raw), indent=2))
