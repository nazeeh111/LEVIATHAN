"""A dimensionless language for discovering forecast observables from reports.

Only a dictionary of allowed primitives and explicit operations is interpreted.
Search happens on fit rows. Validation chooses a prefix of a sparse logit path.
"""

from __future__ import annotations

from itertools import combinations_with_replacement

import numpy as np
from scipy.special import expit
from sklearn.linear_model import LogisticRegression

from .metrics import clip, losses

DURATION = 26.6 * 60
GRAVITY = 9.81
SYMBOLS = {
    "N": "ln(1596 / Tz), log expected wave count",
    "B": "ln(Tp / Tz), period ratio, only a proxy for spectrum shape",
    "S": "ln(2π Hs / (g Tz²)), log deep-water steepness proxy",
    "A": "Hmax / Hs, the observed maximum relative height",
    "Z": "2 A² − N, exposure-adjusted maximum",
    "R": "(N + Euler’s constant) / A², inverse tail-scale proxy",
}
OPERATIONS = {
    "last": "latest report",
    "mean": "mean of 12 reports",
    "spread": "standard deviation of 12 reports",
    "drift": "mean of last 3 minus first 3",
    "short": "mean of last 3",
    "shock": "latest minus mean of previous 11",
}


def primitives(past):
    a = np.asarray(past)
    if a.ndim != 3 or a.shape[1:] != (12, 4) or not np.isfinite(a).all() or np.min(a) <= 0:
        raise ValueError("Need positive finite [report, 12, 4] histories")
    h, m, t, p = np.moveaxis(a, 2, 0)
    amp = m / h
    count = np.log(DURATION / t)
    return dict(
        N=count,
        B=np.log(p / t),
        S=np.log(2 * np.pi / GRAVITY * h / t**2),
        A=amp,
        Z=2 * amp**2 - count,
        R=(count + np.euler_gamma) / amp**2,
    )


def aggregate(x, op):
    if op == "last":
        return x[:, -1]
    if op == "mean":
        return x.mean(1)
    if op == "spread":
        return x.std(1)
    if op == "short":
        return x[:, -3:].mean(1)
    if op == "drift":
        return x[:, -3:].mean(1) - x[:, :3].mean(1)
    if op == "shock":
        return x[:, -1] - x[:, :-1].mean(1)
    raise ValueError("Unknown time operator")


def _atoms(past):
    return {
        f"{op}({name})": aggregate(x, op)
        for name, x in primitives(past).items()
        for op in OPERATIONS
    }


def atoms(past):
    if len(past) <= 25000:
        return _atoms(past)
    out = {}
    for start in range(0, len(past), 25000):
        for key, values in _atoms(past[start : start + 25000]).items():
            if key not in out:
                out[key] = np.empty(len(past))
            out[key][start : start + len(values)] = values
    return out


def vocabulary(names):
    """Interactions of standardized dimensionless atoms, commutative duplicates removed."""
    yield from ((name,) for name in names)
    for a, b in combinations_with_replacement(names, 2):
        if a.startswith(("mean(", "last(", "short(")) or b.startswith(
            ("mean(", "last(", "short(")
        ):
            yield a, b


def standardize(data, stats):
    return {
        key: np.clip((data[key] - mean) / scale, -5.0, 5.0)
        for key, (mean, scale) in stats.items()
    }


def term(z, keys):
    if len(keys) == 1:
        return z[keys[0]]
    if len(keys) == 2:
        return z[keys[0]] * z[keys[1]]
    raise ValueError("Unsupported expression")


def predict(past, law):
    a = atoms(past)
    z = standardize(a, law["standardizers"])
    s = np.full(len(past), float(law["bias"]))
    for entry in law["terms"]:
        s += entry["weight"] * term(z, entry["keys"])
    return clip(expit(s))


