"""A coordinate-free phase sensor from heave and horizontal displacement."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .archive import SOURCES, source
from .gauges import rmse, solve, trailing
from .metrics import blocked_interval
from .twins import individual_waves

RATE = 2.56
LOOK = np.array([3, 5, 8, 13, 20, 26, 38, 51, 77])
WINDOW = 1536
DELAY = 154
BLOCK = 4608
WARMUP = 2 * BLOCK + WINDOW + DELAY + 48 + max(LOOK)
METHODS = ("local", "raw_vector", "projection", "delayed")


def read_signal(raw: Path, file):
    values = np.loadtxt(source(raw, file))
    if (
        values.shape[1] != 5
        or not np.isfinite(values).all()
        or np.any(values[:, 1] != 0)
        or not np.allclose(np.diff(values[:, 0]), 1 / RATE, rtol=0, atol=2e-6)
    ):
        raise ValueError("Require complete, uniformly sampled Datawell triplets with status 0")
    return values[:, 2:]


def compass(raw, width=WINDOW):
    """Cosine with the estimated wave direction in horizontal sensor coordinates."""
    z = raw[:, 0]
    xy = raw[:, 1:]
    c = trailing(0.5 * (xy[1:] + xy[:-1]) * np.diff(z)[:, None], width)
    unit = c / np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1.0e-12)
    return np.r_[np.nan, np.sum(xy[1:] * unit, axis=1)]


def channels(raw, method):
    if method == "local":
        return raw[:, :1]
    if method == "raw_vector":
        return raw
    if method not in ("projection", "delayed"):
        raise ValueError("Unknown representation")
    q = compass(raw)
    if method == "delayed":
        q = np.r_[np.full(DELAY, np.nan), q[:-DELAY]]
    return np.column_stack([raw[:, 0], q])


def history(x):
    """A row ending at each current sample, with most recent lag first."""
    return np.lib.stride_tricks.sliding_window_view(x, 48, axis=0).transpose(0, 2, 1)[:, ::-1]


def chunk(x, indices):
    return x[indices - 47].reshape(len(indices), -1)


def normal_equations(x, y, indices):
    p = 48 * x.shape[-1]
    gram = np.zeros((p, p))
    cross = np.zeros((p, len(LOOK)))
    for start in range(0, len(indices), 8192):
        r = indices[start : start + 8192]
        design = chunk(x, r)
        gram += design.T @ design
        cross += design.T @ y[r]
    return gram, cross


def label_matrix(z):
    return z[np.arange(len(z) - max(LOOK))[:, None] + LOOK]


def select(raw, method):
    x = history(channels(raw, method))
    y = label_matrix(raw[:, 0])
    split = int(0.7 * len(raw))
    fit = np.arange(WINDOW + DELAY + 48, split - max(LOOK))
    val = np.arange(split + WINDOW + DELAY + 48, len(y))
    g, c = normal_equations(x, y, fit)
    weights = np.zeros_like(c)
    choices = [None] * len(LOOK)
    best = np.full(len(LOOK), np.inf)
    for lag in (8, 24, 48):
        m = lag * x.shape[-1]
        for alpha in (1.0e-5, 0.001, 0.05):
            w = solve(g[:m, :m], c[:m], alpha)
            mse = np.zeros(len(LOOK))
            for start in range(0, len(val), 10000):
                ids = val[start : start + 10000]
                err = chunk(x, ids)[:, :m] @ w - y[ids]
                mse += np.sum(err**2, 0)
            for h in np.flatnonzero(mse < best):
                weights[:, h] = 0
                weights[:m, h] = w[:, h]
                choices[h] = dict(
                    lag=lag, ridge=alpha, validation_rmse=np.sqrt(mse[h] / len(val))
                )
            best = np.minimum(best, mse)
    return weights, choices


def refit(x, y, start, choices):
    stop = start - max(LOOK)
    rows = np.arange(stop - 2 * BLOCK, stop)
    g, c = normal_equations(x, y, rows)
    w = np.zeros_like(c)
    for h, cfg in enumerate(choices):
        m = cfg["lag"] * x.shape[-1]
        w[:m, h] = solve(g[:m, :m], c[:m, h], cfg["ridge"])
    return w


def apply(raw, method, frozen, ids):
    weights, choices = frozen
    x = history(channels(raw, method))
    y = label_matrix(raw[:, 0])
    fixed = np.empty((len(ids), len(LOOK)))
    updated = np.empty_like(fixed)
    for start in range(0, len(ids), BLOCK):
        idx = ids[start : start + BLOCK]
        z = chunk(x, idx)
        fixed[start : start + len(idx)] = z @ weights
        local = refit(x, y, idx[0], choices)
        updated[start : start + len(idx)] = z @ local
    return fixed, updated


def compare_errors(target, forecasts, ids):
    losses = {key: (target - p) ** 2 for key, p in forecasts.items()}
    comparisons = {}
    for label, mine in (("fixed", "projection"), ("rolling", "projection_rolling")):
        comparisons[label] = {}
        others = ("local", "raw_vector", "delayed", "local_rolling", "raw_vector_rolling")
        for other in others:
            delta = losses[other][:, 3] - losses[mine][:, 3]
            stats = blocked_interval(delta, ids, days=BLOCK // 48, seed=522)
            stats.pop("days")
            comparisons[label][other] = dict(**stats, block_samples=BLOCK)
    return comparisons


def events(z, ids, target, p):
    """Non-overlapping observed waves. Reference ends before the starting crossing."""
    mu = trailing(z, BLOCK)
    second = trailing(z * z, BLOCK)
    hs = 4 * np.sqrt(np.maximum(second - mu**2, 0))
    count = 0
    large = []
    for i, j, height in individual_waves(z):
        if i < ids[0] + LOOK[3] or j > ids[-1] + LOOK[3] or hs[i - 1] <= 0:
            continue
        count += 1
        if height >= 2 * hs[i - 1]:
            large.append(
                dict(first=i, end=j, height=height, hs=hs[i - 1], ratio=height / hs[i - 1])
            )
    elevated = target[:, 3] > hs[ids] / 2
    policy = {}
    for k, pred in p.items():
        calls = pred[:, 3] > hs[ids] / 2
        policy[k] = dict(hits=np.sum(calls & elevated), false=np.sum(calls & ~elevated))
    return dict(complete=count, large=large, high_samples=int(elevated.sum()), policy=policy)


def study(raw: Path, progress=print):
    files = sorted(name for name, s in SOURCES.items() if s["source"] == "orbital")
    fit = read_signal(raw, files[0])
    with threadpool_limits(limits=1):
        progress("Fitting Brisbane February and freezing orientation-invariant filters")
        frozen = {method: select(fit, method) for method in METHODS}
        results = {}
        for file in files[1:]:
            progress(file)
            test = read_signal(raw, file)
            ids = np.arange(WARMUP, len(test) - max(LOOK))
            target = label_matrix(test[:, 0])[ids]
            predictions = {}
            for method in METHODS:
                fixed, online = apply(test, method, frozen[method], ids)
                predictions[method] = fixed
                predictions[method + "_rolling"] = online
            rotated = test.copy()
            theta = 1.017
            rotated[:, 1:] = test[:, 1:] @ np.array(
                [[np.cos(theta), np.sin(theta)], [-np.sin(theta), np.cos(theta)]]
            )
            rotation_error = np.max(np.abs(compass(test)[ids] - compass(rotated)[ids]))
            metrics = {k: rmse(p - target) for k, p in predictions.items()}
            results[file] = dict(
                n=len(ids),
                rotation_error=rotation_error,
                rms_height=rmse(target),
                rmse=metrics,
                events=events(test[:, 0], ids, target, predictions),
                comparisons=compare_errors(target, predictions, ids),
            )
            progress({k: round(float(v[3]), 5) for k, v in metrics.items()})
    success = all(
        r["comparisons"]["fixed"][other]["lower"] > 0
        for key, r in results.items()
        if key.startswith("tweed")
        for other in ["local", "raw_vector"]
    )
    return dict(
        settings={k: v[1] for k, v in frozen.items()},
        train=files[0],
        test=results,
        sample_rate=RATE,
        leads_s=LOOK / RATE,
        primary_index=3,
        transfer=success,
    )
