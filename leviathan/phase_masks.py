"""A phase mismatch can mimic another medium. Disambiguate with calibrated masks.

The inference operates on four normalized intensity accelerations at a
turning point. Only the simulation routines see the hidden phase or material.
"""

from __future__ import annotations

import argparse
from itertools import combinations, product
from pathlib import Path

import numpy as np

from .constitutive import (
    LEVELS,
    MODULATION,
    center_images,
    experiment,
    readout,
    truth,
)
from .records import digest, serialize
from .response_graph import families, reconstruct

# Coefficients of sin x, sin(2x), cos(2x). At a crest the phase-dependent
# part of the acceleration ratio is q^T M q in this coordinate system.
M = np.array([[7.0, 32.0, 0.0], [32.0, 100.0, 0.0], [0.0, 0.0, -96.0]])
K = 0.25 / (1 + MODULATION)
RADIUS = 0.2
ERROR = 0.001
CORNERS = np.asarray(list(product((-1.0, 1.0), repeat=4)))
POLES = np.asarray(list(product((-1.0, 1.0), repeat=3))) * RADIUS
DIFF = np.eye(4)[1:] - np.eye(4)[:1]


def quadratic(x):
    return np.einsum("...i,ij,...j->...", x, M, x)


def solve(masks, readings):
    """Recover the arbitrary repeatable phase jet and the response at one power."""
    p = np.asarray(masks, dtype=float)
    b = np.asarray(readings, dtype=float)
    if (
        p.shape != (3, 3)
        or b.ndim == 0
        or b.shape[-1] != 4
        or not np.isfinite(b).all()
        or not np.isfinite(p).all()
    ):
        raise ValueError("Use three known phase masks and four finite readings per power")
    if np.linalg.matrix_rank(p) < 3:
        raise ValueError("The masks do not identify all three phase derivatives")
    operator = 2 * p @ M
    phase = (b @ DIFF.T - quadratic(p)) @ np.linalg.inv(operator).T
    return phase, K + quadratic(phase) - b[..., 0]


def risk(masks, tolerance=ERROR):
    """An attainable lower bound and a safe analytic upper bound on readout error."""
    transform = np.linalg.solve(2 * masks @ M, DIFF)
    # Corner search is exact for the bilinear part. The absolute entry
    # sum of the Hessian term controls its contribution in the entire box.
    e = tolerance * CORNERS
    shift = e @ transform.T
    linear = 2 * POLES @ M @ shift.T - e[:, 0]
    attained = np.max(abs(linear + quadratic(shift)))
    separate = np.max(abs(linear)) + tolerance**2 * np.sum(abs(transform.T @ M @ transform))
    return dict(lower=float(attained), upper=float(separate))


def choose():
    """Rank the menu using geometry and an error budget, before seeing outputs."""
    menu = np.array([v for v in product(range(-2, 3), repeat=3) if sum(map(abs, v)) == 2])
    valid = []
    for ids in combinations(range(len(menu)), 3):
        basis = menu[list(ids)]
        if round(np.linalg.det(basis)) == 0:
            continue
        p = basis / 10
        bounds = risk(p)
        valid.append(dict(masks=p, **bounds))
    best = min(valid, key=lambda x: round(x["upper"], 14))
    return dict(
        chosen=best,
        considered=len(menu),
        full_rank=len(valid),
        nearest_lower=min(r["lower"] for r in valid),
        axis=risk(0.2 * np.eye(3)),
    )


def alias(indices):
    return np.sqrt(0.35 * (1 + np.sin(2 * np.pi * indices / 5)) / 96)


def launch(amplitudes, phase, ripple, fine=False):
    n, delta, steps = (192, 0.00625, 20) if fine else (96, 0.0125, 10)
    x = 2 * np.pi * np.arange(n) / n
    basis = np.array([np.sin(x), np.sin(2 * x), np.cos(2 * x)])
    shape = (1 + MODULATION * np.cos(x)) / (1 + MODULATION)
    values = (
        np.sqrt(amplitudes[..., None])
        * shape
        * np.exp(1j * (phase[..., :3] @ basis + phase[..., 3:4]))
    )
    images = center_images(values, ripple, delta, steps)
    return readout(amplitudes, images, delta)


