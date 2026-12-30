"""Full space-time refinement, matched clocks and an adversarial third-grid check."""

from __future__ import annotations

import numpy as np

from .catalogue import basis, measure, nearest, ordered_runs, reflection, shared_launch
from .census import OFFSETS, REPRESENTATIVES, compute, load
from .observability import confusion
from .twins import catalogue, highest, packet


def hardest(coarse, fine):
    """First original, then near-threshold fine, switches and largest changes."""
    near = np.argsort(abs(fine - 8), kind="stable")
    switch = (coarse >= 8) != (fine >= 8)
    worst = np.argsort(-abs(coarse - fine), kind="stable")[:4]
    all_ids = np.r_[0, near[:4], near[switch[near]], worst]
    reps = [min(int(k), len(fine) - 1 - int(k)) for k in all_ids]
    return list(dict.fromkeys(reps))[:20]


def third_grid(folder, low, high, progress):
    chosen = hardest(low, high)
    progress(f"Third-grid check on {len(chosen)} selected pairs")
    compute(folder, words=chosen, grid=144, step=0.125, progress=progress)
    extra = load(folder, chosen, 144, 0.125)
    indices = np.array([[i, len(high) - 1 - i] for i in chosen])
    return dict(
        words=indices,
        coarse=low[indices],
        fine=high[indices],
        finer=extra["height"],
        changed=np.count_nonzero((extra["height"] >= 8) != (high[indices] >= 8)),
        max_abs_energy_drift=abs(extra["drift"]).max(),
        max_sampled_slope=extra["slope"].max(),
    )


def evaluate(folder, earlier, archive, progress=print):
    sea = packet()
    with np.load(earlier, allow_pickle=False) as f:
        coarse = ordered_runs(f)
    compute(folder, grid=96, step=0.125, progress=progress)
    fresh = load(folder, range(REPRESENTATIVES), 96, 0.125)
    finer = ordered_runs(fresh)
    np.savez_compressed(archive, **fresh)
    low, high = coarse["height"], finer["height"]
    downsample = np.array([highest(row[::2])[2] for row in finer["trace"]])
    labels = high >= 8
    shifted = (low >= 8) != labels
    change = high - low
    audit = third_grid(folder, low, high, progress)
    signs, ref = catalogue(sea, np.arange(-18.0, 18.01, 0.125))
    linear = basis(sea, signs)
    probe = int(np.flatnonzero(OFFSETS == 138)[0])
    query = finer["history"][:, probe, :]
    indices, distances = nearest(linear[:, probe, :], query)
    source = ref >= 2
    calls = source[indices]
    z = shared_launch(linear, finer["history"])
    c = shared_launch(linear, coarse["history"])
    layouts = {}
    for name, records, y in [
        ("fine", z, labels),
        ("mixed_fine", np.concatenate([linear, z]), np.r_[source, labels]),
        ("all", np.concatenate([linear, c, z]), np.r_[source, low >= 8, labels]),
    ]:
        progress(f"Computing {name} geometry")
        layouts[name] = measure(records, y, probe)
    examples = []
    ids = np.r_[0, 1023, np.flatnonzero(calls != labels), np.flatnonzero(shifted)]
    for word in list(dict.fromkeys(ids))[:16]:
        examples.append(
            dict(
                word=word,
                probe=query[word],
                linear_probe=linear[word, probe],
                matched_probe=linear[indices[word], probe],
                target=finer["trace"][word],
            )
        )
    return dict(
        grid=96,
        step=0.125,
        words=len(high),
        height=high,
        downsampled=downsample,
        max_abs_energy_drift=abs(fresh["drift"]).max(),
        max_sampled_slope=fresh["slope"].max(),
        rmse=np.sqrt(np.mean(change**2)),
        p95=float(np.quantile(abs(change), 0.95)),
        max_difference=abs(change).max(),
        near_threshold=int((abs(high - 8) < 0.1).sum()),
        changed_indices=np.flatnonzero(shifted),
        sampling_changes=int(((downsample >= 8) != labels).sum()),
        matched=indices,
        residual=distances,
        confusion=confusion(labels, calls),
        exact=int(np.count_nonzero(indices == np.arange(len(indices)))),
        line=reflection(labels),
        changed_from_linear=np.flatnonzero(source != labels),
        geometry=layouts,
        third_grid=audit,
        examples=examples,
    )
