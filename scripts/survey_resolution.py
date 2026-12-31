"""Test fixed decisions on nested linear surveys with finer sampling.

Use direct floating-point traces. Compare the entire initial classification
with the independent integer calculation before interpreting the refinement.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from leviathan.adjustment import CASES, command
from leviathan.evidence import CHECKS
from leviathan.launch import programs
from leviathan.policy import record
from leviathan.records import read
from leviathan.retime import change
from leviathan.twins import grouped, highest, sign_table

NAMES = ("untreated", "A", "B", "A67", "B67")
SURVEYS = ((8, 24), (16, 24), (16, 12))


def elevations(sea, x, y, time):
    """Each column of the hidden sign matrix selects one group of wave pairs."""
    even, odd = sea.components(x[:, None], y, time)
    signs = sign_table(sea.groups)
    responses = signs @ grouped(odd, sea).reshape((-1, sea.groups)).T
    return responses.reshape((len(signs), len(x), len(time))) + even


def measure(key):
    base, _ = programs()
    sea = change(base, command(key))
    time = np.arange(-288, 289) / 16
    axis = np.arange(-288, 289, 12)
    hits = {s: np.zeros((1024, 576 // s[1] + 1, 576 // s[1] + 1), bool) for s in SURVEYS}
    focus = {str(w): {} for w in CASES}
    margin = 8.0
    for j, y in enumerate(axis[24:], 24):
        z = elevations(sea, axis, y, time)
        # A complete wave cannot exceed the whole trace's range. Use the
        # finest trace as a filter for all the nested samplings.
        span = np.ptp(z, axis=2)
        rejected = span[span < 8 - 1e-7]
        if rejected.size:
            margin = min(margin, 8 - rejected.max())
        for word, i in np.argwhere(span >= 8 - 1e-7):
            height = highest(z[word, i])[2]
            margin = min(margin, abs(height - 8))
            hits[16, 12][word, j, i] = height >= 8
            if not (i % 2 or j % 2):
                coarse = highest(z[word, i, ::2])[2]
                hits[8, 24][word, j // 2, i // 2] = coarse >= 8
                hits[16, 24][word, j // 2, i // 2] = height >= 8
                margin = min(margin, abs(coarse - 8))
        for w, (_, (xx, yy)) in CASES.items():
            if y == abs(yy):
                row = z[w if yy >= 0 else 1023 - w, (xx + 288) // 12]
                focus[str(w)] = {str(hz): highest(row[:: 16 // hz])[2] for hz in (8, 16)}
    # The opposite half of the measurement square is supplied by the
    # opposite phase signs in reverse northing order.
    for field in hits.values():
        mid = field.shape[1] // 2
        field[:, :mid] = field[::-1, :mid:-1]
    if margin <= 1e-8:
        raise ArithmeticError("A height classification needs higher precision")
    return hits, focus


def indices(matrix):
    return {str(i): np.flatnonzero(row).tolist() for i, row in enumerate(matrix) if row.any()}


def compare(new, inner):
    exposed = {k: new[k] & ~new["untreated"] for k in NAMES[1:]}
    blocks = {}
    for label, keys in [("original", ("A", "B")), ("adjusted", ("A67", "B67"))]:
        blocks[label] = {}
        for side, code in enumerate(("lower", "upper")):
            possible = np.asarray(inner["untreated"])[:, side] < 8000000
            for k in keys:
                possible |= (np.asarray(inner[k])[:, side] < 8000000) & ~exposed[k].any((1, 2))
            blocks[label][code] = np.flatnonzero(~possible).tolist()
    return dict(
        blocked=blocks,
        added={k: int(z.sum()) for k, z in exposed.items()},
        affected={k: int(z.any((1, 2)).sum()) for k, z in exposed.items()},
        examples={
            str(w): {k: np.flatnonzero(z[w]).tolist() for k, z in exposed.items()}
            for w in CASES
        },
    )


def study(proof, progress=print):
    inner = {**read(CHECKS / "menus.json")["loss"], **proof["inner_um"]}
    height = {}
    grids = {s: {} for s in SURVEYS}
    with threadpool_limits(limits=1):
        for key in NAMES:
            progress(key)
            values, focus = measure(key)
            if indices(values[8, 24]) != proof["hits"][key]:
                raise ArithmeticError(f"Grid differs from the proof for {key}")
            for w, row in focus.items():
                lo, hi = proof["focus"][w]["height_um"][key]
                if not lo <= row["8"] * 1e6 <= hi:
                    raise ArithmeticError("Witness measurement changed")
            height[key] = focus
            for survey in SURVEYS:
                grids[survey][key] = values[survey]
            if not np.array_equal(values[16, 12][:, ::2, ::2], values[16, 24]):
                raise ArithmeticError("Unmatched sampling positions")
    return dict(
        heights=height,
        surveys=[dict(hz=r, spacing=s, **compare(grids[r, s], inner)) for r, s in SURVEYS],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proof", type=Path, default=CHECKS / "repair-receipt.json")
    parser.add_argument("--out", type=Path, default=Path("runs/local/survey-resolution.json"))
    args = parser.parse_args()
    result = study(read(args.proof), lambda k: print(f"Sampling {k}", flush=True))
    record(args.out, result)
    for row in result["surveys"]:
        print(row["hz"], row["spacing"], row["blocked"])
