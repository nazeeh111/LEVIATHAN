"""Rebuild Irish eligibility, remote deadlines and outcomes without learner imports."""

from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[1]
MANIFEST = BASE / "amets-sources.json"
if not MANIFEST.is_file():
    MANIFEST = BASE / "leviathan" / "amets-sources.json"


def need(ok):
    if not ok:
        raise ArithmeticError("Irish station replay inconsistent")


def close(x, y):
    need(math.isclose(x, y, abs_tol=1.0e-10, rel_tol=1.0e-10))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def minute(stamp):
    start = dt.datetime(1970, 1, 1, tzinfo=dt.UTC)
    elapsed = dt.datetime.fromisoformat(stamp) - start
    need(elapsed.total_seconds() % 60 == 0)
    return int(elapsed.total_seconds() / 60)


START = minute("2022-03-01T00:00Z")
END = minute("2022-09-01T00:00Z")
APRIL = minute("2022-04-01T00:00Z")


def read(path):
    records = {}
    with path.open(encoding="utf-8-sig") as f:
        stream = csv.DictReader(f)
        units = next(stream)
        need(units["SignificantWaveHeight"] == "cm" and units["time"] == "UTC")
        for row in stream:
            t = minute(row["time"])
            if START <= t < END:
                need(t not in records)
                h = float(row["SignificantWaveHeight"]) * 0.01
                z = float(row["UpcrossPeriod"])
                p = float(row["PeakPeriod"])
                records[t] = (h, 0 < h < math.inf and 1 <= z <= 30 and 1 <= p <= 40)
    return records


def recent(series):
    # Rebuild independently by walking ordered observations until a gap.
    available = {}
    block = []
    for t in sorted(series):
        if block and not 28 <= t - block[-1] <= 32:
            block = []
        block.append(t)
        if len(block) >= 12 and all(series[k][1] for k in block[-12:]):
            available[t] = max(series[k][0] for k in block[-12:])
    return available


def find(series, when):
    for offset in (0, -1, 1, -2, 2):
        if when + offset in series:
            h = series[when + offset][0]
            return h if 0 < h < math.inf else np.nan
    return np.nan


def probability_cost(row, z, key, cfg, calm, early, target):
    score = row["onsets"]
    threshold = cfg["thresholds"][key]
    need(score["threshold"] == threshold)
    called = calm & (z > threshold)
    actual = calm & (early < 3) & (target >= 3)
    valid = np.isfinite(early) & np.isfinite(target)
    need(int(calm.sum()) == score["eligible"])
    need(int((calm & valid).sum()) == score["verified"])
    need(int(actual.sum()) == score["starts"])
    need(int(called.sum()) == score["alerts"])
    need(int((called & actual).sum()) == score["hits"])
    need(int((~called & actual).sum()) == score["misses"])
    need(int((called & valid & ~actual).sum()) == score["false"])
    need(int((called & ~valid).sum()) == score["unresolved"])
    close(336 * int((called & ~actual).sum()) / int(calm.sum()), score["false_per_336"])


