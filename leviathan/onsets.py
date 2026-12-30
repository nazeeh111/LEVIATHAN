"""A separate storm-onset experiment. See docs/onsets-plan.md for the frozen policy."""

from __future__ import annotations

import csv
import datetime as dt

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from threadpoolctl import threadpool_limits

from .archive import SOURCES, source
from .field import boosting, logistic
from .grammar import DURATION, history_design
from .metrics import apply_platt, blocked_interval, clip, losses, platt, ratio, scores
from .observations import DAY, EPOCH, STATIONS, parse_stamp, past_windows, period
from .records import save

GROUPS = ("estimate", "calibrate", "budget", "early", "later", "transfer", "ireland")
SLOT_GAP = 2_000_000
THRESHOLD = 4.0


def earlier(raw):
    """The first protocol excluded pre-2005 rows at import. Read 2001–2004 separately."""
    tables = {}
    for name, s in SOURCES.items():
        if s["source"] != "queensland" or s["bytes"] < 10_000_000:
            continue
        data = {}
        conflicts = set()
        with source(raw, name).open(encoding="utf-8-sig", newline="") as file:
            rows = csv.reader(file)
            header = next(rows)
            fields = [header.index(key) for key in ["Hs", "Hmax", "Tz", "Tp"]]
            for row in rows:
                if not row or not "2001" <= row[0][:4] <= "2004":
                    continue
                slot = parse_stamp(row[0])
                if slot is None:
                    continue
                hs, hm, tz, tp = [float(row[f]) if row[f].strip() else np.nan for f in fields]
                if not 0 < hs <= hm < np.inf:
                    continue
                if not (1 <= tz <= 30 and 1 <= tp <= 40):
                    tz, tp = np.nan, np.nan
                value = (hs, hm, tz, tp)
                if slot in data and not np.array_equal(data[slot], value, equal_nan=True):
                    conflicts.add(slot)
                data[slot] = value
        slots = np.asarray(sorted(set(data) - conflicts), dtype=int)
        tables[s["station"]] = (slots, np.asarray([data[i] for i in slots]))
    if set(tables) != set(STATIONS[:3]):
        raise ValueError("Require all three earlier site histories")
    return tables


def subset(st, year):
    if year < 2005:
        return 3
    if year < 2015:
        return 0
    if year == 2015:
        return 1
    if year == 2016:
        return 2
    if st >= 6:
        return 6
    return 4 if st < 3 else 5


def issue_year(slots, x, year):
    """Return all eligible issue indices, any missing follow-up and all observed starts."""
    first = (dt.date(int(year), 1, 1) - EPOCH).days * DAY
    end = (dt.date(int(year) + 1, 1, 1) - EPOCH).days * DAY
    if (
        len(slots) < 13
        or np.any(np.diff(slots) <= 0)
        or slots.min() < first
        or slots.max() >= end
    ):
        raise ValueError("Need a single ordered site-year")
    full = np.full(end - first, np.nan)
    full[slots - first] = x[:, 1]
    # Missing values compare false to both tests, so cannot silently count as calm.
    windows = np.lib.stride_tricks.sliding_window_view(full, 13)
    beginnings = (
        np.flatnonzero(
            (windows[:, -1] >= THRESHOLD) & np.all(windows[:, :12] < THRESHOLD, axis=1)
        )
        + first
        + 12
    )
    j = past_windows(slots, x)
    histories = x[j[:, None] - np.arange(11, -1, -1)]
    ok = (np.max(histories[:, :, 1], axis=1) < THRESHOLD) & (slots[j] + 6 < end)
    j = j[ok]
    future = full[slots[j, None] - first + np.arange(1, 7)]
    complete = np.all(np.isfinite(future), axis=1)
    # If an onset is already observed, a later missing value cannot erase it.
    hits = future >= THRESHOLD
    offset = np.where(hits.any(1), hits.argmax(1) + 1, 0)
    censored = np.any(~np.isfinite(future) & (np.cumsum(hits, axis=1) == 0), axis=1)
    offset[censored] = -1
    return slots[j], histories[ok], future, complete, offset, beginnings


