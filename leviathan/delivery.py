"""Post-test latency sensitivity using the fixed Irish strategy and its forecasts.

Reconstruct which history a delayed feed actually supplies, price a changed
cutoff, and decompose the original gain. No new fits or thresholds here.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from . import amets
from .metrics import blocked_interval
from .records import digest, read, serialize


def impact(packet, local, remote, row):
    stamps, _, _ = remote
    t = packet["time"]
    cfg = row["config"]
    method = cfg["paired"]
    now = packet[method + "_0"]
    full = packet[method + "_5"]
    base = packet[cfg["local"]]
    start = amets.minute(amets.DATES[2])
    calm = packet["calm"]
    y = np.column_stack([amets.outcomes(local, t, k) for k in (30, 60)])
    hs = y[:, 1]
    valid = np.isfinite(hs)
    slots = t[valid] // 30
    initial = packet["time_0"]
    expected = packet["time_5"]

    def compare(estimate, earlier=now):
        difference = (earlier[valid] - hs[valid]) ** 2 - (estimate[valid] - hs[valid]) ** 2
        return [blocked_interval(difference, slots, days=n) for n in (7, 28)]

    def selected(lag, wait):
        # History ends no later than the delivery cutoff. The maximum age
        # test refers to the actual release deadline, not to a stale clock.
        _, time, ok = amets.history(remote, t + wait - lag, start)
        latest = time[:, -1]
        return np.where(ok & (t + wait - latest <= 45), latest, -1)

    def lookup(arrivals):
        matched = np.zeros(len(t), bool)
        result = np.empty_like(now)
        for delay in amets.CUTS:
            index = packet[f"time_{delay}"]
            common = index == arrivals
            result[common] = packet[f"{method}_{delay}"][common]
            matched |= common
        result[arrivals == -1] = base[arrivals == -1]
        if not np.all(matched | (arrivals == -1)):
            raise ArithmeticError("The required remote history was not scored previously")
        return result

    def score(series):
        metric = amets.exposure(t, calm, y, series, cfg["thresholds"][method])
        return dict(
            rmse=np.sqrt(np.mean((series[valid] - hs[valid]) ** 2)),
            hits=metric["hits"],
            false=metric["false"],
            unresolved=metric["unresolved"],
            false_per_336=metric["false_per_336"],
        )

    if (
        len(stamps) < 2
        or not np.array_equal(selected(0, 0), initial)
        or not np.array_equal(selected(0, 5), expected)
        or not np.allclose(lookup(expected), full, atol=1e-12, rtol=0)
    ):
        raise ValueError("Could not reproduce the fixed test")
    variants = []
    for lag in range(6):
        result = selected(lag, 5)
        value = lookup(result)
        # Give both the original no-delay comparison and the separately
        # matched replay under the same assumed transmission delay.
        arrivals = selected(lag, 0)
        waiting = lookup(arrivals)
        variants.append(
            dict(
                lag=lag,
                changed=int(np.sum(result != initial)),
                vs_original=compare(value),
                vs_matched=compare(value, waiting),
                immediate=score(waiting),
                delayed=score(value),
            )
        )
    contributions = {}
    for key, mask in [
        ("both_valid", (initial != -1) & (expected != -1) & (initial != expected)),
        ("regained", (initial == -1) & (expected != -1)),
        ("lost", (initial != -1) & (expected == -1)),
        ("same", initial == expected),
    ]:
        keep = valid & mask
        contributions[key] = dict(
            eligible=int(mask.sum()),
            scored=int(keep.sum()),
            contribution=float(
                np.sum((now[keep] - hs[keep]) ** 2 - (full[keep] - hs[keep]) ** 2) / valid.sum()
            ),
        )
    freq, cnt = np.unique(
        (expected - t)[(initial != expected) & (expected != -1)], return_counts=True
    )
    latest = {str(k): int(v) for k, v in zip(freq, cnt, strict=True)}
    subs = {}
    for model in amets.PAIRED:
        subs[model] = compare(full, packet[model + "_0"])
    return dict(
        latest=latest, contributions=contributions, variants=variants, against_immediate=subs
    )


def check(folder, raw):
    table = amets.load(raw)
    test = read(folder / "amets.json")
    if digest(folder / "sealed.json") != test["sha256"]:
        raise ValueError("Missing Irish seal")
    results = {}
    for site in amets.SITES:
        other = next(k for k in amets.SITES if k != site)
        file = folder / (site + ".npz")
        if digest(file) != test["files"][site]:
            raise ValueError("Forecasts changed")
        with np.load(file, allow_pickle=False) as f:
            results[site] = impact(dict(f), table[site], table[other], test["models"][site])
    return dict(status="passed", source=digest(Path(__file__)), sites=results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("raw", type=Path)
    args = p.parse_args()
    print(serialize(check(args.folder, args.raw)))
