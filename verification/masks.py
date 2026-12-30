"""Rational error audit and archived mask simulation checks. Standard library only."""

from __future__ import annotations

import hashlib
import json
from fractions import Fraction as F
from itertools import combinations, product
from math import log2, pi, sin
from pathlib import Path

BASE = Path(__file__).resolve().parent
NOISE = F(1, 1000)
M = ((7, 32, 0), (32, 100, 0), (0, 0, -96))


def need(ok):
    if not ok:
        raise ArithmeticError("Phase-mask result could not be verified")


def cross(u, v):
    return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])


def dot(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def apply(A, v):
    return tuple(dot(r, v) for r in A)


def inverse(A):
    rows = [cross(A[(i + 1) % 3], A[(i + 2) % 3]) for i in range(3)]
    det = dot(A[0], rows[0])
    if det == 0:
        return None
    return [tuple(F(k, det) for k in col) for col in zip(*rows, strict=True)]


MI = inverse(M)


def corner_bound(inv):
    # inv is the inverse of ten times the mask matrix. Antipodal
    # errors produce the same extremum over the phase coefficients.
    trials = []
    for h in product((0, 2), repeat=3):
        v = tuple(10 * x * NOISE for x in apply(inv, h))
        linear = NOISE + sum(map(abs, v)) / 5
        trials.append(linear + abs(dot(v, apply(MI, v))) / 4)
    return max(trials)


def full_upper(inv, lower):
    # For each fixed reading error, maximize the phase contribution
    # at one of the eight vertices. Then optimize the remaining quadratic
    # over the reading-error box. Bound uncompetitive faces by absolute sums.
    cols = [apply(inv, [-1] * 3), *zip(*inv, strict=True)]
    H = [[25 * dot(u, apply(MI, v)) * NOISE**2 for v in cols] for u in cols]
    greatest = F(0)
    for signs in product((-1, 1), repeat=3):
        c = [(2 * dot(signs, x) - (i == 0)) * NOISE for i, x in enumerate(cols)]
        if sum(map(abs, c)) + sum(abs(a) for row in H for a in row) <= lower:
            continue
        # Every coefficient with a strict derivative sign is forced to
        # its corresponding endpoint at an extremum of fixed sign.
        free = [k for k in range(4) if abs(c[k]) <= 2 * sum(map(abs, H[k]))]
        need(len(free) <= 1)
        for direction in (1, -1):
            z = [direction * (1 if a > 0 else -1) for a in c]
            if not free:
                greatest = max(greatest, abs(dot(c, z) + dot(z, apply(H, z))))
                continue
            j = free[0]
            z[j] = 0
            a = H[j][j]
            b = c[j] + 2 * dot(H[j], z)
            d = dot(c, z) + dot(z, apply(H, z))
            candidates = [-1, 1]
            if a != 0 and abs(b) <= 2 * abs(a):
                candidates.append(-b / (2 * a))
            greatest = max(greatest, *(abs(a * t * t + b * t + d) for t in candidates))
    return max(greatest, lower)


def optimal(masks):
    menu = [v for v in product(range(-2, 3), repeat=3) if sum(map(abs, v)) == 2]
    rivals = []
    for rows in combinations(menu, 3):
        inv = inverse(rows)
        if inv:
            rivals.append(corner_bound(inv))
    chosen = [tuple(F(str(v)) * 10 for v in row) for row in masks]
    need(len(chosen) == 3 and all(v in menu for v in chosen))
    inv = inverse(chosen)
    lower = corner_bound(inv)
    upper = full_upper(inv, lower)
    return dict(
        full_rank=len(rivals),
        minimum_lower=str(min(rivals)),
        selected_lower=str(lower),
        selected_upper=str(upper),
        best_proven=upper == min(rivals),
    )


def verify(file=BASE / "mask-study.json"):
    data = json.loads(file.read_text())
    plan = data["selection"]
    masks = plan["chosen"]["masks"]
    result = optimal(masks)
    need(result["full_rank"] == plan["full_rank"] == 544 and result["best_proven"])
    axis = inverse(((2, 0, 0), (0, 2, 0), (0, 0, 2)))
    need(full_upper(axis, corner_bound(axis)) == F(result["selected_upper"]))
    need(float(F(result["selected_upper"])) <= plan["chosen"]["upper"] + 1e-12)
    need(set(data["challenges"]) == {"deceptive", "saturating", "ripple"})
    for name, c in data["challenges"].items():
        levels = [0.25 * 2 ** (i / 5) for i in range(21)]
        truth = [
            s / (1 + 0.8 * s) ** 2
            + (0.35 * sin(2 * pi * log2(4 * s)) if name == "ripple" else 0)
            for s in levels
        ]
        need(all(abs(x - y) < 1e-12 for x, y in zip(truth, c["truth"], strict=True)))
        need(len(c["tests"]) == 2)
        for test, fine in zip(c["tests"], (False, True), strict=True):
            need(test["fine"] is fine)
            errors = []
            for phase, expected, observations in zip(
                c["phase"], truth, test["measurements"], strict=True
            ):
                for add, y in zip([[0, 0, 0], *masks], observations, strict=True):
                    r, s, t = [x + v for x, v in zip(phase, add, strict=True)]
                    slope = r + 2 * s
                    curv = -4 * t
                    third = -r - 8 * s
                    exact = 5 / 24 + slope**2 - 6 * (curv**2 + slope * third) - expected
                    errors.append(abs(exact - y))
            need(abs(max(errors) - test["readout_max"]) < 1e-11)
            diff = max(abs(x - y) for x, y in zip(truth, test["recovered"], strict=True))
            need(abs(diff - test["response_max"]) < 1e-11)
        need(c["noisy_max"] <= c["combined_bound"] and c["mismatch_max"] > c["combined_bound"])
    fake = data["deception"]
    rival = data["challenges"]["ripple"]["truth"]
    real = data["challenges"]["saturating"]["truth"]
    for kind, values in (("wrong_covered", rival), ("true_covered", real)):
        count = sum(
            a <= v <= b for a, b, v in zip(fake["lower"], fake["upper"], values, strict=True)
        )
        need(count == fake[kind])
    pairs = [(i, i + d) for d in (5, 6, 9) for i in range(21 - d)]
    need(
        max(
            abs(rival[j] - rival[i] - v)
            for (i, j), v in zip(pairs, fake["measured"], strict=True)
        )
        < 0.003
    )
    need(
        [i for i, v in enumerate(fake["upper"]) if v < 0] == fake["opposite"] == [4, 9, 14, 19]
    )
    return dict(status="passed", sha256=hashlib.sha256(file.read_bytes()).hexdigest(), **result)


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
