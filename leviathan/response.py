"""Force- and rate-limited heave response on historical forcing.

The device is a thought experiment, not fitted hydrodynamic coefficients.
Integrate the linear plant exactly for held surface samples and force ramps.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from scipy.linalg import expm

from .gauges import ranges
from .metrics import blocked_interval


@dataclass(frozen=True)
class Plant:
    mass: float = 1000.0
    period: float = 10.0
    damping: float = 0.1
    max_force: float = 60.0
    max_rate: float = 40.0

    @property
    def omega(self):
        return 2 * np.pi / self.period

    def matrices(self, dt, at=None):
        """Transition on [displacement, rate] under a held wave and a linear command ramp."""
        w = self.omega
        A = np.array(
            [[0, 1, 0, 0], [-(w**2), -2 * self.damping * w, 1, 0], [0, 0, 0, 1], [0, 0, 0, 0.0]]
        )
        M = expm(A * (dt if at is None else at))
        return (
            M[:2, :2],
            M[:2, 2] * w**2,
            (M[:2, 2] - M[:2, 3] / dt) / self.mass,
            M[:2, 3] / (dt * self.mass),
        )

    def preview(self, dt, delay, horizon=7):
        """Unconstrained horizon solution. Only the next move is sent, after clipping."""
        if not 1 <= delay < horizon:
            raise ValueError("Delay must leave a usable future move")
        A, b, c, d = self.matrices(dt)
        # Controls are ordered [state, waves, initial force, endpoints].
        width = 2 + horizon + 1 + horizon
        basis = np.eye(width)
        transform = basis[:2]
        costs = []
        for step in range(horizon):
            transform = (
                A @ transform
                + np.outer(b, basis[2 + step])
                + np.outer(c, basis[2 + horizon + step])
                + np.outer(d, basis[3 + horizon + step])
            )
            costs.append(np.diag([1.0, 0.5 / self.omega]) @ transform)
        lifted = np.vstack(costs)
        fixed = 3 + horizon + delay
        actuated = lifted[:, fixed:]
        effort = 4.0 / (self.mass * self.omega**2) ** 2
        return -np.linalg.solve(
            actuated.T @ actuated + effort * np.eye(horizon - delay),
            actuated.T @ lifted[:, :fixed],
        )[0]


def simulate(held, forecasts, plant, dt, delay):
    if dt <= 0 or not np.isfinite(held).all() or len(held) < 1:
        raise ValueError("Need a positive step and finite forcing")
    names = ("passive", "velocity", "zero_future", "persistence", "local", "array")
    N = len(names)
    state = np.zeros((N, 2))
    applied = np.zeros(N)
    queue = np.zeros((N, delay))
    a, b, c, d = plant.matrices(dt)
    gain = plant.preview(dt, delay)
    requests = np.empty((N, 7))
    out = np.empty((len(held), N, 4))
    step = plant.max_rate * dt
    for i, observation in enumerate(held):
        requests[:, 0] = observation
        requests[:3, 1:] = 0.0
        requests[3, 1:] = observation
        requests[4, 1:] = forecasts["local"][i, :6]
        requests[5, 1:] = forecasts["array"][i, :6]
        command = (
            state @ gain[:2] + requests @ gain[2:9] + applied * gain[9] + queue @ gain[10:]
        )
        command[0] = 0.0
        command[1] = -0.30 * plant.omega * plant.mass * state[1, 1]
        limited = np.clip(command, queue[:, -1] - step, queue[:, -1] + step)
        limited = np.clip(limited, -plant.max_force, plant.max_force)
        end = queue[:, 0].copy()
        out[i, :, :2] = state
        out[i, :, 2] = applied
        out[i, :, 3] = end
        state = state @ a.T + observation * b + applied[:, None] * c + end[:, None] * d
        applied = end
        queue[:, :-1] = queue[:, 1:]
        queue[:, -1] = limited
    if not np.isfinite(out).all():
        raise ArithmeticError("Device diverged")
    return dict(zip(names, out.transpose(1, 0, 2), strict=True))


def summarize(plant, dt, observations, sim):
    x, v, u0, u1 = sim.T
    work = positive = 0.0
    # Midpoint quadrature with eight substeps. Include both signs of work.
    for fraction in (np.arange(8) + 0.5) / 8:
        a, b, c, d = plant.matrices(dt, dt * fraction)
        rate = a[1, 0] * x + a[1, 1] * v + b[1] * observations + c[1] * u0 + d[1] * u1
        power = (u0 + (u1 - u0) * fraction) * rate
        work += np.sum(power) * dt / 8
        positive += np.maximum(power, 0).sum() * dt / 8
    return dict(
        rms_m=np.mean(x * x) ** 0.5,
        q995_m=np.quantile(abs(x), 0.995),
        peak_m=np.max(abs(x)),
        over_2_m_s=np.sum(abs(x) > 2) * dt,
        max_force_n=np.max(abs(u1)),
        rms_force_n=np.mean(u1**2) ** 0.5,
        max_rate_n_s=np.max(abs(u1 - u0)) / dt,
        net_work_kj=work / 1000,
        positive_kj=positive / 1000,
    )


def replay(data, forecasts, rate=1.0, plant=Plant()):
    dt = 1 / rate
    test = ranges(data)[2]
    start = np.flatnonzero(test)[0] - 300
    values = data.x[start:, 0, 0]
    predicted = {k: v[start:] for k, v in forecasts.items()}
    result = []
    for delay in (1, 2, 3):
        response = simulate(values, predicted, plant, dt, delay)
        metrics = {
            k: summarize(plant, dt, values[300:], state[300:]) for k, state in response.items()
        }
        gain = {}
        for ref in ("passive", "velocity", "persistence", "zero_future", "local"):
            delta = response[ref][300:, 0] ** 2 - response["array"][300:, 0] ** 2
            interval = blocked_interval(delta, data.index[test], days=600 * rate / 48, seed=923)
            interval.pop("days")
            gain[ref] = dict(**interval, seconds=600)
        result.append(
            dict(delay_samples=delay, delay_s=dt * delay, metrics=metrics, gain_m2=gain)
        )
    return dict(
        plant=asdict(plant),
        trials=result,
        step_s=dt,
        duration_s=test.sum() * dt,
        warmup=300,
        preview_samples=6,
    )
