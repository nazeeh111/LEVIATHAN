"""Challenge each indispensable action at one frozen five-gauge pilot report."""

from __future__ import annotations

import argparse
from itertools import combinations
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from . import guard_study as trial
from . import placement, policy
from .evidence import CHECKS, RECEIPTS
from .records import digest, read

ERROR = 550000
SIZES = (96, 144)


def cases(checks):
    levels = np.asarray(checks["five"]["layouts"]["revised"]["levels_um"], dtype=np.int64)
    losses = np.asarray(placement.costs(checks, True), dtype=np.int64)
    if levels.shape != (5, 1024, 2) or losses.shape != (1024, 5, 2):
        raise ValueError("Changed pilot or action table")
    masks = (losses < placement.LIMIT).transpose(0, 2, 1) @ (1 << np.arange(5))
    buckets = {}
    for w, mask in enumerate(masks[:, 0]):
        buckets.setdefault(int(mask), []).append(w)
    answers = []
    for j, key in enumerate(placement.COMMANDS):
        target = 1 << j
        choices = []

        def consider(states, bit=target, output=choices):
            if not all(masks[w, 1] & bit for w in states):
                return
            lo = levels[:, states, 1].max(axis=1)
            hi = levels[:, states, 0].min(axis=1)
            spread = int((lo - hi).max())
            if spread <= 2 * ERROR:
                output.append((spread, tuple(sorted(states))))

        for w in buckets.get(target, []):
            consider([w])
        if not choices:
            for a, b in combinations(buckets, 2):
                if a & b == target:
                    for w in buckets[a]:
                        for v in buckets[b]:
                            consider([w, v])
        if not choices:
            raise ValueError("No forcing group of size one or two")
        span, selected = min(choices)
        top = levels[:, selected, 1].max(axis=1)
        bottom = levels[:, selected, 0].min(axis=1)
        mid = (top + bottom) // 2
        if np.any((top - mid > ERROR) | (mid - bottom > ERROR)):
            raise ValueError("Midpoint not guaranteed")
        inside = (levels[:, :, 0] <= mid[:, None] + ERROR) & (
            levels[:, :, 1] >= mid[:, None] - ERROR
        )
        words = np.flatnonzero(inside.all(axis=0))
        if not set(selected) <= set(words) or not np.all(
            np.bitwise_and.reduce(masks[words], axis=0) == target
        ):
            raise ValueError("Nonunique or inconsistent report")
        answers.append(
            dict(
                command=key,
                witness=list(selected),
                span_um=span,
                report_um=mid.tolist(),
                worlds=words.tolist(),
            )
        )
    return answers


def design():
    probes = cases(placement.study())
    pairs = {(w, case["command"]) for case in probes for w in case["worlds"]}
    jobs = sorted(
        pairs | {(w, trial.HOLD) for w, _ in pairs},
        key=lambda p: (p[0], p[1] != trial.HOLD, p[1]),
    )
    existing = set()
    for name in ("guarded", "ambiguity"):
        base = read(CHECKS / RECEIPTS[name])
        for n, field in zip(SIZES, ("coarse", "fine"), strict=True):
            existing.update((n, r["word"], r["command"]) for r in base[field])
    return dict(
        source=trial.identity(),
        methods={
            k: digest(Path(__file__).with_name(k + ".py")) for k in ("forced", "placement")
        },
        inputs={
            k: digest(CHECKS / RECEIPTS[k])
            for k in (*placement.SOURCES, "ambiguity", "guarded")
        },
        cases=probes,
        jobs=[[n, w, k] for n in SIZES for w, k in jobs],
        prior=[[n, w, k] for n in SIZES for w, k in jobs if (n, w, k) in existing],
    )


def process(out, *, plan_only=False, part=0, parts=1, finish=False):
    if out.is_symlink() or (
        out.exists() and any(out.iterdir()) and not (out / "plan.json").is_file()
    ):
        raise ValueError("Use a dedicated run directory")
    plan = design()
    if not 0 <= part < parts <= len(plan["jobs"]):
        raise ValueError("Wrong partition")
    out.mkdir(exist_ok=True, parents=True)
    policy.record(out / "plan.json", plan)
    if plan_only:
        print(plan["cases"], len(plan["jobs"]), len(plan["prior"]))
        return
    rows = {n: [] for n in SIZES}
    jobs = plan["jobs"] if finish else plan["jobs"][part::parts]
    with threadpool_limits(limits=1):
        for index, (n, w, k) in enumerate(jobs, 1):
            row = trial.lookup(out, plan["source"], n, w, k, not finish)
            rows[n].append(row)
            print(
                f"{index}/{len(jobs)} {n} world {w} {k} inner {row['inner']:.5f} m", flush=True
            )
    if finish or parts == 1:
        if design() != plan:
            raise ValueError("Plan changed during replay")
        policy.record(
            out / "forced.json",
            dict(**plan, coarse=trial.compare(rows[96]), fine=trial.compare(rows[144])),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--finish", action="store_true")
    parser.add_argument("--part", type=int, default=0)
    parser.add_argument("--parts", type=int, default=1)
    args = parser.parse_args()
    process(args.out, plan_only=args.plan, part=args.part, parts=args.parts, finish=args.finish)
