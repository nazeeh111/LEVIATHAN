"""Timestamp-aware Irish buoy replay. See docs/amets-plan.md.

The issue pass constructs test histories, fits and seals predictions. Only
the assessment pass looks up the corresponding test targets.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .archive import verify
from .coast import ALPHA, OPTIONS
from .metrics import blocked_interval
from .records import digest, read, save, serialize
from .workflow import environment

ROOT = Path(__file__).parent
FILES = read(ROOT / "amets-sources.json")
SITES = ("amets_a", "amets_b")
DEPTH = {"amets_a": 100.0, "amets_b": 50.0}
CUTS = (-30, -5, 0, 5, 10)
DATES = ("2021-09-01", "2022-01-01", "2022-03-01", "2022-09-01")
FORMS = ("ridge", "trees", "blend")
LOCAL = ("persistence", "mean3", "autoregression", *FORMS)
PAIRED = tuple(prefix + "_" + k for prefix in ("raw", "physical") for k in FORMS)


def minute(when):
    stamp = dt.datetime.fromisoformat(when)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.UTC)
    if stamp.second or stamp.microsecond or stamp.utcoffset() != dt.timedelta():
        raise ValueError("Require UTC minutes")
    return int(stamp.timestamp() // 60)


def fetch(raw):
    raw.mkdir(parents=True, exist_ok=True)
    for name, item in FILES.items():
        file = raw / name
        if not file.exists():
            with tempfile.NamedTemporaryFile(dir=raw, suffix=".partial", delete=False) as f:
                temp = Path(f.name)
            try:
                subprocess.run(
                    [
                        "curl",
                        "-q",
                        "-fsSL",
                        "--retry",
                        "2",
                        "--max-time",
                        "180",
                        "--max-filesize",
                        str(item["bytes"]),
                        "--proto",
                        "=https",
                        "--proto-redir",
                        "=https",
                        "--output",
                        str(temp),
                        item["url"],
                    ],
                    check=True,
                )
                verify(temp, item)
                os.link(temp, file)
            finally:
                temp.unlink(missing_ok=True)
        verify(file, item)


def load(raw):
    tables = {}
    for name, item in FILES.items():
        path = verify(raw / name, item)
        times, records, places = [], [], set()
        with path.open(encoding="utf-8-sig", newline="") as src:
            rows = csv.DictReader(src)
            units = next(rows)
            keys = ("SignificantWaveHeight", "UpcrossPeriod", "PeakPeriod", "PeakDirection")
            if [units[k] for k in ("time", *keys)] != ["UTC", "cm", "s", "s", "degrees_true"]:
                raise ValueError("Unexpected time, distance or angle units")
            for row in rows:
                times.append(minute(row["time"]))
                h, tz, tp, theta = [float(row[k]) for k in keys]
                records.append([h / 100, tz, tp, theta])
                places.add((float(row["latitude"]), float(row["longitude"])))
        if len(places) != 1 or np.any(np.diff(times) <= 0):
            raise ValueError("Station moved or report ordering changed")
        tables[item["station"]] = np.array(times), np.array(records), places.pop()
    return tables


def history(table, times, start):
    """Newest report by each deadline. A missed report does not shift a target."""
    t, x, _ = table
    end = np.searchsorted(t, times, side="right") - 1
    idx = np.maximum(end[:, None] - np.arange(11, -1, -1), 0)
    values = x[idx]
    h, z, p = values[:, :, :3].transpose(2, 0, 1)
    valid = np.isfinite(h) & (h > 0) & (z >= 1) & (z <= 30) & (p >= 1) & (p <= 40)
    gaps = np.diff(t[idx], axis=1)
    last = t[idx[:, -1]]
    ok = (
        (end >= 11)
        & (t[idx[:, 0]] >= start)
        & (last <= times)
        & (times - last <= 45)
        & valid.all(1)
        & ((gaps >= 28) & (gaps <= 32)).all(1)
    )
    return values, t[idx], ok


def outcomes(table, times, offset):
    """Match by clock with at most two minutes of error, independently of row count."""
    t, x, _ = table
    wanted = times + offset
    j = np.searchsorted(t, wanted)
    ahead = np.minimum(j, len(t) - 1)
    earlier = np.maximum(j - 1, 0)
    at = np.where(abs(t[ahead] - wanted) < abs(t[earlier] - wanted), ahead, earlier)
    hs = x[at, 0]
    return np.where((abs(t[at] - wanted) <= 2) & (hs > 0) & np.isfinite(hs), hs, np.nan)


def local_rows(table, part):
    start, end = map(minute, DATES[part : part + 2])
    clock = table[0]
    times = clock[(clock >= start) & (clock + 62 < end)]
    x, _, ok = history(table, times, start)
    ok = ok & (x[:, -1, 0] >= 0.5)
    return times[ok], x[ok]


def features(history):
    h, z, p, theta = history.transpose(2, 0, 1)
    valid = (theta >= 0) & (theta <= 360)
    angle = np.deg2rad(np.where(valid, theta, 0))
    signals = (
        h,
        z,
        p,
        np.log(h),
        np.log(p / z),
        h / z**2,
        np.cos(angle) * valid,
        np.sin(angle) * valid,
        valid.astype(float),
    )
    return np.column_stack(
        [
            a
            for series in signals
            for a in (
                series,
                series.mean(1),
                series.std(1),
                series[:, -3:].mean(1) - series[:, :3].mean(1),
            )
        ]
    )


def separation(source, receiver):
    lat, lon = source
    y, x = receiver
    east = (x - lon) * 111195 * np.cos(np.deg2rad((lat + y) / 2))
    north = (y - lat) * 111195
    return east, north, float(np.hypot(east, north))


def physical(here, remote, times, stamps, geometry, depth):
    """Use only remote observations available by the specified deadline."""
    h, z, p, theta = remote[:, -1].T
    dx, dy, distance = geometry
    valid = (theta >= 0) & (theta <= 360)
    bearing = np.deg2rad(np.where(valid, theta, 0))
    cosine = -(np.sin(bearing) * dx + np.cos(bearing) * dy) * valid / distance
    omega = 2 * np.pi / p
    k = omega**2 / 9.81
    for _ in range(9):
        u = np.tanh(k * depth)
        k -= (k * u - omega**2 / 9.81) / (u + k * depth * (1 - u**2))
    kd = 2 * k * depth
    speed = 0.5 * omega / k * (1 + kd / np.sinh(np.minimum(80, kd)))
    delay = distance * cosine / (60 * speed)
    needed = times + 60 - delay
    # Bracket only within the visible history, clamping to the two ends.
    right = np.clip((stamps < needed[:, None]).sum(1), 1, 11)
    indices = np.arange(len(h))
    a, b = stamps[indices, right - 1], stamps[indices, right]
    fraction = np.clip((needed - a) / (b - a), 0, 1)
    projected = (1 - fraction) * remote[indices, right - 1, 0] + fraction * remote[
        indices, right, 0
    ]
    current = here[:, -1, 0]
    difference = projected - current
    trend = remote[:, -3:, 0].mean(1) - remote[:, :3, 0].mean(1)
    balance = remote[:, -3:, 0].mean(1) - here[:, -3:, 0].mean(1)
    exposure = np.maximum(cosine, 0) ** 2
    return np.column_stack(
        [
            h,
            z,
            p,
            valid,
            cosine,
            delay,
            exposure,
            projected,
            difference,
            np.log(projected / current),
            trend,
            balance,
            exposure * difference,
            exposure * balance,
            exposure * trend,
            remote[:, :, 0].std(1),
        ]
    )


def inputs(tables, site):
    source = next(k for k in SITES if k != site)
    home, other = tables[site], tables[source]
    geometry = separation(other[2], home[2])
    segments = [local_rows(home, part) for part in range(3)]
    t = np.concatenate([v[0] for v in segments])
    h = np.concatenate([v[1] for v in segments])
    part = np.concatenate([np.full(len(v[0]), j) for j, v in enumerate(segments)])
    # The protected rows contain histories only. No outcome lookup is made for them.
    target = np.full((len(t), 2), np.nan)
    for i, offset in enumerate([30, 60]):
        target[part < 2, i] = outcomes(home, t[part < 2], offset)
    return dict(
        site=site,
        home=home,
        other=other,
        depth=DEPTH[source],
        geometry=geometry,
        t=t,
        h=h,
        part=part,
        target=target,
        local=features(h),
    )


def joined(inputs, cutoff):
    t = inputs["t"]
    starts = np.array([minute(stamp) for stamp in DATES])[inputs["part"]]
    r, time, ok = history(inputs["other"], t + cutoff, starts)
    # Invalid rows have no influence on the paired fit and are never issued.
    r[~ok] = inputs["h"][~ok]
    time[~ok] = t[~ok, None] - 30 * np.arange(11, -1, -1)
    geo = physical(inputs["h"], r, t, time, inputs["geometry"], inputs["depth"])
    return dict(
        raw=np.column_stack([inputs["local"], features(r)]),
        physical=np.column_stack([inputs["local"], geo]),
        ok=ok,
        last=np.where(ok, time[:, -1], -1),
    )


def models(x, y, fit):
    ridge = make_pipeline(StandardScaler(), Ridge(alpha=ALPHA))
    tree = HistGradientBoostingRegressor(**OPTIONS)
    return ridge.fit(x[fit], y[fit]), tree.fit(x[fit], y[fit])


def predict(regressors, x, h):
    ridge, tree = regressors
    r = h + ridge.predict(x)
    b = h + tree.predict(x)
    return dict(
        zip(FORMS, (np.maximum(0.05, v) for v in (r, b, 0.7 * r + 0.3 * b)), strict=True)
    )


def rules(y, eligible, scored):
    # Unresolved calibration alerts cost one. A strict threshold excludes
    # all ties at the first score that would overspend the budget.
    neg = np.sort(scored[eligible & ~y])[::-1]
    index = int(eligible.sum() // 336)
    return float(neg[index]) if len(neg) > index else 0.0


def prepare(tables, site):
    data = inputs(tables, site)
    part = data["part"]
    h = data["h"]
    latest = h[:, -1, 0]
    future = data["target"]
    valid = np.isfinite(future[:, 1])
    fit, cal, test = (part == 0) & valid, (part == 1) & valid, part == 2
    delta = future[:, 1] - latest
    loc = dict(persistence=latest, mean3=h[:, -3:, 0].mean(1))
    ar = make_pipeline(StandardScaler(), Ridge(alpha=ALPHA)).fit(h[fit, :, 0], delta[fit])
    loc["autoregression"] = np.maximum(0.05, latest + ar.predict(h[:, :, 0]))
    loc.update(predict(models(data["local"], delta, fit), data["local"], latest))
    loss = {k: float(np.mean((v[cal] - future[cal, 1]) ** 2)) for k, v in loc.items()}
    local = min(LOCAL, key=loss.get)
    fallback = loc[local]
    immediate = joined(data, 0)
    regressors = {
        key: models(immediate[key], delta, fit & immediate["ok"]) for key in ("raw", "physical")
    }

    def forecasts(view):
        answer = {}
        for key, estimators in regressors.items():
            for model, p in predict(estimators, view[key], latest).items():
                answer[key + "_" + model] = np.where(view["ok"], p, fallback)
        return answer

    at_once = forecasts(immediate)
    loss.update({k: float(np.mean((v[cal] - future[cal, 1]) ** 2)) for k, v in at_once.items()})
    paired = min(PAIRED, key=loss.get)
    calm = h[:, :, 0].max(1) < 3
    eligible = (part == 1) & calm
    onset = (future[:, 0] < 3) & (future[:, 1] >= 3)
    scores = {**loc, **at_once}
    config = dict(
        local=local,
        paired=paired,
        site=site,
        distance_m=data["geometry"][-1],
        calibration_loss=loss,
        fit=int(fit.sum()),
        calibration=int(cal.sum()),
        calibration_events=int((eligible & onset).sum()),
        calibration_eligible=int(eligible.sum()),
        thresholds={k: rules(onset, eligible, p) for k, p in scores.items()},
    )
    packet = dict(time=data["t"][test], calm=calm[test], **{k: p[test] for k, p in loc.items()})
    for cut in CUTS:
        view = immediate if cut == 0 else joined(data, cut)
        predictions = at_once if cut == 0 else forecasts(view)
        packet[f"time_{cut}"] = view["last"][test]
        for key, p in predictions.items():
            packet[f"{key}_{cut}"] = p[test]
    return config, packet


def exposure(t, calm, outcome, estimate, threshold):
    good = np.isfinite(outcome).all(1)
    y = (outcome[:, 0] < 3) & (outcome[:, 1] >= 3)
    alert = (estimate > threshold) & calm
    eligible = int(calm.sum())
    hits = int((alert & y).sum())
    false = int((alert & good & ~y).sum())
    unresolved = int((alert & ~good).sum())
    return dict(
        eligible=eligible,
        verified=int((calm & good).sum()),
        starts=int((y & calm).sum()),
        hits=hits,
        misses=int((y & calm & ~alert).sum()),
        false=false,
        unresolved=unresolved,
        alerts=int(alert.sum()),
        false_per_336=336 * (false + unresolved) / eligible,
        threshold=threshold,
        first=int(t[0]),
        last=int(t[-1]),
    )


def score(table, config, packet):
    t = packet["time"]
    future = np.column_stack([outcomes(table, t, k) for k in (30, 60)])
    valid = np.isfinite(future[:, 1])
    slots = t[valid] // 30
    march = t[valid] < minute("2022-04-01")
    current, chosen = config["local"], config["paired"]

    def reduced(series):
        z = series[valid] - future[valid, 1]
        return dict(
            rmse=np.sqrt(np.mean(z**2)),
            mae=abs(z).mean(),
            march=np.sqrt(np.mean(z[march] ** 2)),
            later=np.sqrt(np.mean(z[~march] ** 2)),
        )

    def scores(name, key):
        forecast = packet[name]
        return dict(
            **reduced(forecast),
            onsets=exposure(t, packet["calm"], future, forecast, config["thresholds"][key]),
        )

    local = {k: scores(k, k) for k in LOCAL}
    deadlines = {}
    for cut in CUTS:
        time = packet[f"time_{cut}"]
        ok = time != -1
        if np.any(time[ok] > t[ok] + cut) or np.any(time[ok] <= t[ok] + cut - 46):
            raise ArithmeticError("Ineligible remote time")
        changes = np.count_nonzero(time != packet["time_0"])
        deadlines[str(cut)] = dict(
            ages=np.quantile(t[ok] - time[ok], [0.1, 0.5, 0.9]),
            fallback=int((~ok).sum()),
            changed=changes,
            models={k: scores(f"{k}_{cut}", k) for k in PAIRED},
        )

    def loss(key):
        return (packet[key][valid] - future[valid, 1]) ** 2

    def contrasts(key):
        delta = loss(key) - loss(chosen + "_5")
        return [blocked_interval(delta, slots, days=n) for n in (7, 28)]

    comparison = {k: contrasts(k) for k in LOCAL}
    for label, cut in [("immediate", 0), ("stale", -30), ("older", -5), ("later", 10)]:
        comparison[label] = contrasts(f"{chosen}_{cut}")

    def supported(keys):
        return all(r["lower"] > 0 for k in keys for r in comparison[k])

    return dict(
        config=config,
        eligible=len(t),
        scored=int(valid.sum()),
        march=int(march.sum()),
        local=local,
        deadlines=deadlines,
        comparisons=comparison,
        wait_supported=supported(["immediate"]),
        sensor_supported=supported([*LOCAL, "stale"]),
        reference=local[current]["rmse"],
    )


def specification():
    return dict(
        inputs=FILES,
        env=environment(),
        code={
            k: digest(ROOT / (k + ".py"))
            for k in (
                "amets",
                "coast",
                "metrics",
                "archive",
                "records",
                "observations",
                "workflow",
            )
        },
    )


def immutable(path, value):
    if path.is_symlink() or (path.exists() and serialize(read(path)) != serialize(value)):
        raise ValueError("Existing Irish record differs. Choose a fresh run directory.")
    if not path.exists():
        save(path, value)


def seal(raw, out, progress=print):
    if out.is_symlink():
        raise ValueError("Linked study directory")
    out.mkdir(parents=True, exist_ok=True)
    spec = specification()
    if any(out.iterdir()) and not (out / "inputs.json").is_file():
        raise ValueError("Choose an empty directory or a verified AMETS study")
    tables = load(raw)
    immutable(out / "inputs.json", spec)
    records = {}
    with threadpool_limits(limits=1):
        for site in SITES:
            target = out / (site + ".npz")
            meta = out / (site + ".json")
            if meta.is_symlink() or target.is_symlink():
                raise ValueError("Linked forecast file")
            if not meta.exists():
                if target.exists():
                    raise ValueError(
                        "Unsealed file present. Preserve it and use a new directory."
                    )
                config, packet = prepare(tables, site)
                if spec != specification():
                    raise ValueError("Changed study inputs")
                with target.open("xb") as file:
                    np.savez_compressed(file, **packet)
                immutable(meta, dict(config=config, sha256=digest(target)))
            records[site] = read(meta)
            if digest(target) != records[site]["sha256"]:
                raise ValueError("Predictions changed after sealing")
            progress(f"Checked sealed predictions at {site}")
    immutable(out / "sealed.json", dict(spec=spec, records=records))


def assess(raw, out):
    fixed = out / "sealed.json"
    frozen = read(fixed)
    if frozen["spec"] != specification() or set(frozen["records"]) != set(SITES):
        raise ValueError("Study changed before scoring")
    tables = load(raw)
    models = {}
    files = {}
    for site in SITES:
        item = frozen["records"][site]
        path = out / (site + ".npz")
        if (
            path.is_symlink()
            or digest(path) != item["sha256"]
            or item["config"]["site"] != site
        ):
            raise ValueError("Predictions differ from sealed choices")
        with np.load(path, allow_pickle=False) as saved:
            packet = {k: saved[k] for k in saved.files}
        models[site] = score(tables[site], item["config"], packet)
        files[site] = item["sha256"]
    outcome = dict(models=models, sources=FILES, files=files, sha256=digest(fixed))
    immutable(out / "amets.json", outcome)
    return outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("fetch", "seal", "score"))
    parser.add_argument("--raw", type=Path, default=Path("work/raw"))
    parser.add_argument("--out", type=Path, default=Path("runs/amets"))
    args = parser.parse_args()
    if args.action == "fetch":
        fetch(args.raw)
    elif args.action == "seal":
        seal(args.raw, args.out)
    else:
        body = assess(args.raw, args.out)
        for name, row in body["models"].items():
            model = row["config"]["paired"]
            print(
                name,
                model,
                row["reference"],
                [row["deadlines"][str(c)]["models"][model]["rmse"] for c in CUTS],
            )


if __name__ == "__main__":
    main()
