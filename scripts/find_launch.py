"""Regenerate launch witnesses using an exchange search and mixed-integer programming.

This optional proposal step uses SciPy 1.16 or newer for multipliers. Its
output is accepted only after the separate integer checker evaluates it.
"""

from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp, minimize
from threadpoolctl import threadpool_limits

SOURCE = Path(__file__).resolve().parents[1] / "verification"
# Start near the two strongest time differences of the unchanged field.
SEEDS = [[-12, 0, -10.9, -6.11], [-5, 0, -0.81, -5.75]]
REGION = [(-12, 12), (0, 12), (-18, 18), (-18, 18)]


class Field:
    def __init__(self):
        modes = json.loads((SOURCE / "modes.json").read_text())["modes"]
        nx, ny, phase, _ = zip(*modes, strict=True)
        self.kx = 2 * np.pi * np.asarray(nx) / 1152
        self.ky = 2 * np.pi * np.asarray(ny) / 1152
        self.f = np.sqrt(9.81 * np.hypot(self.kx, self.ky))
        self.phi = np.asarray(phase, float)
        self.amp = 2 / np.sqrt(48)
        x, y = np.meshgrid(np.arange(-12.0, 12.01, 1.5), np.arange(0, 12.01, 1.5))
        self.x, self.y = x.ravel(), y.ravel()
        self.t = np.arange(-18.0, 18.01, 0.125)
        self.spatial = (
            self.amp
            * np.cos(self.y[:, None] * self.ky)
            * np.exp(1j * (self.x[:, None] * self.kx + self.phi))
        )
        self.temporal = np.exp(-1j * self.t[None, :] * self.f[:, None])

    def terms(self, q):
        x, y, t, u = q
        return (
            self.amp
            * np.cos(self.ky * y)
            * np.exp(1j * (self.kx * x + self.phi))
            * (np.exp(-1j * self.f * t) - np.exp(-1j * self.f * u))
        )

    def response(self, c, cap, active):
        """Minimize a single weighted difference coordinate by coordinate."""
        angle = np.angle(c)
        delays = np.sign(angle) * np.minimum((np.pi - np.abs(angle)) / self.f, cap)
        delays[angle == 0] = cap
        improvement = np.real(c * (1 - np.exp(1j * self.f * delays)))
        keep = np.argsort(-improvement)[:active]
        result = np.zeros(48)
        result[keep] = delays[keep]
        return np.real(c @ np.exp(1j * result * self.f)), result

    def point(self, q, d):
        """Difference and analytic derivatives in x, y and both times."""
        x, y, t, u = q
        wave = self.amp * np.exp(1j * (self.kx * x + self.phi + self.f * d))
        left = wave * np.exp(-1j * self.f * t)
        right = wave * np.exp(-1j * self.f * u)
        factor = np.cos(self.ky * y)
        surf = (left - right) * factor
        return surf.sum().real, np.array(
            [
                -np.sum(surf.imag * self.kx),
                -np.sum((left - right).real * self.ky * np.sin(self.ky * y)),
                np.sum(left.imag * self.f * factor),
                -np.sum(right.imag * self.f * factor),
            ]
        )

    def worst(self, d):
        """Find a strong counterexample to a candidate. This is not a proof of coverage."""
        state = np.real((self.spatial * np.exp(1j * d * self.f)) @ self.temporal)
        hi, lo = state.argmax(1), state.argmin(1)
        rows = np.column_stack([self.x, self.y, self.t[hi], self.t[lo]])
        score = np.ptp(state, axis=1)
        out = []

        def objective(q):
            value, g = self.point(q, d)
            return -value, -g

        for i in np.argsort(-score):
            if any(
                np.linalg.norm((rows[i] - prev) * [0.08, 0.08, 0.4, 0.4]) <= 0.9
                for _, prev in out
            ):
                continue
            sol = minimize(
                objective,
                rows[i],
                jac=True,
                bounds=REGION,
                method="L-BFGS-B",
                options={"ftol": 1e-15, "gtol": 1e-10},
            )
            out.append((-sol.fun, sol.x))
            if len(out) >= 4 or score[i] < score.max() - 0.5:
                break
        return sorted(out, key=lambda z: -z[0])

    def separating_average(self, cap, active):
        """Maximize the lower certificate over two positions, times and weights."""
        init = np.r_[np.array(SEEDS).ravel(), 0.5, 0.5]

        def objective(params):
            pos = params[:8].reshape(-1, 4)
            weights = params[8:]
            cf = np.array([self.terms(q) for q in pos])
            val, d = self.response(weights @ cf, cap, active)
            g1 = np.concatenate(
                [w * self.point(q, d)[1] for q, w in zip(pos, weights, strict=True)]
            )
            g2 = np.real(cf @ np.exp(1j * self.f * d))
            return -val, -np.r_[g1, g2]

        constraint = {
            "type": "eq",
            "fun": lambda q: q[8:].sum() - 1,
            "jac": lambda q: np.r_[np.zeros(8), np.ones(2)],
        }
        sol = minimize(
            objective,
            init,
            jac=True,
            bounds=REGION * 2 + [(0, 1)] * 2,
            constraints=[constraint],
            method="SLSQP",
            options={"ftol": 1e-13, "maxiter": 200},
        )
        pos = sol.x[:8].reshape(-1, 4)
        weights = sol.x[8:] / sol.x[8:].sum()
        return pos, weights

    def sparse(self, active=28, cap=0.25):
        """Try ternary commands against a growing collection of differences."""
        qs = np.array(
            [[-12.0, 0.0, -10.9, -6.12], [-5.0, 0.0, -0.81, -5.75], [4.0, 0.0, -0.3, -5.29]]
        )
        eye = np.eye(48)
        offsets = np.r_[np.exp(1j * cap * self.f) - 1, np.exp(-1j * cap * self.f) - 1]
        for _ in range(20):
            cf = np.array([self.terms(q) for q in qs])
            a = np.real(np.hstack((cf, cf)) * offsets)
            lhs = np.block(
                [
                    [a, -np.ones((len(qs), 1))],
                    [eye, eye, np.zeros((48, 1))],
                    [np.ones((1, 96)), np.zeros((1, 1))],
                ]
            )
            bounds = Bounds(np.zeros(97), np.r_[np.ones(96), 20])
            rhs = np.r_[-cf.sum(1).real, np.ones(48), active]
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="Unrecognized options.*threads.*")
                sol = milp(
                    np.r_[np.zeros(96), 1.0],
                    integrality=np.r_[np.ones(96), 0],
                    bounds=bounds,
                    constraints=LinearConstraint(lhs, -np.inf, rhs),
                    options={"threads": 1, "mip_rel_gap": 1e-9},
                )
            if not sol.success:
                raise ArithmeticError(sol.message)
            d = cap * np.round(sol.x[:48] - sol.x[48:96])
            peaks = self.worst(d)
            if peaks[0][0] < 7.98:
                return d
            if peaks[0][0] - sol.fun < 1e-7:
                break
            qs = np.r_[qs, np.stack([q for h, q in peaks if h > sol.fun + 1e-8])]
        raise ArithmeticError(
            "No candidate with the desired margin. Verify the shipped schedule separately."
        )

    def optimize_cap(self, initial, qs):
        """Exchange active constraints against local peaks, then read their multipliers."""
        v = np.r_[initial, 0.2]
        limit = np.r_[
            np.column_stack([np.eye(48), np.ones(48)]),
            np.column_stack([-np.eye(48), np.ones(48)]),
        ]
        cuts = list(qs)
        for _ in range(35):
            c = np.array([self.terms(q) for q in cuts])

            def response(params, coefs=c):
                return 8.0 - np.real(coefs @ np.exp(1j * params[:-1] * self.f))

            def gradient(params, coefs=c):
                return np.column_stack(
                    [
                        np.imag(coefs * np.exp(1j * params[:-1] * self.f)) * self.f,
                        np.zeros(len(coefs)),
                    ]
                )

            sol = minimize(
                lambda x: x[-1],
                v,
                jac=lambda x: np.r_[np.zeros(48), 1],
                constraints=[
                    {"type": "ineq", "fun": response, "jac": gradient},
                    {"type": "ineq", "fun": lambda x: limit @ x, "jac": lambda x: limit},
                ],
                method="SLSQP",
                options={"ftol": 1e-13, "maxiter": 300},
            )
            v = sol.x
            peaks = self.worst(v[:-1])
            if peaks[0][0] - 8.0 < 1e-10:
                weights = sol.multipliers[: len(cuts)]
                weights = weights / weights.sum()
                keep = weights > 1e-6
                if np.count_nonzero(keep) != 2:
                    raise ArithmeticError("Expected two active tests")
                return (
                    v[:-1],
                    float(v[-1]),
                    np.array(cuts)[keep],
                    weights[keep] / weights[keep].sum(),
                )
            # Several mesh starts can converge on the same local maximum.
            # Replacing redundant cuts keeps SLSQP from losing numerical rank.
            updated = []
            for value, q in peaks:
                if value > 8 + 1e-11 and not any(np.linalg.norm(q - v) < 1e-4 for v in updated):
                    updated.append(q)
            cuts = updated + [
                q for q in cuts if not any(np.linalg.norm(q - v) < 1e-3 for v in updated)
            ]
            if not sol.success:
                v[-1] += 1e-6
        raise ArithmeticError("No stable cap proposal")


