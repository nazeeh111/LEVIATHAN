"""Audit elapsed-time joins using two absolute time sources on the SWIFT instruments.

Only the two pinned, same-hour bursts are supported. No local-clock unwrap,
midnight interpolation or assumption about packet delivery order is made here.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
from scipy.io import loadmat

from .archive import SOURCES, source

DEVICES = (22, 23, 24, 25)
EXAMPLES = (1, 2)
TRIM = slice(199, 2700)  # MATLAB rows 200:2700 inclusive
DAYS = {1: (date(2022, 9, 12), 7), 2: (date(2022, 9, 8), 21)}


@dataclass
class Instrument:
    device: int
    ticks: np.ndarray
    t: np.ndarray
    gps_check: np.ndarray
    heave: np.ndarray
    stable: np.ndarray
    velocity_t: np.ndarray
    velocity: np.ndarray
    valid_velocity: np.ndarray
    position_t: np.ndarray
    location: np.ndarray
    valid_position: np.ndarray


def require(ok, message):
    if not ok:
        raise ValueError(message)


def lift(ticks, anchors, absolute):
    """Translate integer microseconds using a UTC anchor available by each sample."""
    idx = np.searchsorted(anchors, ticks, side="right") - 1
    require(idx.min() >= 0 and np.all(np.diff(anchors) > 0), "Need prior ordered anchors")
    lag = ticks - anchors[idx]
    require(lag.max() <= 250000, "UTC association gap")
    return absolute[idx] + lag


def instrument(raw, example, device):
    name = next(k for k in SOURCES if k.startswith(f"ExampleData{example}_SWIFT{device}_"))
    fields = loadmat(source(raw, name), simplify_cells=True)["sbgData"]
    clock, z = fields["UtcTime"], fields["ShipMotion"]
    pos, vel = fields["GpsPos"], fields["GpsVel"]
    day, hour = DAYS[example]
    for key, expect in zip(
        ["year", "month", "day", "hour"], [day.year, day.month, day.day, hour], strict=True
    ):
        require(np.all(clock[key][198:2700] == expect), f"Bad UTC {key}")
    # Use only the final anchor before the start and the checked burst itself.
    prev = slice(198, 2700)
    flags = clock["clock_status"][prev].astype(int)
    require(np.all(np.isin(flags, [165, 167])), "Unexpected clock flags")
    anchors = clock["time_stamp"][prev].astype(np.int64)
    absolute = (
        clock["min"][prev].astype(np.int64) * 60000000
        + clock["sec"][prev].astype(np.int64) * 1000000
        + np.rint(clock["nanosec"][prev] / 1000).astype(np.int64)
    )
    ticks = z["time_stamp"][TRIM].astype(np.int64)
    time = lift(ticks, anchors, absolute)
    require(np.all(np.diff(time) > 0), "Non-monotone heave UTC")
    # GPS week starts Sunday. GPS led UTC by 18 s in September 2022.
    hour_gps = (((day.weekday() + 1) % 7) * 86400 + hour * 3600 + 18) * 1000000

    def gps(field):
        return field["gps_tow"][TRIM].astype(np.int64) * 1000 - hour_gps

    check = gps(vel) + (ticks - vel["time_stamp"][TRIM].astype(np.int64))
    for field in (pos, vel, clock):
        converted = lift(field["time_stamp"][TRIM].astype(np.int64), anchors, absolute)
        require(np.max(abs(gps(field) - converted)) <= 1100, "GPS and UTC disagree")
    require(np.max(abs(time - check)) <= 1100, "GPS-only heave check failed")
    # Do not ask an uninitialized heave filter to predict or certify a measurement.
    anchor = np.searchsorted(anchors, ticks, side="right") - 1
    stable = ((z["heave_status"][TRIM] & 1) == 1) & (flags[anchor] == 167)
    return Instrument(
        device=device,
        ticks=ticks,
        t=time * 1e-6,
        gps_check=check * 1e-6,
        heave=-z["heave"][TRIM].astype(float),
        stable=stable,
        velocity_t=gps(vel) * 1e-6,
        velocity=np.column_stack([vel[k][TRIM] for k in ("vel_e", "vel_n")]).astype(float),
        valid_velocity=(vel["gps_vel_status"][TRIM] & 63) == 0,
        position_t=gps(pos) * 1e-6,
        location=np.column_stack([pos[k][TRIM] for k in ("lat", "long")]),
        valid_position=(pos["gps_pos_status"][TRIM] & 63) == 0,
    )


def channels(raw, example):
    if example not in EXAMPLES:
        raise ValueError("Unknown example")
    return [instrument(raw, example, d) for d in DEVICES]


def audit(raw, example):
    devices = channels(raw, example)
    name = f"ExampleData{example}_processedData.mat"
    archive = loadmat(source(raw, name), variable_names=["data"], simplify_cells=True)["data"]
    elapsed = np.column_stack([v.ticks for v in devices]) * 1e-6
    absolute = np.column_stack([v.t for v in devices])
    gps = np.column_stack([v.gps_check for v in devices])
    stable = np.column_stack([v.stable for v in devices])
    heave = np.column_stack([v.heave for v in devices])
    require(np.array_equal(archive["z"], heave), "Processed heave differs from the message")
    require(np.max(abs(archive["t"] - elapsed)) < 1e-9, "Processed time differs from ticks")
    start = archive["indWindowStart"].astype(int) - 1
    end = archive["indWindowEnd"].astype(int) - 1
    forecast = archive["predWindowStart"].astype(int) - 1
    until = archive["predWindowEnd"].astype(int) - 1
    require(np.array_equal(forecast, end), "Forecast origin mismatch")
    warm = []
    for i, (a, b, c) in enumerate(zip(start, end, until, strict=True)):
        require(
            np.array_equal(archive["z_in"][:, :, i], heave[a : b + 1])
            and np.array_equal(archive["z_pred_in"][:, :, i], heave[b : c + 1])
            and np.max(abs(archive["t_in"][:, :, i] - elapsed[a : b + 1])) < 1e-9,
            "Window does not match instrument rows",
        )
        warm.append(bool(stable[a : c + 1].all()))
    warm = np.asarray(warm)
    active = absolute[end]
    latest = active.max(1, keepdims=True)
    lead = {}
    for dt in [1, 2, 3, 5, 10, 14]:
        index = end + dt * 5
        require(np.all(index <= until), "Lead exceeds archive support")
        delta = absolute[index] - latest
        second = gps[index] - gps[end].max(1, keepdims=True)
        require(np.array_equal(delta < 0, second < 0), "Independent clock signs differ")
        lead[str(dt)] = dict(
            rows=delta.size,
            negative=int((delta < 0).sum()),
            negative_at_quarter_second_error=int((delta < -0.5).sum()),
            min_s=float(delta.min()),
            max_s=float(delta.max()),
            per_device_median_s=np.median(delta, axis=0),
            warm_rows=delta[warm].size,
            warm_negative=int((delta[warm] < 0).sum()),
        )
    return dict(
        date=DAYS[example][0].isoformat(),
        devices=list(DEVICES),
        rows=len(absolute),
        windows=len(end),
        warm_windows=warm.sum(),
        median_from_first=np.median(active - active[:, :1], axis=0),
        max_skew_s=np.ptp(active, axis=1).max(),
        max_tick_skew_s=np.ptp(elapsed[end], axis=1).max(),
        max_gps_difference_ms=float(np.max(abs(absolute - gps)) * 1000),
        last_warmup_s=max(v.t[np.flatnonzero(v.stable)[0]] for v in devices),
        lead=lead,
    )


def timing(raw):
    results = [audit(raw, i) for i in EXAMPLES]
    return {
        **{
            k: sum(a["lead"]["5"][k] for a in results)
            for k in ("rows", "negative", "warm_rows", "warm_negative")
        },
        "examples": results,
    }
