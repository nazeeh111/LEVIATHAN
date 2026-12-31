"""Upper bound for joint sensor and actuator design at 628 observation sites."""

from __future__ import annotations

import hashlib
import json
from fractions import Fraction as F

from certify import check
from continuous_waves import factors, survey
from decision import HERE, spatial
from refined_menu import refine
from repair import CAP, allowed, patch, programs
from retiming import waves
from sites import extra_sites

CORRECTIONS = {16: F(-162, 1000), 35: F(162, 1000)}
NAMES = ("A2", "B2", "untreated")


def changed(cmds, corrections):
    result = {}
    for k in ("A", "B"):
        row = cmds[k].copy()
        for index, delta in corrections.items():
            row[index] += delta
        check(max(map(abs, row)) <= CAP, "delay cap")
        result[k + "2"] = row
    return result


def baseline():
    old = json.loads((HERE / "continuous-receipt.json").read_text())["hits"]["untreated"]
    for i, v in enumerate(
        json.loads((HERE / "sites-receipt.json").read_text())["extra"]["untreated"]
    ):
        for w in v["exposed"]:
            old.setdefault(str(w), []).append(i + 625)
    return old


def outcomes(data, side):
    old = json.loads((HERE / "menus.json").read_text())["loss"]["untreated"]
    return allowed(
        dict(untreated=old, **data["inner_um"]),
        dict(untreated=baseline(), **data["hits"]),
        NAMES,
        side,
    )


def calculate(corrections, refine_words, progress=None):
    cmds = programs(json.loads((HERE / "decision.json").read_text())["commands"])
    modes = list(waves(json.loads((HERE / "modes.json").read_text())["modes"]))
    trial = changed(cmds, corrections)
    inner = patch(modes, trial)
    detail = refine(modes, trial["A2"], refine_words)
    for w, span in detail.items():
        inner["A2"][w] = span
    if progress:
        progress("inner", detail)
    sites = [
        (x, y, spatial(modes, x, y - 72), factors(modes, x, y))
        for x in range(-288, 289, 24)
        for y in range(0, 289, 24)
    ]
    hits = {}
    extra = {}
    for k, c in trial.items():
        hits[k] = survey(modes, sites, c)[0]
        extra[k] = extra_sites(modes, c)
        for index, entry in enumerate(extra[k]):
            for w in entry["exposed"]:
                hits[k].setdefault(str(w), []).append(625 + index)
        if progress:
            progress(k, len(hits[k]), [entry["height_um"] for entry in extra[k]])
    result = dict(
        status="passed",
        previous=hashlib.sha256((HERE / "sites-receipt.json").read_bytes()).hexdigest(),
        corrections_ms={str(k): int(v * 1000) for k, v in corrections.items()},
        inner_um=inner,
        extra=extra,
        hits=hits,
    )
    actions = outcomes(result, 1)
    check(all(actions), "no usable action")
    result["action_counts"] = [sum(len(g) == n for g in actions) for n in range(1, 4)]
    return result


def verify():
    return calculate(CORRECTIONS, (8, 16))


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
