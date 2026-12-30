"""Aligned field replays using only inputs timestamped by the UTC issue time."""

from __future__ import annotations

import numpy as np
from threadpoolctl import threadpool_limits

from .clocks import DAYS, DEVICES, EXAMPLES, channels, require
from .metrics import blocked_interval
from .transport import HISTORY, LEADS, RATE, forecasts

ISSUES = np.arange(282, 521, 2)
PRIMARY = 1
DELAY = 8
SCALE = np.array([111_195.0 * np.cos(np.deg2rad(41.6878)), 111_195.0])
ORIGIN = np.array([-9.0545, 41.6878])


def interpolate(t, x, at, valid, cutoff, hold=False):
    """Use no sample after cutoff, even for interpolation or handling a missing fix."""
    ids = np.flatnonzero((t <= cutoff) & valid)
    before = t[ids]
    require(len(ids) > 1 and np.all(np.diff(before) > 0), "Require ordered valid samples")
    require(at[0] >= before[0], "Insufficient history after warm-up")
    right = np.searchsorted(before, at, side="left")
    beyond = right == len(before)
    require(hold or not beyond.any(), "Missing right interpolation bracket")
    right = np.minimum(right, len(before) - 1)
    left = np.maximum(0, right - 1)
    gap = np.where(beyond, at - before[-1], before[right] - before[left])
    values = np.asarray(x[ids]).reshape(len(ids), -1)
    rows = np.column_stack([np.interp(at, before, v) for v in values.T])
    return rows, dict(held=int(beyond.sum()), max_gap=float(gap.max()), last=before[right[-1]])


def history(devices, issue, delay=0, delayed_device=25):
    """Aligned inputs in metres, metres per second and horizontal metres."""
    raw, locations, checks = [], [], []
    for sensor in devices:
        cutoff = issue - (delay if sensor.device == delayed_device else 0)
        grid = cutoff - np.arange(HISTORY, 0, -1) / RATE
        z, report = interpolate(sensor.t, sensor.heave, grid, sensor.stable, cutoff)
        uv, motion = interpolate(
            sensor.velocity_t, sensor.velocity, grid, sensor.valid_velocity, cutoff, hold=True
        )
        good = (sensor.position_t >= grid[0]) & (sensor.position_t <= cutoff)
        good &= sensor.valid_position
        require(np.any(good), "Missing GPS position")
        loc = sensor.location[good].mean(0)
        positions = sensor.position_t[good]
        last = max(report["last"], motion["last"], positions.max())
        require(last <= cutoff, "Future observation")
        locations.append((loc[::-1] - ORIGIN) * SCALE)
        raw.append(np.column_stack((z, uv)))
        checks.append((issue - last, motion["held"], motion["max_gap"], report["max_gap"]))
    return np.stack(raw, axis=1), np.asarray(locations), np.asarray(checks)


def truth(devices, issue):
    """Interpolate verification values only. Keep this call separate from forecasting."""
    return np.column_stack(
        [interpolate(d.t, d.heave, issue + LEADS, d.stable, np.inf)[0][:, 0] for d in devices]
    )


def blocks(delta, width, issues=ISSUES):
    # Resample whole elapsed-time blocks, including all four devices at once.
    r = blocked_interval(delta, issues - issues[0], days=width / 48, seed=981)
    r.pop("days")
    return dict(seconds=width, **r)


def evaluate(target, estimates):
    errors = {k: (x - target) ** 2 for k, x in estimates.items()}
    results = {}
    success = True
    for key, error in errors.items():
        delta = (error - errors["hybrid"])[:, PRIMARY, :].mean(1)
        intervals = [blocks(delta, seconds) for seconds in (30, 60)]
        if key not in ("hybrid", "delayed") and not all(i["lower"] > 0 for i in intervals):
            success = False
        results[key] = dict(
            rmse=np.sqrt(error.mean((0, 2))),
            by_device=np.sqrt(error.mean(0)),
            intervals=intervals,
        )
    return dict(methods=results, improvement=success)


def trial(raw, out, progress=print):
    archive = {}
    reports = []
    with threadpool_limits(limits=1):
        for example in EXAMPLES:
            devices = channels(raw, example)
            rows, checks, positions, actual = [], [], [], []
            for index, issue in enumerate(ISSUES):
                if index % 30 == 0:
                    progress(f"UTC array {example}, origin {index + 1}/{len(ISSUES)}")
                block, xy, audit = history(devices, issue)
                delayed, delayed_xy, control = history(devices, issue, DELAY)
                predictions = forecasts(block, xy)
                predictions["delayed"] = forecasts(delayed, delayed_xy, hybrid_only=True)[
                    "hybrid"
                ]
                rows.append(predictions)
                checks.append([audit, control])
                positions.append(xy)
                actual.append(truth(devices, issue))
            checks = np.array(checks)
            target = np.array(actual)
            estimates = {name: np.stack([row[name] for row in rows]) for name in rows[0]}
            values = {"observed": target, **estimates}
            for key, x in {**values, "timing": checks, "positions": positions}.items():
                archive[f"example{example}_{key}"] = np.asarray(x)
            stats = evaluate(target, estimates)
            reports.append(
                dict(
                    date=DAYS[example][0].isoformat(),
                    hour_utc=DAYS[example][1],
                    n=len(ISSUES) * len(devices),
                    coordinates=np.mean(positions, axis=0),
                    min_headroom=checks[:, :, :, 0].min(),
                    velocity_holds=int(checks[:, 0, :, 1].sum()),
                    max_velocity_gap=checks[:, 0, :, 2].max(),
                    max_heave_gap=checks[:, 0, :, 3].max(),
                    series={k: v[:, PRIMARY] for k, v in values.items()},
                    **stats,
                )
            )
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, issues=ISSUES, leads=LEADS, devices=DEVICES, **archive)
    return dict(
        issues=ISSUES,
        leads=LEADS,
        devices=DEVICES,
        primary_index=PRIMARY,
        examples=reports,
        success=all(r["improvement"] for r in reports),
    )
