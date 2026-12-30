"""Enclose the proposed extra scalar pilots separately from the floating search."""

import json

from menus import HERE, pilot, waves


def calculate():
    modes = list(waves(json.loads((HERE / "modes.json").read_text())["modes"]))
    return [
        dict(point=[y, t], levels=pilot(modes, y, t))
        for y, t in ((54, -31), (54, -40), (54, -32), (60, -55), (24, -75), (108, -75))
    ]


if __name__ == "__main__":
    print(json.dumps(dict(proposals=calculate()), separators=(",", ":"), sort_keys=True))