def form(tables, extra):
    batches = []
    starts = {k: [] for k in GROUPS}
    for st, key in enumerate(STATIONS):
        for data in (tables, extra):
            if key not in data:
                continue
            slots, x = data[key]
            years = period(slots)
            for year in np.unique(years):
                lock = years == year
                if lock.sum() < 13:
                    continue
                fold = subset(st, year)
                t, h, f, obs, delta, events = issue_year(slots[lock], x[lock], year)
                starts[GROUPS[fold]].extend(map(int, events + st * SLOT_GAP))
                batches.append(
                    (
                        t.astype(np.int64) + st * SLOT_GAP,
                        h,
                        f,
                        obs,
                        delta,
                        np.full(len(t), fold),
                    )
                )
    arrays = [np.concatenate(col) for col in zip(*batches, strict=True)]
    order = np.argsort(arrays[0])
    return [a[order] for a in arrays], starts


def leaf_cdf(train, U, V, query, cut):
    """Exact difference of conditional empirical CDFs per leaf, strictly below cut."""
    out = np.zeros(len(cut))
    order = np.argsort(train)
    order2 = np.argsort(query)
    rows, begin = np.unique(query[order2], return_index=True)
    for leaf, part in zip(rows, np.split(order2, begin[1:]), strict=True):
        lo, hi = np.searchsorted(train[order], [leaf, leaf + 1])
        group = order[lo:hi] if hi > lo else order
        a = np.searchsorted(np.sort(U[group]), cut[part], side="left")
        b = np.searchsorted(np.sort(V[group]), cut[part], side="left")
        out[part] = (a - b + 0.25) / (len(group) + 0.5)
    return out


def distribution(history, train_years, rel_u, rel_v, query, cut):
    """Use disjoint whole years to grow partitions and estimate leaf distributions."""
    forecasts = []
    for side in (0, 1):
        grow = (train_years % 2) == side
        estimate = ~grow
        model = ExtraTreesRegressor(
            n_estimators=16,
            max_depth=8,
            min_samples_leaf=450,
            max_features=0.8,
            n_jobs=1,
            random_state=729 + side,
        )
        model.fit(history[grow], np.log(np.column_stack([rel_u[grow], rel_v[grow]])))
        for tree in model.estimators_:
            forecasts.append(
                leaf_cdf(
                    tree.apply(history[estimate]),
                    rel_u[estimate],
                    rel_v[estimate],
                    tree.apply(query),
                    cut,
                )
            )
    return clip(np.mean(forecasts, axis=0))


def alerts(slots, delta, prob, threshold):
    candidates = np.flatnonzero(prob > threshold)
    accepted = []
    next_free = -1
    for row in candidates:
        if slots[row] >= next_free:
            accepted.append(row)
            next_free = slots[row] + 12
    idx = np.array(accepted, dtype=int)
    offsets = delta[idx]
    good = idx[offsets >= 2]
    target = slots[good] + delta[good]
    if len(np.unique(target)) != len(target):
        raise ValueError("Cooldown did not ensure unique hits")
    return dict(
        threshold=float(threshold),
        alerts=len(idx),
        hits=len(good),
        false=len(idx) - len(good),
        too_late=int((offsets == 1).sum()),
        unscored=int((offsets < 0).sum()),
        precision=ratio(len(good), len(idx)),
        false_per_week=ratio(7 * DAY * (len(idx) - len(good)), len(slots)),
        offsets=np.bincount(delta[good], minlength=7)[2:7],
    )


def policy(slots, delta, prob):
    """Optimize among score cutoffs with ties and six-hour suppression.

    Earliest available calls maximize the count of equal-length intervals.
    Enlarging the eligible set therefore cannot decrease that total. It can
    lower the false count, so a false-count-only early stop would be invalid.
    """
    if len(slots) == 0 or not np.isfinite(prob).all() or np.any(np.diff(slots) <= 0):
        raise ValueError("Expected ordered, distinct opportunities and finite risks")
    good = delta >= 2
    possible = len(np.unique(slots[good] + delta[good]))
    budget = len(slots) // (DAY * 7)
    cuts = np.r_[np.unique(prob)[::-1], np.nextafter(np.min(prob), -np.inf)]
    best = None
    for q in cuts:
        rule = alerts(slots, delta, prob, q)
        if rule["alerts"] > possible + budget:
            break
        if rule["false"] > budget:
            continue
        if best is None or (rule["hits"], -rule["false"]) > (best["hits"], -best["false"]):
            best = rule
    return best


