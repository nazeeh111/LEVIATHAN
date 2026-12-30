"""An empirical test of robust-design tables on later, unseen reports.

Only the plan fitted to January and February is used for the new months.
No history or native recorded row is part of the public output.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from .amets import DATES, FILES, SITES, history, load, local_rows, minute, outcomes
from .planner import parse, plan
from .records import digest, serialize

NAMES = ("Local", "Mean", "Remote", "Wait")
RADIUS_MM = 50
NORMAL, CAUTION, OUTSIDE, AMBIGUOUS = 0, 1, 2, 3


def aligned(tables, target, part):
    local = tables[target]
    remote = tables[next(name for name in SITES if name != target)]
    times, here = local_rows(local, part)
    data = [here[:, -1, 0], here[:, -3:, 0].mean(1)]
    keep = np.ones(len(times), bool)
    for cutoff in (0, 5):
        there, stamps, valid = history(remote, times + cutoff, minute(DATES[part]))
        if np.any(stamps[valid, -1] > times[valid] + cutoff):
            raise ArithmeticError("Remote measurement after issue")
        keep &= valid
        data.append(there[:, -1, 0])
    x = np.rint(np.column_stack(data)[keep] * 1000).astype(np.int64)
    y = outcomes(local, times[keep], 60)
    return times[keep], x, y, len(times)


def fit(x, y):
    lines = [
        "world,read:Local,read:Mean,read:Remote:2,read:Wait:3:5,loss:Normal,loss:Precaution"
    ]
    for i, (signals, height) in enumerate(zip(x, y, strict=True)):
        if not np.isfinite(height):
            continue
        data = ",".join(f"{v / 1000:.3f}" for v in signals)
        lines.append(f"{i},{data},{int(height >= 4)},{int(height <= 3)}")
    table = parse("\n".join(lines))
    result = plan(table, 1, "0.05", by=5)
    if not result["conservative"]["possible"]:
        return dict(status=result["status"], panel=list(NAMES), fallback=True)
    return dict(
        status=result["status"],
        panel=result["conservative"]["frontier"][0]["sensors"],
        frontier=result["conservative"]["frontier"],
        fallback=False,
    )


def issue(x, y, reports, panel):
    """Evaluate all possible histories, in bounded chunks. Uses no test outcomes."""
    ids = [NAMES.index(name) for name in panel]
    selected = np.isfinite(y)
    examples, labels = x[selected], y[selected]
    choices = np.full(len(reports), OUTSIDE, dtype=np.int8)
    for i in range(0, len(reports), 64):
        block = reports[i : i + 64]
        overlap = np.ones((len(block), len(examples)), bool)
        for j in ids:
            overlap &= abs(block[:, j, None] - examples[None, :, j]) <= RADIUS_MM
        high = np.any(overlap[:, labels >= 4], axis=1)
        low = np.any(overlap[:, labels <= 3], axis=1)
        choices[i : i + len(block)] = np.select(
            [~overlap.any(1), low & high, high],
            [OUTSIDE, AMBIGUOUS, CAUTION],
            default=NORMAL,
        )
    return choices


def evaluate(t, label, prediction, include=None):
    picked = np.isfinite(label)
    if include is not None:
        picked &= include
    flags = picked & (prediction == CAUTION)
    ordinary = picked & (prediction == NORMAL)
    high = label >= 4
    low = label <= 3
    fail = (high & ordinary) | (low & flags)
    weeks = (t - minute(DATES[2])) // (7 * 24 * 60)
    return dict(
        scored=int(picked.sum()),
        issued=int((flags | ordinary).sum()),
        precaution=int(flags.sum()),
        normal=int(ordinary.sum()),
        high=int((picked & high).sum()),
        low=int((picked & low).sum()),
        missed=int((ordinary & high).sum()),
        correct_high=int((flags & high).sum()),
        unnecessary=int((flags & low).sum()),
        correct_low=int((ordinary & low).sum()),
        abstained_high=int((picked & high & ~(ordinary | flags)).sum()),
        abstained_low=int((picked & low & ~(ordinary | flags)).sum()),
        outside=int((picked & (prediction == OUTSIDE)).sum()),
        ambiguous=int((picked & (prediction == AMBIGUOUS)).sum()),
        blocks=len(np.unique(weeks[picked])),
        issued_blocks=len(np.unique(weeks[flags | ordinary])),
        violation_blocks=len(np.unique(weeks[fail])),
    )


def experiment(raw):
    tables = load(raw)
    output = {}
    for site in SITES:
        _, x, y, total = aligned(tables, site, 1)
        record = fit(x, y)
        n = np.isfinite(y)
        # Freeze this decision before constructing later histories.
        if record["status"] == "guaranteed":
            trained = issue(x, y, x[n], record["panel"])
            if np.any(
                (trained > 1)
                | ((trained == NORMAL) & (y[n] >= 4))
                | ((trained == CAUTION) & (y[n] <= 3))
            ):
                raise ArithmeticError("Planner and reading evaluator disagree")
        t, reports, labels, later = aligned(tables, site, 2)
        persistence = (reports[:, 0] >= 3500).astype(np.int8)
        scores = {"persistence": evaluate(t, labels, persistence)}
        for name, use in {
            "planned": record["panel"],
            "local": ["Local"],
            "all": list(NAMES),
        }.items():
            picks = issue(x, y, reports, use)
            scores[name] = evaluate(t, labels, picks)
            scores[name + "_matched_persistence"] = evaluate(
                t, labels, persistence, picks <= CAUTION
            )
        output[site] = dict(
            training_local=total,
            training_both=len(x),
            training_scored=int(n.sum()),
            training_high=int((y >= 4).sum()),
            training_low=int((y <= 3).sum()),
            test_local=later,
            test_both=len(t),
            test_no_label=int((~np.isfinite(labels)).sum()),
            selection=record,
            scores=scores,
        )
    return dict(
        sites=output,
        radius_mm=RADIUS_MM,
        fields=NAMES,
        source={
            name: digest(Path(__file__).with_name(name + ".py"))
            for name in ("planner", "paneltrial", "amets")
        },
        inputs={name: item["sha256"] for name, item in FILES.items()},
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path, default=Path("work/raw"))
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        p.error("Use a new output file")
    report = experiment(args.raw)
    with args.out.open("x", encoding="utf-8") as stream:
        stream.write(serialize(report) + "\n")
