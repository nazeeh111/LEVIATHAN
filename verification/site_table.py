"""Build an independently enclosed startup CSV at any integer tank position.

The loss table is copied from the interval study. Run menus.py and compare
that table first. Recompute the readings here, even for numerical candidates.
"""

import argparse
import json
from pathlib import Path

from certify import AMP, add, check, circular, divide, enc, mul, neg, rotate, total
from menus import HERE, UNIT, WORLDS, bit, outside, waves


def reduced(angle):
    # Extra angle doublings allow the entire period and earlier times.
    z = circular(divide(angle, 4))
    z = rotate(z, z)
    return rotate(z, z)


def generate(x, y):
    check(-576 <= x <= 576 and -576 <= y <= 576, "position outside periodic square")
    menu = json.loads((HERE / "menus.json").read_text())
    modes = list(waves(json.loads((HERE / "modes.json").read_text())["modes"]))
    pairs = []
    for kx, ky, w, phase in modes:
        hx = reduced(add(phase, mul(kx, enc(x))))
        time = reduced(neg(mul(w, enc(-75))))
        a = rotate(hx, time)[0]
        pairs.append([mul(mul(AMP, a), reduced(mul(ky, enc(y - 72 + z)))[0]) for z in (0, 144)])

    def dec(v):
        return ("-" if v < 0 else "") + f"{abs(v) // UNIT}.{abs(v) % UNIT:06d}".rstrip(
            "0"
        ).rstrip(".")

    def cell(r):
        return dec(r[0]) if r[0] == r[1] else dec(r[0]) + ".." + dec(r[1])

    lines = ["world,read:Start,loss:A,loss:B"]
    for i in range(WORLDS):
        r = outside(*total(pair[bit(i, j)] for j, pair in enumerate(pairs)))
        lines.append(
            ",".join([str(i), cell(r), cell(menu["loss"]["A"][i]), cell(menu["loss"]["B"][i])])
        )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("x", type=int)
    p.add_argument("y", type=int)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    text = generate(args.x, args.y)
    with args.out.open("x", encoding="utf8") as f:
        f.write(text)
    print(args.out)
