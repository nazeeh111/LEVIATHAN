"""Fixed-budget retrieval of missing heave measurements in five files.

The evaluator reveals readings only at requested indices. Scoring targets
a sampled maximum. No order here represents a real-time warning.
"""

from __future__ import annotations

import argparse
import itertools
import os
import subprocess
import tempfile
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

from . import sampling
from .archive import SOURCES, verify
from .policy import record
from .records import digest, read
from .sampling import SCALE, Sample, audit, propose

INPUTS = read(Path(__file__).with_name("spotter-sources.json"))
TRANSFER = {k: v for k, v in SOURCES.items() if v["source"] == "orbital" and "2020-06-01" in k}
RULES = ("turning", "bisect", "uniform", "spline")
BLOCK = 101
BUDGET = 4
CURVE = 4200000000
INITIAL = tuple(range(0, BLOCK, 4))


def fetch(raw):
    raw.mkdir(parents=True, exist_ok=True)
    for name, item in INPUTS.items():
        dst = raw / name
        if not dst.exists():
            with tempfile.NamedTemporaryFile(dir=raw, delete=False, suffix=".partial") as fp:
                temp = Path(fp.name)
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
                        str(temp),
                        item["url"],
                    ],
                    check=True,
                )
                verify(temp, item)
                try:
                    os.link(temp, dst)
                except FileExistsError:
                    verify(dst, item)
            finally:
                temp.unlink(missing_ok=True)
        verify(dst, item)
    return list(INPUTS)


def rounded(text, scale):
    return int((Decimal(text.strip()) * scale).to_integral_value())


