"""Recompute the near-threshold spatial comparison in world 296."""

import json
from fractions import Fraction as F

from certify import S, check, fixed_text
from continuous_waves import analyze, curvature, factors, phases
from decision import HERE, SCALE, spatial, traces
from repair import PAIR, programs, surface
from retiming import waves


def verify():
    commands = programs(json.loads((HERE / "decision.json").read_text())["commands"])
    modes = list(waves(json.loads((HERE / "modes.json").read_text())["modes"]))
    result = {}
    for shift in (None, 0, 67, 68, 200, 258):
        name = "untreated" if shift is None else "A" + str(shift or "")
        delay = commands["untreated" if shift is None else "A"].copy()
        if shift:
            delay[PAIR] += F(shift, 1000)
        time = traces(modes, delay)
        clock = phases(modes, delay)
        measurements = {}
        for mm in (0, 5, 10, 12, 13, 15, 20, 6000):
            y = -240 - F(mm, 1000)
            row = surface(time, spatial(modes, 288, y - 72))[296]
            lower, upper, _ = analyze(
                row, factors(modes, 288, y), clock, 296, curvature(modes), True
            )
            measurements[str(mm)] = [
                fixed_text(lower * SCALE, S, 8, False),
                fixed_text(upper * SCALE, S, 8),
            ]
        result[name] = measurements
    check(F(result["A68"]["12"][1]) < 8 < F(result["A68"]["13"][0]), "millimetre comparison")
    check(all(F(v[1]) < 8 for v in result["untreated"].values()), "pre-existing exposure")
    return dict(status="passed", word=296, start_m=[288, -240], south_mm=result)


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