def verify_site(site, tables, archive, data):
    local = tables[site]
    remote = tables[next(k for k in tables if k != site)]
    stop = sorted(remote)
    available = recent(remote)
    histories = recent(local)
    clock = [k for k in histories if local[k][0] >= 0.5 and k + 62 < END]
    calm = np.array([histories[k] < 3 for k in clock])
    need(np.array_equal(clock, archive["time"]) and np.array_equal(calm, archive["calm"]))
    early = np.array([find(local, t + 30) for t in clock])
    target = np.array([find(local, t + 60) for t in clock])
    valid = np.isfinite(target)
    n = int(valid.sum())
    need(data["scored"] == n and len(clock) == data["eligible"])
    march = np.asarray(clock) < APRIL
    need(int((valid & march).sum()) == data["march"])
    cfg = data["config"]
    need(cfg["site"] == site)
    paired = cfg["paired"]
    local_methods = data["local"]
    need(len(local_methods) == 6)
    need(cfg["local"] == min(local_methods, key=cfg["calibration_loss"].get))
    need(len(data["deadlines"]) == 5)
    need(paired == min(data["deadlines"]["0"]["models"], key=cfg["calibration_loss"].get))

    def check(name, p, out):
        need(len(p) == len(clock) and np.isfinite(p).all())
        errors = np.abs(target - p)
        close(errors[valid].mean(), out["mae"])
        for mask, code in [
            (valid, "rmse"),
            (valid & march, "march"),
            (valid & ~march, "later"),
        ]:
            close(np.linalg.norm(errors[mask]) / math.sqrt(int(mask.sum())), out[code])
        probability_cost(out, p, name, cfg, calm, early, target)

    for k, out in local_methods.items():
        check(k, archive[k], out)
    time_zero = archive["time_0"]
    for cut in (-30, -5, 0, 5, 10):
        at = []
        for t in clock:
            deadline = t + cut
            i = bisect.bisect_right(stop, deadline) - 1
            ok = i >= 0 and deadline - stop[i] <= 45 and stop[i] in available
            at.append(stop[i] if ok else -1)
        need(np.array_equal(at, archive[f"time_{cut}"]))
        row = data["deadlines"][str(cut)]
        at = np.array(at)
        missing = at < 0
        need(row["fallback"] == int(missing.sum()))
        need(row["changed"] == int((at != time_zero).sum()))
        need(len(row["models"]) == 6)
        for k, out in row["models"].items():
            z = archive[f"{k}_{cut}"]
            check(k, z, out)
            need(np.allclose(z[missing], archive[cfg["local"]][missing]))
            same = at == time_zero
            need(np.allclose(z[same], archive[k + "_0"][same], atol=1e-11, rtol=1e-11))
    keys = {"immediate": 0, "stale": -30, "older": -5, "later": 10}
    anchor = archive[paired + "_5"]
    for method, comparison in data["comparisons"].items():
        other = archive[paired + "_" + str(keys[method]) if method in keys else method]
        gain = ((target - other) ** 2 - (target - anchor) ** 2)[valid]
        for value, days in zip(comparison, (7, 28), strict=True):
            close(value["point"], gain.mean())
            # Independent aggregation before repeating the declared resampling.
            clusters = {}
            for stamp, z in zip(np.asarray(clock)[valid], gain, strict=True):
                clusters.setdefault(int(stamp) // (1440 * days), []).append(z)
            totals = np.array([math.fsum(v) for v in clusters.values()])
            counts = np.array([len(v) for v in clusters.values()])
            draws = np.random.default_rng(4201).integers(len(counts), size=(2500, len(counts)))
            distribution = totals[draws].sum(1) / counts[draws].sum(1)
            need(len(counts) == value["blocks"] and days == value["days"])
            close(value["lower"], np.percentile(distribution, 2.5))
            close(value["upper"], np.percentile(distribution, 97.5))
    return dict(
        eligible=len(clock),
        scored=n,
        deadlines_checked=5 * len(clock),
        methods_scored=36,
        eligible_onsets=int((calm & (early < 3) & (target >= 3)).sum()),
    )


def verify(folder, raw):
    report = json.loads((folder / "amets.json").read_text())
    sources = json.loads(MANIFEST.read_text())
    need(report["sources"] == sources)
    need(report["sha256"] == digest(folder / "sealed.json"))
    records = json.loads((folder / "sealed.json").read_text())["records"]
    tables = {}
    for name, item in sources.items():
        need(digest(raw / name) == item["sha256"])
        tables[item["station"]] = read(raw / name)
    result = {}
    for key in tables:
        row = report["models"][key]
        file = folder / (key + ".npz")
        need(digest(file) == report["files"][key] == records[key]["sha256"])
        need(records[key]["config"] == row["config"])
        with np.load(file, allow_pickle=False) as packet:
            result[key] = verify_site(key, tables, dict(packet), row)
    return dict(status="passed", sites=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("raw", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.folder, args.raw), indent=2))