def dual_record(pos, weights):
    return dict(
        points=[[f"{v:.12f}" for v in pair] for pair in pos], weight=f"{weights[0]:.14f}"
    )


def search():
    field = Field()
    q, w = field.separating_average(0.195, 48)
    cf = w @ np.array([field.terms(x) for x in q])
    idx = int(np.argmin(abs(cf.imag * np.sin(0.195 * field.f))))
    _, initial = field.response(cf, 0.195, 48)
    out = dict(boundary_pair=idx)
    solutions = []
    for sign, label in [(1, "positive"), (-1, "negative")]:
        initial[idx] = sign * 0.195
        d, b, peaks, weights = field.optimize_cap(initial, q)
        out[label] = dual_record(peaks, weights)
        solutions.append((b, d))
    best, d = min(solutions, key=lambda z: z[0])
    low = np.floor(best * 1e9) / 1e9
    out["lower"] = f"{low:.9f}"
    out["upper"] = f"{low + 1e-9:.9f}"
    at_cap = abs(d) >= best - 1e-8
    d[at_cap] = np.sign(d[at_cap]) * (low + 1e-9)
    out["dense"] = [f"{v:.13f}" for v in d]
    out["sparse"] = dual_record(*field.separating_average(0.25, 27))
    out["switches"] = [str(float(v)) for v in field.sparse()]
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="New JSON path for a candidate witness")
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        proposal = search()
    with args.out.open("x") as output:
        json.dump(proposal, output, indent=2)
        output.write("\n")
    print("Proposed", args.out, "Run the independent verifier before accepting it.")
