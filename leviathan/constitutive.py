"""Power-contrast experiment for non-polynomial envelope laws.

Run with python -m leviathan.constitutive. The simulator is never called
by the design, interval or regression routines. Time is dimensionless.
"""

from __future__ import annotations

import argparse
import json
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
from threadpoolctl import threadpool_limits

from .records import builtin, digest, serialize
from .response_graph import designs, families, infer, reconstruct, worst_distance

LEVELS = 2 ** (np.arange(21) / 5) / 4
DISPERSION = 0.5
MODULATION = 0.2
TOLERANCE = 0.003
PERTURBATION = 0.35


def rate(intensity, ripple):
    """Two test media. Their difference in sensitivity repeats each octave."""
    phase_rate = intensity / (1 + 0.8 * intensity)
    if not ripple:
        return phase_rate
    if intensity.min() < 0.01:
        raise ArithmeticError("Intensity left the defined range of the logarithmic test")
    angle = 2 * np.pi * np.log2(4 * intensity)
    return phase_rate - PERTURBATION * np.log(2) / (2 * np.pi) * np.cos(angle)


def truth(intensity, ripple):
    base = intensity / (1 + 0.8 * intensity) ** 2
    if ripple:
        base += PERTURBATION * np.sin(2 * np.pi * np.log2(4 * intensity))
    return base


def center_images(initial, ripple, delta, steps):
    """Two split-step intervals for each initial field and its conjugate."""
    dt = delta / steps
    n = initial.shape[-1]
    k = np.fft.fftfreq(n, 1 / n)
    free = np.exp(-1j * DISPERSION * k**2 * dt)
    z = np.stack([initial.conj(), initial])
    images = [abs(z[..., 0]) ** 2]
    for _ in range(2):
        z *= np.exp(0.5j * dt * rate(abs(z) ** 2, ripple))
        for j in range(steps):
            z = np.fft.ifft(free * np.fft.fft(z, axis=-1), axis=-1)
            time = dt if j != steps - 1 else 0.5 * dt
            z *= np.exp(1j * time * rate(abs(z) ** 2, ripple))
        images.append(abs(z[..., 0]) ** 2)
    return np.stack([images[2][0], images[1][0], images[0][0], images[1][1], images[2][1]])


def readout(intensities, images, delta, modulation=MODULATION):
    """Return intensity acceleration divided by the prepared spatial curvature."""
    stencil = np.array([-1, 16, -30, 16, -1]) / (12 * delta**2)
    second = np.tensordot(stencil, images, axes=1)
    curvature = -2 * modulation * intensities / (1 + modulation)
    return second / curvature


def measure(pairs, ripple, fine=False, seed=812, mismatch=0.0):
    """A different unknown phase for each pair. One calibrated launch at index 0."""
    n, delta, steps = (192, 0.00625, 20) if fine else (96, 0.0125, 10)
    x = 2 * np.pi * np.arange(n) / n
    s = LEVELS[np.asarray(pairs)]
    samples = np.vstack((s, np.full((1, 2), LEVELS[0])))
    phase_basis = np.stack([np.sin(x), np.cos(2 * x), np.sin(3 * x)])
    coefficients = np.random.default_rng(seed).uniform(-0.2, 0.2, (len(pairs), 3))
    phase = np.zeros((len(samples), 2, n))
    phase[:-1] = (coefficients @ phase_basis)[:, None, :]
    phase[:-1, 1] += mismatch * np.cos(2 * x)
    profile = (1 + MODULATION * np.cos(x)) / (1 + MODULATION)
    start = np.sqrt(samples[..., None]) * profile * np.exp(1j * phase)
    intensity = center_images(start, ripple, delta, steps)
    normalized = readout(samples, intensity, delta)
    reference = DISPERSION**2 / (1 + MODULATION) - normalized[-1, 0]
    return normalized[:-1, 0] - normalized[:-1, 1], reference


def incidence(pairs):
    left, right = np.asarray(pairs).T
    basis = np.eye(len(LEVELS))
    return basis[right] - basis[left]


def controls(design, y, target):
    """Fit three response models from the exact same differences."""
    # Remove the unmeasured additive constant by fixing the first coordinate.
    matrix = design[:, 1:]
    ols = np.linalg.lstsq(matrix, y, rcond=None)[0]
    polynomial = np.stack([LEVELS**k for k in range(1, 5)], axis=1)
    p = np.linalg.lstsq(design @ polynomial, y, rcond=None)[0]
    length = len(matrix)
    slack = -np.eye(length)
    inequality = np.block([[matrix, slack], [-matrix, slack]])
    fit = linprog(
        np.r_[np.zeros(matrix.shape[1]), np.ones(length)],
        A_ub=inequality,
        b_ub=np.r_[y, -y],
        bounds=(None, None),
        method="highs-ds",
    )
    if not fit.success:
        raise ArithmeticError(fit.message)
    return dict(
        least_squares=target[:, 1:] @ ols,
        polynomial=target @ polynomial @ p,
        absolute=target[:, 1:] @ fit.x[: matrix.shape[1]],
    )


def experiment(pairs, values, anchor):
    return dict(
        intensities=LEVELS,
        anchor=anchor,
        anchor_tolerance=TOLERANCE,
        edges=pairs,
        changes=values,
        tolerance=TOLERANCE,
        failures=1,
    )


