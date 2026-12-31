"""Recheck the laser comparison after removing whole blocks touching an extreme."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from . import acquisition as ac
from . import diagnose, laser
from .archive import verify
from .evidence import CHECKS
from .policy import record
from .records import digest, read
from .sampling import SCALE
from .sampling_trial import BLOCK, largest


def specification():
    return {
        name: digest(Path(__file__).with_name(name + ".py"))
        for name in ("diagnose", "clock_study", "retrieve", "laser")
    }


def replay(raw, progress=print):
    frozen = read(CHECKS / "selection.json")
    reference = read(CHECKS / "laser.json")
    if frozen["sources"] != ac.sources() or reference["selection"] != digest(
        CHECKS / "selection.json"
    ):
        raise ValueError("Recheck the original selection")
    kernel = ac.model(frozen["correlation"])
    cases = {}
    with threadpool_limits(limits=1):
        for name, entry in laser.INPUTS.items():
            data = np.loadtxt(verify(raw / name, entry))
            dt = laser.CADENCE[name]
            if np.max(np.abs(np.diff(data[:, 0]) * SCALE - dt)) > 0.01:
                raise ValueError("Timestamp sequence changed")
            z = [None if not np.isfinite(v) else round(float(v) * SCALE) for v in data[:, 1]]
            report = diagnose.audit(z, dt, threshold=13600000000)
            items, repeated, metadata = laser.blocks(data, dt)
            levels = [x for x in z if x is not None]
            limits = {"high": max(levels), "low": min(levels)}
            values = {}
            for key in ("spline", "both"):
                values[key] = np.asarray(
                    [ac.recover(b, key, kernel)[0] for b in items], np.int64
                )
            original = laser.comparison(items, repeated, values)
            test = reference["results"][name]
            for key in ("controls", "scores"):
                if any(row != test[key][k] for k, row in original[key].items()):
                    raise ValueError("Original comparison changed")
            ref = np.asarray([largest(b.values)[0] for b in items], np.int64)
            table = [
                (item.index, abs(int(a) - int(h)), abs(int(b) - int(h)))
                for item, h, a, b in zip(
                    items, ref, values["both"], values["spline"], strict=True
                )
            ]
            exclude = {
                key: np.asarray([limit not in b.values for b in items], bool)
                for key, limit in limits.items()
            }
            contrast = {"all": diagnose.summarize(table)}
            for key, mask in exclude.items():
                contrast["without_" + key] = diagnose.summarize(
                    [r for r, keep in zip(table, mask, strict=True) if keep]
                )
            mask = exclude["high"]
            without = laser.comparison(
                [b for b, keep in zip(items, mask, strict=True) if keep],
                repeated[mask],
                {k: row[mask] for k, row in values.items()},
            )
            raw_blocks = [
                i
                for i in range(len(z) // BLOCK)
                if limits["high"] in z[i * BLOCK : (i + 1) * BLOCK]
            ]
            cases[name] = dict(
                clock=report,
                comparison=contrast,
                without_high=without,
                maximum_blocks=len(raw_blocks),
                excluded_from_trial=metadata["blocks"] - metadata["eligible"],
            )
            progress(f"Reproduced both methods on {len(items)} blocks from {name}")
    return dict(sources=specification(), original=digest(CHECKS / "laser.json"), cases=cases)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path, default=Path("work/raw"))
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        p.error("Use a new output file")
    record(args.out, replay(args.raw))
