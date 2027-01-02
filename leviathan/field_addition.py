"""Check a fixed local sensor with one extra channel on the earlier AMETS split."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from . import augment, paneltrial, planner
from .records import digest, save

NAMES = paneltrial.NAMES


def encode(x, y):
    lines = [
        "world,read:Local,read:Mean,read:Remote:2,read:Wait:3:5,loss:Normal,loss:Precaution"
    ]
    for i, (signals, height) in enumerate(zip(x, y, strict=True)):
        if not np.isfinite(height):
            continue
        readings = ",".join(f"{v / 1000:.3f}" for v in signals)
        lines.append(f"{i},{readings},{int(height >= 4)},{int(height <= 3)}")
    return "\n".join(lines) + "\n"


def choose(x, y):
    t = planner.parse(encode(x, y))
    result = augment.analyze(t, list(NAMES[1:]), limit=1, error="0.05", by=5)
    a = result["conservative"]
    return dict(
        worlds=result["worlds"],
        pairs=a["conflicts_by_size"][1],
        residual=a["residual_by_size"][1],
        sufficient=a["sufficient_now"],
        status=result["status"],
        recommended=a["recommended"],
        candidates=[{k: v for k, v in row.items() if k != "worlds"} for row in a["candidates"]],
    )


def methods():
    return {
        k: digest(Path(__file__).with_name(k + ".py"))
        for k in (
            "field_addition",
            "paneltrial",
            "amets",
            "coast",
            "observations",
            "planner",
            "augment",
        )
    }


def experiment(raw):
    tables = paneltrial.load(raw)
    result = {}
    for name in paneltrial.SITES:
        _, x, y, _ = paneltrial.aligned(tables, name, 1)
        design = choose(x, y)
        t, reports, labels, _ = paneltrial.aligned(tables, name, 2)
        persistence = (reports[:, 0] >= 3500).astype(np.int8)
        scores = {}
        for key in NAMES:
            active = ["Local"] if key == "Local" else ["Local", key]
            action = paneltrial.issue(x, y, reports, active)
            scores[key] = dict(
                rule=paneltrial.evaluate(t, labels, action),
                matched=paneltrial.evaluate(
                    t, labels, persistence, action <= paneltrial.CAUTION
                ),
            )
        result[name] = dict(design=design, scores=scores)
    return dict(
        sites=result,
        methods=methods(),
        sources={k: item["sha256"] for k, item in paneltrial.FILES.items()},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--raw", default=Path("work/raw"), type=Path)
    args = parser.parse_args()
    if args.out.exists() or args.out.is_symlink():
        parser.error("Use a new output path")
    result = experiment(args.raw)
    save(args.out, result)
    print(args.out)
