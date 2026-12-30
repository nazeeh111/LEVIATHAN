"""Expand certified pilot intervals to cover two particular simulated grids."""

import argparse
from pathlib import Path

import numpy as np

from leviathan.catalogue import ordered_runs
from leviathan.census import OBSERVED, OFFSETS, REPRESENTATIVES, identity, load
from leviathan.evidence import CHECKS
from leviathan.records import digest, read, serialize


def calculate(cache):
    menu = read(CHECKS / "menus.json")
    keys = menu["pilots"]
    spans = {k: np.array(p["values"], dtype=np.int64) for k, p in keys.items()}
    sources = {}
    for n, step in ((64, 0.25), (96, 0.125)):
        original = load(cache, range(REPRESENTATIVES), n, step)
        histories = ordered_runs(original)["history"]
        sources[str(n)] = identity(n, step)
        for k, values in spans.items():
            i = int(np.flatnonzero(OFFSETS == int(k)).item())
            j = int(np.flatnonzero(OBSERVED == keys[k]["time"]).item())
            x = histories[:, i, j] * menu["unit"]
            if np.any(~np.isfinite(x)) or np.max(abs(x)) > 100 * menu["unit"]:
                raise ValueError("Unexpected simulated pilot")
            values[:, 0] = np.minimum(values[:, 0], np.floor(x) - 1)
            values[:, 1] = np.maximum(values[:, 1], np.ceil(x) + 1)
    return dict(
        menus=digest(CHECKS / "menus.json"),
        sources=sources,
        envelopes=spans,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--orbits", type=Path, default=Path("runs/local/orbits"))
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    data = calculate(args.orbits)
    with args.out.open("x", encoding="utf8") as stream:
        stream.write(serialize(data) + "\n")
