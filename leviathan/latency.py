"""Paired field replay separating unavailable samples from misread acquisition times."""

from __future__ import annotations

import numpy as np
from threadpoolctl import threadpool_limits

from .arraytrial import DELAY, ISSUES, PRIMARY, blocks, history, truth
from .clocks import DAYS, DEVICES, EXAMPLES, channels
from .transport import HISTORY, LAGS, LEADS, RATE, empirical, moments, physical, predict

COMMON = ISSUES[ISSUES >= 288]
TRIM = DELAY * RATE


def estimate(block, xy, ages, trim=None):
    """Age-aware hybrid heave predictor. Ages are measured in half-second samples."""
    ages = np.asarray(ages)
    x, xy = np.asarray(block, float), np.asarray(xy, float)
    if (
        ages.ndim != 1
        or not len(ages)
        or not np.issubdtype(ages.dtype, np.integer)
        or ages.min() < 0
        or ages.max() > 60
        or x.shape != (HISTORY, len(ages), 3)
        or xy.shape != (len(ages), 2)
        or not np.isfinite(x).all()
        or not np.isfinite(xy).all()
        or np.min(x.std(0)) < 1e-10
    ):
        raise ValueError("Require 120 s of varying channels and ages of 0 to 60 half-seconds")
    trim = int(ages.max()) if trim is None else trim
    mean = x.mean(0)
    std = x.std(0)
    z = (x - mean) / std
    g = physical(x, xy, ages)
    e = empirical(z, ages, trim)
    p = predict(moments(g, e), z[-LAGS:][::-1].reshape(-1))
    return p * std[:, 0] + mean[:, 0]


def evaluate(truth, reference, blind, aligned, index, issues):
    losses = {
        name: (truth - p) ** 2
        for name, p in [("current", reference), ("uncorrected", blind), ("known_age", aligned)]
    }
    report = {}
    for group, mask in {
        "all": np.ones(len(DEVICES), bool),
        "self": np.arange(len(DEVICES)) == index,
        "neighbors": np.arange(len(DEVICES)) != index,
    }.items():
        subset = {key: x[:, :, mask].mean(axis=2) for key, x in losses.items()}
        gain = subset["uncorrected"][:, PRIMARY] - subset["known_age"][:, PRIMARY]
        report[group] = dict(
            rmse={k: np.sqrt(v.mean(axis=0)) for k, v in subset.items()},
            correction_m2=[blocks(gain, d, issues) for d in (30, 60)],
        )
    return report


def trial(raw, out, progress=print):
    archive = {}
    examples = []
    base = np.zeros(len(DEVICES), int)
    with threadpool_limits(limits=1):
        for burst in EXAMPLES:
            devices = channels(raw, burst)
            all_current = np.array(
                [estimate(*history(devices, t)[:2], base, TRIM) for t in ISSUES]
            )
            actual = np.array([truth(devices, t) for t in ISSUES])
            prefix = f"example{burst}_"
            archive[prefix + "observed"] = actual
            archive[prefix + "current"] = all_current
            matched = {}
            full_25 = None
            for j, target in enumerate(DEVICES):
                progress(f"UTC replay {burst}, holding back sensor {target}")
                origins = ISSUES if target == 25 else COMMON
                ages = base.copy()
                ages[j] = TRIM
                blind = []
                aligned = []
                for t in origins:
                    x, loc, audit = history(devices, t, delay=DELAY, delayed_device=target)
                    if audit[j, 0] < DELAY - 1e-8:
                        raise ArithmeticError("An input arrived after the simulated cutoff")
                    blind.append(estimate(x, loc, base, TRIM))
                    aligned.append(estimate(x, loc, ages, TRIM))
                blind, aligned = np.array(blind), np.array(aligned)
                archive[prefix + f"{target}_uncorrected"] = blind
                archive[prefix + f"{target}_known_age"] = aligned
                keep = len(COMMON)
                matched[str(target)] = evaluate(
                    actual[-keep:],
                    all_current[-keep:],
                    blind[-keep:],
                    aligned[-keep:],
                    j,
                    COMMON,
                )
                if target == 25:
                    full_25 = evaluate(actual, all_current, blind, aligned, j, ISSUES)
            examples.append(
                dict(date=DAYS[burst][0].isoformat(), matched=matched, full_25=full_25)
            )
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out, issues=ISSUES, common=COMMON, leads=LEADS, devices=DEVICES, **archive
    )
    return dict(
        common=COMMON,
        leads=LEADS,
        devices=DEVICES,
        primary_index=PRIMARY,
        training_pairs=HISTORY - LAGS - RATE * max(LEADS) - TRIM,
        delay=DELAY,
        examples=examples,
    )
