"""Probability scoring and paired uncertainty with whole-time-block resampling."""

from __future__ import annotations

import numpy as np
from scipy.special import expit, logit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score

from .observations import DAY

EPS = 1e-8
BUDGETS = (1, 7, 30)


def clip(p):
    a = np.asarray(p, dtype=float)
    if not np.isfinite(a).all():
        raise ValueError("Non-finite probability")
    return np.clip(a, EPS, 1 - EPS)


def losses(y, p):
    p = clip(p)
    return -np.where(y, np.log(p), np.log1p(-p))


def platt(y, p):
    """Regularized recalibration on a separate period, preserving direction."""
    if np.unique(y).size != 2:
        raise ValueError("Calibration requires events and controls")
    x = logit(clip(p))[:, None]
    fit = LogisticRegression(C=10.0, tol=1e-9).fit(x, y)
    slope = float(fit.coef_[0, 0])
    if slope <= 0 or np.ptp(x) < 1e-10:
        return float(logit(np.mean(y))), 0.0
    return float(fit.intercept_[0]), slope


def apply_platt(p, coef):
    a, b = coef
    return clip(expit(a + b * logit(clip(p))))


def budget_thresholds(y, p):
    """Use strict > to exclude every tie on the first inadmissible score."""
    negatives = np.sort(np.asarray(p)[~np.asarray(y, dtype=bool)])[::-1]
    return {
        str(days): float(negatives[len(y) // (DAY * days)])
        if len(negatives) > len(y) // (DAY * days)
        else 0.0
        for days in BUDGETS
    }


def ratio(a, b):
    return float(a / b) if b else None


def decision(y, p, threshold):
    y = np.asarray(y, dtype=bool)
    alert = p > threshold
    tp = int((alert & y).sum())
    fp = int((alert & ~y).sum())
    fn = int(y.sum()) - tp
    return dict(
        threshold=threshold,
        alerts=tp + fp,
        hits=tp,
        false=fp,
        misses=fn,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        false_per_day=ratio(fp * DAY, len(y)),
    )


def scores(y, p, thresholds):
    y = np.asarray(y, dtype=bool)
    p = clip(p)
    if not len(y) or y.shape != p.shape:
        raise ValueError("Require matched observations and predictions")
    bins = np.array([0.0, 0.0025, 0.005, 0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64, 1.0])
    reliability = []
    for j in range(len(bins) - 1):
        mask = (p >= bins[j]) & (p < bins[j + 1])
        if mask.any():
            reliability.append(
                dict(
                    low=bins[j],
                    high=bins[j + 1],
                    n=mask.sum(),
                    events=y[mask].sum(),
                    reported=p[mask].mean(),
                    observed=y[mask].mean(),
                )
            )
    mixed = y.any() and not y.all()
    return dict(
        n=len(y),
        events=y.sum(),
        rate=y.mean(),
        mean_p=p.mean(),
        log_loss=losses(y, p).mean(),
        brier=((y - p) ** 2).mean(),
        average_precision=average_precision_score(y, p) if mixed else None,
        auc=roc_auc_score(y, p) if mixed else None,
        alerts={k: decision(y, p, t) for k, t in thresholds.items()},
        reliability=reliability,
    )


def blocked_interval(delta, slots, days=7, seed=4201, reps=2500):
    """Paired percentile bootstrap of score differences, clustering sites together."""
    delta = np.asarray(delta)
    if len(delta) != len(slots) or not len(delta) or not np.isfinite(delta).all():
        raise ValueError("Need finite paired scores and time blocks")
    _, index = np.unique(slots // (DAY * days), return_inverse=True)
    n = np.bincount(index)
    sums = np.bincount(index, weights=delta)
    draws = np.random.default_rng(seed).integers(len(n), size=(reps, len(n)))
    values = sums[draws].sum(1) / n[draws].sum(1)
    return dict(
        days=days,
        blocks=len(n),
        point=float(delta.mean()),
        lower=float(np.quantile(values, 0.025)),
        upper=float(np.quantile(values, 0.975)),
    )


def episode_score(stations, slots, y, alert, gap_hours=6):
    """A hit must forecast an actual positive slot. Count episodes and first slots."""
    episodes = hits = first = 0
    for station in np.unique(stations):
        rows = np.flatnonzero((stations == station) & y)
        if not len(rows):
            continue
        order = rows[np.argsort(slots[rows])]
        starts = np.r_[0, np.flatnonzero(np.diff(slots[order]) > gap_hours * 2) + 1]
        episodes += len(starts)
        first += alert[order[starts]].sum()
        hits += np.logical_or.reduceat(alert[order], starts).sum()
    return dict(
        gap_hours=gap_hours,
        episodes=episodes,
        hit_episodes=hits,
        onset_hits=first,
        onset_recall=ratio(first, episodes),
    )


def shift_null(stations, slots, y, p, seed=5237, reps=399):
    """Conditional association diagnostic, circular shifts within each site-year.

    Work on the eligible sequence. Preserve score autocorrelation and prevalence.
    This diagnostic need not be exchangeable under seasonal change.
    """
    from .observations import period

    observed = 0.0
    null = np.zeros(reps)
    rng = np.random.default_rng(seed)
    group = stations.astype(int) * 10000 + period(slots)
    for key in np.unique(group):
        loc = np.flatnonzero(group == key)
        idx = loc[np.argsort(slots[loc])]
        if len(idx) < 2 * 7 * DAY + 1:
            continue
        a = y[idx] - np.mean(y[idx])
        b = logit(clip(p[idx]))
        b -= b.mean()
        cov = np.fft.irfft(np.fft.rfft(a) * np.fft.rfft(b).conj(), n=len(idx))
        observed += cov[0]
        null += cov[rng.integers(7 * DAY, len(a) - 7 * DAY, size=reps)]
    return dict(
        statistic="sum of within-site-year centered outcome × log odds",
        observed=observed,
        null_95=np.quantile(null, 0.95),
        replicates=reps,
        exceedance_fraction=(1 + np.count_nonzero(null >= observed)) / (reps + 1),
    )
