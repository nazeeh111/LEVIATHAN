"""Compact, attributed hindcasts for reconstructing the selected field cases."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .archive import SOURCES
from .gauges import trailing
from .orbital import (
    BLOCK,
    LOOK,
    RATE,
    WARMUP,
    channels,
    chunk,
    history,
    label_matrix,
    read_signal,
    refit,
    select,
)
from .twins import individual_waves


def window_stats(z, i, j):
    def reference(samples):
        return float(4 * np.std(z[i - samples : i]))

    preceding = z[i - BLOCK : i]
    sizes = [v[2] for v in individual_waves(preceding)]
    h13 = np.mean(sorted(sizes, reverse=True)[: int(np.ceil(len(sizes) / 3))])
    previous = {str(minutes): reference(round(RATE * 60 * minutes)) for minutes in [20, 30, 60]}
    height = float(np.ptp(z[i:j]))
    down = [
        row
        for row in individual_waves(-z[max(0, i - 250) : j + 250])
        if row[0] < 250 + (j - i) and row[1] > 250
    ]
    return dict(
        preceding_hs=previous,
        h13=h13,
        height=height,
        peak=np.max(z[i:j]),
        trough=np.min(z[i:j]),
        relative=height / previous["30"],
        max_overlapping_downcrossing=max([a[2] for a in down], default=None),
    )


def field_case(raw: Path, name, models):
    values = read_signal(raw, name)
    z = values[:, 0]
    hs = 4 * np.sqrt(np.maximum(trailing(z**2, BLOCK) - trailing(z, BLOCK) ** 2, 0))
    rows = [
        a
        for a in individual_waves(z)
        if a[0] >= WARMUP + LOOK[3] and a[1] <= len(z) - max(LOOK) - 1 + LOOK[3]
    ]
    i, j, _ = max(rows, key=lambda wave: wave[2] / hs[wave[0] - 1])
    peak = i + int(np.argmax(z[i:j]))
    region = np.arange(max(WARMUP + max(LOOK), peak - 256), min(len(z) - max(LOOK), peak + 129))
    times = np.loadtxt(raw / name, usecols=0)
    origin = dt.datetime.fromtimestamp(times[peak], dt.UTC)
    traces = {}
    for kind, (_, choices) in models.items():
        x = history(channels(values, kind))
        y = label_matrix(z)
        p = np.empty((len(LOOK), len(region)))
        # Reconstruct each archived forecast at its actual issue index.
        issue = region[None, :] - LOOK[:, None]
        starts = (issue - WARMUP) // BLOCK * BLOCK + WARMUP
        for start in np.unique(starts):
            matrix = refit(x, y, int(start), choices)
            for h in range(len(LOOK)):
                mask = starts[h] == start
                if mask.any():
                    p[h, mask] = chunk(x, issue[h, mask]) @ matrix[:, h]
        traces[kind] = p
    return dict(
        source=name,
        peak_index=peak,
        first=i,
        end=j,
        utc=origin.isoformat(),
        offset=region[0] - peak,
        rate=RATE,
        leads=LOOK,
        stats=window_stats(z, i, j),
        heave=z[region],
        horizontal=values[region, 1:],
        rolling=traces,
    )


def replays(raw, progress=print):
    files = sorted(name for name, s in SOURCES.items() if s["source"] == "orbital")
    fit = read_signal(raw, files[0])
    with threadpool_limits(limits=1):
        models = {method: select(fit, method) for method in ("local", "raw_vector")}
        cases = []
        for name in files[1:]:
            progress(name)
            cases.append(field_case(raw, name, models))
    return dict(cases=cases)