def deceive():
    pairs = families(21, (5, 6, 9))
    indices = np.asarray(pairs)
    theta = np.zeros((len(pairs), 2, 4))
    # A common odd phase adds the same quadratic term at both powers.
    theta[:, :, 0] = np.random.default_rng(177).uniform(-0.2, 0.2, (len(pairs), 1))
    theta[:, :, 2] = alias(indices)
    result = launch(LEVELS[indices], theta, False)
    measured = result[:, 0] - result[:, 1]
    correct = truth(LEVELS, False)
    wrong = truth(LEVELS, True)
    expected = wrong[indices[:, 1]] - wrong[indices[:, 0]]
    anchor = K - launch(np.array([LEVELS[0]]), np.zeros((1, 4)), False)[0]
    fit = reconstruct(experiment(pairs, measured, anchor))
    if fit["status"] != "bounded":
        raise ArithmeticError("The counterexample failed to imitate a rival medium")
    lo = np.array([v["low"] for v in fit["intervals"]])
    hi = np.array([v["high"] for v in fit["intervals"]])
    return dict(
        largest_mismatch=np.max(abs(theta[:, 0, 2] - theta[:, 1, 2])),
        biggest_difference=max(abs(measured - expected)),
        opposite=np.flatnonzero(hi * correct < 0),
        wrong_covered=int(np.sum((lo <= wrong) & (hi >= wrong))),
        true_covered=int(np.sum((lo <= correct) & (hi >= correct))),
        lower=lo,
        upper=hi,
        measured=measured,
        anchor=anchor,
    )


def challenge(basis, condition):
    seed = 301 if condition == "ripple" else 277
    phase = np.zeros((len(LEVELS), 4))
    rng = np.random.default_rng(seed)
    if condition == "deceptive":
        phase[:, 2] = alias(np.arange(len(LEVELS)))
    else:
        phase[:, :3] = rng.uniform(-0.2, 0.2, (len(LEVELS), 3))
    phase[:, 3] = rng.uniform(-np.pi, np.pi, len(LEVELS))
    add = np.zeros((4, 4))
    add[1:, :3] = basis
    entry = phase[:, None, :] + add[None, :, :]
    inputs = np.broadcast_to(LEVELS[:, None], entry.shape[:-1])
    ripple = condition == "ripple"
    expected = truth(LEVELS, ripple)
    theoretical = K + quadratic(entry[:, :, :3]) - expected[:, None]
    exact, recovered = solve(basis, theoretical)
    if not np.allclose(exact, phase[:, :3], atol=1e-11) or not np.allclose(
        expected, recovered, atol=1e-11
    ):
        raise ArithmeticError("Mask inversion failed")
    tests = []
    for fine in (False, True):
        actual = launch(inputs, entry, ripple, fine)
        estimate, answer = solve(basis, actual)
        tests.append(
            dict(
                fine=fine,
                readout_max=float(np.max(abs(actual - theoretical))),
                response_max=float(np.max(abs(answer - expected))),
                phase_max=float(np.max(abs(estimate - phase[:, :3]))),
                recovered=answer,
                measurements=actual,
            )
        )
    # Challenge the full bound at all 16 corners of the readout error box.
    _, corner = solve(basis, theoretical[:, None, :] + ERROR * CORNERS)
    worst = np.max(abs(corner - expected[:, None]))
    # Separate this from a simulation in which numerical error is also present.
    perturbed = actual + rng.uniform(-ERROR, ERROR, actual.shape)
    _, noisy = solve(basis, perturbed)
    effective = np.max(abs(perturbed - theoretical))
    if np.max(abs(noisy - expected)) > risk(basis, effective)["upper"] + 1e-11:
        raise ArithmeticError("Predicted error envelope failed")
    # Deliberately violate the repeatable phase assumption on one mask.
    changed = entry.copy()
    changed[:, 1, 2] += 0.01
    _, mismatch = solve(basis, launch(inputs, changed, ripple, True))
    return dict(
        truth=expected,
        phase=phase[:, :3],
        tests=tests,
        corner_max=worst,
        combined_tolerance=effective,
        combined_bound=risk(basis, effective)["upper"],
        noisy_max=max(abs(noisy - expected)),
        noisy=noisy,
        mismatch_max=max(abs(mismatch - expected)),
        mismatch=mismatch,
    )


def study():
    schedule = choose()
    masks = schedule["chosen"]["masks"]
    return dict(
        source={
            k: digest(Path(__file__).with_name(k + ".py"))
            for k in ("phase_masks", "response_graph", "constitutive")
        },
        selection=schedule,
        readout_tolerance=ERROR,
        deception=deceive(),
        challenges={
            name: challenge(masks, name) for name in ("deceptive", "saturating", "ripple")
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.out:
        if args.out.exists():
            raise FileExistsError(args.out)
        value = serialize(study())
        with args.out.open("x") as file:
            file.write(value + "\n")
    else:
        print(serialize(study()))
