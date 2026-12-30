"""Causal phase-resolved, direct multi-step forecasts. No centered filtering."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .archive import source
from .metrics import blocked_interval

HORIZONS = (1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 30, 60)
MAX_LAG = 48
MEAN_BLOCK = 300
SHIFT = 600


def yura(raw: Path):
    a = np.loadtxt(source(raw, "yura87.dat"))
    if (
        a.shape != (85547, 4)
        or not np.array_equal(a[:, 0], np.arange(len(a)))
        or not np.isfinite(a).all()
    ):
        raise ValueError("Expected uninterrupted 1 Hz measurements from three gauges")
    # Columns after time are (-4.93,25.02), (5.80,92.12), (0,0) metres.
    return a[:, [3, 1, 2]]


def trailing(x, width):
    if x.ndim == 1:
        return trailing(x[:, None], width)[:, 0]
    total = np.vstack((np.zeros((1, x.shape[1])), np.cumsum(x, axis=0)))
    means = (total[width:] - total[:-width]) / width
    return np.vstack([np.full((width - 1, x.shape[1]), np.nan), means])


@dataclass(frozen=True)
class Windows:
    index: np.ndarray
    x: np.ndarray
    y: np.ndarray
    scale: np.ndarray
    reference: np.ndarray
    length: int


def windows(raw, delay=0, horizons=HORIZONS):
    if raw.ndim != 2 or raw.shape[1] != 3 or not np.isfinite(raw).all():
        raise ValueError("Expected three complete, synchronized signals")
    if delay < 0 or min(horizons) <= 0:
        raise ValueError("A control delay must be nonnegative and labels strictly future")
    times = np.arange(MEAN_BLOCK + SHIFT, len(raw) - max(horizons))
    means = trailing(raw, MEAN_BLOCK)
    times_by_channel = times[:, None] - np.array([0, delay, delay])
    if times_by_channel.min() < MEAN_BLOCK - 1:
        raise ValueError("Delay too long for the warmup")
    mu = means[times_by_channel, np.arange(3)[None, :]]
    lags = times_by_channel[:, None, :] - np.arange(MAX_LAG)[None, :, None]
    x = raw[lags, np.arange(3)] - mu[:, None, :]
    y = raw[times[:, None] + horizons] - mu[:, None, :]
    scale = np.sqrt(
        np.maximum(1.0e-8, trailing(raw[:, 0] ** 2, MEAN_BLOCK)[times] - mu[:, 0] ** 2)
    )
    return Windows(times, x, y[:, :, 0], scale, mu[:, 0], len(raw))


def ranges(w: Windows):
    # A contiguous 15-minute gap also separates control histories delayed by ten minutes.
    b1 = int(w.length * 0.60)
    b2 = int(w.length * 0.75)
    i = w.index
    return (
        i + max(HORIZONS) < b1,
        (i >= b1 + MEAN_BLOCK + SHIFT) & (i + max(HORIZONS) < b2),
        i >= b2 + MEAN_BLOCK + SHIFT,
    )


def solve(gram, cross, alpha):
    r = alpha * np.trace(gram) / len(gram)
    return np.linalg.solve(gram + r * np.eye(len(gram)), cross)


def causal_filters(w: Windows, channels, progress=lambda msg: None):
    """Select the lag and penalty per horizon on a contiguous validation block."""
    train, validation, test = ranges(w)
    x = w.x[:, :, :channels].reshape(len(w.x), -1)
    gram = x[train].T @ x[train]
    cross = x[train].T @ w.y[train]
    best = np.full(len(HORIZONS), np.inf)
    filters = np.zeros_like(cross)
    choices = [None] * len(HORIZONS)
    valid = x[validation]
    for lag in (8, 20, MAX_LAG):
        m = lag * channels
        for ridge in (1.0e-5, 0.001, 0.03, 0.25):
            weights = solve(gram[:m, :m], cross[:m], ridge)
            errors = np.mean((valid[:, :m] @ weights - w.y[validation]) ** 2, axis=0)
            take = errors < best
            best[take] = errors[take]
            filters[:, take] = 0
            filters[:m, take] = weights[:, take]
            for h in np.flatnonzero(take):
                choices[h] = dict(lag=lag, ridge=ridge)
    fixed = x @ filters
    progress(f"Static {channels}-channel prediction complete")
    # Correct remaining error using local training pairs available at block start.
    # Withhold maximum lead even when the desired horizon is shorter.
    short = x[:, : 20 * channels]
    prediction = fixed.copy()
    first = np.flatnonzero(validation)[0]
    for start in range(first, len(x), 300):
        stop = start - max(HORIZONS)
        begin = max(0, stop - 3600)
        design = short[begin:stop]
        residual = w.y[begin:stop] - fixed[begin:stop]
        adjustment = solve(design.T @ design, design.T @ residual, 0.035)
        prediction[start : start + 300] += short[start : start + 300] @ adjustment
    return fixed, prediction, choices


def rmse(residual):
    return np.sqrt(np.mean(residual**2, axis=0))


def evaluate(raw, progress=print, rate=1.0):
    with threadpool_limits(limits=1):
        data = windows(raw)
        train, val, test = ranges(data)
        single, online_single, one_choice = causal_filters(data, 1, progress)
        multi, online_multi, multi_choice = causal_filters(data, 3, progress)
        control = windows(raw, SHIFT)
        delayed, _, _ = causal_filters(control, 3, progress)
        predictions = {
            "equilibrium": np.zeros_like(data.y),
            "persist": np.broadcast_to(data.x[:, 0, :1], data.y.shape),
            "local": single,
            "array": multi,
            "local_online": online_single,
            "array_online": online_multi,
            "delayed": delayed,
        }
        compare = {}
        for name, pred in predictions.items():
            compare[name] = dict(
                valid_rmse=rmse(pred[val] - data.y[val]),
                test_rmse=rmse(pred[test] - data.y[test]),
            )
        forecast = {}
        for kind in ("local", "array"):
            use = compare[kind + "_online"]["valid_rmse"] < compare[kind]["valid_rmse"]
            forecast[kind] = np.where(use, predictions[kind + "_online"], predictions[kind])
            compare[kind + "_selected"] = dict(
                use_online=use, test_rmse=rmse(forecast[kind][test] - data.y[test])
            )
        y = data.y[test]
        times = data.index[test]
        sq = (forecast["local"][test] - y) ** 2 - (forecast["array"][test] - y) ** 2
        # Ten-minute blocks, treating each second as a tick in the bootstrap.
        intervals = [blocked_interval(d, times, days=600 / 48, seed=9173) for d in sq.T]
        for entry in intervals:
            entry.pop("days")
            entry["seconds"] = 600 / rate
        high = y > 2 * data.scale[test, None]
        tail = {}
        for method, p in forecast.items():
            calls = p[test] > 2 * data.scale[test, None]
            tail[method] = dict(
                positive=high.sum(0),
                calls=calls.sum(0),
                hits=(high & calls).sum(0),
                false=(~high & calls).sum(0),
            )
        return (
            dict(
                horizons=HORIZONS,
                counts=[train.sum(), val.sum(), test.sum()],
                start=int(times[0]),
                end=int(times[-1]),
                array=[[0.0, 0.0], [-4.93, 25.02], [5.8, 92.12]] if rate == 1 else None,
                depth=42.0 if rate == 1 else None,
                sample_rate=rate,
                selection={"local": one_choice, "array": multi_choice},
                models=compare,
                gain_m2=intervals,
                high_samples=tail,
            ),
            data,
            forecast,
        )


def load_window(raw, source_name="yura"):
    if source_name == "yura":
        return yura(raw)
    if source_name != "ewdm":
        raise ValueError("Unknown gauge archive")
    a = np.loadtxt(source(raw, "spot.csv"), delimiter=",")
    stamps = a[:, 3] * 3600 + a[:, 4] * 60 + a[:, 5] + a[:, 6] / 1000
    if (
        a.shape != (54000, 10)
        or not np.isfinite(a).all()
        or np.max(abs(np.diff(stamps) - 0.4)) > 0.002
    ):
        raise ValueError("Expected uninterrupted 2.5 Hz triplets")
    # A different task. The last two predictors are horizontal motions at the same buoy.
    return a[:, [9, 7, 8]]
