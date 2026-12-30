"""All layouts with optimal resolved conditioning, including every continuous shift."""

from __future__ import annotations

import argparse
from itertools import combinations
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .design import DURATIONS, NOISE, check_grid, plan
from .records import digest, read, save, serialize
from .recovery import BASE, CAP, LAYOUTS, MODES, SIDE, K, dictionary, direct, functional


def canonical(shape):
    return min(
        tuple(sorted((sign * (u - v)) % 26 for u in shape)) for v in shape for sign in (1, -1)
    )


def classes():
    """Test all quadruples on Z/26, including the two lifts of every residue mod 13."""
    counts = {}
    for q in combinations(range(26), 4):
        if {(u - v) % 13 for u in q for v in q if u != v} == set(range(1, 13)):
            name = canonical(q)
            counts[name] = counts.get(name, 0) + 1
    if sum(counts.values()) != 832 or len(counts) != 16:
        raise ArithmeticError("Unexpected number of difference-set orbits")
    return counts


class Placement:
    """A fixed set of rows. Varying the target covers every common translation."""

    def __init__(self, shape, n):
        self.shape = shape
        self.n = n
        self.rows = BASE * np.asarray(shape)
        a = direct(self.rows, n)
        self.g = a.conj().transpose(0, 2, 1) @ a
        self.eig, self.u = np.linalg.eigh(self.g)
        self.vals = np.maximum(self.eig, 0.0)[:, :, None]
        self.ell = dictionary()[1]
        self.origin = functional(y=0)
        self.cache = {}

    def support(self, locations):
        """Primal values under two norm budgets. Recheck using the unprojected Gram."""
        c = self.origin[:, :, None] * np.exp(-1j * K * np.outer(self.ell, locations))
        u = self.u
        coeff = u.conj().transpose(0, 2, 1) @ c
        power = abs(coeff) ** 2
        a = 1 / CAP**2
        b = self.vals / NOISE**2
        lo = np.zeros(len(locations))
        hi = np.ones_like(lo)
        for _ in range(37):
            t = (lo + hi) * 0.5
            q = (1 - t) * a + t * b
            gradient = np.sum(power * (a - b) / q**2, axis=(0, 1))
            lo = np.where(gradient < 0, t, lo)
            hi = np.where(gradient < 0, hi, t)
        direction = u @ (coeff / ((1 - lo) * a + lo * b))
        gd = self.g @ direction
        size = np.linalg.norm(direction, axis=(0, 1)) / CAP
        size2 = np.sqrt(np.sum((gd * direction.conj()).real, axis=(0, 1))) / NOISE
        scale = np.maximum(size, size2)
        value = np.sum((c.conj() * direction).real, axis=(0, 1)) / scale
        # Decoder weights are T times this direction scaled by t/noise^2.
        multiplier = lo / NOISE**2
        residual = np.linalg.norm(c - gd * multiplier, axis=(0, 1))
        dual = CAP * residual + multiplier * NOISE**2 * size2
        if not np.all(np.isfinite(value)) or np.max(abs(dual - value)) > 2e-5:
            raise ArithmeticError("Inconsistent translated placement")
        return value

    def score(self, y):
        flat = np.ravel(y) % SIDE
        needed = np.array(sorted(set(flat) - self.cache.keys()))
        for i in range(0, len(needed), 128):
            q = needed[i : i + 128]
            self.cache.update(zip(q, self.support(q), strict=True))
        return np.array([self.cache[t] for t in flat]).reshape(y.shape)

    def placement(self, center):
        rows = self.rows + 72.0 - center
        return np.sort((rows + SIDE / 2) % SIDE - SIDE / 2)

    def screen(self):
        # For center in [k,k+1], the whole interval [k-11,k+12] is present.
        knots = np.arange(int(SIDE), dtype=float)
        scores = self.score(knots)
        windows = np.roll(np.r_[scores, scores], 11)
        worst = np.lib.stride_tricks.sliding_window_view(windows, 24)[: len(scores)].max(1)
        k = int(worst.argmin())
        return dict(minimum=worst[k], center=k + 0.5, tests=len(scores)), knots, worst

    def tighten(self, knots, worst, limit):
        """Bisect possible centers, preserving a lower bound on every child cell."""
        cells = knots[worst <= limit]
        bounds = worst[worst <= limit]
        discarded = worst[worst > limit].min(initial=np.inf)
        step = 1.0
        best = None
        for _ in range(10):
            if not len(cells):
                return float(discarded), best
            step *= 0.5
            cells = np.ravel(np.column_stack([cells, cells + step]))
            positions = np.column_stack([cells + step - 12, cells + 12, cells + 0.5 * step])
            bounds = np.maximum(np.repeat(bounds, 2), self.score(positions).max(1))
            j = int(np.argmin(bounds))
            best = float(cells[j] + 0.5 * step)
            if step in (0.25, 0.0625, 0.015625):
                limit = min(limit, check_grid(self.placement(best), self.n)["continuous"])
            discarded = min(discarded, bounds[bounds > limit].min(initial=np.inf))
            keep = bounds <= limit
            cells, bounds = cells[keep], bounds[keep]
        return float(min(discarded, bounds.min(initial=np.inf))), best


def optimize(n, progress=print):
    records = []
    candidates = []
    for shape, count in sorted(classes().items()):
        problem = Placement(shape, n)
        item, z, lower = problem.screen()
        progress(f"{n} s {shape} screening lower {item['minimum']:.6f}")
        records.append(dict(shape=shape, translations_and_reflections=count, **item))
        candidates.append((problem, z, lower))
    chosen = int(np.argmin([entry["minimum"] for entry in records]))
    seed = candidates[chosen][0].placement(records[chosen]["center"])
    current = check_grid(seed, n)
    for i in np.argsort([entry["minimum"] for entry in records]):
        problem, z, lower = candidates[i]
        record = records[i]
        floor = record["minimum"]
        if floor <= current["continuous"]:
            floor, center = problem.tighten(z, lower, current["continuous"])
            if center is not None:
                candidate = problem.placement(center)
                audit = check_grid(candidate, n)
                if audit["continuous"] < current["continuous"]:
                    current, chosen, seed = audit, int(i), candidate
        record["floor"] = floor
        record["tests"] = len(problem.cache)
    floor = min(r["floor"] for r in records)
    if floor > current["continuous"] + 1e-6:
        raise ArithmeticError("No feasible spectral placement in interval")
    refined = plan(seed, n)
    release = check_grid(refined["rows"], n)
    reference = np.array(LAYOUTS["difference_set"]) + 170.5
    reference[2] -= 576
    return dict(
        shapes=records,
        index=chosen,
        lower=floor,
        rows=seed,
        best=current,
        proposal=refined,
        released=release,
        reviewer=check_grid(reference, n),
    )


def study(progress=print):
    with threadpool_limits(limits=1):
        return dict(
            sources={
                k: digest(Path(__file__).with_name(k + ".py"))
                for k in ("spectral", "design", "recovery")
            },
            combinations=sum(classes().values()),
            geometries=len(classes()),
            modes=MODES,
            noise_m=NOISE / np.sqrt(2),
            by_duration={str(n): optimize(n, progress) for n in DURATIONS},
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("runs/spectral.json"))
    path = p.parse_args().out
    result = study()
    if path.exists() and serialize(read(path)) != serialize(result):
        raise ValueError("Destination occupied")
    if not path.exists():
        save(path, result)
    for key, row in result["by_duration"].items():
        print(key, row["lower"], row["best"]["continuous"], row["released"]["continuous"])
