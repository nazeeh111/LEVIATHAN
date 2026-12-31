"""Select actual measurements for a fixed-budget wave archive audit.

The policy learns a correlation function on a development day. No
interpolated or simulated value contributes to the recovered height.
"""

from __future__ import annotations

import argparse
import hashlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.linalg import toeplitz
from scipy.special import ndtr
from threadpoolctl import threadpool_limits

from .archive import SOURCES
from .gauges import load_window
from .orbital import read_signal
from .policy import record
from .records import digest, read, serialize
from .sampling import SCALE, Sample
from .sampling_trial import BLOCK, BUDGET, INITIAL, largest, spline

FIT = "brisbane_4183_2020-02-01.csv"
EXTERNAL = {"ewdm": ("spot.csv", 400000000), "yura": ("yura87.dat", 1000000000)}
STRATEGIES = ("mean", "gain", "range", "opportunity", "both", "pivot")
INDEX = np.arange(BLOCK)


def correlation(data):
    """Biased autocovariance of a centred, zero-extended record. Variance one."""
    level = np.asarray(data, dtype=float)
    if level.ndim != 1 or len(level) < BLOCK or not np.all(np.isfinite(level)):
        raise ValueError("Invalid development record")
    q = level - level.mean()
    energy = q @ q
    if energy <= 0:
        raise ValueError("A constant record cannot identify a correlation")
    values = [float(q[: len(q) - j] @ q[j:] / energy) for j in range(BLOCK)]
    return np.round(values, 12).tolist()


def conditional(kernel, known, values):
    """Unit-scale conditional covariance, rescaled using visible amplitudes."""
    block = kernel[np.ix_(known, known)]
    cross = kernel[known]
    weight = np.linalg.solve(block, cross)
    mean = values @ weight
    mean[known] = values
    scale = max(float(values @ np.linalg.solve(block, values) / len(values)), 1e-18)
    return mean, (kernel - cross.T @ weight) * scale


def wave_ids(fit):
    cuts = np.flatnonzero((fit[:-1] <= 0) & (fit[1:] > 0)) + 1
    return list(zip(cuts[:-1], cuts[1:], strict=True))


def expected_positive(excess, sigma):
    t = excess / np.maximum(sigma, 1e-15)
    return np.maximum(0.0, excess * ndtr(t) + sigma * np.exp(-0.5 * t * t) / np.sqrt(2 * np.pi))


def simulate_pivots(mean, cov, seen):
    """Approximate the value of querying the peaks of possible largest waves."""
    # Common, antithetic quadrature points use no test labels.
    g = np.random.default_rng(914).standard_normal((16, BLOCK))
    factor = np.linalg.cholesky((cov + cov.T) / 2 + np.eye(BLOCK) * 1e-14)
    noise = g @ factor.T
    score = np.zeros(BLOCK)
    for sample in mean + np.vstack([noise, -noise]):
        sample[seen] = mean[seen]
        _, a, b = largest(sample)
        if a < b:
            v = sample[a:b]
            known = v[seen[a:b]]
            p, q = v.argmax(), v.argmin()
            score[a + p] += v[p] - max(0.0, float(known.max(initial=0)))
            score[a + q] += min(0.0, float(known.min(initial=0))) - v[q]
    return score


