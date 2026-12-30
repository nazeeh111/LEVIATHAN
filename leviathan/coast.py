"""Independent paired-buoy forecast test. See docs/coast-plan.md.

The first pass builds forecasts without assembling a future-label vector on
the protected years. The second pass scores the sealed forecasts by station
and timestamp and reads the held-out target columns for the first time.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .archive import verify
from .metrics import (
    apply_platt,
    blocked_interval,
    budget_thresholds,
    clip,
    episode_score,
    platt,
    scores,
)
from .observations import DAY, EPOCH, parse_stamp
from .records import digest, read, save, serialize
from .workflow import environment

HOME = Path(__file__).parent
FILES = read(HOME / "coast-sources.json")
SITES = ("caloundra", "northmoretonbay")
LOCATION = {
    "caloundra": (-26.8476, 153.1557, 12.0),
    "northmoretonbay": (-26.8985, 153.2788, 35.0),
}
LEADS = (1, 2, 4, 6)
LOCAL = ["persistence", "mean3", "ridge", "trees", "blend"]
PAIRED = ["raw_ridge", "raw_trees", "raw_blend"]
WINDOWS = (
    ("2013-05-01", "2014-01-01"),
    ("2014-01-01", "2014-07-01"),
    ("2014-07-01", "2015-01-01"),
    ("2015-01-01", "2016-01-01"),
    ("2016-01-01", "2017-01-01"),
)
OPTIONS = dict(
    max_iter=70,
    max_leaf_nodes=9,
    max_bins=96,
    min_samples_leaf=100,
    learning_rate=0.065,
    l2_regularization=0.7,
    early_stopping=False,
    random_state=531,
)
ALPHA = 240.0


def slot(stamp):
    return (dt.date.fromisoformat(stamp) - EPOCH).days * DAY


def fetch(raw):
    raw.mkdir(parents=True, exist_ok=True)
    for name, info in FILES.items():
        dst = raw / name
        if not dst.exists():
            with tempfile.NamedTemporaryFile(dir=raw, suffix=".partial", delete=False) as file:
                tmp = Path(file.name)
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
                        "--proto",
                        "=https",
                        "--proto-redir",
                        "=https",
                        "--max-filesize",
                        str(info["bytes"]),
                        info["url"],
                        "--output",
                        str(tmp),
                    ],
                    check=True,
                )
                verify(tmp, info)
                os.link(tmp, dst)
            finally:
                tmp.unlink(missing_ok=True)
        verify(dst, info)


def read_sites(raw):
    start, end = slot(WINDOWS[0][0]), slot(WINDOWS[-1][1])
    data = {k: np.full((end - start, 5), np.nan) for k in SITES}
    seen = {k: set() for k in SITES}
    for file, item in FILES.items():
        station = item["station"]
        with verify(raw / file, item).open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                time = parse_stamp(row["Date/Time"])
                if time is None or not start <= time < end:
                    continue
                if time in seen[station]:
                    raise ValueError(f"Duplicate time at {station}")
                seen[station].add(time)
                h, m, z, p, d = (
                    float(row[k]) if row[k].strip() else np.nan
                    for k in ["Hs", "Hmax", "Tz", "Tp", "Dir_Tp TRUE"]
                )
                if not 0 < h <= m < np.inf:
                    continue
                if not 1 <= z <= 30 or not 1 <= p <= 40:
                    z, p = np.nan, np.nan
                data[station][time - start] = [h, m, z, p, d if 0 <= d <= 360 else np.nan]
    return data


def partition(data, site, idx):
    start, stop = [slot(v) for v in WINDOWS[idx]]
    rows = slice(start - slot(WINDOWS[0][0]), stop - slot(WINDOWS[0][0]))
    return start, data[site][rows], data[SITES[1 - SITES.index(site)]][rows]


def histories(here, away, lead):
    """Only a clock and past values determine eligibility. Missing future values are retained."""
    if here.shape != away.shape or here.ndim != 2 or here.shape[1] != 5 or lead not in LEADS:
        raise ValueError("Check paired histories")
    idx = np.arange(23, len(here) - lead)
    local = here[idx[:, None] - np.arange(11, -1, -1)]
    remote = away[idx[:, None] - np.arange(23, -1, -1)]
    ok = (
        (local[:, -1, 0] >= 0.5)
        & np.isfinite(local[:, :, :4]).all((1, 2))
        & np.isfinite(remote[:, :, :4]).all((1, 2))
    )
    return idx[ok], local[ok], remote[ok]


def travel(source, receiver, direction, tp):
    """Plane-group delay in half hours, signed toward the receiver.

    A peak direction is where waves come FROM. Lateral separation and
    turning rays are not identified by one peak period and direction.
    """
    a, b, depth = LOCATION[source]
    c, d, _ = LOCATION[receiver]
    dx = (d - b) * 111195 * np.cos(np.deg2rad((a + c) / 2))
    dy = (c - a) * 111195
    distance = float(np.hypot(dx, dy))
    q = np.deg2rad(direction)
    aligned = -(np.sin(q) * dx + np.cos(q) * dy) / distance
    omega = 2 * np.pi / tp
    target = omega**2 / 9.81
    k = np.maximum(target, np.sqrt(target / depth))
    for _ in range(8):
        tanh = np.tanh(k * depth)
        k -= (k * tanh - target) / (tanh + k * depth * (1 - tanh**2))
    kd = 2 * k * depth
    ratio = np.where(kd > 80, 0.0, kd / np.sinh(np.minimum(80, kd)))
    cg = 0.5 * omega / k * (1 + ratio)
    return aligned, aligned * distance / (cg * 1800), distance


def age_features(local, other, site, lead, age):
    """Represent a discrepancy at the most plausible already observed departure."""
    source = SITES[1 - SITES.index(site)]
    _, _, z, p, theta = other[:, -1].T
    valid = np.isfinite(theta)
    align, delay, _ = travel(source, site, np.nan_to_num(theta), p)
    align = np.where(valid, align, 0)
    delay = np.where(valid, delay, 0)
    exposure = np.maximum(align, 0) ** 2
    # Time relative to issue of a source observation needed at the target.
    # The newest available source is of age 'age'. Never extrapolate it.
    desired = delay - lead - age
    offset = np.clip(desired, 0, 11)
    a = np.floor(offset).astype(int)
    b = np.minimum(11, a + 1)
    at = np.arange(len(a))
    forecast = (1 - offset + a) * other[at, -1 - a, 0] + (offset - a) * other[at, -1 - b, 0]
    h = local[:, -1, 0]
    inshore = local[:, -3:, 0].mean(1)
    offshore = other[:, -3:, 0].mean(1)
    diff = forecast - h
    balance = offshore - inshore
    growth = offshore - other[:, :3, 0].mean(1)
    energy = (forecast**2 - h**2) / (2 * np.maximum(h, 0.5))
    raw = np.column_stack(
        [
            valid,
            align,
            delay,
            exposure,
            offset,
            np.maximum(0, -desired),
            forecast,
            offshore,
            diff,
            balance,
            energy,
            growth,
            np.log(forecast / h),
            np.log(p / local[:, -1, 3]),
            np.log(z / local[:, -1, 2]),
            np.std(other[:, :, 0], axis=1),
            p,
            z,
            exposure * diff,
            exposure * energy,
            exposure * balance,
            exposure * growth,
            align * growth,
        ]
    )
    if not np.isfinite(raw).all():
        raise ValueError("Nonfinite propagation features")
    return raw


def local_design(past):
    h, m, z, p, d = past.transpose(2, 0, 1)
    angle = np.deg2rad(np.nan_to_num(d))
    observed = np.isfinite(d)
    features = [
        h,
        m,
        z,
        p,
        np.log(h),
        np.log(p / z),
        m / h,
        h / z**2,
        np.sin(angle) * observed,
        np.cos(angle) * observed,
        observed.astype(float),
    ]
    # Give the local predictors all lags and the same smoothed summaries.
    return np.column_stack(
        [
            v
            for x in features
            for v in (
                x,
                x.mean(1),
                x.std(1),
                x[:, -3:].mean(1),
                x[:, -3:].mean(1) - x[:, :3].mean(1),
            )
        ]
    )


def design(here, remote, site, lead):
    own = local_design(here)
    paired = np.column_stack([own, local_design(remote[:, -12:])])
    yield "local", own
    yield "raw", paired
    for kind, age in (("transport", 0), ("half_hour", 1), ("six_hours", 12)):
        shifted = remote[:, 12 - age : 24 - age]
        yield kind, np.column_stack([own, age_features(here, shifted, site, lead, age)])


def fit_scale(x, mask, truth, present):
    target = truth[mask] - present[mask]
    reg = make_pipeline(StandardScaler(), Ridge(alpha=ALPHA))
    tree = HistGradientBoostingRegressor(**OPTIONS)
    r = present + reg.fit(x[mask], target).predict(x)
    b = present + tree.fit(x[mask], target).predict(x)
    return np.maximum(0.05, r), np.maximum(0.05, b), np.maximum(0.05, 0.70 * r + 0.30 * b)


def fit_events(x, y, fit, cal):
    results = {}
    for key, model in [
        (
            "direct_logit",
            make_pipeline(
                StandardScaler(), LogisticRegression(C=0.015, max_iter=1000, tol=1e-8)
            ),
        ),
        ("direct_trees", HistGradientBoostingClassifier(**OPTIONS)),
    ]:
        p = model.fit(x[fit], y[fit]).predict_proba(x)[:, 1]
        results[key] = apply_platt(p, platt(y[cal], p[cal]))
    return results


def issue(data, site, lead):
    inputs = []
    for part in range(len(WINDOWS)):
        start, local, remote = partition(data, site, part)
        j, h, r = histories(local, remote, lead)
        # The protected future arrays remain unset until every prediction is on disk.
        future = local[j + lead, :2] if part <= 2 else np.full((len(j), 2), np.nan)
        inputs.append((j + start, h, r, future, np.full(len(j), part)))
    t, h, r, y, part = (np.concatenate(parts) for parts in zip(*inputs, strict=True))
    scorable = np.isfinite(y).all(1)
    fit = (part <= 1) & scorable
    cal = (part == 2) & scorable
    test = part >= 3
    truth = y[:, 1] >= 4
    evaluable = lead == 2 and all(np.unique(truth[mask]).size == 2 for mask in (fit, cal))
    point = {"persistence": h[:, -1, 0], "mean3": h[:, -3:, 0].mean(1)}
    probabilities = {}
    for key, x in design(h, r, site, lead):
        ridge, tree, combo = fit_scale(x, fit, y[:, 0], point["persistence"])
        if key in ("raw", "local"):
            prefix = "raw_" if key == "raw" else ""
            point[prefix + "ridge"] = ridge
            point[prefix + "trees"] = tree
            point[prefix + "blend"] = combo
            if evaluable:
                probabilities.update(
                    {prefix + k: v for k, v in fit_events(x, truth, fit, cal).items()}
                )
        else:
            point[key] = combo
    if evaluable:
        for key, v in point.items():
            model = LogisticRegression(C=10.0, max_iter=500, tol=1e-9)
            predictor = -((4.0 / v[:, None]) ** 2)
            probabilities[key] = clip(
                model.fit(predictor[cal], truth[cal]).predict_proba(predictor)[:, 1]
            )
    cutoffs = {k: budget_thresholds(truth[cal], p[cal])["7"] for k, p in probabilities.items()}
    development = {k: np.mean((v[cal] - y[cal, 0]) ** 2) for k, v in point.items()}
    config = dict(
        site=site,
        lead=lead,
        fit=int(fit.sum()),
        calibration=int(cal.sum()),
        calibration_mse=development,
        reference=min(LOCAL, key=development.get),
        methods=list(point),
        cutoffs=cutoffs,
        calibration_events=int(truth[cal].sum()),
    )
    result = dict(
        slot=t[test],
        group=part[test],
        **{k: v[test] for k, v in point.items()},
        **{"p_" + k: v[test] for k, v in probabilities.items()},
    )
    if any(not np.isfinite(v).all() for v in result.values()):
        raise ValueError("Nonfinite issue record")
    return config, result


def score(data, config, record):
    site = config["site"]
    t = record["slot"]
    lead = config["lead"]
    future = data[site][t - slot(WINDOWS[0][0]) + lead, :2]
    mask = np.isfinite(future).all(1)
    truth = future[:, 0]
    losses = {k: (record[k][mask] - truth[mask]) ** 2 for k in config["methods"]}
    years = record["group"][mask]
    methods = {}
    for key, err in losses.items():
        methods[key] = dict(
            rmse=np.sqrt(err.mean()),
            mae=np.sqrt(err).mean(),
            by_year=[np.sqrt(err[years == i].mean()) for i in (3, 4)],
        )
    gains = {
        k: [blocked_interval(value - losses["transport"], t[mask], days=n) for n in (7, 28)]
        for k, value in losses.items()
        if k != "transport"
    }
    selected = config["reference"]
    per_year = np.array(methods[selected]["by_year"]) - np.array(
        methods["transport"]["by_year"]
    )

    def beats(bench):
        return all(v["lower"] > 0 for key in bench for v in gains[key])

    useful = beats([*LOCAL, "six_hours"]) and bool(np.all(per_year > 0))
    hazard = {}
    for k, cut in config["cutoffs"].items():
        y = future[mask, 1] >= 4
        p = record["p_" + k][mask]
        value = scores(y, p, {"7": cut})
        events = episode_score(np.zeros(len(y), int), t[mask], y, p > cut)
        unresolved = int((record["p_" + k][~mask] > cut).sum())
        hazard[k] = dict(
            loss=value["log_loss"],
            average_precision=value["average_precision"],
            brier=value["brier"],
            decision=value["alerts"]["7"],
            episodes=events,
            unresolved=unresolved,
            false_per_week_with_unresolved=336
            * (value["alerts"]["7"]["false"] + unresolved)
            / len(t),
        )
    return dict(
        config=config,
        eligible=len(t),
        scored=int(mask.sum()),
        missing=int((~mask).sum()),
        methods=methods,
        gains_m2=gains,
        sensor_supported=useful,
        representation_supported=useful and beats(PAIRED),
        hazard=hazard,
        events=int((future[mask, 1] >= 4).sum()),
    )


def immutable_inputs():
    return dict(
        env=environment(),
        sources=FILES,
        code={
            name: digest(HOME / (name + ".py"))
            for name in ("coast", "observations", "metrics", "records", "archive")
        },
    )


def seal(raw, out, progress=print):
    inputs = immutable_inputs()
    out.mkdir(exist_ok=True, parents=True)
    if any(out.iterdir()) and not (out / "inputs.json").is_file():
        raise ValueError("Choose an empty directory")
    if (out / "inputs.json").exists():
        if read(out / "inputs.json") != inputs:
            raise ValueError("Inputs changed. Start a new trial.")
    else:
        save(out / "inputs.json", inputs)
    data = read_sites(raw)
    records = {}
    with threadpool_limits(limits=1):
        for site in SITES:
            for lead in (2, 1, 4, 6):
                stem = f"{site}-{lead}"
                path = out / (stem + ".npz")
                rec = out / (stem + ".json")
                if not rec.exists():
                    if path.exists():
                        raise ValueError(f"Uncommitted outputs at {path}")
                    progress(f"Fitting {stem}")
                    config, rows = issue(data, site, lead)
                    if immutable_inputs() != inputs:
                        raise ValueError("Changed trial code during experiment")
                    with path.with_suffix(".partial").open("wb") as f:
                        np.savez_compressed(f, **rows)
                    os.replace(path.with_suffix(".partial"), path)
                    save(rec, dict(config=config, sha256=digest(path)))
                record = read(rec)
                if record["sha256"] != digest(path):
                    raise ValueError(f"Forecast archive changed for {stem}")
                records[stem] = record
                progress(f"Sealed {stem}")
    body = dict(inputs=inputs, records=records)
    seal_path = out / "sealed.json"
    if seal_path.exists() and serialize(read(seal_path)) != serialize(body):
        raise ValueError("Changed sealed study")
    if not seal_path.exists():
        save(seal_path, body)
    return body


def assess(raw, out):
    frozen = read(out / "sealed.json")
    if frozen["inputs"] != immutable_inputs() or len(frozen["records"]) != len(SITES) * len(
        LEADS
    ):
        raise ValueError("Incomplete trial or stale input identity")
    data = read_sites(raw)
    details = {}
    for key, r in frozen["records"].items():
        file = out / (key + ".npz")
        if digest(file) != r["sha256"]:
            raise ValueError(f"Altered forecast for {key}")
        with np.load(file, allow_pickle=False) as f:
            rows = {name: f[name] for name in f.files}
        cfg = r["config"]
        site = cfg["site"]
        if key != f"{site}-{cfg['lead']}":
            raise ValueError("Job label mismatch")
        result = score(data, cfg, rows)
        details[key] = dict(**result, sha256=r["sha256"])
    body = dict(
        sha256=digest(out / "sealed.json"),
        sites=LOCATION,
        distance_m=travel(*SITES, np.array([90.0]), np.array([8.0]))[2],
        sources=FILES,
        models=details,
        options=OPTIONS,
        alpha=ALPHA,
        code_hash=hashlib.sha256(serialize(frozen["inputs"]).encode()).hexdigest(),
    )
    dst = out / "coast.json"
    if dst.exists() and serialize(read(dst)) != serialize(body):
        raise ValueError("Recomputed score differs")
    if not dst.exists():
        save(dst, body)
    return body


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("fetch", "seal", "score"))
    p.add_argument("--raw", type=Path, default=Path("work/raw"))
    p.add_argument("--out", type=Path, default=Path("runs/coast"))
    args = p.parse_args()
    if args.action == "fetch":
        fetch(args.raw)
    elif args.action == "seal":
        print("Frozen jobs", len(seal(args.raw, args.out)["records"]))
    else:
        report = assess(args.raw, args.out)
        for key, r in report["models"].items():
            print(
                key,
                r["scored"],
                r["sensor_supported"],
                r["representation_supported"],
                {k: round(v["rmse"], 5) for k, v in r["methods"].items()},
            )


if __name__ == "__main__":
    main()
