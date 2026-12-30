"""Search for joint schedules in a finite family of line-indistinguishable seas.

This is a numerical proposal tool. Execute with python -m scripts.action_search.
Its outputs are candidates. Only verification/decision.py establishes the
reported guarantees. A different optimizer version can yield different commands.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from threadpoolctl import threadpool_limits

from leviathan.catalogue import basis
from leviathan.census import OBSERVED, OFFSETS
from leviathan.launch import programs
from leviathan.records import serialize
from leviathan.twins import sign_table


class Family:
    """A separable batch evaluator. Bit j toggles every tenth mode."""

    def __init__(self, spacing, interval):
        self.sea, _ = programs()
        s = self.sea
        self.axis = np.arange(-12.0, 12.01, spacing)
        self.time = np.arange(-18.0, 18.01, interval)
        self.signs = sign_table(10)
        self.shift = (1 - self.signs[:, s.group]) * s.split
        self.north = np.cos(self.axis[:, None, None] * s.ky + self.shift)
        phase = self.axis[:, None, None] * s.kx - self.time[None, :, None] * s.omega + s.phase
        self.angle = 2 * s.amplitude * np.exp(1j * phase)

    def sample(self, d, ids):
        """Maximal range with a common spatial coordinate in each assignment."""
        signal = (self.angle * np.exp(1j * d * self.sea.omega)).real.reshape(-1, 48)
        values = []
        for subset in np.array_split(ids, (len(ids) + 47) // 48):
            series = (self.north[:, subset] @ signal.T).reshape(
                len(self.axis), len(subset), len(self.axis), -1
            )
            ranges = np.ptp(series, axis=-1).transpose(1, 0, 2).reshape(len(subset), -1)
            rows, cols = np.unravel_index(ranges.argmax(1), (len(self.axis),) * 2)
            z = series[rows, np.arange(len(subset)), cols]
            witness = np.column_stack(
                [
                    subset,
                    self.axis[cols],
                    self.axis[rows],
                    self.time[z.argmax(1)],
                    self.time[z.argmin(1)],
                ]
            )
            values.append((ranges.max(1), witness))
        return tuple(np.concatenate([q[i] for q in values]) for i in (0, 1))

    def terms(self, point):
        i, x, y, t, u = point
        s = self.sea
        return (
            2
            * s.amplitude
            * np.cos(s.ky * y + self.shift[int(i)])
            * np.exp(1j * (s.kx * x + s.phase))
            * (np.exp(-1j * s.omega * t) - np.exp(-1j * s.omega * u))
        )

    def search(self, subset, cap, initial=None, rounds=8):
        w = self.sea.omega
        d = np.zeros(48) if initial is None else np.clip(initial, -cap, cap)
        active = set()
        for _ in range(rounds):
            values, points = self.sample(d, subset)
            worst = values.max()
            if worst < 7.92:
                break
            before = len(active)
            active.update(tuple(points[i]) for i in np.argsort(-values)[:24])
            if len(active) == before:
                break
            rows = np.stack([self.terms(p) for p in sorted(active)])

            def slack(x, matrix=rows):
                return x[-1] - (matrix @ np.exp(1j * w * x[:-1])).real

            def jac(x, matrix=rows):
                grad = (matrix * (w * np.exp(1j * w * x[:-1]))).imag
                return np.column_stack([grad, np.ones(len(grad))])

            sol = minimize(
                lambda x: x[-1],
                np.r_[d, worst],
                jac=lambda x: np.r_[np.zeros(48), 1.0],
                method="SLSQP",
                constraints=[dict(type="ineq", fun=slack, jac=jac)],
                bounds=[(-cap, cap)] * 48 + [(0.0, 15.0)],
                options=dict(ftol=1e-10, maxiter=150),
            )
            if not np.all(np.isfinite(sol.x)):
                raise ArithmeticError("Unusable proposal")
            d = sol.x[:-1]
        return d


def separate(history, ranges, threshold):
    """Only worlds with no safe alternative constrain a two-command decision."""
    first, second = map(np.asarray, ranges)
    if np.any(np.minimum(first, second) >= threshold):
        return dict(status="uncovered")
    constrained = [history[score >= threshold] for score in (second, first)]
    if not all(len(v) for v in constrained):
        return dict(status="common")
    options = []
    for left, right in (constrained, constrained[::-1]):
        lo, hi = left.max(axis=0), right.min(axis=0)
        pos = np.unravel_index(np.argmax(hi - lo), lo.shape)
        options.append(
            dict(
                radius=(hi[pos] - lo[pos]) / 2,
                offset=OFFSETS[pos[0]],
                at=OBSERVED[pos[1]],
                cut=(hi[pos] + lo[pos]) / 2,
                below=0 if left is constrained[0] else 1,
            )
        )
    best = max(options, key=lambda row: row["radius"])
    return dict(status="split" if best["radius"] > 0 else "overlap", **best)


def proposals(cap):
    grid = Family(4.0, 0.25)
    fine = Family(2.0, 0.125)
    values = np.arange(1024)
    # An initial split by sign limits the search cost. The final test
    # relaxes it to allow either schedule wherever both can work.
    commands = []
    scores = []
    for bit in (0, 1):
        ids = values[values % 2 == bit]
        seed = grid.search(ids, 0.25)
        d = fine.search(ids, cap, seed)
        estimates, _ = fine.sample(d, values)
        commands.append(d)
        scores.append(estimates)
    proposal = separate(basis(grid.sea, grid.signs), scores, 7.945)
    return dict(
        cap=cap,
        commands=commands,
        largest_grid_range=np.minimum(*scores).max(),
        observation=proposal,
        proof=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cap", type=float, default=0.26)
    args = parser.parse_args()
    if not 0 < args.cap <= 1 or args.out.exists():
        parser.error("Choose 0 < cap <= 1 second and a new file")
    with threadpool_limits(1):
        report = serialize(proposals(args.cap))
    with args.out.open("x") as stream:
        stream.write(report + "\n")