def choose(kernel, visible, policy):
    """The only data argument is a mapping of acquired positions to readings."""
    if policy not in (*STRATEGIES, "variance") or not visible or len(visible) >= BLOCK:
        raise ValueError("Check policy or number of visible samples")
    known = sorted(visible)
    z = np.asarray([visible[i] for i in known], dtype=float) / SCALE
    if min(known) < 0 or max(known) >= BLOCK or not np.isfinite(z).all():
        raise ValueError("Invalid query")
    mean, cov = conditional(kernel, known, z)
    seen = np.zeros(BLOCK, bool)
    seen[known] = True
    sd = np.sqrt(np.maximum(0.0, np.diag(cov)))
    score = np.zeros(BLOCK)
    if policy == "variance":
        score = sd.copy()
    elif policy == "pivot":
        score = simulate_pivots(mean, cov, seen)
    else:
        spans = wave_ids(mean)
        current = largest(z)[0]
        if policy == "mean":
            _, a, b = largest(mean)
            spans = [] if a == b else [(a, b)]
        for a, b in spans:
            m = mean[a:b]
            v = m[seen[a:b]]
            high, low = max(0.0, float(v.max(initial=0))), min(0.0, float(v.min(initial=0)))
            if policy == "mean":
                p, q = m.argmax(), m.argmin()
                score[a + p] = m[p] - high
                score[a + q] = low - m[q]
                continue
            if policy in ("gain", "range"):
                center = low, high
            else:
                center = min(low, float(m.min())), max(high, float(m.max()))
            # Would a real reading beat the current complete-wave height?
            # The optimistic variant anticipates the other extremum on
            # a subsequent read. It cannot count that prediction as data.
            need_high = max(high, current + center[0])
            need_low = min(low, center[1] - current)
            rise = m - need_high
            fall = need_low - m
            if policy == "gain":
                score[a:b] = np.maximum(0, np.maximum(rise, fall))
            else:
                v = expected_positive(rise, sd[a:b]) + expected_positive(fall, sd[a:b])
                if policy == "both":
                    v *= max(0.0, float(np.ptp(m)) - current) + float(np.mean(sd[a:b]))
                score[a:b] = v
    score[seen] = -np.inf
    if not score.max() > 0:
        score = np.abs(mean - np.interp(INDEX, known, z))
        score[seen] = -np.inf
    if not np.isfinite(score[~seen]).all():
        raise ArithmeticError("Unusable conditional distribution")
    return int(score.argmax())


@dataclass(frozen=True)
class Segment:
    index: int
    values: tuple[int, ...]
    dt: int


def recover(block, rule, kernel):
    visible = {i: block.values[i] for i in INITIAL}
    clock = [block.dt * i for i in range(BLOCK)]
    added = []
    for _ in range(BUDGET):
        if rule == "spline":
            j = spline(clock, {i: Sample(clock[i], v) for i, v in visible.items()})
        else:
            j = choose(kernel, visible, rule)
        if j in visible or not 0 <= j < BLOCK:
            raise ArithmeticError("Repeated or invalid request")
        visible[j] = block.values[j]
        added.append(j)
    return largest([visible[i] for i in sorted(visible)])[0], added


def population(level, dt, *, center=False):
    out = []
    n = len(level) // BLOCK
    for i in range(n):
        z = tuple(int(round(v * SCALE)) for v in level[i * BLOCK : (i + 1) * BLOCK])
        if center:
            # This optional datum depends only on the visible initial observations.
            from fractions import Fraction

            offset = round(Fraction(sum(z[j] for j in INITIAL), len(INITIAL)))
            z = tuple(x - offset for x in z)
        if largest([z[j] for j in INITIAL])[0] > 0:
            out.append(Segment(i, z, dt))
    return out, dict(blocks=n, eligible=len(out), tail=len(level) % BLOCK)


def model(matrix):
    kernel = toeplitz(np.asarray(matrix, dtype=float))
    if kernel.shape != (BLOCK, BLOCK) or not np.isfinite(kernel).all():
        raise ValueError("Invalid fitted covariance")
    kernel = kernel + np.eye(BLOCK) * 1e-6
    np.linalg.cholesky(kernel)
    return kernel


def sources():
    return {
        name: digest(Path(__file__).with_name(name + ".py"))
        for name in ("acquisition", "sampling_trial", "gauges", "orbital")
    }


def fit(raw, progress=print):
    day = read_signal(raw, FIT)[:, 0]
    cutoff = 3 * len(day) // 5
    start = 7 * len(day) // 10
    if start - cutoff <= 2 * 60 * 60 * 2.56:
        raise ValueError("Insufficient gap")
    corr = correlation(day[:cutoff])
    blocks, meta = population(day[start:], 390625000)
    kernel = model(corr)
    scores = {}
    for rule in STRATEGIES:
        errors = []
        for block in blocks:
            height, _ = recover(block, rule, kernel)
            errors.append(abs(height - largest(block.values)[0]))
        scores[rule] = round(sum(errors) / len(errors) / SCALE, 9)
        progress(f"{rule} {scores[rule]:.8f}")
    return dict(
        training_file=FIT,
        sha256=SOURCES[FIT]["sha256"],
        sources=sources(),
        training_rows=cutoff,
        validation_start=start,
        validation=meta,
        correlation=corr,
        scores_m=scores,
        chosen=min(STRATEGIES, key=scores.get),
    )


