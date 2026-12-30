"""Build the public evidence from local outcomes. Raw records stay in the study folder."""

from __future__ import annotations

import hashlib

import numpy as np

from .field import issue
from .records import serialize
from .workflow import JOBS

# Artificial six-hour histories. Each value is chosen for a readable example.
# The forecast is computed by the same frozen model used in the trials.
EXAMPLE_HS = (1.14, 1.19, 1.21, 1.17, 1.26, 1.28, 1.32, 1.37, 1.31, 1.44, 1.46, 1.48)
EXAMPLE_MAX = (1.95, 1.87, 2.33, 1.99, 2.11, 2.03, 2.43, 2.39, 2.45, 2.61, 2.59, 2.65)
EXAMPLE_TZ = (5.2, 5.2, 5.4, 5.3, 5.5, 5.4, 5.6, 5.4, 5.5, 5.7, 5.7, 5.6)
EXAMPLE_TP = (8.8, 8.7, 8.4, 8.8, 8.8, 8.9, 8.6, 8.9, 9.0, 9.2, 9.1, 9.3)


def demonstration(model, index):
    past = np.array([EXAMPLE_HS, EXAMPLE_MAX, EXAMPLE_TZ, EXAMPLE_TP], float).T
    past[:, :2] = np.round(past[:, :2] * (1 + 0.08 * index), 3)
    p = issue(past[None, :, :], model)["probability"]
    return dict(synthetic=True, slot=946734 + 48 * index, past=past, p=dict(equation=p))


def average_pair(values):
    """Nonoverlapping pairs, time-stamped at the end of each pair."""
    a = np.asarray(values)
    return np.round((a[..., 1::2] + a[..., 2::2]) / 2, 4)


def event_record(row):
    # Native displacement values, including horizontal channels, are excluded.
    # The exact crest, trough, height and error at the selected crest remain
    # event statistics. The native waveform is available from a local rebuild.
    peak = -int(row["offset"])
    if peak % 2 or len(row["heave"]) % 2 != 1:
        raise ValueError("Selected case does not have the expected temporal support")
    return dict(
        source=row["source"],
        rate=row["rate"],
        display_rate=row["rate"] / 2,
        binning="mean of two samples, timestamped at the end of the pair",
        leads=row["leads"],
        utc=row["utc"],
        stats=row["stats"],
        start_s=(row["first"] - row["peak_index"]) / row["rate"],
        end_s=(row["end"] - row["peak_index"]) / row["rate"],
        offset=1 - peak // 2,
        heave_mean=average_pair(row["heave"]),
        predictions_mean={key: average_pair(values) for key, values in row["rolling"].items()},
        crest_predictions={
            key: np.asarray(values)[:, peak] for key, values in row["rolling"].items()
        },
    )


def release(results):
    """Return new dictionaries. Never change any archived result or underlying array."""
    public = dict(results)
    for name in JOBS:
        tests = results[name]["tests"]
        model = results[name]["model"]
        public[name] = dict(
            results[name],
            tests={
                key: dict(value, replay=demonstration(model, index))
                for index, (key, value) in enumerate(sorted(tests.items()))
            },
        )
    public["cases"] = dict(cases=[event_record(v) for v in results["cases"]["cases"]])
    return public


def chart_hash(data):
    return hashlib.sha256((serialize(data) + "\n").encode()).hexdigest()


def check_public(results):
    for i, case in enumerate(results["cases"]["cases"]):
        if (
            any(k in case for k in ("horizontal", "heave", "rolling"))
            or case["display_rate"] != 1.28
        ):
            raise ValueError(f"Unexpected native samples in case {i}")
        if len(case["heave_mean"]) != 192:
            raise ValueError("Incorrect aggregation span")
    for job in JOBS:
        item = results[job]
        for i, (_, trial) in enumerate(sorted(item["tests"].items())):
            sample = trial["replay"]
            expected = demonstration(item["model"], i)
            if (
                not sample.get("synthetic")
                or sample.get("slot") != expected["slot"]
                or not np.array_equal(sample["past"], expected["past"])
                or set(sample) != set(expected)
            ):
                raise ValueError(f"Non-synthetic example in {job}")
