"""Compare linear, nonlinear and mixed-model sensor decisions without test tuning."""

from __future__ import annotations

import numpy as np
from scipy.spatial.distance import cdist

from .census import OBSERVED, OFFSETS, REPRESENTATIVES, compute, load
from .layout import analyze
from .observability import RADII, confusion, distances, frontier
from .twins import catalogue, grouped, packet


def ordered_runs(collected):
    """A reflected representative has all its signs reversed."""
    restore = {}
    for key in ("history", "trace", "height"):
        values = collected[key]
        restore[key] = np.concatenate([values[:, 0], values[::-1, 1]])
    return restore


def basis(sea, signs):
    histories = []
    for d in OFFSETS:
        e, o = sea.components(-96.0, d, OBSERVED)
        histories.append(e + signs @ grouped(o, sea).T)
    return np.stack(histories, axis=1)


def nearest(train, query):
    distance = cdist(query, train, metric="chebyshev")
    j = distance.argmin(1)
    return j, distance[np.arange(len(j)), j]


def geometry(histories, labels):
    result = []
    for offset, h in zip(OFFSETS, histories.transpose(1, 0, 2), strict=True):
        result.append(dict(offset=offset, **frontier(distances(h, labels))))
    return result


def design(rows):
    full = max(rows, key=lambda item: item["radius"])
    choices = []
    for k, radius in enumerate(RADII):
        picked = max(
            rows,
            key=lambda r: (
                r["curve"][k]["zero_false"],
                -r["curve"][k]["min_errors"],
                r["radius"],
            ),
        )
        choices.append(dict(offset=picked["offset"], radius=radius))
    return dict(
        max_margin_offset=full["offset"],
        max_margin=full["radius"],
        conservative=choices,
        locations=rows,
    )


def reflection(labels):
    a, b = np.split(labels, 2)
    b = b[::-1]
    return dict(
        discordant=np.count_nonzero(a != b),
        both=np.count_nonzero(a & b),
        neither=np.count_nonzero(~a & ~b),
    )


def refinement_selection(nonlinear, linear, matches=None):
    sample = np.random.default_rng(32501).choice(REPRESENTATIVES, 8, replace=False).tolist()
    near = np.argsort(np.abs(nonlinear - 8), kind="stable")[:5]
    worst = np.argsort(-np.abs(nonlinear - linear), kind="stable")[:3]
    errors = np.array([], dtype=int)
    if matches is not None:
        wrong = (nonlinear >= 8) != (linear[matches] >= 8)
        penalty = abs(nonlinear - 8) + abs(linear[matches] - 8)
        ids = np.flatnonzero(wrong)
        errors = ids[np.argsort(-penalty[ids], kind="stable")[:3]]
    targeted = [min(int(k), 1023 - int(k)) for k in np.r_[near, worst, errors, 0]]
    return sample, list(dict.fromkeys(sample + targeted))


def refinement(folder, coarse, linear, matches, progress):
    sample, selected = refinement_selection(coarse, linear, matches)
    progress("Refining fixed random pairs and boundary cases")
    compute(folder, words=selected, grid=96, step=0.125, progress=progress)
    finer = load(folder, selected, 96, 0.125)
    index = np.array([(v, 1023 - v) for v in selected])
    detail = finer["height"]
    diff = detail - coarse[index]
    flip = (detail >= 8) != (coarse[index] >= 8)
    return dict(
        assignment=index,
        coarse=coarse[index],
        fine=detail,
        random_pairs=sample,
        fine_max_drift=abs(finer["drift"]).max(),
        random_rmse=np.mean(diff[: len(sample)] ** 2) ** 0.5,
        random_changes=int(flip[: len(sample)].sum()),
        targeted_changes=int(flip[len(sample) :].sum()),
    )


def shared_launch(linear, nonlinear):
    out = nonlinear.copy()
    if np.max(abs(linear[:, :, 0] - out[:, :, 0])) > 1e-10:
        raise ArithmeticError("Inconsistent initial fields")
    out[:, :, 0] = linear[:, :, 0]
    return out


def measure(data, labels, probe):
    info = design(geometry(data, labels))
    info["unknown_bias_138"] = frontier(distances(data[:, probe, :], labels, unknown_bias=True))
    info["budget"] = analyze(data, labels, OFFSETS, OBSERVED, OFFSETS[probe])
    return info


def evaluate(folder, progress=print, archive=None):
    sea = packet()
    collected = load(folder, range(REPRESENTATIVES))
    computed = ordered_runs(collected)
    signs, reference = catalogue(sea, np.arange(-18.0, 18.01, 0.125))
    _, same_step = catalogue(sea, np.arange(-18.0, 18.01, 0.25))
    linear = reference * sea.hs
    heights = computed["height"]
    response = heights >= 8
    x = basis(sea, signs)
    z = computed["history"]
    probe = int(np.flatnonzero(OFFSETS == 138)[0])
    ids, residual = nearest(x[:, probe, :], z[:, probe, :])
    calls = linear[ids] >= 8
    test = confusion(response, calls)
    source = linear >= 8
    progress("Checking ambiguity, margins and zero-false limits")
    common = shared_launch(x, z)
    combined = np.concatenate([x, common])
    mixed_labels = np.r_[source, response]
    geometry_results = {}
    for name, data, labels in [
        ("linear", x, source),
        ("nonlinear", common, response),
        ("mixed", combined, mixed_labels),
    ]:
        g = measure(data, labels, probe)
        geometry_results[name] = g
        progress(f"{name} best margin at {g['max_margin_offset']} m")
    checks = refinement(folder, heights, linear, ids, progress)
    if archive is not None:
        np.savez_compressed(archive, **collected)
    # Full histories and target traces stay in the hashed orbit archive. Small
    # excerpts support local comparison without shipping the entire ensemble.
    examples = []
    for i in dict.fromkeys(
        [0, 1023, *np.flatnonzero(calls != response)[:8], *np.argsort(np.abs(heights - 8))[:6]]
    ):
        examples.append(
            dict(
                word=int(i),
                nonlinear_probe=z[i, probe],
                linear_probe=x[i, probe],
                simulated_target=computed["trace"][i],
                matched=int(ids[i]),
            )
        )
    return dict(
        grid=64,
        step=0.25,
        probe=138,
        words=len(heights),
        linear=linear,
        nonlinear=heights,
        max_abs_energy_drift=float(abs(collected["drift"]).max()),
        max_sampled_slope=float(collected["slope"].max()),
        matched=ids,
        residual=residual,
        confusion=test,
        exact=int((ids == np.arange(len(ids))).sum()),
        line=reflection(response),
        linear_line=reflection(source),
        changed=int((response != source).sum()),
        sampling_changes=int(np.count_nonzero(source != (same_step >= 2))),
        near_threshold=int(np.count_nonzero(abs(heights - 8) < 0.10)),
        geometry=geometry_results,
        refinement=checks,
        examples=examples,
    )
