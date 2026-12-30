"""Integer certificate that the two extremal phase words have unique probe readings.

Uses no optimizer. All eliminations are checked here against integer enclosures.
"""

from __future__ import annotations

import hashlib
import json
from itertools import product
from pathlib import Path

from certify import (
    AMP,
    K,
    Q,
    add,
    check,
    circular,
    compact,
    divide,
    enc,
    fixed_text,
    mul,
    neg,
    root,
    rotate,
    sub,
)

DIRECTORY = Path(__file__).parent
# Nearest integer approximation is unnecessary. Each entry is rounded downward
# with absolute error ≤ 2/Q. Reserve all 48 possible errors in every comparison.
RADIUS = 3 * Q // 100 + 2 * 48
TIMES = tuple(range(-75, -29))
TAG = (0, 7, 14, 23, 31, 44)


def columns(modes):
    vectors = {}
    check(len(modes) == 48, "wrong mode count")
    for i, (nx, ny, phase, _) in enumerate(modes):
        if ny % 8 == 0:
            # sin(72 ky)=0 exactly, so the two signs specify the same physical field.
            continue
        kx, ky = mul(enc(nx), K), mul(enc(ny), K)
        omega = root(mul(enc("9.81"), root(add(mul(kx, kx), mul(ky, ky)))))
        # At x=-96, y=138, the + and - phases differ by this whole column.
        mix = mul(AMP, sub(circular(mul(ky, enc(66)))[0], circular(mul(ky, enc(210)))[0]))
        theta = sub(add(mul(kx, enc(-96)), enc(phase)), mul(omega, enc(TIMES[0])))
        z = circular(divide(theta, 4))
        z = rotate(z, z)
        z = rotate(z, z)
        step = circular(neg(omega))
        col = []
        for _ in TIMES:
            col.append(compact(mul(mix, z[0])))
            z = rotate(z, step)
        vectors[i] = tuple(col)
    return vectors


def projections(vectors, proof):
    margins = []
    for line in proof:
        j = line["column"]
        weights = line["weights"]
        check(
            len(weights) == len(TIMES) and all(type(w) is int for w in weights),
            "invalid witness",
        )
        score = {
            i: sum(w * c for w, c in zip(weights, col, strict=True))
            for i, col in vectors.items()
        }
        norm = sum(map(abs, weights))
        # Every subset containing j has projection at least this large.
        low = score[j] + sum(min(0, v) for i, v in score.items() if i != j)
        check(norm and low > RADIUS * norm, "insufficient separating functional")
        margins.append(low // norm - 2 * 48)
        del vectors[j]
    return margins


def subsets(cols):
    values = [(0,) * len(TIMES)]
    for col in cols:
        values.extend([tuple(x + y for x, y in zip(v, col, strict=True)) for v in values])
    return values


def exclude(vectors):
    """Exact meet-in-the-middle sup-norm test. Buckets are a lossless prescreen."""
    cols = list(vectors.values())
    check(len(cols) <= 32, "insufficient pruning")
    half = len(cols) // 2
    width = 2 * RADIUS + 1
    buckets = {}
    for j, row in enumerate(subsets(cols[:half])):
        key = tuple(row[i] // width for i in TAG)
        buckets.setdefault(key, []).append((j, row))
    candidates = 0
    for k, row in enumerate(subsets(cols[half:])):
        intervals = [
            range((-row[i] - RADIUS) // width, (-row[i] + RADIUS) // width + 1) for i in TAG
        ]
        for key in product(*intervals):
            for j, left in buckets.get(key, ()):
                if not (j or k):
                    continue
                candidates += 1
                check(
                    any(abs(x + y) > RADIUS for x, y in zip(left, row, strict=True)),
                    "an alternative assignment remains",
                )
    return candidates


def verify(folder=DIRECTORY):
    data = (folder / "modes.json").read_bytes()
    witnesses = (folder / "projections.json").read_bytes()
    vectors = columns(json.loads(data)["modes"])
    nontrivial = len(vectors)
    margins = projections(vectors, json.loads(witnesses)["witnesses"])
    candidates = exclude(vectors)
    return dict(
        status="passed",
        source_sha256=hashlib.sha256(data).hexdigest(),
        proof_sha256=hashlib.sha256(witnesses).hexdigest(),
        probe_m=[-96, 138],
        observations=len(TIMES),
        window_s=[TIMES[0], TIMES[-1]],
        nontrivial=nontrivial,
        eliminated=len(margins),
        smallest_projection_m=fixed_text(min(margins), Q, up=False),
        residual_subsets=2 ** len(vectors),
        candidate_pairs=candidates,
        opposed_alternatives=0,
        strict_separation_m="0.030",
        robust_radius_m="0.015",
    )


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
