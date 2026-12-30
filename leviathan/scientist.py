"""Active symbolic discrimination using intensity-only controlled experiments.

The learner sees power settings and images, never the generator's coefficients,
phases, gradients or time-stepping internals. It can also ingest bench images.
"""

from __future__ import annotations

from itertools import combinations, product

import numpy as np

from .envelope import Medium, contrast, grid, numbers, paired_images, pulses

LEVELS = (0.5, 1.5)
DT = 0.0125
# Reflection admits even spatial derivatives. Coefficients are fitted, not supplied.
TERMS = tuple(product(range(1, 6), range(0, 7, 2), range(1, 5)))


def factor(levels, q):
    lo, hi = levels
    return (hi**q - lo**q) / (hi - lo)


def kernels(x):
    """Periodic Gaussian test functions for noise-robust weak differentiation."""
    w = np.stack(
        [
            np.exp(-0.5 * ((x - c) / scale) ** 2)
            for c in np.arange(-5, 6)
            for scale in (0.65, 1.6)
        ]
    )
    w /= w.sum(1, keepdims=True)
    return {k: np.fft.ifft((1j * numbers(x)) ** k * np.fft.fft(w)).real for k in range(0, 7, 2)}


def library(x, rho, levels):
    """Apply spatial derivatives to smooth windows rather than observed powers."""
    weights = kernels(x)
    columns = []
    for power, order in product(range(1, 6), range(0, 7, 2)):
        feature = (rho**power @ weights[order].T).ravel()
        for q in range(1, 5):
            columns.append(factor(levels, q) * feature)
    return np.stack(columns, axis=1)


def experiment(x, images, levels, dt=DT):
    if images.ndim != 4 or images.shape[-1] != len(x):
        raise ValueError("Expected [time, power, profile, position] intensity data")
    rho = (images[0, 0] / levels[0] + images[0, 1] / levels[1]) / 2
    weak = (contrast(images, levels, dt) @ kernels(x)[0].T).ravel()
    return library(x, rho, levels), weak


def candidates(design, target):
    norms = np.sum(design**2, 0)
    coefs = (target @ design) / np.maximum(norms, 1e-25)
    errors = np.linalg.norm(design * coefs - target[:, None], axis=0) / max(
        1e-12, np.linalg.norm(target)
    )
    return coefs, errors


def choose(x, rho, coefs, indices, choices):
    """Maximize worst pair separation per launch at fixed camera noise.

    Uses inputs only. No results from the proposed experiments are requested here.
    """
    if len(indices) < 2:
        raise ValueError("No unresolved pair")
    rows = []
    for levels in choices:
        design = library(x, rho, levels)[:, indices]
        scale = np.hypot(1 / levels[0], 1 / levels[1]) / (levels[1] - levels[0])
        pred = design * coefs[indices]
        separation = min(
            np.mean((pred[:, i] - pred[:, j]) ** 2) ** 0.5
            for i, j in combinations(range(len(indices)), 2)
        )
        rows.append(
            dict(levels=levels, separation=separation, utility=separation / scale / sum(levels))
        )
    return sorted(rows, key=lambda row: -row["utility"])


def identify(design, target, max_terms=2, tolerance=0.003):
    """Exact one- or two-term subset search. Prefer a short adequate equation."""
    if max_terms not in (1, 2):
        raise ValueError("Supported term limits are one and two")
    if np.linalg.norm(target) < 1.0e-10:
        return dict(terms=[], residual=0.0, adequate=False)
    one, errors = candidates(design, target)
    i = int(errors.argmin())
    selected = [i]
    weights = [one[i]]
    residual = errors[i]
    if residual > tolerance and max_terms == 2:
        gram = design.T @ design
        dots = design.T @ target
        # All nonsingular pairs, evaluated in normalized coordinates.
        norm = np.sqrt(np.maximum(gram.diagonal(), 1e-30))
        c = gram / norm[:, None] / norm
        r = dots / norm
        ii, jj = np.triu_indices(len(r), 1)
        ok = np.abs(c[ii, jj]) < 1 - 1.0e-8
        if ok.any():
            ii, jj = ii[ok], jj[ok]
            corr = c[ii, jj]
            score = (r[ii] ** 2 + r[jj] ** 2 - 2 * corr * r[ii] * r[jj]) / (1 - corr**2)
            best = int(score.argmax())
            selected = [int(ii[best]), int(jj[best])]
            weights = np.linalg.lstsq(design[:, selected], target, rcond=None)[0]
            residual = np.linalg.norm(design[:, selected] @ weights - target) / np.linalg.norm(
                target
            )
    terms = [
        dict(
            index=i,
            power=TERMS[i][0],
            derivative=TERMS[i][1],
            exposure=TERMS[i][2],
            coefficient=b,
        )
        for i, b in zip(selected, weights, strict=True)
    ]
    return dict(terms=terms, residual=residual, adequate=bool(residual < tolerance))