def evaluate(items, estimates):
    if not items:
        return dict(
            groups=0, positive=0, scores={}, reason="No initially observed complete wave"
        )
    ref = np.asarray([largest(q.values)[0] for q in items], np.int64)
    base = np.asarray([largest([q.values[j] for j in INITIAL])[0] for q in items], np.int64)
    groups = np.unique([q.index // 25 for q in items], return_inverse=True)[1]
    n = int(groups.max()) + 1
    draws = np.random.default_rng(20261230).integers(0, n, (10000, n))
    size = np.bincount(groups)
    denom = size[draws].sum(axis=1)
    scores = {}
    cuts = (105 * base + 99) // 100
    for name, row in {"initial": base, **estimates}.items():
        row = np.asarray(row, dtype=np.int64)
        if row.shape != ref.shape:
            raise ValueError("Unequal comparison")
        loss = np.abs(row - ref)
        diff = loss - np.abs(estimates["spline"] - ref)
        error = np.bincount(groups, weights=diff)
        boot = error[draws].sum(axis=1) / denom / SCALE
        scores[name] = dict(
            mae_m=round(float(loss.mean() / SCALE), 9),
            bias_m=round(float((row - ref).mean() / SCALE), 9),
            p95_m=round(float(np.quantile(loss, 0.95) / SCALE), 9),
            worst_m=round(float(loss.max() / SCALE), 9),
            mean_difference_m=round(float(diff.mean() / SCALE), 9),
            interval_m=np.round(np.quantile(boot, [0.025, 0.975]), 9).tolist(),
            wins=int((diff < 0).sum()),
            ties=int((diff == 0).sum()),
            losses=int((diff > 0).sum()),
            hits=int(((row >= cuts) & (ref >= cuts)).sum()),
            false_calls=int(((row >= cuts) & (ref < cuts)).sum()),
            misses=int(((row < cuts) & (ref >= cuts)).sum()),
        )
    return dict(groups=n, positive=int((ref >= cuts).sum()), scores=scores)


def test_external(raw, frozen, progress=print):
    if frozen["sources"] != sources() or frozen["sha256"] != SOURCES[FIT]["sha256"]:
        raise ValueError("Development procedure changed")
    policy = frozen["chosen"]
    if policy != min(STRATEGIES, key=frozen["scores_m"].get):
        raise ValueError("Validation selection changed")
    kernel = model(frozen["correlation"])
    reports = {}
    for label in (*EXTERNAL, "yura_centered"):
        centered = label == "yura_centered"
        source = "yura" if centered else label
        file, dt = EXTERNAL[source]
        stream = load_window(raw, source)[:, 0]
        blocks, meta = population(stream, dt, center=centered)
        result = {}
        for key in dict.fromkeys(("spline", "variance", "mean", policy)):
            result[key] = np.array([recover(item, key, kernel)[0] for item in blocks], np.int64)
            progress(f"Scored {label} {key}")
        reports[label] = dict(
            **meta, source_sha256=SOURCES[file]["sha256"], **evaluate(blocks, result)
        )
    return dict(
        frozen=hashlib.sha256(serialize(frozen).encode()).hexdigest(),
        chosen=policy,
        reports=reports,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=("fit", "evaluate"))
    p.add_argument("--raw", type=Path, default=Path("work/raw"))
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    with threadpool_limits(limits=1):
        if args.operation == "fit":
            if args.model.exists() or args.out:
                p.error("Use a fresh model file and no test output")
            record(args.model, fit(args.raw))
        else:
            if not args.out or args.out.exists():
                p.error("Use a fresh output file")
            record(args.out, test_external(args.raw, read(args.model)))
