"""Check the follow-up 200 ms timing change in the linear model.

Two ambiguous patch bounds receive a finer grid. The wider comparison
uses the continuous-time calculation on the original 625 sites.
"""

from __future__ import annotations

import hashlib
import json
from fractions import Fraction as F

import numpy as np
from certify import AMP, add, check, divide, mul, total
from continuous_waves import factors, phases, survey
from decision import ERR, HERE, SCALE, bit, compact, spatial
from menus import outside
from repair import LIMIT, PAIR, allowed, patch, programs
from retiming import UNIT, waves


def refine(modes, command, words):
    """At 1 m and 1/16 s, halve every step and quarter the interpolation bound."""
    clock = phases(modes, command)
    temporal = np.asarray(
        [[compact(c) for pair in clock(k * UNIT // 2) for c in pair] for k in range(-288, 289)],
        np.int64,
    )
    angles = np.array([spatial(modes, x, y) for x in range(-12, 13) for y in range(-12, 13)])
    residual = total(
        divide(mul(AMP, add(add(mul(x, x), mul(y, y)), divide(mul(w, w), 256))), 4)
        for x, y, w, _ in modes
    )[1]
    check(temporal.shape == (577, 96) and angles.shape == (625, 48, 2, 2), "mesh")
    values = {}
    for word in words:
        signs = [bit(word, i) for i in range(48)]
        space = angles[:, np.arange(48), signs, :].reshape(625, 96)
        signal = space @ temporal.T
        check(signal.dtype == np.int64, "integer accumulation")
        raw = int(np.ptp(signal, axis=1).max())
        values[word] = outside((raw - 2 * ERR) * SCALE, (raw + 2 * ERR) * SCALE + residual)
    return values


def verify(progress=None):
    modes = list(waves(json.loads((HERE / "modes.json").read_text())["modes"]))
    cmds = programs(json.loads((HERE / "decision.json").read_text())["commands"])
    path = HERE / "continuous-receipt.json"
    primary = json.loads(path.read_text())
    trial = {}
    for k in ("A", "B"):
        row = cmds[k].copy()
        row[PAIR] += F(1, 5)
        check(max(map(abs, row)) <= F(26, 100), "delay cap")
        trial[k + "200"] = row
    initial = patch(modes, trial)
    fine = refine(modes, trial["A200"], (8, 16))
    record = {}
    for word, new in fine.items():
        coarse = initial["A200"][word]
        check(
            coarse[0] < LIMIT <= coarse[1] and coarse[0] <= new[0] <= new[1] < LIMIT,
            "unresolved patch bound",
        )
        record[str(word)] = dict(coarse=coarse, fine=new)
        initial["A200"][word] = new
    if progress:
        progress("inner", record)
    sites = [
        (x, y, spatial(modes, x, y - 72), factors(modes, x, y))
        for x in range(-288, 289, 24)
        for y in range(0, 289, 24)
    ]
    hits, focus = {}, {}
    for k, c in trial.items():
        hits[k], focus[k], _ = survey(modes, sites, c)
        if progress:
            progress(k, focus[k])
    inner = {
        **initial,
        "untreated": json.loads((HERE / "menus.json").read_text())["loss"]["untreated"],
    }
    both = {**hits, "untreated": primary["hits"]["untreated"]}
    blocked = {}
    for side, key in enumerate(("lower", "upper")):
        permits = allowed(inner, both, ("A200", "B200", "untreated"), side)
        blocked[key] = [j for j, a in enumerate(permits) if not a]
    return dict(
        status="passed",
        previous=hashlib.sha256(path.read_bytes()).hexdigest(),
        shift_ms=200,
        refinement=record,
        inner_um=initial,
        hits=hits,
        focus_um=focus,
        blocked=blocked,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