def discover(fit_x, fit_y, val_x, val_y, *, depth=10, seed=8045):
    """Logistic matching pursuit with a curvature penalty and a frozen selection fold."""
    a, b = atoms(fit_x), atoms(val_x)
    stats = {key: (float(x.mean()), max(float(x.std()), 1e-6)) for key, x in a.items()}
    candidates = list(vocabulary(list(a)))
    za, zb = standardize(a, stats), standardize(b, stats)
    del a, b
    rng = np.random.default_rng(seed)
    # No case-control subsampling. Uniform subsample for dictionary screening only.
    rows = np.sort(rng.choice(len(fit_y), min(len(fit_y), 48000), replace=False))
    zz = {key: value[rows] for key, value in za.items()}
    design = np.empty((len(rows), len(candidates)), dtype=np.float32, order="F")
    for j, c in enumerate(candidates):
        design[:, j] = term(zz, c)
    design -= design.mean(0)
    norm = np.maximum(design.std(0), 1e-4)
    design /= norm
    selected = []
    p = np.full(len(fit_y), np.mean(fit_y))
    path = []
    proposals = []
    for step in range(min(depth, len(candidates))):
        # Greedy score of an unused term against the current training residual.
        resid = (fit_y[rows] - p[rows]).astype(np.float32)
        score = np.abs(resid @ design) / np.sqrt(np.sum(p[rows] * (1 - p[rows])) + 1.0)
        score /= np.array([1.0 + 0.20 * (len(keys) - 1) for keys in candidates])
        score[selected] = -np.inf
        winner = int(score.argmax())
        selected.append(winner)
        proposals.append(
            dict(step=step + 1, keys=candidates[winner], score=float(score[winner]))
        )
        keys = [candidates[j] for j in selected]
        train = np.column_stack([term(za, k) for k in keys])
        valid = np.column_stack([term(zb, k) for k in keys])
        model = LogisticRegression(C=0.1, solver="newton-cholesky", max_iter=60, tol=1e-8).fit(
            train, fit_y
        )
        p = model.predict_proba(train)[:, 1]
        forecast = model.predict_proba(valid)[:, 1]
        path.append(
            dict(
                selection_loss=losses(val_y, forecast).mean(),
                bias=model.intercept_[0],
                terms=[
                    dict(keys=k, weight=w) for k, w in zip(keys, model.coef_[0], strict=True)
                ],
            )
        )
    best = min(path, key=lambda r: r["selection_loss"] + 2e-6 * len(r["terms"]))
    used = {k for entry in best["terms"] for k in entry["keys"]}
    law = {**best, "standardizers": {k: v for k, v in stats.items() if k in used}}
    report = dict(
        candidates=len(candidates),
        screen_rows=len(rows),
        proposals=proposals,
        depths=[r["selection_loss"] for r in path],
        symbols=SYMBOLS,
        operations=OPERATIONS,
        fit_rate=np.mean(fit_y),
        selection_rate=np.mean(val_y),
    )
    return law, report


def rayleigh(past, threshold=2.0, absolute=None):
    """Narrow-band independent-wave proxy with a persistent count and Hs."""
    count = DURATION / past[:, -1, 2]
    r = threshold if absolute is None else absolute / past[:, -1, 0]
    return clip(-np.expm1(count * np.log1p(-np.exp(-2 * r**2))))


def history_design(past, short=False):
    if len(past) > 25000:
        return np.concatenate(
            [history_design(past[j : j + 25000], short) for j in range(0, len(past), 25000)]
        )
    h, m, t, p = np.moveaxis(past, 2, 0)
    a = m / h
    columns = []
    for x in [np.log(h), np.log(m), np.log(t), np.log(p), a, np.log(p / t), np.log(h / t**2)]:
        if short:
            columns.extend([x[:, -1], x.mean(1), x.std(1), x[:, -1] - x[:, 0]])
        else:
            columns.extend(
                [
                    x[:, -1],
                    x[:, -2],
                    x[:, -3:].mean(1),
                    x.mean(1),
                    x.std(1),
                    x.min(1),
                    x.max(1),
                    x[:, -3:].mean(1) - x[:, :3].mean(1),
                ]
            )
    return np.column_stack(columns).astype(np.float32)


def persistence(past, absolute=None):
    """Persistence score. Map to probability by a training-only logistic model."""
    return past[:, -1, 1] if absolute is not None else past[:, -1, 1] / past[:, -1, 0]


def law_text(law, calibration=(0.0, 1.0)):
    bias, slope = calibration
    terms = " ".join(
        f"{slope * t['weight']:+.5g} × " + " × ".join(f"z[{k}]" for k in t["keys"])
        for t in law["terms"]
    )
    return f"log odds = {bias + slope * law['bias']:.6g} {terms}"


def influence(past, law, calibration):
    """Exact additive decomposition of a calibrated logit for the last issue."""
    bias, slope = calibration
    z = standardize(atoms(past), law["standardizers"])
    parts = {"intercept": float(bias + slope * law["bias"])}
    for t in law["terms"]:
        parts[" × ".join(t["keys"])] = float(slope * t["weight"] * term(z, t["keys"])[-1])
    return parts