def forecast(law, design):
    return sum(
        (t["coefficient"] * design[:, t["index"]] for t in law["terms"]), np.zeros(len(design))
    )


def assess(law, pair):
    design, target = pair
    prediction = forecast(law, design)
    error = prediction - target
    scale = np.linalg.norm(target)
    return dict(
        rmse=np.mean(error**2) ** 0.5,
        relative=np.linalg.norm(error) / scale if scale > 1.0e-7 else None,
        sign_agreement=np.mean((target > 0) == (prediction > 0)),
        fitted_slope=float(target @ prediction / max(float(prediction @ prediction), 1.0e-20)),
    )


def pool(*pairs):
    return tuple(np.concatenate(cols) for cols in zip(*pairs, strict=True))


def frames(x, p, medium, levels=LEVELS, dt=DT, **kwargs):
    return experiment(x, paired_images(x, p, levels, medium, dt=dt, **kwargs), levels, dt)


def investigate(seed=3189, progress=print):
    x = grid()
    medium = Medium()
    base = pulses(x, 12, seed)
    first = frames(x, base, medium)
    coef, err = candidates(*first)
    contenders = np.flatnonzero(err <= err.min() + 0.003)
    progress(
        f"{len(TERMS)} expressions. {len(contenders)} indistinguishable on first launch pair"
    )
    # Lab costs and candidate power pairs are fixed before seeing the response.
    proposed = pulses(x, 8, seed + 1)
    menu = [
        (0.25, 0.75),
        (0.4, 1.2),
        (0.5, 1.5),
        (0.5, 2.0),
        (0.7, 1.5),
        (0.8, 2.0),
        (1.0, 2.2),
        (0.4, 2.2),
    ]
    priorities = choose(x, abs(proposed) ** 2, coef, contenders, menu)
    next_levels = priorities[0]["levels"]
    expected = library(x, abs(proposed) ** 2, next_levels)[:, contenders] * coef[contenders]
    probe = int(np.argmax(np.ptp(expected, axis=1)))
    second = frames(x, proposed, medium, next_levels)
    both = pool(first, second)
    law = identify(*both)
    alternatives = [
        dict(
            index=i,
            power=TERMS[i][0],
            order=TERMS[i][1],
            exposure=TERMS[i][2],
            fit=coef[i],
            before=err[i],
            prediction=expected[probe, j],
            after=np.linalg.norm(expected[:, j] - second[1]) / np.linalg.norm(second[1]),
        )
        for j, i in enumerate(contenders)
    ]
    progress(f"Next power levels {next_levels}. Selected {law['terms']}")
    unseen = pulses(x, 24, seed + 2)
    test_levels = (0.63, 1.26)
    test = frames(x, unseen, medium, test_levels)
    tests = {
        "unseen": assess(law, test),
        "refined": assess(law, frames(x, unseen, medium, test_levels, dt=DT / 2, substeps=24)),
        "defocusing": assess(law, frames(x, unseen, Medium(cubic=-1.0), test_levels)),
        "linear": assess(law, frames(x, unseen, Medium(cubic=0.0), test_levels)),
        "phase_error": assess(law, frames(x, unseen, medium, test_levels, phase_defect=0.3)),
    }
    for sigma in (1.0e-6, 1.0e-5, 1.0e-4):
        tests[f"noise_{sigma:g}"] = assess(
            law, frames(x, unseen, medium, test_levels, noise=sigma)
        )
    shifted = Medium(quintic=-0.22)
    challenge = frames(x, pulses(x, 16, seed + 3), shifted, test_levels)
    old = assess(law, challenge)
    if old["relative"] > 0.02:
        revised = identify(
            *pool(challenge, frames(x, pulses(x, 12, seed + 4), shifted, next_levels))
        )
        final = frames(x, pulses(x, 24, seed + 5), shifted, (0.45, 1.65))
        revision = dict(
            old=old, law=revised, fresh=assess(revised, final), old_fresh=assess(law, final)
        )
    else:
        revision = None
    sample = unseen[0:1]
    image = paired_images(x, sample, test_levels, medium)
    design, y = experiment(x, image, test_levels)
    return dict(
        seed=seed,
        candidates=len(TERMS),
        first_levels=LEVELS,
        first_profiles=len(base),
        priorities=priorities,
        probe=probe,
        actual=second[1][probe],
        contenders=alternatives,
        law=law,
        tests=tests,
        revision=revision,
        dt=DT,
        test_profiles=len(unseen),
        sample=dict(
            x=x,
            base=abs(sample[0]) ** 2,
            levels=test_levels,
            centers=np.arange(-5, 6),
            pred=forecast(law, design)[::2],
            observed=y[::2],
        ),
    )