def decode(rows, spotter):
    stamps = []
    levels = []
    for row in rows:
        fields = row.strip().split(",") if spotter else row.split()
        # Both Spotter files can append a sixth, unlabelled marker.
        # Withhold the entire block if a nonempty marker is present.
        if spotter and len(fields) > 5 and any(x.strip() for x in fields[5:]):
            return None, "marked"
        if len(fields) < 5 or (not spotter and len(fields) != 5):
            return None, "malformed"
        try:
            if not spotter and Decimal(fields[1]) != 0:
                return None, "marked"
            stamps.append(rounded(fields[1 if spotter else 0], SCALE))
            levels.append(
                rounded(fields[4 if spotter else 2], SCALE // 1000 if spotter else SCALE)
            )
        except (InvalidOperation, ValueError, OverflowError):
            return None, "malformed"
    if any(
        not 250000000 <= q - p <= 600000000
        for p, q in zip(stamps[:-1], stamps[1:], strict=True)
    ):
        return None, "timing"
    times = (
        [t - stamps[0] for t in stamps]
        if spotter
        else [390625000 * i for i in range(len(rows))]
    )
    return [Sample(t, x, 5000000) for t, x in zip(times, levels, strict=True)], ""


def largest(z):
    crossings = [i for i in range(1, len(z)) if z[i - 1] <= 0 < z[i]]
    return max(
        (
            (max(z[a:b]) - min(z[a:b]), a, b)
            for a, b in zip(crossings[:-1], crossings[1:], strict=True)
        ),
        default=(0, 0, 0),
        key=lambda r: r[0],
    )


def spline(times, visible):
    """Use the strongest complete wave on the current interpolated record."""
    indices = sorted(visible)
    z = [visible[j].z / SCALE for j in indices]
    axis = np.asarray(times, float) / SCALE
    fit = CubicSpline(axis[indices], z, bc_type="natural")(axis)
    # Interpolation at the original knots is exact by definition.
    fit[indices] = z
    _, a, b = largest(fit)
    choices = []
    if a < b:
        known = [fit[i] for i in indices if a <= i < b]
        p = a + int(np.argmax(fit[a:b]))
        q = a + int(np.argmin(fit[a:b]))
        if p not in visible:
            choices.append((fit[p] - max([0.0, *known]), -p))
        if q not in visible:
            choices.append((min([0.0, *known]) - fit[q], -q))
    if choices:
        return -max(choices)[1]
    difference = np.abs(fit - np.interp(axis, axis[indices], z))
    difference[indices] = -1.0
    return int(difference.argmax())


def query(times, visible, threshold, rule):
    if rule == "spline":
        return spline(times, visible)
    ids = sorted(visible)
    observations = [visible[i] for i in ids]
    if rule != "uniform":
        _, order = audit(observations, threshold, CURVE, 0)
        for i, request in propose(observations, order, rule):
            if ids[i] + 1 < ids[i + 1]:
                return min(range(ids[i] + 1, ids[i + 1]), key=lambda j: abs(times[j] - request))
    a, b = max(
        ((a, b) for a, b in zip(ids[:-1], ids[1:], strict=True) if a + 1 < b),
        key=lambda v: times[v[1]] - times[v[0]],
    )
    return min(range(a + 1, b), key=lambda j: abs(2 * times[j] - times[a] - times[b]))


def recover(data, threshold, rule):
    times = [d.t for d in data]
    seen = {i: data[i] for i in INITIAL}
    for _ in range(BUDGET):
        j = query(times, seen, threshold, rule)
        if j in seen or not 0 <= j < len(times):
            raise ValueError("Invalid retrieval")
        seen[j] = data[j]
    rows = [seen[j] for j in sorted(seen)]
    result, _ = audit(rows, threshold, CURVE, 0)
    return largest([d.z for d in rows])[0], result["status"]


def summarize(scores):
    if not scores:
        raise ValueError("No eligible wave records")
    methods = {}
    for rule in RULES:
        total = 0
        hit = false = miss = 0
        status = Counter()
        grouped = Counter()
        for index, target, threshold, values in scores:
            estimate, flag = values[rule]
            status[flag] += 1
            err = abs(target - estimate)
            total += err
            grouped[index // 25] += abs(target - values["turning"][0]) - err
            hit += int(min(estimate, target) >= threshold)
            false += int(estimate >= threshold > target)
            miss += int(target >= threshold > estimate)
        methods[rule] = dict(
            mae_m=round(total / len(scores) / SCALE, 9),
            turning_minus_m=round(sum(grouped.values()) / len(scores) / SCALE, 9),
            groups=len(grouped),
            turning_wins=sum(z < 0 for z in grouped.values()),
            ties=sum(z == 0 for z in grouped.values()),
            hits=hit,
            misses=miss,
            false_calls=false,
            certificates=dict(status),
        )
    return methods


def score(path, entry, spotter):
    skipped = Counter()
    scores = []
    initial = Counter()
    n = 0
    with verify(path, entry).open(encoding="utf-8-sig") as file:
        if (
            spotter
            and next(file).strip() != "millis,GPS_Epoch_Time(s),outx(mm),outy(mm),outz(mm)"
        ):
            raise ValueError("Unrecognized displacement file")
        while True:
            rows = list(itertools.islice(file, BLOCK))
            if len(rows) != BLOCK:
                break
            i = n
            n += 1
            data, reason = decode(rows, spotter)
            if data is None:
                skipped[reason] += 1
                continue
            first = [data[j] for j in INITIAL]
            base = largest([x.z for x in first])[0]
            if base <= 0:
                skipped["no_initial_wave"] += 1
                continue
            threshold = (105 * base + 99) // 100
            start, _ = audit(first, threshold, CURVE, 0)
            initial[start["status"]] += 1
            methods = {k: recover(data, threshold, k) for k in RULES}
            target = largest([d.z for d in data])[0]
            scores.append((i, target, threshold, methods))
    return dict(
        blocks=n,
        tail=len(rows),
        skipped=dict(skipped),
        eligible=len(scores),
        events=sum(target >= cutoff for _, target, cutoff, _ in scores),
        initial=dict(initial),
        methods=summarize(scores),
    )


def study(raw, progress=print):
    if len(INPUTS) != 2 or len(TRANSFER) != 3:
        raise ValueError("Incomplete displacement inventory")
    result = {}
    for name, item in {**INPUTS, **TRANSFER}.items():
        progress(name)
        result[name] = score(raw / name, item, name in INPUTS)
        progress(f"Scored {result[name]['eligible']} blocks")
    return dict(
        block_size=BLOCK,
        requests=BUDGET,
        initial_count=len(INITIAL),
        sources={k: v["sha256"] for k, v in {**INPUTS, **TRANSFER}.items()},
        sampling=digest(Path(sampling.__file__)),
        trial=digest(Path(__file__)),
        files=result,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("work/raw"))
    parser.add_argument("--out", type=Path, default=Path("runs/local/retrieval.json"))
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.fetch:
        from .archive import fetch as original

        original(args.raw, ["orbital"])
        fetch(args.raw)
    value = study(args.raw, lambda s: print(s, flush=True))
    record(args.out, value)
