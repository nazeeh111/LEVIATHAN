"""A controlled split failure using published overlapping North Sea targets."""

from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.spatial import cKDTree
from threadpoolctl import threadpool_limits

from .archive import source
from .field import logistic
from .metrics import scores

FEATURES = ["H_s", "T_0", "lambda_40", "lambda_30", "nu", "Q_p", "BFI", "r", "v_wind", "p"]


def k14(raw: Path):
    with ZipFile(source(raw, "k14.zip")) as z:
        item = z.getinfo("data/abin_matrix_full_encoded.csv")
        if item.file_size != 195662519:
            raise ValueError("Unexpected K14 payload")
        with z.open(item) as csv:
            keys = csv.readline().decode().strip().split(",")
            indices = [keys.index(k) for k in FEATURES + ["AI_10min"]]
            rows = np.loadtxt(csv, delimiter=",", usecols=indices)
    if len(rows) != 1048575 or not np.isfinite(rows).all():
        raise ValueError("Unexpected K14 matrix")
    return rows


def leakage(data, seed=31537):
    a = data[:, :-1]
    target = data[:, -1]
    label = target >= 2.0
    n = len(label)
    boundary = n * 4 // 5
    rng = np.random.default_rng(seed)
    queries = np.sort(rng.choice(np.arange(boundary, n), 20000, replace=False))
    pool = np.setdiff1d(np.arange(n), queries, assume_unique=True)
    donors = {
        "random": np.sort(rng.choice(pool, 200000, replace=False)),
        "purged": np.sort(rng.choice(boundary - 4096, 200000, replace=False)),
    }
    result = {}
    with threadpool_limits(limits=1):
        for key, rows in donors.items():
            scale = np.maximum(np.std(a[rows], axis=0), 1e-10)
            tree = cKDTree(a[rows] / scale)
            _, near = tree.query(a[queries] / scale, k=10)
            neighbors = rows[near]
            distance = abs(neighbors - queries[:, None])
            p = (np.sum(label[neighbors], 1) + 0.5) / 11
            spectral = logistic(a[:, [FEATURES.index("r")]], label, rows, queries)
            all_features = logistic(a, label, rows, queries)
            result[key] = dict(
                n=len(rows),
                within_128=np.mean(distance.min(1) <= 128),
                nearest_ordinal_distance=np.median(distance[:, 0]),
                predictions={
                    name: scores(label[queries], pred, {})
                    for name, pred in (
                        ("neighbors", p),
                        ("crest_trough", spectral),
                        ("linear", all_features),
                    )
                },
            )
    return dict(
        rows=n,
        positive_rows=label.sum(),
        positive_runs=np.count_nonzero(label & ~np.r_[False, label[:-1]]),
        adjacent=np.corrcoef(target[1:], target[:-1])[0, 1],
        unchanged=np.mean(target[1:] == target[:-1]),
        seed=seed,
        queries=len(queries),
        boundary=boundary,
        embargo=4096,
        features=FEATURES,
        splits=result,
    )


def islands(data, seed=516):
    """Repeat within 128 long strata using the same interior queries in both arms."""
    rng = np.random.default_rng(seed)
    features = data[:, :-1]
    y = data[:, -1] >= 2.0
    width = len(y) // 128
    centered = np.arange(len(y)) % width - width // 2
    keep = np.arange(len(y)) < width * 128
    test = np.flatnonzero((abs(centered) < 512) & (centered % 5 == 0) & keep)
    score = {}
    for label, allowed in (
        ("adjacent", keep.copy()),
        ("blocked", (abs(centered) >= 2048) & keep),
    ):
        allowed[test] = False
        train = np.sort(rng.choice(np.flatnonzero(allowed), 200000, replace=False))
        scale = features[train].std(0)
        near = train[cKDTree(features[train] / scale).query(features[test] / scale, k=10)[1]]
        p = (y[near].sum(1) + 0.5) / 11
        score[label] = dict(
            metrics=scores(y[test], p, {}),
            within_128=(abs(near - test[:, None]).min(1) <= 128).mean(),
            closest_offset=abs(near - test[:, None]).min(),
        )
    return dict(strata=128, width=width, seed=seed, queries=len(test), methods=score)


def run(raw):
    data = k14(raw)
    return {**leakage(data), "islands": islands(data)}