def trial(pairs, ripple, choices):
    held = [p for p in combinations(range(len(LEVELS)), 2) if p not in pairs]
    initial = np.array([j - i == 5 for i, j in pairs])
    observed, anchor = measure(pairs, ripple)
    refined, fine_anchor = measure(pairs, ripple, True)
    incompatible, _ = measure(pairs, ripple, mismatch=0.1)
    exact = truth(LEVELS, ripple)
    design, target = incidence(pairs), incidence(held)
    simulated, _ = measure(held, ripple, seed=1013)
    actual = target @ exact
    expected = design @ exact
    changed = infer(len(exact), pairs, incompatible, TOLERANCE, failures=1)
    result = dict(
        exact=exact,
        anchor=anchor,
        first=observed[initial],
        observed=observed,
        refined=refined,
        fine_anchor=fine_anchor,
        mismatched=incompatible,
        withheld_readout=simulated,
        error=dict(
            contrast=np.max(abs(observed - expected)),
            refined=np.max(abs(refined - expected)),
            anchor=abs(anchor - exact[0]),
            fine_anchor=abs(fine_anchor - exact[0]),
            withheld=np.max(abs(simulated - actual)),
        ),
        mismatch=dict(
            consistent=changed is not None, maximum=np.max(abs(incompatible - expected))
        ),
        withheld=len(held),
        scores={},
    )
    noise = np.random.default_rng(361).uniform(-0.002, 0.002, size=len(pairs))
    u, v = np.asarray(held).T
    fault = pairs.index((0, 5))
    for label, offset in (("bounded", 0.0), ("fault", 0.23)):
        y = observed + noise
        y[fault] += offset
        residual = abs(y - expected)
        bounded = residual.copy()
        if offset:
            bounded[fault] = 0.0
        source = experiment(pairs, y, anchor)
        recovered = reconstruct(source)
        if max(bounded.max(), abs(anchor - exact[0])) > TOLERANCE:
            raise ArithmeticError("Simulated error exceeds declared measurement model")
        if recovered["status"] != "bounded":
            raise ArithmeticError("Full experimental design should resolve all levels")
        bounds = infer(len(exact), pairs, y, TOLERANCE, failures=1)
        low = np.array([p["low"] for p in recovered["intervals"]])
        high = np.array([p["high"] for p in recovered["intervals"]])
        lo, hi = bounds["lower"][u, v], bounds["upper"][u, v]
        if (
            np.any(low > exact)
            or np.any(high < exact)
            or np.any(lo > actual)
            or np.any(hi < actual)
        ):
            raise ArithmeticError("Lost a true synthetic answer")
        radius = (choices["distance"] + 1) * TOLERANCE
        if max(high - low) / 2 > radius + 1e-11:
            raise ArithmeticError("Interval exceeds the worst-case radius")
        predictions = controls(design, y, target)
        predictions["interval"] = (lo + hi) / 2
        result["scores"][label] = dict(
            contrasts=y,
            predictions=predictions,
            largest_good_error=bounded.max(),
            feasible_omissions=recovered["feasible_omissions"],
            lower=low,
            upper=high,
            maximum_radius=max(high - low) / 2,
            max_level_error=max(abs((low + high) / 2 - exact)),
            held_truth_covered=int(np.count_nonzero((lo <= actual) & (actual <= hi))),
            errors={
                k: dict(
                    rmse=np.sqrt(np.mean((value - simulated) ** 2)),
                    maximum=max(abs(value - simulated)),
                )
                for k, value in predictions.items()
            },
        )
    return result


def irregular():
    # A feasible witness from scripts/find_pairs.py. Its distance is checked
    # directly. The search does not certify a minimal number of pairs.
    edges = [
        (0, 3),
        (0, 5),
        (0, 6),
        (0, 7),
        (0, 8),
        (0, 9),
        (0, 10),
        (1, 2),
        (1, 3),
        (1, 6),
        (2, 6),
        (2, 7),
        (3, 8),
        (4, 8),
        (4, 9),
        (4, 11),
        (5, 10),
        (5, 14),
        (6, 11),
        (7, 12),
        (7, 16),
        (8, 13),
        (8, 18),
        (9, 14),
        (9, 17),
        (10, 15),
        (10, 16),
        (10, 19),
        (10, 20),
        (11, 16),
        (12, 17),
        (12, 20),
        (13, 18),
        (13, 19),
        (14, 19),
        (15, 17),
        (15, 20),
        (16, 18),
    ]
    return dict(edges=edges, distance=worst_distance(len(LEVELS), edges))


def study(progress=lambda _: None):
    rows = designs()
    choices = next(r for r in rows if 5 in r["steps"])
    pairs = families(len(LEVELS), choices["steps"])
    progress(f"Optimal designs: {rows[0]}, starting with step 5: {choices}")
    simulations = {}
    with threadpool_limits(1):
        for law in ("saturating", "ripple"):
            progress("Simulating " + law)
            simulations[law] = trial(pairs, law == "ripple", choices)
    return dict(
        source={
            k: digest(Path(__file__).with_name(k + ".py"))
            for k in ("constitutive", "response_graph")
        },
        intensities=LEVELS,
        design=choices,
        alternatives=rows,
        irregular=irregular(),
        edges=pairs,
        tolerance=TOLERANCE,
        laws=simulations,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="New JSON report path")
    parser.add_argument(
        "--example", type=Path, help="Write a synthetic corrupted trial for the recover command"
    )
    args = parser.parse_args()
    if args.example:
        pairs = families(len(LEVELS), (5, 6, 9))
        values, anchor = measure(pairs, True)
        values += np.random.default_rng(361).uniform(-0.002, 0.002, size=len(pairs))
        values[pairs.index((0, 5))] += 0.23
        with args.example.open("x") as file:
            file.write(serialize(experiment(pairs, values, anchor)) + "\n")
        return
    if args.out:
        if args.out.exists():
            raise FileExistsError(args.out)
        content = serialize(study(print))
        with args.out.open("x") as file:
            file.write(content + "\n")
    else:
        print(json.dumps(study(), default=builtin, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
