"""Read complete waves from the saved elevation traces independently.

The linear path is reconstructed directly from each directional wave. The
cubic path is checked against the separate matched survey. Supply --fields
to compare every reported outside wave with the unabridged 628-site records.
"""

from __future__ import annotations

import argparse
import json
import math
from decimal import Decimal, localcontext
from pathlib import Path

if __package__:
    from . import transfer
else:
    import transfer

require = transfer.require
CASES = ((1, 144, 8), (2, 144, 8), (3, 96, 8), (3, 144, 8), (3, 144, 16))
KEYS = ("untreated", "A1")
CELLS = (244, 245, 246)
SITES = [[24 * (i % 25 - 12), 24 * (i // 25 - 12)] for i in CELLS]


def wave(values):
    """First maximum among consecutive complete upcrossing intervals."""
    cuts = [j for j in range(1, len(values)) if values[j - 1] <= 0 < values[j]]
    candidates = []
    for a, b in zip(cuts, cuts[1:], strict=False):
        hi = max(range(a, b), key=values.__getitem__)
        lo = min(range(a, b), key=values.__getitem__)
        candidates.append(
            dict(crest=hi, trough=lo, start=a, stop=b, height=values[hi] - values[lo])
        )
    require(candidates, "Missing complete wave")
    return max(candidates, key=lambda r: r["height"])


def linear(x, y, word, command):
    with localcontext() as ctx:
        ctx.prec = 50
        delays = [Decimal(0)] * 48
        if command == "A1":
            delays = list(map(Decimal, transfer.read("decision.json")["commands"]["A"]))
            delays[16] -= Decimal("0.413")
    amplitudes = []
    for i, (nx, ny, phi, _) in enumerate(transfer.read("modes.json")["modes"]):
        kx = nx * math.pi / 576
        ky = ny * math.pi / 576
        omega = math.sqrt(9.81 * math.hypot(kx, ky))
        center = 72 if word & (1 << (i % 10)) == 0 else -72
        for side in (-1, 1):
            angle = float(phi) + kx * x + side * ky * (y - center) + omega * float(delays[i])
            amplitudes.append((angle, omega))
    return [
        math.fsum(math.cos(a - b * t / 8) for a, b in amplitudes) / math.sqrt(48)
        for t in range(-144, 145)
    ]


def verify(fields=None):
    original = transfer.read("forced.json")
    traces = transfer.read("outside-wave.json")
    require(traces["source"] == original["source"] == transfer.sources(), "Changed solver")
    require(
        traces["code"] == transfer.digest(transfer.SOURCE / "outside_wave.py")
        and traces["original"] == transfer.digest(transfer.HERE / "forced.json"),
        "Changed replay",
    )
    expected = [[*spec, k] for spec in CASES for k in KEYS]
    require(
        traces["jobs"] == expected and traces["sites"] == SITES and traces["word"] == 114,
        "Different sites or commands",
    )
    checked = {}
    for spec, row in zip(expected, traces["records"], strict=True):
        order, n, hz, key = spec
        require(
            [row[k] for k in ("order", "grid", "hz", "command")] == spec, "Different equation"
        )
        if order == 1:
            require(row["drift"] is None, "Unexpected integration")
        else:
            require(math.isfinite(row["drift"]), "Non-finite energy")
        values = row["levels"]
        require(
            len(values) == 3
            and all(len(z) == 36 * hz + 1 and all(math.isfinite(v) for v in z) for z in values),
            "Incomplete series",
        )
        peaks = [wave(z) for z in values]
        require(peaks == row["waves"], "Incomplete or nonmaximum wave")
        if order == 1:
            for (x, y), z in zip(SITES, values, strict=True):
                series = linear(x, y, 114, key)
                require(
                    max(abs(x1 - x2) for x1, x2 in zip(series, z, strict=True)) < 1e-10,
                    "Linear propagation changed",
                )
        if hz == 16:
            require([wave(z[::2]) for z in values] == row["thinned"], "Thinning mismatch")
        if hz == 8 and order == 3:
            label = "coarse" if n == 96 else "fine"
            trial = next(r for r in original[label] if r["word"] == 114 and r["command"] == key)
            require(
                [i for i, r in zip(CELLS, peaks, strict=True) if r["height"] >= 8]
                == [i for i in CELLS if i in trial["high"]],
                "Changed exceedances",
            )
            require(
                all(r["height"] <= trial["wide_max"] for r in peaks),
                "Larger than outside maximum",
            )
            if key == "A1":
                require(
                    trial["added"] == list(CELLS)
                    and trial["worst"]
                    == [
                        245,
                        checked[3, n, hz, "untreated"]["waves"][1]["height"],
                        peaks[1]["height"],
                    ],
                    "Changed failure",
                )
            if fields:
                file = fields / f"{n}-114-{key}.json"
                require(file.is_file() and not file.is_symlink(), "Missing original field")
                full = json.loads(file.read_text())
                require(
                    full["source"] == traces["source"]
                    and full["value"]["word"] == 114
                    and full["value"]["grid"] == n
                    and full["value"]["command"] == key,
                    "Different field",
                )
                require(
                    all(
                        full["value"]["height"][i] == r["height"]
                        for i, r in zip(CELLS, peaks, strict=True)
                    ),
                    "Mismatch with simulation",
                )
        checked[tuple(spec)] = row

    def pair(order, n, hz, thin=False):
        return [
            [
                checked[order, n, hz, key]["thinned" if thin else "waves"][i]["height"]
                for key in KEYS
            ]
            for i in range(3)
        ]

    result = dict(
        linear=pair(1, 144, 8),
        quadratic=pair(2, 144, 8),
        coarse=pair(3, 96, 8),
        cubic=pair(3, 144, 8),
        step=pair(3, 144, 16, True),
        dense=pair(3, 144, 16),
    )
    return dict(
        sha256=transfer.digest(transfer.HERE / "outside-wave.json"), sites=SITES, heights=result
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fields", type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.fields), sort_keys=True, separators=(",", ":")))
