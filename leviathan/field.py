"""Fit, select, calibrate, then test. None of the models sees a location ID."""

from __future__ import annotations

import gc
from pathlib import Path

import numpy as np
from scipy.special import expit
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from . import grammar as g
from .metrics import (
    apply_platt,
    blocked_interval,
    budget_thresholds,
    episode_score,
    losses,
    platt,
    scores,
    shift_null,
)
from .observations import SPLITS, STATIONS, Sample, examples
from .records import save


def split_counts(s: Sample, y):
    return {
        name: dict(rows=int(s.mask(name).sum()), events=int(y[s.mask(name)].sum()))
        for name in SPLITS
    }


def logistic(x, y, train, out):
    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(C=0.2, tol=1.0e-7, max_iter=1500, solver="newton-cholesky"),
    )
    return model.fit(x[train], y[train]).predict_proba(x[out])[:, 1]


def boosting(x, y, train, out):
    model = HistGradientBoostingClassifier(
        max_iter=90,
        max_leaf_nodes=15,
        learning_rate=0.07,
        min_samples_leaf=180,
        l2_regularization=4.0,
        early_stopping=False,
        random_state=8021,
        max_bins=128,
    )
    return model.fit(x[train], y[train]).predict_proba(x[out])[:, 1]


def predictions(s, y, threshold, absolute, progress):
    train, select = s.mask("fit"), s.mask("select")
    out = ~train
    raw = {}
    progress("Generating normalized tail observables")
    law, search = g.discover(s.past[train], y[train], s.past[select], y[select])
    raw["equation"] = g.predict(s.past[out], law)
    progress("Scoring probability baselines")
    raw["climate"] = np.full(out.sum(), y[train].mean())
    raw["rayleigh"] = g.rayleigh(s.past[out], threshold, absolute)
    raw["persistence"] = logistic(g.persistence(s.past, absolute)[:, None], y, train, out)
    raw["logistic"] = logistic(g.history_design(s.past, short=True), y, train, out)
    gc.collect()
    progress("Fitting boosted history model")
    raw["boosted"] = boosting(g.history_design(s.past), y, train, out)
    # This compares probability models as trained. No test set chooses a baseline.
    dev = {k: losses(y[select], p[select[out]]).mean() for k, p in raw.items()}
    best = min((k for k in dev if k != "equation"), key=dev.get)
    cal = s.mask("calibrate")
    coefs = {key: platt(y[cal], score[cal[out]]) for key, score in raw.items()}
    probs = {key: apply_platt(score, coefs[key]) for key, score in raw.items()}
    probs["rayleigh_raw"] = raw["rayleigh"]
    cuts = {key: budget_thresholds(y[cal], score[cal[out]]) for key, score in probs.items()}
    model = dict(
        law=law,
        search=search,
        formula=g.law_text(law, coefs["equation"]),
        calibration=coefs,
        thresholds=cuts,
        development_loss=dev,
        reference=best,
    )
    return model, probs


def assess(s, y, model, probs, fold):
    mask = s.mask(fold)
    held = mask[~s.mask("fit")]
    yy = y[mask]
    p = {key: value[held] for key, value in probs.items()}
    metrics = {key: scores(yy, pred, model["thresholds"][key]) for key, pred in p.items()}
    reference = model["reference"]
    delta = losses(yy, p[reference]) - losses(yy, p["equation"])
    stations = s.station[mask]
    slot = s.slot[mask]
    groups = {}
    for label in np.unique(stations):
        m = stations == label
        groups[STATIONS[label]] = dict(
            n=m.sum(),
            events=yy[m].sum(),
            rate=yy[m].mean(),
            gain=delta[m].mean(),
            equation=p["equation"][m].mean(),
            reference=p[reference][m].mean(),
            reference_loss=losses(yy[m], p[reference][m]).mean(),
            equation_loss=losses(yy[m], p["equation"][m]).mean(),
        )
    episodes = {
        k: episode_score(stations, slot, yy, p[k] > model["thresholds"][k]["7"])
        for k in ("equation", reference)
    }
    truth = s.future[mask]
    # A data-driven replay chosen for coverage of an observed event, not as evidence of skill.
    rows = np.flatnonzero(yy)
    index = int(rows[np.argmax(truth[rows, 1])]) if len(rows) else 0
    global_index = np.flatnonzero(mask)[index]
    trace = dict(
        station=STATIONS[stations[index]],
        slot=slot[index],
        past=s.past[global_index],
        target=truth[index],
        label=yy[index],
        p={key: value[index] for key, value in p.items()},
    )
    return dict(
        methods=metrics,
        by_site=groups,
        episodes=episodes,
        intervals=[blocked_interval(delta, slot, d) for d in [7, 14, 28]],
        shift=shift_null(stations, slot, yy, p["equation"]),
        replay=trace,
    )


def benchmark(tables, output: Path, offset=2, threshold=2.0, absolute=None, progress=print):
    """Write an inspectable trial plus exact row-level held-out forecasts."""
    output.mkdir(parents=True, exist_ok=True)
    progress(f"Pairing fixed histories with targets {offset} reports ahead")
    with threadpool_limits(limits=1):
        s = examples(tables, offset)
        y = s.labels(threshold=threshold, absolute=absolute)
        model, probs = predictions(s, y, threshold, absolute, progress)
        save(output / "model.json", model)
        progress("Saved fitted equation, comparator and thresholds. Scoring held-out data")
        held = s.fold >= 3
        np.savez_compressed(
            output / "predictions.npz",
            station=s.station[held],
            slot=s.slot[held],
            fold=s.fold[held],
            future=s.future[held],
            event=y[held],
            **{key: p[held[s.fold != 0]] for key, p in probs.items()},
        )
        results = {k: assess(s, y, model, probs, k) for k in ("later", "transfer", "ireland")}
    passed = all(
        interval["lower"] > 0
        for k in ("transfer", "ireland")
        for interval in results[k]["intervals"]
    )
    data = dict(
        offset=offset,
        relative_threshold=threshold if absolute is None else None,
        absolute_m=absolute,
        model=model,
        counts=split_counts(s, y),
        tests=results,
        replicated_gain=passed,
    )
    save(output / "report.json", data)
    return data


def issue(history, model):
    """Apply the fitted expression without access to labels, locations or future fits."""
    law = model["law"]
    coefs = model["calibration"]["equation"]
    p = float(apply_platt(g.predict(history, law), coefs)[-1])
    parts = g.influence(history, law, coefs)
    if not np.isclose(expit(sum(parts.values())), p, atol=1e-7):
        raise ValueError("Forecast decomposition discrepancy")
    return dict(
        probability=p,
        contributions=parts,
        alerts={k: p > t for k, t in model["thresholds"]["equation"].items()},
    )
