"""Test the frozen Brisbane sampling rule on the original Gullfaks and WAT files.

The Gullfaks record is for non-commercial use only. See docs/laser-plan.md.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.interpolate import Akima1DInterpolator, CubicSpline
from threadpoolctl import threadpool_limits

from . import acquisition as ac
from .archive import verify
from .evidence import CHECKS
from .policy import record
from .records import digest, read
from .sampling import SCALE
from .sampling_trial import BLOCK, BUDGET, INITIAL, largest

INPUTS = read(Path(__file__).with_name("laser-sources.json"))
CADENCE = {"gfaks89.dat": 400000000, "sea.dat": 250000000}
RULES = ("spline", "not_a_knot", "makima", "mean", "variance", "certain", "both")
THRESHOLDS = {"8": 8 * SCALE, "13.6": 13600000000}


def fetch(raw):
    raw.mkdir(parents=True, exist_ok=True)
    for name, item in INPUTS.items():
        path = raw / name
        if not path.exists():
            with tempfile.NamedTemporaryFile(dir=raw, delete=False, suffix=".partial") as f:
                tmp = Path(f.name)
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
                        str(item["bytes"]),
                        "--output",
                        str(tmp),
                        item["url"],
                    ],
                    check=True,
                )
                verify(tmp, item)
                try:
                    os.link(tmp, path)
                except FileExistsError:
                    verify(path, item)
            finally:
                tmp.unlink(missing_ok=True)
        verify(path, item)
    return list(INPUTS)


def blocks(rows, dt):
    n = len(rows) // BLOCK
    if rows.ndim != 2 or rows.shape[1] != 2 or dt <= 0:
        raise ValueError("Expected time and elevation")
    excluded = Counter()
    items = []
    repeats = []
    for i in range(n):
        t, y = rows[i * BLOCK : (i + 1) * BLOCK].T
        if not np.isfinite(t).all() or not np.isfinite(y).all():
            excluded["missing"] += 1
        elif np.any(np.abs(np.diff(t) * SCALE - dt) > 1000000.01):
            excluded["timing"] += 1
        else:
            z = tuple(round(float(v) * SCALE) for v in y)
            if largest([z[j] for j in INITIAL])[0] <= 0:
                excluded["no_initial_wave"] += 1
            else:
                items.append(ac.Segment(i, z, dt))
                repeats.append(bool((y[:-1] == y[1:]).any()))
    return (
        items,
        np.asarray(repeats, bool),
        dict(
            blocks=n,
            eligible=len(items),
            skipped=dict(excluded),
            tail=len(rows) % BLOCK,
            adjacent_equal=sum(repeats),
        ),
    )


def alternative(visible, rule, kernel):
    """Clock and visible values only. Natural spline and selected rule use original code."""
    ids = sorted(visible)
    z = np.asarray([visible[j] for j in ids], float) / SCALE
    x = ac.INDEX
    seen = np.zeros(BLOCK, bool)
    seen[ids] = True
    if rule == "certain":
        # The 'both' policy with the standard deviations removed from
        # both the expected improvement and the weight of each possible wave.
        fit, _ = ac.conditional(kernel, ids, z)
        current = largest(z)[0]
        score = np.zeros(BLOCK)
        for a, b in ac.wave_ids(fit):
            m = fit[a:b]
            v = m[seen[a:b]]
            high, low = float(v.max(initial=0)), float(v.min(initial=0))
            need_high = max(high, current + min(low, float(m.min())))
            need_low = min(low, max(high, float(m.max())) - current)
            score[a:b] = (np.maximum(0, m - need_high) + np.maximum(0, need_low - m)) * max(
                0, float(np.ptp(m)) - current
            )
        score[seen] = -np.inf
        if score.max() > 0:
            return int(score.argmax())
    else:
        if rule == "not_a_knot":
            fit = CubicSpline(ids, z)(x)
        elif rule == "makima":
            fit = Akima1DInterpolator(ids, z, method="makima")(x)
        else:
            raise ValueError("Unknown comparison")
        fit[ids] = z
        _, a, b = largest(fit)
        if a < b:
            m = fit[a:b]
            v = m[seen[a:b]]
            p, q = a + int(m.argmax()), a + int(m.argmin())
            options = []
            if not seen[p]:
                options.append((fit[p] - v.max(initial=0), -p))
            if not seen[q]:
                options.append((v.min(initial=0) - fit[q], -q))
            if options:
                return -max(options)[1]
    difference = np.abs(fit - np.interp(x, ids, z))
    difference[ids] = -1
    return int(difference.argmax())


def recover(item, rule, kernel):
    if rule in ("spline", "variance", "mean", "both"):
        return ac.recover(item, rule, kernel)
    visible = {j: item.values[j] for j in INITIAL}
    asked = []
    for _ in range(BUDGET):
        j = alternative(visible, rule, kernel)
        if j in visible or not 0 <= j < BLOCK:
            raise ArithmeticError("Invalid retrieval")
        visible[j] = item.values[j]
        asked.append(j)
    return largest([visible[j] for j in sorted(visible)])[0], asked


def calls(ref, values, limit):
    positive = ref >= limit
    hits = int(np.sum(positive & (values >= limit)))
    return dict(
        hits=hits,
        misses=int(positive.sum()) - hits,
        false_calls=int(np.sum((~positive) & (values >= limit))),
    )


def comparison(items, repeated, values):
    if not items:
        raise ValueError("No eligible blocks")
    base = np.array([largest([item.values[j] for j in INITIAL])[0] for item in items], np.int64)
    ref = np.array([largest(item.values)[0] for item in items], np.int64)
    scores = ac.evaluate(items, values)
    controls = {}
    for rule, row in {"initial": base, **values}.items():
        error = np.abs(row - ref)
        controls[rule] = dict(
            no_repeat_mae_m=round(float(error[~repeated].mean() / SCALE), 9)
            if not np.all(repeated)
            else None,
            calls={key: calls(ref, row, cut) for key, cut in THRESHOLDS.items()},
        )
    return dict(**scores, controls=controls)


def replay(raw, progress=print):
    path = CHECKS / "selection.json"
    frozen = read(path)
    if frozen["chosen"] != "both" or frozen["sources"] != ac.sources():
        raise ValueError("Brisbane procedure changed")
    kernel = ac.model(frozen["correlation"])
    results = {}
    with threadpool_limits(limits=1):
        for name, dt in CADENCE.items():
            points = np.loadtxt(verify(raw / name, INPUTS[name]))
            items, repeated, meta = blocks(points, dt)
            values = {}
            for rule in RULES:
                values[rule] = np.asarray(
                    [recover(item, rule, kernel)[0] for item in items], np.int64
                )
                progress(f"{name} {len(items)}/{meta['blocks']} {rule}")
            results[name] = dict(**meta, **comparison(items, repeated, values))
    return dict(
        program=digest(Path(__file__)),
        selection=digest(path),
        sources={name: item["sha256"] for name, item in INPUTS.items()},
        results=results,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("work/raw"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Use a new output file")
    record(args.out, replay(args.raw))