def study(tables, raw, out, progress=print):
    progress("Building issue opportunities and first exceedances")
    (index, x, future, ok, offset, group), starts = form(tables, earlier(raw))
    years = period(index % SLOT_GAP)
    target = offset >= 2
    train = (group == 0) & ok
    screen = group > 0
    h = x[:, -1, 0]
    u = future[train, 0] / h[train]
    v = future[train].max(1) / h[train]
    test = history_design(x, short=True)
    with threadpool_limits(limits=1):
        progress("Fitting disjoint-year conditional distributions")
        forecasts = {
            "paired_cdf": distribution(
                test[train], years[train], u, v, test[screen], THRESHOLD / h[screen]
            )
        }
        steady = np.exp(
            (DURATION / x[screen, -1, 2]) * np.log1p(-np.exp(-2 * (THRESHOLD / h[screen]) ** 2))
        )
        forecasts["rayleigh"] = clip(steady * (1 - steady**5))
        forecasts["height"] = logistic(h[:, None], target, train, screen)
        forecasts["logistic"] = logistic(test.astype(float), target, train, screen)
        progress("Fitting onset trees")
        forecasts["trees"] = boosting(history_design(x), target, train, screen)
    index, offset, ok, group, target = (a[screen] for a in [index, offset, ok, group, target])
    cal = (group == 1) & ok
    budget = group == 2
    coefs = {key: platt(target[cal], p[cal]) for key, p in forecasts.items()}
    proba = {key: apply_platt(p, coefs[key]) for key, p in forecasts.items()}
    scores_cal = {key: losses(target[cal], p[cal]).mean() for key, p in proba.items()}
    reference = min((key for key in scores_cal if key != "paired_cdf"), key=scores_cal.get)
    rules = {k: policy(index[budget], offset[budget], p[budget]) for k, p in proba.items()}
    results = {}
    for fold in range(3, len(GROUPS)):
        name = GROUPS[fold]
        ids = group == fold
        times = index[ids]
        offsets = offset[ids]
        evaluated = ids & ok
        count = len(starts[name])
        feasible = np.unique(times[offsets >= 2] + offsets[offsets >= 2])
        if not set(feasible) <= set(starts[name]):
            raise ValueError("Onset labels disagree with independent start detection")
        board = {}
        for k, p in proba.items():
            rule = alerts(times, offsets, p[ids], rules[k]["threshold"])
            metrics = scores(target[evaluated], p[evaluated], {})
            board[k] = dict(
                **rule,
                recall=ratio(rule["hits"], count),
                loss=metrics["log_loss"],
                average_precision=metrics["average_precision"],
            )
        delta = losses(target[evaluated], proba[reference][evaluated]) - losses(
            target[evaluated], proba["paired_cdf"][evaluated]
        )
        results[name] = dict(
            onsets=count,
            addressable=len(feasible),
            opportunities=len(times),
            complete=int(evaluated.sum()),
            methods=board,
            intervals=[
                blocked_interval(delta, index[evaluated] % SLOT_GAP, d) for d in (7, 28)
            ],
        )
    challenge = results["early"]
    model = challenge["methods"]["paired_cdf"]
    success = (
        all(row["lower"] > 0 for row in challenge["intervals"])
        and model["false_per_week"] <= 1
        and model["hits"] >= challenge["methods"][reference]["hits"]
    )
    data = dict(
        fit=int(train.sum()),
        calibration=coefs,
        calibration_loss=scores_cal,
        reference=reference,
        rules=rules,
        results=results,
        success=bool(success),
    )
    save(out / "onsets.json", data)
    np.savez_compressed(
        out / "onsets.npz", index=index, offset=offset, complete=ok, group=group, **proba
    )
    return data
