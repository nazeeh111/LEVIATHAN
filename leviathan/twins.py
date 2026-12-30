"""Phase twins. Exact directional ambiguities and an off-axis experiment.

Each pair has equal amplitudes at (kx, ±ky). Swapping its two phases changes
only a part of the surface that is odd across the line y=0.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from scipy.spatial import cKDTree

G = 9.81


@dataclass(frozen=True)
class Sea:
    box: float
    hs: float
    target: float
    nx: np.ndarray
    ny: np.ndarray
    phase: np.ndarray
    split: np.ndarray
    amplitude: np.ndarray
    group: np.ndarray

    @property
    def kx(self):
        return 2 * np.pi / self.box * self.nx

    @property
    def ky(self):
        return 2 * np.pi / self.box * self.ny

    @property
    def omega(self):
        return np.sqrt(G * np.hypot(self.kx, self.ky))

    @property
    def groups(self):
        return int(self.group.max() + 1)

    def components(self, x, y, t):
        """Return even part and columns multiplying the hidden signs."""
        theta = (
            np.asarray(x)[..., None] * self.kx
            - np.asarray(t)[..., None] * self.omega
            + self.phase
        )
        cross = np.asarray(y)[..., None] * self.ky
        common = 2 * self.amplitude * np.cos(theta)
        even = (common * np.cos(cross) * np.cos(self.split)).sum(-1)
        odd = common * np.sin(cross) * np.sin(self.split)
        return even, odd

    def surface(self, x, y, t, signs=1):
        e, o = self.components(x, y, t)
        return e + (o * signs).sum(-1)

    def modes(self):
        return dict(**asdict(self), kx=self.kx, ky=self.ky, omega=self.omega)


def packet(seed=117, hs=4.0, coherent=22, target=72.0, groups=10):
    """A purpose-built, periodic crossing sea. No sampling claim for the paired phases."""
    rng = np.random.default_rng(seed)
    nx, ny = np.meshgrid(np.arange(3, 13), np.arange(1, 9))
    radius = np.hypot(nx, ny)
    angle = np.arctan2(ny, nx)
    # Approximate directional, peaked gravity spectrum on an integer lattice.
    ratio = np.sqrt(radius / 6.4)
    shape = ratio**-5 * np.exp(-1.25 * ratio**-4)
    shape *= 3.3 ** np.exp(-0.5 * ((ratio - 1) / np.where(ratio <= 1, 0.07, 0.09)) ** 2)
    weight = shape * radius**-1.5 * np.exp(-0.5 * ((angle - 0.47) / 0.34) ** 2)
    weight[radius > 13] = 0.0
    n = 48
    chosen = rng.choice(len(nx.ravel()), n, p=weight.ravel() / weight.sum(), replace=False)
    nx, ny = nx.ravel()[chosen], ny.ravel()[chosen]
    if not 1 <= groups <= n or not 0 <= coherent <= n or hs <= 0:
        raise ValueError("Invalid component count or scale")
    # Stratified equal energy components. The first packet meets at (0,target,0).
    phase = rng.uniform(-np.pi, np.pi, n)
    phase[:coherent] = 0.0
    split = 2 * np.pi * ny * target / 1152.0
    amplitude = np.full(n, hs / (4 * np.sqrt(n)))
    return Sea(1152.0, hs, target, nx, ny, phase, split, amplitude, np.arange(n) % groups)


def individual_waves(trace):
    """Crest-to-trough heights between successive upward zero crossings."""
    z = np.asarray(trace)
    cuts = np.flatnonzero((z[:-1] <= 0) & (z[1:] > 0)) + 1
    return [
        (int(i), int(j), float(np.ptp(z[i:j])))
        for i, j in zip(cuts[:-1], cuts[1:], strict=True)
    ]


def highest(trace):
    return max(individual_waves(trace), key=lambda a: a[2], default=(0, 0, 0.0))


def worst_range(even, odd):
    """Sharp sampled range over all 2**K phase assignments, without enumeration.

    The range relaxes the consecutive-crossing definition. A value below
    threshold certifies exclusion for this sampled trace, a large range alone
    cannot certify a rogue wave.
    """
    even = np.asarray(even)
    odd = np.asarray(odd)
    if odd.ndim != 2 or even.shape != (len(odd),) or len(even) < 2:
        raise ValueError("Expected a time series and a time-by-mode matrix")
    best = -np.inf
    for i, hi in enumerate(even):
        distances = hi - even + np.sum(np.abs(odd[i] - odd), axis=1)
        j = int(distances.argmax())
        if distances[j] > best:
            best = distances[j]
            pair = (i, j)
    diff = odd[pair[0]] - odd[pair[1]]
    signs = np.where(diff >= 0, 1, -1)
    return float(best), pair, signs


def grouped(odd, sea):
    return odd @ (sea.group[:, None] == np.arange(sea.groups))


def sign_table(count):
    if not 1 <= count <= 15:
        raise ValueError("Finite catalogue supports one to fifteen sign groups")
    return 1 - 2 * ((np.arange(2**count)[:, None] >> np.arange(count)) & 1)


def catalogue(sea, times):
    signs = sign_table(sea.groups)
    e, o = sea.components(0, sea.target, times)
    traces = e + signs @ grouped(o, sea).T
    ratios = np.array([highest(row)[2] for row in traces]) / sea.hs
    return signs, ratios


def distinguish(odd, signs, positive):
    """Half of the closest opposed history distance in the sup norm."""
    pos = np.flatnonzero(positive)
    neg = np.flatnonzero(~positive)
    if not len(pos) or not len(neg):
        raise ValueError("Experiment needs both outcomes")
    obs = signs @ odd.T
    radii, idx = cKDTree(obs[neg]).query(obs[pos], p=np.inf)
    i = int(np.argmin(radii))
    return float(radii[i] / 2), (int(pos[i]), int(neg[idx[i]]))


def design(sea, signs, ratios):
    """Choose a sensor without access to which of the enumerated worlds occurred."""
    times = np.arange(-75.0, -29.9, 1.0)
    x = -96.0
    rows = []
    for y in np.arange(0.0, 150.0, 6.0):
        _, o = sea.components(x, y, times)
        bound, pair = distinguish(grouped(o, sea), signs, ratios >= 2)
        rows.append(dict(y=y, radius=bound, pair=pair))
    best = max(rows, key=lambda r: r["radius"])
    return dict(x=x, start=times[0], end=times[-1], dt=1, locations=rows, best=best)


def run(sea=None):
    sea = sea or packet()
    t = np.arange(-18.0, 18.001, 0.125)
    a = sea.surface(0, sea.target, t)
    b = sea.surface(0, sea.target, t, -1)
    tt = np.arange(-75.0, 18.001, 0.125)
    e, o = sea.components(0, sea.target, t)
    upper, pair, witness = worst_range(e, o)
    attained = e + o @ witness
    signs, ratios = catalogue(sea, t)
    design_result = design(sea, signs, ratios)
    fine_t = np.arange(-18.0, 18.0001, 0.03125)
    return dict(
        sea=sea.modes(),
        window=[t[0], t[-1]],
        dt=0.125,
        a=dict(peak=float(a.max()), height=highest(a)[2], ratio=highest(a)[2] / sea.hs),
        b=dict(peak=float(b.max()), height=highest(b)[2], ratio=highest(b)[2] / sea.hs),
        fine_ratios=[
            highest(sea.surface(0, sea.target, fine_t, s))[2] / sea.hs for s in (1, -1)
        ],
        line_error=max(
            float(np.max(np.abs(sea.surface(x, 0, tt) - sea.surface(x, 0, tt, -1))))
            for x in (-240.0, -96.0, 0.0, 144.0)
        ),
        spread_bound=dict(
            upper=upper,
            times=t[list(pair)],
            signs=witness,
            attained=np.ptp(attained),
            max_individual=highest(attained)[2],
            actual_assignments=2 ** len(witness),
        ),
        catalogue=dict(
            groups=sea.groups,
            total=len(ratios),
            events=int((ratios >= 2).sum()),
            min_ratio=ratios.min(),
            max_ratio=ratios.max(),
            ratios=ratios,
            design=design_result,
        ),
    )
