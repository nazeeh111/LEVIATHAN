"""Assemble numerical counterfactuals for the five known failures and a control.

The numerical records motivate explicit action exclusions. Integer proof
readers consume the exclusions, not a numerical solver's claim to accuracy.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from . import spillover
from .policy import record
from .records import digest, read

WORLDS = (1, 152, 176, 271, 399, 778)
GRIDS = (96, 144)


def assemble(survey, focus, folder):
    ident = spillover.identity()
    saved = {}
    for pair in [*survey["pairs"], focus]:
        for key in ("before", "after"):
            r = pair[key]
            saved[r["grid"], r["word"], r["command"]] = r
    if survey["identity"] != ident or focus["identity"] != ident:
        raise ValueError("Changed numerical inputs")
    rows = []
    for grid in GRIDS:
        for word in WORLDS:
            values = {}
            for k in ["untreated", "A", "B"]:
                entry = saved.get((grid, word, k))
                if entry is None:
                    entry = spillover.checked(folder, ident, word, k, grid)
                values[k] = entry
            rows.append(
                dict(
                    grid=grid,
                    word=word,
                    fields=values,
                    changes={
                        k: spillover.effect(values["untreated"], values[k]) for k in ("A", "B")
                    },
                )
            )
    return dict(identity=ident, entries=rows)


def check(result, survey, focus):
    if (
        result["identity"] != spillover.identity()
        or not result["identity"] == survey["identity"] == focus["identity"]
    ):
        raise ValueError("Incompatible paired solver")
    if [(r["grid"], r["word"]) for r in result["entries"]] != [
        (n, w) for n in GRIDS for w in WORLDS
    ]:
        raise ValueError("Unexpected world list")
    exclusions = {}
    for row in result["entries"]:
        n, w = row["grid"], row["word"]
        fields = row["fields"]
        for k in ("untreated", "A", "B"):
            field = fields[k]
            h = np.asarray(field["height"])
            if (
                (field["grid"], field["word"], field["command"]) != (n, w, k)
                or h.shape != (25, 25)
                or not np.all(np.isfinite(h))
                or np.any(h < 0)
            ):
                raise ValueError("Invalid survey cell")
            i, j = np.unravel_index(h.argmax(), h.shape)
            if (
                field["maximum"] != float(h[i, j])
                or field["location"] != [int(24 * j - 288), int(24 * i - 288)]
                or abs(field["target"] - h[15, 12]) > 1e-10
                or field["discrepancy"] > 1e-10
                or field["target"] > field["range"] + 1e-10
            ):
                raise ValueError("Inconsistent survey point")
            if k != "untreated":
                score = spillover.effect(fields["untreated"], field)
                if score != row["changes"][k]:
                    raise ValueError("Counterfactual scores changed")
                if n == 96 and score["added"]:
                    exclusions[str(w)] = exclusions.get(str(w), "") + k
        for pair in [*survey["pairs"], focus]:
            after = pair["after"]
            if (after["grid"], after["word"]) == (n, w):
                if (
                    fields[after["command"]] != after
                    or fields["untreated"] != pair["before"]
                    or row["changes"][after["command"]] != pair["summary"]
                ):
                    raise ValueError("Common simulation changed")
    return exclusions


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--survey", type=Path, default=Path("runs/local/spillover/survey.json"))
    p.add_argument("--focus", type=Path, default=Path("runs/local/grid-152.json"))
    p.add_argument("--out", type=Path, default=Path("runs/local/conflicts"))
    args = p.parse_args()
    if args.out.is_symlink() or (
        args.out.exists()
        and any(args.out.iterdir())
        and not (args.out / "replays.json").is_file()
        and not any(args.out.glob("96-1-*.json"))
    ):
        p.error("Use a dedicated simulation directory")
    args.out.mkdir(parents=True, exist_ok=True)
    with threadpool_limits(1):
        src = read(args.survey)
        extra = read(args.focus)
        output = assemble(src, extra, args.out)
        print(check(output, src, extra))
        target = args.out / "replays.json"
        record(target, output)
        print(digest(target))
