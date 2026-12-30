"""Chronologically later, site-aware trial sharing information across thresholds."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit
from threadpoolctl import threadpool_limits

from .archive import SOURCES, source
from .field import boosting
from .grammar import atoms, history_design, predict
from .metrics import apply_platt, blocked_interval, budget_thresholds, losses, platt, scores
from .observations import STATIONS, examples, period, read_table
from .records import read, save

CUTS = (1.55, 1.7, 1.85, 1.95, 2.0, 2.1, 2.2)


def extension(raw, tables):
    merged = {}
    audit = {}
    for name, entry in SOURCES.items():
        if entry["source"] != "future":
            continue
        station = entry["station"]
        counts = Counter()
        rows = list(read_table(source(raw, name), "queensland", counts))
        future_slots, values = map(np.asarray, zip(*rows, strict=True))
        if np.any(period(future_slots) != 2019) or station in merged:
            raise ValueError("Expected one fresh file per station in 2019")
        t, x = tables[station]
        use = period(t) >= 2017
        merged[station] = (np.r_[t[use], future_slots], np.vstack([x[use], values]))
        audit[station] = counts
    if set(merged) != set(STATIONS[:6]):
        raise ValueError("Need all six stations")
    return merged, audit


def estimate(x, ratio, cuts=CUTS):
    """Composite logistic objective with threshold-specific intercepts."""
    levels = np.array(cuts)
    y = (ratio[:, None] >= levels).astype(float)
    k = len(levels)
    terms = 2 if k > 1 else 1
    trend = np.column_stack([np.ones(k), levels**2 - 4])[:, :terms]

    def fun(params):
        bias = params[:k]
        beta = params[k:].reshape(terms, x.shape[1])
        logits = bias + x @ beta.T @ trend.T
        err = expit(logits) - y
        value = (np.logaddexp(0.0, logits) - y * logits).sum() + 5.0 * k * np.sum(beta**2)
        grad = (err @ trend).T @ x + 10.0 * k * beta
        return value / y.size, np.r_[err.sum(0), grad.ravel()] / y.size

    start = np.r_[logit(np.clip(y.mean(0), 1.0e-5, 1 - 1.0e-5)), np.zeros(x.shape[1] * terms)]
    result = minimize(
        fun,
        start,
        jac=True,
        method="L-BFGS-B",
        options={"ftol": 1.0e-11, "gtol": 1.0e-7, "maxiter": 400},
    )
    if not result.success:
        raise ArithmeticError(result.message)
    # At r = 2 the threshold slope cancels.
    return dict(
        bias=result.x[list(cuts).index(2.0)],
        slope=result.x[k : k + x.shape[1]],
        iterations=result.nit,
        objective=result.fun,
    )


def trial(raw: Path, tables, field: Path, progress=print):
    selected, audit = extension(raw, tables)
    data = examples(selected)
    years = period(data.slot)
    train, cal, test = (years == year for year in (2017, 2018, 2019))
    future_ratio = data.future[:, 1] / data.future[:, 0]
    y = data.labels()
    site = np.eye(6)[data.station]
    features = atoms(data.past)
    mat = np.column_stack([*features.values(), site])
    avg, scale = mat[train].mean(0), mat[train].std(0)
    z = np.clip((mat - avg) / np.maximum(1.0e-9, scale), -5, 5)
    probs = {}
    estimates = {}
    with threadpool_limits(limits=1):
        for method, levels in [("pooled", CUTS), ("single", (2.0,))]:
            progress(f"Fitting {method}")
            result = estimate(z[train], future_ratio[train], levels)
            estimates[method] = result
            probs[method] = expit(z[~train] @ result["slope"] + result["bias"])
        progress("Fitting competing boosted history model")
        probs["trees"] = boosting(
            np.column_stack([history_design(data.past), site]), y, train, ~train
        )
        original = read(field / "primary" / "model.json")
        probs["frozen"] = predict(data.past[~train], original["law"])
    estimates["variables"] = [*features.keys(), *STATIONS[:6]]
    calibration = {}
    results = {}
    risks = {}
    for method, p in probs.items():
        if method == "frozen":
            coefs = original["calibration"]["equation"]
            thresholds = original["thresholds"]["equation"]
        else:
            coefs = platt(y[cal], p[cal[~train]])
            thresholds = budget_thresholds(y[cal], apply_platt(p[cal[~train]], coefs))
        calibration[method] = coefs
        risks[method] = apply_platt(p[test[~train]], coefs)
        results[method] = scores(y[test], risks[method], thresholds)
    comparisons = {}
    for method in ("single", "trees", "frozen"):
        delta = losses(y[test], risks[method]) - losses(y[test], risks["pooled"])
        comparisons[method] = [blocked_interval(delta, data.slot[test], d) for d in [7, 28]]
    success = all(row["lower"] > 0 for key in ("single", "trees") for row in comparisons[key])
    result = dict(
        audit=audit,
        levels=CUTS,
        estimates=estimates,
        calibration=calibration,
        means=avg,
        scales=scale,
        tests=results,
        gains=comparisons,
        success=success,
        counts=[train.sum(), cal.sum(), test.sum()],
    )
    save(field / "followup.json", result)
    np.savez_compressed(
        field / "followup.npz",
        event=y[test],
        slot=data.slot[test],
        station=data.station[test],
        **risks,
    )
    return result
